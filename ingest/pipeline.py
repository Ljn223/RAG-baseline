"""
Ingestion Pipeline
Orchestrates PDF processing, chunking, and knowledge base building
"""

import yaml
from pathlib import Path
from loguru import logger
from .pdf_processor import PDFProcessor
from .chunker import TextChunker
from .kb_builder import KnowledgeBaseBuilder


class IngestionPipeline:
    """End-to-end ingestion pipeline"""

    def __init__(self, config_path: str):
        """
        Initialize pipeline with config

        Args:
            config_path: Path to YAML config file
        """
        with open(config_path, 'r', encoding='utf-8') as f:
            self.config = yaml.safe_load(f)

        logger.info(f"Loaded config from {config_path}")

    def run(self):
        """Execute full ingestion pipeline"""
        logger.info("=" * 60)
        logger.info("Starting Ingestion Pipeline")
        logger.info("=" * 60)

        # Step 1: PDF Processing
        logger.info("\n[Step 1/3] Processing PDF documents...")
        pdf_processor = PDFProcessor(use_pdfplumber=True)
        raw_pdf_dir = self.config['paths']['raw_pdfs']
        pages_data = pdf_processor.process_directory(raw_pdf_dir)

        if not pages_data:
            logger.error("No pages extracted from PDFs. Exiting.")
            return None

        logger.success(f"✓ Extracted {len(pages_data)} pages from PDFs")

        # Step 2: Chunking
        logger.info("\n[Step 2/3] Chunking documents...")
        chunker = TextChunker(
            chunk_size=self.config['chunking']['chunk_size'],
            chunk_overlap=self.config['chunking']['chunk_overlap']
        )
        chunks = chunker.chunk_documents(pages_data)

        if not chunks:
            logger.error("No chunks created. Exiting.")
            return None

        logger.success(f"✓ Created {len(chunks)} chunks")

        # Step 3: Build Knowledge Base
        logger.info("\n[Step 3/3] Building knowledge base...")
        kb_builder = KnowledgeBaseBuilder(
            embedding_model_name=self.config['embedding']['model_name'],
            device=self.config['embedding']['device'],
            batch_size=self.config['embedding']['batch_size']
        )

        kb_dir = self.config['paths']['knowledge_base']
        kb_info = kb_builder.build_vector_store(chunks, kb_dir)

        logger.success(f"✓ Knowledge base built successfully")
        logger.info(f"  - Index path: {kb_info['index_path']}")
        logger.info(f"  - Total chunks: {kb_info['num_chunks']}")
        logger.info(f"  - Embedding dim: {kb_info['embedding_dim']}")

        logger.info("\n" + "=" * 60)
        logger.info("Ingestion Pipeline Completed Successfully!")
        logger.info("=" * 60)

        return kb_info


if __name__ == "__main__":
    import sys
    sys.path.append(str(Path(__file__).parent.parent))

    pipeline = IngestionPipeline("../config/baseline.yaml")
    pipeline.run()
