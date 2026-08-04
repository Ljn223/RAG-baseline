"""
RAG Baseline Pipeline - 简化版（暂时跳过RAGAS评估）
"""
import sys
import os
from pathlib import Path
import yaml
import json
from loguru import logger
from dotenv import load_dotenv
from tqdm import tqdm

from ingest.pipeline import IngestionPipeline
from retrieval.retriever import RetrieverFactory
from generation.generator import AnswerGenerator
from evaluation.experiment_manager import ExperimentManager

# 加载环境变量
load_dotenv()

class RAGPipelineSimple:
    """简化的RAG Pipeline（跳过RAGAS）"""
    
    def __init__(self, config_path: str):
        with open(config_path, 'r', encoding='utf-8') as f:
            self.config = yaml.safe_load(f)
        self.config_path = config_path
        logger.info(f"RAG Pipeline initialized with config: {config_path}")
    
    def run_ingestion(self):
        logger.info("\n" + "=" * 60)
        logger.info("STEP 1: INGESTION")
        logger.info("=" * 60)
        
        pipeline = IngestionPipeline(self.config_path)
        kb_info = pipeline.run()
        return kb_info
    
    def run_rag(self, test_set_path: str):
        logger.info("\n" + "=" * 60)
        logger.info("STEP 2: RAG INFERENCE")
        logger.info("=" * 60)
        
        with open(test_set_path, 'r', encoding='utf-8') as f:
            test_set = json.load(f)
        
        logger.info(f"Loaded {len(test_set)} test questions")
        
        # 初始化检索器
        logger.info("Initializing retriever...")
        retriever = RetrieverFactory.create_retriever(
            retrieval_config=self.config['retrieval'],
            embedding_config=self.config['embedding'],
            kb_dir=self.config['paths']['knowledge_base']
        )
        
        # 初始化生成器
        logger.info("Initializing generator...")
        generator = AnswerGenerator(
            provider=self.config['llm']['provider'],
            model_name=self.config['llm']['model_name'],
            temperature=self.config['llm']['temperature'],
            max_tokens=self.config['llm']['max_tokens'],
            prompt_template=self.config['generation']['prompt_template']
        )
        
        # 运行RAG
        results = []
        logger.info("Running RAG inference...")
        
        for item in tqdm(test_set, desc="Processing questions"):
            question = item['question']
            ground_truth = item['ground_truth']
            
            retrieved_chunks = retriever.retrieve(question)
            gen_result = generator.generate(question, retrieved_chunks)
            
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
        
        logger.success(f"Completed RAG inference for {len(results)} questions")
        return results
    
    def run_full_pipeline(self, skip_ingestion: bool = False):
        logger.info("\n" + "=" * 80)
        logger.info("RAG BASELINE PIPELINE - SIMPLE VERSION")
        logger.info("=" * 80)
        
        exp_manager = ExperimentManager(self.config['paths']['experiments'])
        exp_dir = exp_manager.create_experiment(
            name=self.config['experiment']['name'],
            config=self.config,
            description=self.config['experiment']['description'] + " (No RAGAS)"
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
                return
            
            results = self.run_rag(test_set_path)
            
            # 保存结果
            exp_manager.save_results(exp_dir, results)
            
            # 简单统计
            total = len(results)
            logger.info("\n" + "=" * 80)
            logger.success("PIPELINE COMPLETED!")
            logger.info("=" * 80)
            logger.info(f"\nExperiment directory: {exp_dir}")
            logger.info(f"Total questions processed: {total}")
            logger.info(f"\nResults saved to: {exp_dir}/results.json")
            logger.info("\nNote: RAGAS evaluation skipped due to dependency issues")
            logger.info("You can manually review the results in results.json")
            
            exp_manager.update_status(exp_dir, 'completed')
            return exp_dir, results
            
        except Exception as e:
            logger.error(f"Pipeline failed: {str(e)}")
            import traceback
            traceback.print_exc()
            exp_manager.update_status(exp_dir, 'failed', {'error': str(e)})
            raise

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description='Run RAG Baseline Pipeline (Simple)')
    parser.add_argument('--config', type=str, default='config/baseline.yaml')
    parser.add_argument('--skip-ingestion', action='store_true')
    
    args = parser.parse_args()
    
    pipeline = RAGPipelineSimple(args.config)
    pipeline.run_full_pipeline(skip_ingestion=args.skip_ingestion)
