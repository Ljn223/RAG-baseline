"""
Answer Generator
Generates answers using LLM based on retrieved context
"""

import os
from typing import List, Dict, Any, Optional
from openai import OpenAI
from loguru import logger


class AnswerGenerator:
    """Generate answers using LLM"""

    def __init__(
        self,
        provider: str = "deepseek",
        model_name: str = "deepseek-chat",
        api_key: Optional[str] = None,
        temperature: float = 0.1,
        max_tokens: int = 2048,
        prompt_template: Optional[str] = None
    ):
        """
        Initialize answer generator

        Args:
            provider: LLM provider ('deepseek', 'openai')
            model_name: Model name
            api_key: API key (if None, reads from env)
            temperature: Sampling temperature
            max_tokens: Maximum tokens in response
            prompt_template: Custom prompt template
        """
        self.provider = provider
        self.model_name = model_name
        self.temperature = temperature
        self.max_tokens = max_tokens

        # Get API key
        if api_key is None:
            if provider == "deepseek":
                api_key = os.getenv("DEEPSEEK_API_KEY")
            else:
                api_key = os.getenv("OPENAI_API_KEY")

        if not api_key:
            raise ValueError(f"API key not found for provider: {provider}")

        # Initialize client
        if provider == "deepseek":
            self.client = OpenAI(
                api_key=api_key,
                base_url="https://api.deepseek.com"
            )
        else:
            self.client = OpenAI(api_key=api_key)

        # Set prompt template
        if prompt_template is None:
            self.prompt_template = self._default_prompt_template()
        else:
            self.prompt_template = prompt_template

        logger.info(f"AnswerGenerator initialized: {provider}/{model_name}")

    def _default_prompt_template(self) -> str:
        """Default prompt template"""
        return """你是一个金融领域的专业助手。请基于以下检索到的文档内容回答用户问题。

检索到的文档：
{context}

用户问题：{question}

请仔细阅读文档内容，如果文档中包含答案，请准确回答；如果文档中没有相关信息，请明确说明"根据提供的文档无法回答该问题"。
不要编造或推测文档中没有的信息。

回答："""

    def _format_context(self, retrieved_chunks: List[Dict[str, Any]]) -> str:
        """Format retrieved chunks into context string"""
        context_parts = []

        for idx, chunk in enumerate(retrieved_chunks, 1):
            source = chunk.get('source', 'Unknown')
            page = chunk.get('page', 'Unknown')
            text = chunk.get('text', '')

            context_parts.append(f"[文档{idx}] 来源: {source}, 页码: {page}\n{text}")

        return "\n\n".join(context_parts)

    def generate(
        self,
        question: str,
        retrieved_chunks: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Generate answer for a question

        Args:
            question: User question
            retrieved_chunks: List of retrieved chunk dicts

        Returns:
            Dict with answer and metadata
        """
        # Format context
        context = self._format_context(retrieved_chunks)

        # Create prompt
        prompt = self.prompt_template.format(
            context=context,
            question=question
        )

        # Call LLM
        try:
            response = self.client.chat.completions.create(
                model=self.model_name,
                messages=[
                    {"role": "user", "content": prompt}
                ],
                temperature=self.temperature,
                max_tokens=self.max_tokens
            )

            answer = response.choices[0].message.content.strip()

            # Prepare result
            result = {
                'question': question,
                'answer': answer,
                'context': context,
                'retrieved_chunks': retrieved_chunks,
                'model': self.model_name,
                'usage': {
                    'prompt_tokens': response.usage.prompt_tokens,
                    'completion_tokens': response.usage.completion_tokens,
                    'total_tokens': response.usage.total_tokens
                }
            }

            logger.debug(f"Generated answer for: {question[:50]}... (tokens: {response.usage.total_tokens})")
            return result

        except Exception as e:
            logger.error(f"Failed to generate answer: {str(e)}")
            return {
                'question': question,
                'answer': f"生成答案时出错: {str(e)}",
                'context': context,
                'retrieved_chunks': retrieved_chunks,
                'error': str(e)
            }

    def generate_batch(
        self,
        questions: List[str],
        retrieved_chunks_list: List[List[Dict[str, Any]]]
    ) -> List[Dict[str, Any]]:
        """
        Generate answers for multiple questions

        Args:
            questions: List of questions
            retrieved_chunks_list: List of retrieved chunks for each question

        Returns:
            List of result dicts
        """
        if len(questions) != len(retrieved_chunks_list):
            raise ValueError("Number of questions must match number of retrieved chunks lists")

        results = []
        for question, chunks in zip(questions, retrieved_chunks_list):
            result = self.generate(question, chunks)
            results.append(result)

        return results


if __name__ == "__main__":
    # Test the generator
    from dotenv import load_dotenv
    load_dotenv()

    generator = AnswerGenerator(
        provider="deepseek",
        model_name="deepseek-chat",
        temperature=0.1
    )

    # Mock retrieved chunks
    mock_chunks = [
        {
            'text': '国电电力主要从事火力发电和水力发电业务。',
            'source': '国电电力.pdf',
            'page': 1,
            'score': 0.95
        },
        {
            'text': '公司拥有多个发电厂，总装机容量达到1000万千瓦。',
            'source': '国电电力.pdf',
            'page': 2,
            'score': 0.88
        }
    ]

    result = generator.generate(
        question="国电电力的主营业务是什么？",
        retrieved_chunks=mock_chunks
    )

    print(f"Question: {result['question']}")
    print(f"Answer: {result['answer']}")
    print(f"Tokens used: {result.get('usage', {}).get('total_tokens', 'N/A')}")
