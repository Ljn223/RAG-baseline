"""
Badcase Analyzer
Analyzes and classifies evaluation errors
"""

import json
from typing import List, Dict, Any
from collections import defaultdict
from loguru import logger


class BadcaseAnalyzer:
    """Analyze and classify badcases"""

    def __init__(self, threshold: float = 0.6):
        """
        Initialize badcase analyzer

        Args:
            threshold: Score threshold below which a case is considered bad
        """
        self.threshold = threshold
        logger.info(f"BadcaseAnalyzer initialized with threshold: {threshold}")

    def classify_error(
        self,
        question: str,
        ground_truth: str,
        generated_answer: str,
        contexts: List[str],
        ragas_scores: Dict[str, float] = None
    ) -> str:
        """
        Classify the type of error

        Args:
            question: Question text
            ground_truth: Expected answer
            generated_answer: RAG generated answer
            contexts: Retrieved contexts
            ragas_scores: Individual RAGAS scores for this sample

        Returns:
            Error type string
        """
        if ragas_scores is None:
            ragas_scores = {}

        # Priority-based classification
        faithfulness = ragas_scores.get('faithfulness', 1.0)
        context_recall = ragas_scores.get('context_recall', 1.0)
        answer_relevancy = ragas_scores.get('answer_relevancy', 1.0)

        # 1. Retrieval failure (context doesn't contain answer)
        if context_recall < 0.5:
            # Check if contexts are empty or irrelevant
            if not contexts or len(contexts) == 0:
                return "retrieval_no_results"
            else:
                return "retrieval_wrong_docs"

        # 2. Generation hallucination (answer not faithful to context)
        if faithfulness < 0.5:
            return "generation_hallucination"

        # 3. Answer relevancy issue (answer doesn't address question)
        if answer_relevancy < 0.5:
            return "generation_irrelevant"

        # 4. Information missing (partial correctness)
        if context_recall >= 0.5 and faithfulness >= 0.5 and answer_relevancy >= 0.5:
            # All scores moderate but not high
            return "generation_incomplete"

        # 5. Document processing issue (if context is garbled or malformed)
        if contexts and any(len(ctx.strip()) < 20 for ctx in contexts):
            return "document_processing"

        # Default: generation problem
        return "generation_other"

    def analyze_results(
        self,
        results: List[Dict[str, Any]],
        score_key: str = 'average_score'
    ) -> Dict[str, Any]:
        """
        Analyze all results and identify badcases

        Args:
            results: List of evaluation result dicts
            score_key: Key for score in results (e.g., 'average_score', 'normalized_score')

        Returns:
            Dict with badcase analysis
        """
        logger.info("=" * 60)
        logger.info("Analyzing Badcases")
        logger.info("=" * 60)

        badcases = []
        error_type_counts = defaultdict(int)

        for idx, result in enumerate(results):
            score = result.get(score_key, result.get('ragas_scores', {}).get('average', 1.0))

            # Check if it's a badcase
            if score < self.threshold:
                error_type = self.classify_error(
                    question=result.get('question', ''),
                    ground_truth=result.get('ground_truth', ''),
                    generated_answer=result.get('answer', ''),
                    contexts=result.get('contexts', []),
                    ragas_scores=result.get('ragas_scores', {})
                )

                badcase = {
                    'index': idx,
                    'question': result.get('question', ''),
                    'ground_truth': result.get('ground_truth', ''),
                    'generated_answer': result.get('answer', ''),
                    'score': score,
                    'error_type': error_type,
                    'ragas_scores': result.get('ragas_scores', {}),
                    'contexts': result.get('contexts', [])
                }

                badcases.append(badcase)
                error_type_counts[error_type] += 1

        # Calculate statistics
        total_cases = len(results)
        num_badcases = len(badcases)
        accuracy = (total_cases - num_badcases) / total_cases if total_cases > 0 else 0

        analysis = {
            'total_cases': total_cases,
            'num_badcases': num_badcases,
            'accuracy': accuracy,
            'badcase_rate': num_badcases / total_cases if total_cases > 0 else 0,
            'error_type_distribution': dict(error_type_counts),
            'badcases': badcases
        }

        logger.success(f"✓ Badcase analysis completed")
        logger.info(f"\nStatistics:")
        logger.info(f"  Total cases: {total_cases}")
        logger.info(f"  Badcases: {num_badcases} ({num_badcases / total_cases * 100:.1f}%)")
        logger.info(f"  Accuracy: {accuracy:.2%}")

        logger.info(f"\nError Type Distribution:")
        for error_type, count in error_type_counts.items():
            logger.info(f"  {error_type}: {count} ({count / num_badcases * 100:.1f}%)")

        return analysis

    def save_badcases(
        self,
        analysis: Dict[str, Any],
        output_path: str
    ):
        """
        Save badcase analysis to JSON file

        Args:
            analysis: Analysis result dict
            output_path: Path to save JSON file
        """
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(analysis, f, ensure_ascii=False, indent=2)

        logger.success(f"✓ Badcases saved to {output_path}")


# Error type descriptions
ERROR_TYPE_DESCRIPTIONS = {
    'retrieval_no_results': 'Retrieval Failed: No documents retrieved',
    'retrieval_wrong_docs': 'Retrieval Failed: Retrieved wrong/irrelevant documents',
    'generation_hallucination': 'Generation Problem: Hallucination (unfaithful to context)',
    'generation_irrelevant': 'Generation Problem: Answer doesn\'t address the question',
    'generation_incomplete': 'Generation Problem: Incomplete information',
    'document_processing': 'Document Processing: Malformed or poorly extracted text',
    'generation_other': 'Generation Problem: Other generation issues'
}


if __name__ == "__main__":
    # Test the analyzer
    sample_results = [
        {
            'question': 'Test question 1',
            'ground_truth': 'Correct answer',
            'answer': 'Wrong answer',
            'contexts': ['Some context'],
            'ragas_scores': {
                'faithfulness': 0.3,
                'context_recall': 0.8,
                'answer_relevancy': 0.7,
                'average': 0.4
            },
            'average_score': 0.4
        },
        {
            'question': 'Test question 2',
            'ground_truth': 'Correct answer',
            'answer': 'Correct answer',
            'contexts': ['Relevant context'],
            'ragas_scores': {
                'faithfulness': 0.9,
                'context_recall': 0.9,
                'answer_relevancy': 0.9,
                'average': 0.9
            },
            'average_score': 0.9
        }
    ]

    analyzer = BadcaseAnalyzer(threshold=0.6)
    analysis = analyzer.analyze_results(sample_results)
    print(f"\nBadcase Analysis: {json.dumps(analysis, indent=2, ensure_ascii=False)}")
