"""
RAGAS Evaluator
Performs RAGAS evaluation on RAG outputs
"""

import sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent.parent))

# Workaround for langchain_community deprecation issue
# RAGAS 0.4.3 still tries to import from deprecated langchain_community.chat_models.vertexai
from unittest.mock import MagicMock
sys.modules['langchain_community.chat_models.vertexai'] = MagicMock()

import json
import os
from typing import List, Dict, Any
from datasets import Dataset
from ragas import evaluate
from ragas.metrics.collections.faithfulness import Faithfulness
from ragas.metrics.collections.answer_relevancy import AnswerRelevancy
from ragas.metrics.collections.context_precision import ContextPrecision
from ragas.metrics.collections.context_recall import ContextRecall
from ragas.llms import llm_factory
from ragas.embeddings import OpenAIEmbeddings
from openai import OpenAI
from dotenv import load_dotenv
from loguru import logger

# Load environment variables
load_dotenv()


class RAGASEvaluator:
    """Evaluate RAG performance using RAGAS metrics"""

    def __init__(self, api_key: str = None, use_deepseek: bool = True):
        """
        Initialize RAGAS evaluator

        Args:
            api_key: API key for RAGAS metrics (OpenAI or DeepSeek)
            use_deepseek: If True, use DeepSeek API (default). If False, use OpenAI API.
        """
        # Configure LLM for RAGAS metrics using llm_factory
        if use_deepseek:
            deepseek_key = api_key or os.getenv('DEEPSEEK_API_KEY')
            if not deepseek_key:
                raise ValueError("DeepSeek API key not found. Set DEEPSEEK_API_KEY or pass api_key")

            # Create DeepSeek client (OpenAI-compatible)
            client = OpenAI(
                api_key=deepseek_key,
                base_url="https://api.deepseek.com/v1"
            )
            self.llm = llm_factory('deepseek-chat', client=client)

            # Use OpenAI embeddings (DeepSeek doesn't have embedding API)
            openai_key = os.getenv('OPENAI_API_KEY')
            if openai_key:
                openai_client = OpenAI(api_key=openai_key)
                self.embeddings = OpenAIEmbeddings(
                    model='text-embedding-3-small',
                    client=openai_client
                )
                logger.info("Using DeepSeek API for LLM and OpenAI for embeddings")
            else:
                raise ValueError("OPENAI_API_KEY required for embeddings. DeepSeek doesn't provide embedding API.")
        else:
            openai_key = api_key or os.getenv('OPENAI_API_KEY')
            if not openai_key:
                raise ValueError("OpenAI API key not found. Set OPENAI_API_KEY or pass api_key")

            client = OpenAI(api_key=openai_key)
            self.llm = llm_factory('gpt-4o-mini', client=client)
            self.embeddings = OpenAIEmbeddings(
                model='text-embedding-3-small',
                client=client
            )
            logger.info("Using OpenAI API for RAGAS evaluation")

        # Initialize metrics with LLM and embeddings (required in RAGAS 0.4+)
        self.metrics = [
            Faithfulness(llm=self.llm),
            AnswerRelevancy(llm=self.llm, embeddings=self.embeddings),
            ContextPrecision(llm=self.llm),
            ContextRecall(llm=self.llm)
        ]
        logger.info("RAGAS Evaluator initialized with 4 metrics")

    def prepare_dataset(
        self,
        results: List[Dict[str, Any]]
    ) -> Dataset:
        """
        Prepare results for RAGAS evaluation

        Args:
            results: List of RAG result dicts with:
                - question: str
                - answer: str (RAG generated)
                - contexts: List[str] (retrieved contexts)
                - ground_truth: str (expected answer)

        Returns:
            HuggingFace Dataset for RAGAS
        """
        data = {
            'question': [],
            'answer': [],
            'contexts': [],
            'ground_truth': []
        }

        for result in results:
            data['question'].append(result['question'])
            data['answer'].append(result.get('answer', ''))

            # contexts must be a list of strings
            contexts = result.get('contexts', [])
            if isinstance(contexts, str):
                contexts = [contexts]
            data['contexts'].append(contexts)

            data['ground_truth'].append(result.get('ground_truth', ''))

        dataset = Dataset.from_dict(data)
        logger.info(f"Prepared dataset with {len(dataset)} samples")
        return dataset

    def evaluate(
        self,
        results: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Run RAGAS evaluation

        Args:
            results: List of RAG result dicts

        Returns:
            Dict with metric scores
        """
        logger.info("=" * 60)
        logger.info("Running RAGAS Evaluation")
        logger.info("=" * 60)

        # Prepare dataset
        dataset = self.prepare_dataset(results)

        # Run evaluation
        logger.info("Computing RAGAS metrics...")
        try:
            eval_results = evaluate(
                dataset,
                metrics=self.metrics,
                llm=self.llm,
                embeddings=self.embeddings
            )

            # Extract scores
            scores = {
                'faithfulness': float(eval_results['faithfulness']),
                'answer_relevancy': float(eval_results['answer_relevancy']),
                'context_precision': float(eval_results['context_precision']),
                'context_recall': float(eval_results['context_recall'])
            }

            # Calculate average
            scores['average'] = sum(scores.values()) / len(scores)

            logger.success("✓ RAGAS evaluation completed")
            logger.info("\nRAGAS Metrics:")
            for metric, score in scores.items():
                logger.info(f"  {metric}: {score:.4f}")

            return scores

        except Exception as e:
            logger.error(f"RAGAS evaluation failed: {str(e)}")
            return {
                'error': str(e),
                'faithfulness': 0.0,
                'answer_relevancy': 0.0,
                'context_precision': 0.0,
                'context_recall': 0.0,
                'average': 0.0
            }


class HumanEvaluator:
    """Manual evaluation with scoring scale"""

    def __init__(self, scoring_scale: int = 5):
        """
        Initialize human evaluator

        Args:
            scoring_scale: Maximum score (1 to scoring_scale)
        """
        self.scoring_scale = scoring_scale
        logger.info(f"HumanEvaluator initialized with {scoring_scale}-point scale")

    def evaluate_sample(
        self,
        question: str,
        ground_truth: str,
        generated_answer: str
    ) -> Dict[str, Any]:
        """
        Evaluate a single sample manually

        Args:
            question: Question text
            ground_truth: Expected answer
            generated_answer: RAG generated answer

        Returns:
            Dict with score and notes
        """
        print("\n" + "=" * 60)
        print("Manual Evaluation")
        print("=" * 60)
        print(f"\nQuestion: {question}")
        print(f"\nGround Truth: {ground_truth}")
        print(f"\nGenerated Answer: {generated_answer}")
        print(f"\nScoring Scale (1-{self.scoring_scale}):")
        print(f"  {self.scoring_scale}: 完全正确")
        print(f"  {self.scoring_scale - 1}: 基本正确，有轻微遗漏")
        print(f"  {(self.scoring_scale + 1) // 2}: 部分正确")
        print(f"  2: 相关但错误")
        print(f"  1: 完全错误")

        while True:
            try:
                score = int(input(f"\nEnter score (1-{self.scoring_scale}): "))
                if 1 <= score <= self.scoring_scale:
                    break
                print(f"Please enter a number between 1 and {self.scoring_scale}")
            except ValueError:
                print("Please enter a valid number")

        notes = input("Notes (optional): ").strip()

        return {
            'score': score,
            'notes': notes,
            'normalized_score': score / self.scoring_scale
        }

    def calculate_metrics(
        self,
        evaluation_results: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Calculate aggregate metrics from human evaluations

        Args:
            evaluation_results: List of evaluation result dicts

        Returns:
            Dict with aggregate metrics
        """
        scores = [r['score'] for r in evaluation_results]

        return {
            'average_score': sum(scores) / len(scores),
            'normalized_average': sum(r['normalized_score'] for r in evaluation_results) / len(evaluation_results),
            'total_samples': len(scores),
            'score_distribution': {
                str(i): scores.count(i) for i in range(1, self.scoring_scale + 1)
            }
        }


if __name__ == "__main__":
    # Test RAGAS evaluator
    sample_results = [
        {
            'question': '国电电力的主营业务是什么？',
            'answer': '国电电力主要从事火力发电和水力发电业务。',
            'contexts': ['国电电力主要从事火力发电和水力发电业务。公司拥有多个发电厂。'],
            'ground_truth': '国电电力主要从事火力发电和水力发电业务。'
        }
    ]

    evaluator = RAGASEvaluator()
    scores = evaluator.evaluate(sample_results)
    print(f"\nRAGAS Scores: {scores}")
