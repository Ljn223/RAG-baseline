"""
Experiment Manager
Manages experiment configurations, runs, and results tracking
"""

import os
import json
import yaml
import shutil
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, Optional
from loguru import logger


class ExperimentManager:
    """Manage RAG experiments and track results"""

    def __init__(self, experiments_dir: str = "experiments"):
        """
        Initialize experiment manager

        Args:
            experiments_dir: Root directory for experiments
        """
        self.experiments_dir = Path(experiments_dir)
        self.experiments_dir.mkdir(parents=True, exist_ok=True)
        logger.info(f"ExperimentManager initialized: {self.experiments_dir}")

    def create_experiment(
        self,
        name: str,
        config: Dict[str, Any],
        description: str = ""
    ) -> str:
        """
        Create a new experiment directory

        Args:
            name: Experiment name
            config: Experiment configuration dict
            description: Optional description

        Returns:
            Path to experiment directory
        """
        # Create experiment directory with timestamp
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        exp_name = f"{name}_{timestamp}"
        exp_dir = self.experiments_dir / exp_name
        exp_dir.mkdir(parents=True, exist_ok=True)

        # Save config
        config_path = exp_dir / "config.yaml"
        with open(config_path, 'w', encoding='utf-8') as f:
            yaml.dump(config, f, allow_unicode=True)

        # Save metadata
        metadata = {
            'name': name,
            'full_name': exp_name,
            'description': description,
            'created_at': timestamp,
            'status': 'created'
        }
        metadata_path = exp_dir / "metadata.json"
        with open(metadata_path, 'w', encoding='utf-8') as f:
            json.dump(metadata, f, ensure_ascii=False, indent=2)

        logger.info(f"Created experiment: {exp_name}")
        return str(exp_dir)

    def save_results(
        self,
        exp_dir: str,
        results: Dict[str, Any]
    ):
        """
        Save experiment results

        Args:
            exp_dir: Experiment directory
            results: Results dict containing RAG outputs
        """
        exp_dir = Path(exp_dir)

        # Save full results
        results_path = exp_dir / "results.json"
        with open(results_path, 'w', encoding='utf-8') as f:
            json.dump(results, f, ensure_ascii=False, indent=2)

        logger.info(f"Saved results to {results_path}")

    def save_metrics(
        self,
        exp_dir: str,
        metrics: Dict[str, Any]
    ):
        """
        Save evaluation metrics

        Args:
            exp_dir: Experiment directory
            metrics: Metrics dict
        """
        exp_dir = Path(exp_dir)

        metrics_path = exp_dir / "metrics.json"
        with open(metrics_path, 'w', encoding='utf-8') as f:
            json.dump(metrics, f, ensure_ascii=False, indent=2)

        logger.success(f"✓ Saved metrics to {metrics_path}")

    def save_badcases(
        self,
        exp_dir: str,
        badcases: Dict[str, Any]
    ):
        """
        Save badcase analysis

        Args:
            exp_dir: Experiment directory
            badcases: Badcase analysis dict
        """
        exp_dir = Path(exp_dir)

        badcases_path = exp_dir / "badcases.json"
        with open(badcases_path, 'w', encoding='utf-8') as f:
            json.dump(badcases, f, ensure_ascii=False, indent=2)

        logger.success(f"✓ Saved badcases to {badcases_path}")

    def update_status(
        self,
        exp_dir: str,
        status: str,
        additional_info: Dict[str, Any] = None
    ):
        """
        Update experiment status

        Args:
            exp_dir: Experiment directory
            status: New status ('running', 'completed', 'failed')
            additional_info: Additional metadata to save
        """
        exp_dir = Path(exp_dir)
        metadata_path = exp_dir / "metadata.json"

        with open(metadata_path, 'r', encoding='utf-8') as f:
            metadata = json.load(f)

        metadata['status'] = status
        metadata['updated_at'] = datetime.now().strftime("%Y%m%d_%H%M%S")

        if additional_info:
            metadata.update(additional_info)

        with open(metadata_path, 'w', encoding='utf-8') as f:
            json.dump(metadata, f, ensure_ascii=False, indent=2)

        logger.info(f"Updated experiment status: {status}")

    def generate_report(
        self,
        exp_dir: str,
        output_path: Optional[str] = None
    ) -> str:
        """
        Generate experiment report

        Args:
            exp_dir: Experiment directory
            output_path: Optional output path for report

        Returns:
            Report text
        """
        exp_dir = Path(exp_dir)

        # Load all data
        with open(exp_dir / "metadata.json", 'r', encoding='utf-8') as f:
            metadata = json.load(f)

        with open(exp_dir / "config.yaml", 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)

        metrics_path = exp_dir / "metrics.json"
        if metrics_path.exists():
            with open(metrics_path, 'r', encoding='utf-8') as f:
                metrics = json.load(f)
        else:
            metrics = {}

        badcases_path = exp_dir / "badcases.json"
        if badcases_path.exists():
            with open(badcases_path, 'r', encoding='utf-8') as f:
                badcases = json.load(f)
        else:
            badcases = {}

        # Generate report
        report = f"""
# Experiment Report: {metadata['name']}

## Metadata
- Full Name: {metadata['full_name']}
- Created: {metadata['created_at']}
- Status: {metadata['status']}
- Description: {metadata.get('description', 'N/A')}

## Configuration
- Embedding Model: {config['embedding']['model_name']}
- LLM: {config['llm']['model_name']}
- Chunk Size: {config['chunking']['chunk_size']}
- Chunk Overlap: {config['chunking']['chunk_overlap']}
- Retrieval Method: {config['retrieval']['method']}
- Top-K: {config['retrieval']['top_k']}

## RAGAS Metrics
"""
        if metrics.get('ragas_scores'):
            ragas = metrics['ragas_scores']
            report += f"""- Faithfulness: {ragas.get('faithfulness', 0):.4f}
- Answer Relevancy: {ragas.get('answer_relevancy', 0):.4f}
- Context Precision: {ragas.get('context_precision', 0):.4f}
- Context Recall: {ragas.get('context_recall', 0):.4f}
- Average: {ragas.get('average', 0):.4f}
"""
        else:
            report += "No RAGAS metrics available\n"

        report += "\n## Badcase Analysis\n"
        if badcases:
            report += f"""- Total Cases: {badcases.get('total_cases', 0)}
- Badcases: {badcases.get('num_badcases', 0)}
- Accuracy: {badcases.get('accuracy', 0):.2%}
- Badcase Rate: {badcases.get('badcase_rate', 0):.2%}

### Error Type Distribution
"""
            for error_type, count in badcases.get('error_type_distribution', {}).items():
                report += f"- {error_type}: {count}\n"
        else:
            report += "No badcase analysis available\n"

        # Save report
        if output_path is None:
            output_path = exp_dir / "report.md"

        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(report)

        logger.success(f"✓ Generated report: {output_path}")
        return report

    def compare_experiments(
        self,
        exp_dirs: list,
        output_path: Optional[str] = None
    ) -> str:
        """
        Compare multiple experiments

        Args:
            exp_dirs: List of experiment directories
            output_path: Optional output path for comparison report

        Returns:
            Comparison report text
        """
        experiments = []

        for exp_dir in exp_dirs:
            exp_dir = Path(exp_dir)

            with open(exp_dir / "metadata.json", 'r', encoding='utf-8') as f:
                metadata = json.load(f)

            metrics_path = exp_dir / "metrics.json"
            if metrics_path.exists():
                with open(metrics_path, 'r', encoding='utf-8') as f:
                    metrics = json.load(f)
            else:
                metrics = {}

            experiments.append({
                'name': metadata['name'],
                'full_name': metadata['full_name'],
                'metrics': metrics
            })

        # Generate comparison report
        report = "# Experiment Comparison\n\n"
        report += "## RAGAS Metrics Comparison\n\n"
        report += "| Experiment | Faithfulness | Answer Relevancy | Context Precision | Context Recall | Average |\n"
        report += "|------------|--------------|------------------|-------------------|----------------|----------|\n"

        for exp in experiments:
            ragas = exp['metrics'].get('ragas_scores', {})
            report += f"| {exp['name']} | "
            report += f"{ragas.get('faithfulness', 0):.4f} | "
            report += f"{ragas.get('answer_relevancy', 0):.4f} | "
            report += f"{ragas.get('context_precision', 0):.4f} | "
            report += f"{ragas.get('context_recall', 0):.4f} | "
            report += f"{ragas.get('average', 0):.4f} |\n"

        report += "\n## Accuracy Comparison\n\n"
        report += "| Experiment | Total Cases | Badcases | Accuracy |\n"
        report += "|------------|-------------|----------|----------|\n"

        for exp in experiments:
            badcase_analysis = exp['metrics'].get('badcase_analysis', {})
            report += f"| {exp['name']} | "
            report += f"{badcase_analysis.get('total_cases', 0)} | "
            report += f"{badcase_analysis.get('num_badcases', 0)} | "
            report += f"{badcase_analysis.get('accuracy', 0):.2%} |\n"

        # Save comparison
        if output_path is None:
            output_path = self.experiments_dir / "comparison.md"

        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(report)

        logger.success(f"✓ Generated comparison report: {output_path}")
        return report


if __name__ == "__main__":
    # Test the manager
    manager = ExperimentManager("../experiments")

    config = {
        'embedding': {'model_name': 'bge-base-zh'},
        'llm': {'model_name': 'deepseek-chat'},
        'chunking': {'chunk_size': 500, 'chunk_overlap': 50},
        'retrieval': {'method': 'dense_vector', 'top_k': 5}
    }

    exp_dir = manager.create_experiment(
        name="baseline",
        config=config,
        description="Initial baseline experiment"
    )

    print(f"Created experiment: {exp_dir}")
