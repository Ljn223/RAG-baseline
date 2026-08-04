"""
RAG Baseline Pipeline
End-to-end execution of RAG baseline with evaluation
"""

import sys
import os
from pathlib import Path
sys.path.append(str(Path(__file__).parent))

import yaml
import json
from loguru import logger
from dotenv import load_dotenv
from tqdm import tqdm

from ingest.pipeline import IngestionPipeline
from retrieval.retriever import RetrieverFactory
from generation.generator import AnswerGenerator
from evaluation.ragas_eval import RAGASEvaluator
from evaluation.badcase_analyzer import BadcaseAnalyzer
from evaluation.experiment_manager import ExperimentManager


class RAGPipeline:
    """Complete RAG pipeline with evaluation"""

    def __init__(self, config_path: str):
        """
        Initialize RAG pipeline

        Args:
            config_path: Path to configuration file
        """
        with open(config_path, 'r', encoding='utf-8') as f:
            self.config = yaml.safe_load(f)

        self.config_path = config_path
        logger.info(f"RAG Pipeline initialized with config: {config_path}")

    def run_ingestion(self):
        """Run ingestion pipeline to build knowledge base"""
        logger.info("\n" + "=" * 60)
        logger.info("STEP 1: INGESTION")
        logger.info("=" * 60)

        pipeline = IngestionPipeline(self.config_path)
        kb_info = pipeline.run()
        return kb_info

    def run_rag(self, test_set_path: str) -> list:
        """
        Run RAG on test set

        Args:
            test_set_path: Path to test set JSON

        Returns:
            List of RAG results
        """
        logger.info("\n" + "=" * 60)
        logger.info("STEP 2: RAG INFERENCE")
        logger.info("=" * 60)

        # Load test set
        with open(test_set_path, 'r', encoding='utf-8') as f:
            test_set = json.load(f)

        logger.info(f"Loaded {len(test_set)} test questions")

        # Initialize retriever
        logger.info("Initializing retriever...")
        retriever = RetrieverFactory.create_retriever(
            retrieval_config=self.config['retrieval'],
            embedding_config=self.config['embedding'],
            kb_dir=self.config['paths']['knowledge_base']
        )

        # Initialize generator
        logger.info("Initializing generator...")
        generator = AnswerGenerator(
            provider=self.config['llm']['provider'],
            model_name=self.config['llm']['model_name'],
            temperature=self.config['llm']['temperature'],
            max_tokens=self.config['llm']['max_tokens'],
            prompt_template=self.config['generation']['prompt_template']
        )

        # Run RAG for each question
        results = []
        logger.info("Running RAG inference...")

        for item in tqdm(test_set, desc="Processing questions"):
            question = item['question']
            ground_truth = item['ground_truth']

            # Retrieve
            retrieved_chunks = retriever.retrieve(question)

            # Generate
            gen_result = generator.generate(question, retrieved_chunks)

            # Prepare result
            result = {
                'question': question,
                'ground_truth': ground_truth,
                'answer': gen_result['answer'],
                'contexts': [chunk['text'] for chunk in retrieved_chunks],
                'retrieved_chunks': retrieved_chunks,
                'source': item.get('source', ''),
                'page': item.get('page', ''),
                'question_type': item.get('question_type', ''),
                'usage': gen_result.get('usage', {})
            }

            results.append(result)

        logger.success(f"✓ Completed RAG inference for {len(results)} questions")
        return results

    def run_evaluation(self, results: list) -> dict:
        """
        Run evaluation on RAG results

        Args:
            results: List of RAG results

        Returns:
            Dict with evaluation metrics
        """
        logger.info("\n" + "=" * 60)
        logger.info("STEP 3: EVALUATION")
        logger.info("=" * 60)

        # RAGAS evaluation
        logger.info("Running RAGAS evaluation...")
        ragas_evaluator = RAGASEvaluator()
        ragas_scores = ragas_evaluator.evaluate(results)

        # Badcase analysis
        logger.info("\nRunning badcase analysis...")
        badcase_analyzer = BadcaseAnalyzer(threshold=0.6)

        # Add RAGAS scores to each result
        for result in results:
            result['ragas_scores'] = ragas_scores  # Note: RAGAS gives overall scores

        badcase_analysis = badcase_analyzer.analyze_results(
            results,
            score_key='ragas_scores'
        )

        evaluation_results = {
            'ragas_scores': ragas_scores,
            'badcase_analysis': badcase_analysis
        }

        return evaluation_results

    def run_full_pipeline(self, skip_ingestion: bool = False):
        """
        Run complete pipeline from ingestion to evaluation

        Args:
            skip_ingestion: If True, skip ingestion (use existing KB)
        """
        logger.info("\n" + "=" * 80)
        logger.info("RAG BASELINE PIPELINE - FULL RUN")
        logger.info("=" * 80)

        # Create experiment
        exp_manager = ExperimentManager(self.config['paths']['experiments'])
        exp_dir = exp_manager.create_experiment(
            name=self.config['experiment']['name'],
            config=self.config,
            description=self.config['experiment']['description']
        )
        exp_manager.update_status(exp_dir, 'running')

        try:
            # Step 1: Ingestion
            if not skip_ingestion:
                kb_info = self.run_ingestion()
            else:
                logger.info("Skipping ingestion (using existing knowledge base)")

            # Step 2: RAG Inference
            test_set_path = os.path.join(
                self.config['paths']['test_set'],
                'test_set.json'
            )

            if not os.path.exists(test_set_path):
                logger.error(f"Test set not found: {test_set_path}")
                logger.info("Please generate test set first using data/test_set_generator.py")
                return

            results = self.run_rag(test_set_path)

            # Save results
            exp_manager.save_results(exp_dir, results)

            # Step 3: Evaluation
            evaluation = self.run_evaluation(results)

            # Save metrics and badcases
            exp_manager.save_metrics(exp_dir, evaluation)
            exp_manager.save_badcases(exp_dir, evaluation['badcase_analysis'])

            # Generate report
            exp_manager.update_status(exp_dir, 'completed')
            report = exp_manager.generate_report(exp_dir)

            logger.info("\n" + "=" * 80)
            logger.success("PIPELINE COMPLETED SUCCESSFULLY!")
            logger.info("=" * 80)
            logger.info(f"\nExperiment directory: {exp_dir}")
            logger.info("\nQuick Summary:")
            logger.info(f"  RAGAS Average: {evaluation['ragas_scores']['average']:.4f}")
            logger.info(f"  Accuracy: {evaluation['badcase_analysis']['accuracy']:.2%}")
            logger.info(f"  Badcases: {evaluation['badcase_analysis']['num_badcases']}/{evaluation['badcase_analysis']['total_cases']}")

            return exp_dir, evaluation

        except Exception as e:
            logger.error(f"Pipeline failed: {str(e)}")
            exp_manager.update_status(exp_dir, 'failed', {'error': str(e)})
            raise


if __name__ == "__main__":
    import argparse

    # Load environment variables
    load_dotenv()

    # Parse arguments
    parser = argparse.ArgumentParser(description='Run RAG Baseline Pipeline')
    parser.add_argument('--config', type=str, default='config/baseline.yaml',
                        help='Path to config file')
    parser.add_argument('--skip-ingestion', action='store_true',
                        help='Skip ingestion (use existing KB)')

    args = parser.parse_args()

    # Run pipeline
    pipeline = RAGPipeline(args.config)
    pipeline.run_full_pipeline(skip_ingestion=args.skip_ingestion)
