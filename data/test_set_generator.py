"""
Test Set Generator
Generates test questions from PDF documents for RAG evaluation
"""

import os
import sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent.parent))

import json
import random
from typing import List, Dict, Any
from openai import OpenAI
from loguru import logger
from tqdm import tqdm
from ingest.pdf_processor import PDFProcessor


class TestSetGenerator:
    """Generate test questions from documents"""

    def __init__(
        self,
        api_key: str = None,
        model_name: str = "deepseek-chat"
    ):
        """
        Initialize test set generator

        Args:
            api_key: API key for LLM (if None, reads from env)
            model_name: Model name for question generation
        """
        if api_key is None:
            api_key = os.getenv("DEEPSEEK_API_KEY")

        if not api_key:
            raise ValueError("API key not found")

        self.client = OpenAI(
            api_key=api_key,
            base_url="https://api.deepseek.com"
        )
        self.model_name = model_name
        logger.info(f"TestSetGenerator initialized with {model_name}")

    def _generate_questions_from_page(
        self,
        page_data: Dict[str, Any],
        question_type: str,
        num_questions: int = 1
    ) -> List[Dict[str, Any]]:
        """
        Generate questions from a single page

        Args:
            page_data: Page data dict with text, source, page
            question_type: Type of question to generate
            num_questions: Number of questions to generate

        Returns:
            List of question dicts
        """
        text = page_data['text']
        source = page_data['source']
        page = page_data['page']

        # Skip if page is too short
        if len(text) < 100:
            return []

        # Create prompt based on question type
        prompts = {
            'basic_fact': f"""基于以下金融文档内容，生成{num_questions}个基础事实查询问题。
这些问题应该能从文档中直接找到明确答案，如：时间、名称、数字、具体规定等。

文档内容：
{text}

请以JSON格式输出，包含question（问题）和answer（答案）字段。
输出格式示例：
{{"questions": [{{"question": "...", "answer": "..."}}]}}
""",
            'multi_condition': f"""基于以下金融文档内容，生成{num_questions}个多条件查询问题。
这些问题需要综合文档中多处信息才能回答，如：对比、筛选、条件组合等。

文档内容：
{text}

请以JSON格式输出，包含question（问题）和answer（答案）字段。
输出格式示例：
{{"questions": [{{"question": "...", "answer": "..."}}]}}
""",
            'summarization': f"""基于以下金融文档内容，生成{num_questions}个文档总结类问题。
这些问题要求对内容进行归纳总结，如：核心观点、主要内容、关键发现等。

文档内容：
{text}

请以JSON格式输出，包含question（问题）和answer（答案）字段。
输出格式示例：
{{"questions": [{{"question": "...", "answer": "..."}}]}}
""",
            'reasoning': f"""基于以下金融文档内容，生成{num_questions}个推理分析类问题。
这些问题需要基于文档信息进行推理和分析，如：趋势判断、影响分析、原因推测等。

文档内容：
{text}

请以JSON格式输出，包含question（问题）和answer（答案）字段。
输出格式示例：
{{"questions": [{{"question": "...", "answer": "..."}}]}}
"""
        }

        prompt = prompts.get(question_type, prompts['basic_fact'])

        try:
            response = self.client.chat.completions.create(
                model=self.model_name,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.7,
                max_tokens=1500
            )

            content = response.choices[0].message.content.strip()

            # Parse JSON response
            # Try to extract JSON from markdown code blocks
            if "```json" in content:
                content = content.split("```json")[1].split("```")[0].strip()
            elif "```" in content:
                content = content.split("```")[1].split("```")[0].strip()

            data = json.loads(content)
            questions_list = data.get('questions', [])

            # Add metadata
            result = []
            for q_data in questions_list:
                result.append({
                    'question': q_data.get('question', ''),
                    'ground_truth': q_data.get('answer', ''),
                    'source': source,
                    'page': page,
                    'reference_context': text,
                    'question_type': question_type
                })

            return result

        except Exception as e:
            logger.error(f"Failed to generate questions: {str(e)}")
            return []

    def generate_test_set(
        self,
        pdf_dir: str,
        distribution: Dict[str, int],
        output_path: str
    ) -> List[Dict[str, Any]]:
        """
        Generate full test set from PDFs

        Args:
            pdf_dir: Directory containing PDF files
            distribution: Dict mapping question types to counts
            output_path: Path to save test set JSON

        Returns:
            List of test questions
        """
        logger.info("=" * 60)
        logger.info("Generating Test Set")
        logger.info("=" * 60)

        # Extract pages from PDFs
        logger.info("Processing PDF documents...")
        pdf_processor = PDFProcessor(use_pdfplumber=True)
        pages_data = pdf_processor.process_directory(pdf_dir)

        if not pages_data:
            raise ValueError("No pages extracted from PDFs")

        logger.info(f"Extracted {len(pages_data)} pages from PDFs")

        # Map question types
        type_mapping = {
            'basic_fact': 'basic_fact',
            'multi_condition': 'multi_condition',
            'summarization': 'summarization',
            'reasoning': 'reasoning'
        }

        all_questions = []

        # Generate questions for each type
        for q_type_key, target_count in distribution.items():
            q_type = type_mapping.get(q_type_key, 'basic_fact')

            logger.info(f"\nGenerating {target_count} questions of type: {q_type}")

            # Sample pages randomly
            sampled_pages = random.sample(pages_data, min(len(pages_data), target_count))

            # Generate questions
            for page_data in tqdm(sampled_pages, desc=f"Generating {q_type}"):
                questions = self._generate_questions_from_page(
                    page_data,
                    q_type,
                    num_questions=1
                )
                all_questions.extend(questions)

                # Break if we reach target
                if len([q for q in all_questions if q['question_type'] == q_type]) >= target_count:
                    break

        # Shuffle and trim to exact distribution
        logger.info(f"\nGenerated {len(all_questions)} questions in total")

        # Save test set
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(all_questions, f, ensure_ascii=False, indent=2)

        logger.success(f"✓ Test set saved to {output_path}")
        logger.info(f"  Total questions: {len(all_questions)}")

        # Print statistics
        type_counts = {}
        for q in all_questions:
            q_type = q['question_type']
            type_counts[q_type] = type_counts.get(q_type, 0) + 1

        logger.info("\nQuestion type distribution:")
        for q_type, count in type_counts.items():
            logger.info(f"  {q_type}: {count}")

        return all_questions


if __name__ == "__main__":
    from dotenv import load_dotenv
    import yaml

    load_dotenv()

    # Load config
    with open("config/baseline.yaml", 'r', encoding='utf-8') as f:
        config = yaml.safe_load(f)

    generator = TestSetGenerator()

    test_set = generator.generate_test_set(
        pdf_dir=config['paths']['raw_pdfs'],
        distribution=config['test_set']['distribution'],
        output_path=os.path.join(config['paths']['test_set'], 'test_set.json')
    )

    print(f"\nGenerated {len(test_set)} test questions")
