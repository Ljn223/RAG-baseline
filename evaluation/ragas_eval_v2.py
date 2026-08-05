"""
RAGAS Evaluator V2
Compatible with RAGAS 0.2.14
"""

import sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent.parent))

# Workaround for langchain_community deprecation issue
from unittest.mock import MagicMock
sys.modules['langchain_community.chat_models.vertexai'] = MagicMock()

import json
import os
from typing import List, Dict, Any
from datasets import Dataset
from dotenv import load_dotenv
from loguru import logger

# Load environment variables
load_dotenv()

# Import RAGAS components for 0.2.14
try:
    from ragas import evaluate
    from ragas.metrics import (
        faithfulness,
        answer_relevancy,
        context_precision,
        context_recall
    )
    logger.info("RAGAS 0.2.14 successfully imported")
except Exception as e:
    logger.error(f"Failed to import RAGAS: {e}")
    raise


class RAGASEvaluator:
    """Evaluate RAG performance using RAGAS 0.2.14 metrics"""

    def __init__(self, use_deepseek: bool = True, use_local_embeddings: bool = True):
        """
        Initialize RAGAS evaluator

        Args:
            use_deepseek: Use DeepSeek API instead of OpenAI (default: True)
            use_local_embeddings: Use local HuggingFace embeddings (default: True)
        """
        # Configure LLM for RAGAS
        if use_deepseek:
            deepseek_key = os.getenv('DEEPSEEK_API_KEY')
            if not deepseek_key:
                raise ValueError("DEEPSEEK_API_KEY not found in environment")

            # Set up DeepSeek as OpenAI-compatible endpoint
            from langchain_openai import ChatOpenAI

            self.llm = ChatOpenAI(
                model="deepseek-chat",
                openai_api_key=deepseek_key,
                openai_api_base="https://api.deepseek.com/v1",
                temperature=0
            )
            logger.info("Using DeepSeek API for RAGAS evaluation")
        else:
            openai_key = os.getenv('OPENAI_API_KEY')
            if not openai_key:
                raise ValueError("OPENAI_API_KEY not found in environment")

            from langchain_openai import ChatOpenAI
            self.llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)
            logger.info("Using OpenAI API for RAGAS evaluation")

        # Configure embeddings
        if use_local_embeddings:
            from langchain_huggingface import HuggingFaceEmbeddings

            self.embeddings = HuggingFaceEmbeddings(
                model_name="BAAI/bge-large-zh-v1.5",
                model_kwargs={'device': 'cpu'},  # Use 'cuda' if GPU available
                encode_kwargs={'normalize_embeddings': True}
            )
            logger.info("Using local HuggingFace embeddings (bge-large-zh-v1.5)")
        else:
            from langchain_openai import OpenAIEmbeddings
            openai_key = os.getenv('OPENAI_API_KEY')
            if not openai_key:
                raise ValueError("OPENAI_API_KEY required for OpenAI embeddings")

            self.embeddings = OpenAIEmbeddings(openai_api_key=openai_key)
            logger.info("Using OpenAI embeddings")

        # RAGAS 0.2.14 uses metric objects directly
        self.metrics = [
            faithfulness,
            answer_relevancy,
            context_precision,
            context_recall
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
            elif isinstance(contexts, list):
                # Extract text from context dicts if needed
                contexts = [
                    ctx if isinstance(ctx, str) else ctx.get('text', str(ctx))
                    for ctx in contexts
                ]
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
        logger.info("Running RAGAS Evaluation (v0.2.14)")
        logger.info("=" * 60)

        # Prepare dataset
        dataset = self.prepare_dataset(results)

        # Run evaluation
        logger.info("Computing RAGAS metrics...")
        logger.info(f"Total samples: {len(dataset)}")

        try:
            eval_results = evaluate(
                dataset,
                metrics=self.metrics,
                llm=self.llm,  # Pass custom LLM
                embeddings=self.embeddings  # Pass embeddings
            )

            # Extract scores - RAGAS 0.2.14 returns lists of scores per sample
            # We need to calculate the mean
            import numpy as np

            scores = {}
            for metric_name in ['faithfulness', 'answer_relevancy', 'context_precision', 'context_recall']:
                metric_values = eval_results[metric_name]
                if isinstance(metric_values, list):
                    # Use nanmean to ignore NaN values
                    mean_value = np.nanmean(metric_values)
                    if np.isnan(mean_value):
                        scores[metric_name] = 0.0
                        logger.warning(f"All values are NaN for {metric_name}, setting to 0.0")
                    else:
                        scores[metric_name] = float(mean_value)
                else:
                    scores[metric_name] = float(metric_values)

            # Calculate average across all metrics (ignore 0.0 from all-NaN metrics)
            valid_scores = [v for v in scores.values() if v > 0.0]
            if valid_scores:
                scores['average'] = sum(valid_scores) / len(valid_scores)
            else:
                scores['average'] = 0.0

            logger.success("✓ RAGAS evaluation completed")
            logger.info("\nRAGAS Metrics:")
            for metric, score in scores.items():
                logger.info(f"  {metric}: {score:.4f}")

            return scores

        except Exception as e:
            logger.error(f"RAGAS evaluation failed: {str(e)}")
            import traceback
            logger.error(traceback.format_exc())
            return {
                'error': str(e),
                'faithfulness': 0.0,
                'answer_relevancy': 0.0,
                'context_precision': 0.0,
                'context_recall': 0.0,
                'average': 0.0
            }


def load_results(results_path: str) -> List[Dict[str, Any]]:
    """Load RAG results from JSON file"""
    with open(results_path, 'r', encoding='utf-8') as f:
        data = json.load(f)

    if isinstance(data, dict) and 'results' in data:
        return data['results']
    elif isinstance(data, list):
        return data
    else:
        raise ValueError("Invalid results format")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="RAGAS Evaluator V2")
    parser.add_argument(
        '--results',
        type=str,
        default='experiments/baseline_20260804_215724/results.json',
        help='Path to RAG results JSON file'
    )
    parser.add_argument(
        '--output',
        type=str,
        default=None,
        help='Output path for evaluation results'
    )

    args = parser.parse_args()

    # Load results
    logger.info(f"Loading results from: {args.results}")
    results = load_results(args.results)
    logger.info(f"Loaded {len(results)} results")

    # Initialize evaluator
    evaluator = RAGASEvaluator()

    # Run evaluation
    scores = evaluator.evaluate(results)

    # Save results
    if args.output:
        output_path = args.output
    else:
        results_dir = Path(args.results).parent
        output_path = results_dir / 'ragas_evaluation.json'

    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(scores, f, ensure_ascii=False, indent=2)

    logger.success(f"Evaluation results saved to: {output_path}")
