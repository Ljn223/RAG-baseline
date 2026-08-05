"""
Simple RAG Evaluator
Manual evaluation when RAGAS has compatibility issues
"""

import sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent.parent))

import json
import random
from typing import List, Dict, Any
from loguru import logger


class SimpleEvaluator:
    """Simple manual evaluator for RAG outputs"""

    def __init__(self, scoring_scale: int = 5):
        """
        Initialize simple evaluator

        Args:
            scoring_scale: Maximum score (1 to scoring_scale)
        """
        self.scoring_scale = scoring_scale
        logger.info(f"SimpleEvaluator initialized with {scoring_scale}-point scale")

    def evaluate_sample(
        self,
        question: str,
        ground_truth: str,
        generated_answer: str,
        contexts: List[str] = None
    ) -> Dict[str, Any]:
        """
        Evaluate a single sample manually

        Args:
            question: Question text
            ground_truth: Expected answer
            generated_answer: RAG generated answer
            contexts: Retrieved contexts (optional)

        Returns:
            Dict with scores and notes
        """
        print("\n" + "=" * 80)
        print("Manual Evaluation")
        print("=" * 80)
        print(f"\nQuestion: {question}")
        print(f"\nGround Truth: {ground_truth}")
        print(f"\nGenerated Answer: {generated_answer}")

        if contexts:
            print(f"\nRetrieved Contexts ({len(contexts)}):")
            for i, ctx in enumerate(contexts[:3], 1):  # Show first 3
                print(f"\n  [{i}] {ctx[:200]}..." if len(ctx) > 200 else f"\n  [{i}] {ctx}")

        print(f"\n\nScoring Guidelines (1-{self.scoring_scale}):")
        print(f"  {self.scoring_scale}: 完全正确，信息完整准确")
        print(f"  {self.scoring_scale - 1}: 基本正确，有轻微遗漏或冗余")
        print(f"  {(self.scoring_scale + 1) // 2}: 部分正确，核心信息对但不完整")
        print(f"  2: 相关但有明显错误")
        print(f"  1: 完全错误或不相关")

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
            'question': question,
            'score': score,
            'notes': notes,
            'normalized_score': score / self.scoring_scale
        }

    def batch_evaluate(
        self,
        results: List[Dict[str, Any]],
        sample_size: int = 20,
        random_sample: bool = True
    ) -> Dict[str, Any]:
        """
        Evaluate a batch of results

        Args:
            results: List of RAG result dicts
            sample_size: Number of samples to evaluate
            random_sample: Whether to randomly sample

        Returns:
            Dict with evaluation results and statistics
        """
        logger.info(f"Starting batch evaluation of {sample_size} samples")

        # Sample results
        if random_sample and len(results) > sample_size:
            sampled = random.sample(results, sample_size)
            logger.info(f"Randomly sampled {sample_size} from {len(results)} results")
        else:
            sampled = results[:sample_size]
            logger.info(f"Using first {sample_size} results")

        # Evaluate each sample
        evaluations = []
        for i, result in enumerate(sampled, 1):
            logger.info(f"\n{'='*80}")
            logger.info(f"Sample {i}/{len(sampled)}")
            logger.info(f"{'='*80}")

            eval_result = self.evaluate_sample(
                question=result['question'],
                ground_truth=result.get('ground_truth', ''),
                generated_answer=result.get('answer', ''),
                contexts=result.get('contexts', [])
            )
            evaluations.append(eval_result)

        # Calculate statistics
        scores = [e['score'] for e in evaluations]
        normalized_scores = [e['normalized_score'] for e in evaluations]

        stats = {
            'total_samples': len(evaluations),
            'average_score': sum(scores) / len(scores),
            'normalized_average': sum(normalized_scores) / len(normalized_scores),
            'min_score': min(scores),
            'max_score': max(scores),
            'score_distribution': {
                str(i): scores.count(i) for i in range(1, self.scoring_scale + 1)
            },
            'evaluations': evaluations
        }

        # Print summary
        logger.success("\n" + "=" * 80)
        logger.success("Evaluation Summary")
        logger.success("=" * 80)
        logger.info(f"Total Samples: {stats['total_samples']}")
        logger.info(f"Average Score: {stats['average_score']:.2f} / {self.scoring_scale}")
        logger.info(f"Normalized Average: {stats['normalized_average']:.2%}")
        logger.info(f"Score Range: {stats['min_score']} - {stats['max_score']}")
        logger.info("\nScore Distribution:")
        for score, count in stats['score_distribution'].items():
            pct = count / len(scores) * 100
            logger.info(f"  Score {score}: {count} ({pct:.1f}%)")

        return stats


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


def save_evaluation(evaluation_results: Dict[str, Any], output_path: str):
    """Save evaluation results to JSON file"""
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(evaluation_results, f, ensure_ascii=False, indent=2)
    logger.success(f"Evaluation results saved to: {output_path}")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Simple RAG Evaluator")
    parser.add_argument(
        '--results',
        type=str,
        default='experiments/baseline_20260804_215724/results.json',
        help='Path to RAG results JSON file'
    )
    parser.add_argument(
        '--sample-size',
        type=int,
        default=20,
        help='Number of samples to evaluate'
    )
    parser.add_argument(
        '--output',
        type=str,
        default=None,
        help='Output path for evaluation results (default: auto-generated)'
    )
    parser.add_argument(
        '--no-random',
        action='store_true',
        help='Disable random sampling (use first N samples)'
    )

    args = parser.parse_args()

    # Load results
    logger.info(f"Loading results from: {args.results}")
    results = load_results(args.results)
    logger.info(f"Loaded {len(results)} results")

    # Initialize evaluator
    evaluator = SimpleEvaluator(scoring_scale=5)

    # Run evaluation
    evaluation_results = evaluator.batch_evaluate(
        results=results,
        sample_size=min(args.sample_size, len(results)),
        random_sample=not args.no_random
    )

    # Save results
    if args.output:
        output_path = args.output
    else:
        # Auto-generate output path
        results_dir = Path(args.results).parent
        output_path = results_dir / 'manual_evaluation.json'

    save_evaluation(evaluation_results, str(output_path))
