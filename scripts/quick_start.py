"""
Quick Start Script
Runs the complete RAG baseline pipeline step-by-step
"""

import os
import sys
from pathlib import Path

# Add project root to path
sys.path.append(str(Path(__file__).parent))

from loguru import logger
from dotenv import load_dotenv


def check_environment():
    """Check if environment is properly configured"""
    logger.info("Checking environment...")

    # Check API keys
    load_dotenv()

    deepseek_key = os.getenv('DEEPSEEK_API_KEY')
    openai_key = os.getenv('OPENAI_API_KEY')

    if not deepseek_key:
        logger.error("DEEPSEEK_API_KEY not found in environment")
        logger.info("Please set it in .env file (copy from .env.template)")
        return False

    if not openai_key:
        logger.warning("OPENAI_API_KEY not found - RAGAS evaluation may fail")
        logger.info("RAGAS requires OpenAI API for evaluation metrics")

    logger.success("✓ Environment check passed")
    return True


def main():
    """Main entry point"""
    logger.info("=" * 80)
    logger.info("RAG BASELINE QUICK START")
    logger.info("=" * 80)

    # Check environment
    if not check_environment():
        logger.error("Environment check failed. Please configure .env file.")
        return

    print("\nThis script will:")
    print("  1. Process PDFs and build knowledge base")
    print("  2. Generate test set (if not exists)")
    print("  3. Run RAG inference")
    print("  4. Evaluate with RAGAS metrics")
    print("  5. Analyze badcases")
    print("  6. Generate experiment report")

    response = input("\nContinue? (y/n): ").strip().lower()
    if response != 'y':
        logger.info("Aborted by user")
        return

    # Check if test set exists
    test_set_path = Path("data/test_set/test_set.json")

    if not test_set_path.exists():
        logger.info("\n" + "=" * 80)
        logger.info("Step 0: Generating Test Set")
        logger.info("=" * 80)

        print("\nTest set not found. Generating...")
        from data.test_set_generator import TestSetGenerator
        import yaml

        with open("config/baseline.yaml", 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)

        generator = TestSetGenerator()
        test_set = generator.generate_test_set(
            pdf_dir=config['paths']['raw_pdfs'],
            distribution=config['test_set']['distribution'],
            output_path=str(test_set_path)
        )

        logger.success(f"✓ Generated {len(test_set)} test questions")
    else:
        logger.info(f"✓ Test set found: {test_set_path}")

    # Run full pipeline
    logger.info("\n" + "=" * 80)
    logger.info("Running Full RAG Baseline Pipeline")
    logger.info("=" * 80)

    from run_baseline import RAGPipeline

    pipeline = RAGPipeline("config/baseline.yaml")
    exp_dir, evaluation = pipeline.run_full_pipeline(skip_ingestion=False)

    logger.info("\n" + "=" * 80)
    logger.success("✓✓✓ BASELINE COMPLETED SUCCESSFULLY! ✓✓✓")
    logger.info("=" * 80)

    print(f"\n📊 Results Summary:")
    print(f"  Experiment: {exp_dir}")
    print(f"\n  RAGAS Metrics:")
    for metric, score in evaluation['ragas_scores'].items():
        print(f"    {metric}: {score:.4f}")

    print(f"\n  Badcase Analysis:")
    ba = evaluation['badcase_analysis']
    print(f"    Total cases: {ba['total_cases']}")
    print(f"    Badcases: {ba['num_badcases']}")
    print(f"    Accuracy: {ba['accuracy']:.2%}")

    print(f"\n  Error Type Distribution:")
    for error_type, count in ba['error_type_distribution'].items():
        print(f"    {error_type}: {count}")

    print(f"\n📁 Files Generated:")
    print(f"    {exp_dir}/metrics.json")
    print(f"    {exp_dir}/badcases.json")
    print(f"    {exp_dir}/report.md")
    print(f"    {exp_dir}/results.json")

    print(f"\n✅ Next Steps:")
    print(f"  1. Review badcases in {exp_dir}/badcases.json")
    print(f"  2. Read full report: {exp_dir}/report.md")
    print(f"  3. Start optimization experiments!")


if __name__ == "__main__":
    main()
