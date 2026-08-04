"""
Knowledge Base Builder
Creates and manages vector store from chunked documents
"""

import os
import pickle
from pathlib import Path
from typing import List, Dict, Any, Optional
import numpy as np
import faiss
from sentence_transformers import SentenceTransformer
from loguru import logger


class KnowledgeBaseBuilder:
    """Build and save FAISS vector store with embeddings"""

    def __init__(
        self,
        embedding_model_name: str = "BAAI/bge-base-zh-v1.5",
        device: str = "cuda",
        batch_size: int = 32
    ):
        """
        Initialize knowledge base builder

        Args:
            embedding_model_name: HuggingFace model name
            device: 'cuda' or 'cpu'
            batch_size: Batch size for embedding generation
        """
        self.embedding_model_name = embedding_model_name
        self.device = device
        self.batch_size = batch_size

        # Load embedding model
        logger.info(f"Loading embedding model: {embedding_model_name}")
        self.embedding_model = SentenceTransformer(embedding_model_name, device=device)
        self.embedding_dim = self.embedding_model.get_sentence_embedding_dimension()
        logger.info(f"Embedding dimension: {self.embedding_dim}")

    def embed_texts(self, texts: List[str]) -> np.ndarray:
        """
        Generate embeddings for a list of texts

        Args:
            texts: List of text strings

        Returns:
            Numpy array of embeddings (shape: [n, embedding_dim])
        """
        logger.info(f"Generating embeddings for {len(texts)} texts")

        embeddings = self.embedding_model.encode(
            texts,
            batch_size=self.batch_size,
            show_progress_bar=True,
            convert_to_numpy=True,
            normalize_embeddings=True  # Normalize for cosine similarity
        )

        return embeddings

    def build_vector_store(
        self,
        chunks: List[Dict[str, Any]],
        save_dir: str
    ) -> Dict[str, Any]:
        """
        Build FAISS index and save with metadata

        Args:
            chunks: List of chunk dicts from TextChunker
            save_dir: Directory to save the knowledge base

        Returns:
            Dict with index info and paths
        """
        if not chunks:
            raise ValueError("No chunks provided to build knowledge base")

        save_dir = Path(save_dir)
        save_dir.mkdir(parents=True, exist_ok=True)

        # Extract texts for embedding
        texts = [chunk['text'] for chunk in chunks]

        # Generate embeddings
        embeddings = self.embed_texts(texts)

        # Build FAISS index
        logger.info("Building FAISS index")
        index = faiss.IndexFlatL2(self.embedding_dim)
        index.add(embeddings.astype('float32'))

        # Save index
        index_path = save_dir / "faiss_index.bin"
        faiss.write_index(index, str(index_path))
        logger.info(f"FAISS index saved to {index_path}")

        # Save metadata
        metadata_path = save_dir / "metadata.pkl"
        with open(metadata_path, 'wb') as f:
            pickle.dump(chunks, f)
        logger.info(f"Metadata saved to {metadata_path}")

        # Save config
        config = {
            'embedding_model': self.embedding_model_name,
            'embedding_dim': self.embedding_dim,
            'num_chunks': len(chunks),
            'index_type': 'IndexFlatL2'
        }
        config_path = save_dir / "kb_config.pkl"
        with open(config_path, 'wb') as f:
            pickle.dump(config, f)
        logger.info(f"Config saved to {config_path}")

        return {
            'index_path': str(index_path),
            'metadata_path': str(metadata_path),
            'config_path': str(config_path),
            'num_chunks': len(chunks),
            'embedding_dim': self.embedding_dim
        }


class KnowledgeBaseLoader:
    """Load existing knowledge base for retrieval"""

    def __init__(self, kb_dir: str):
        """
        Load knowledge base from directory

        Args:
            kb_dir: Directory containing FAISS index and metadata
        """
        kb_dir = Path(kb_dir)
        if not kb_dir.exists():
            raise FileNotFoundError(f"Knowledge base directory not found: {kb_dir}")

        # Load FAISS index
        index_path = kb_dir / "faiss_index.bin"
        self.index = faiss.read_index(str(index_path))
        logger.info(f"Loaded FAISS index from {index_path}")

        # Load metadata
        metadata_path = kb_dir / "metadata.pkl"
        with open(metadata_path, 'rb') as f:
            self.chunks = pickle.load(f)
        logger.info(f"Loaded {len(self.chunks)} chunks metadata")

        # Load config
        config_path = kb_dir / "kb_config.pkl"
        with open(config_path, 'rb') as f:
            self.config = pickle.load(f)

    def get_chunk(self, idx: int) -> Dict[str, Any]:
        """Get chunk by index"""
        return self.chunks[idx]

    def get_chunks(self, indices: List[int]) -> List[Dict[str, Any]]:
        """Get multiple chunks by indices"""
        return [self.chunks[idx] for idx in indices]


if __name__ == "__main__":
    # Test the builder
    sample_chunks = [
        {
            'text': '这是第一个测试chunk',
            'source': 'test.pdf',
            'page': 1,
            'chunk_id': 'test_p1_c0'
        },
        {
            'text': '这是第二个测试chunk',
            'source': 'test.pdf',
            'page': 1,
            'chunk_id': 'test_p1_c1'
        }
    ]

    builder = KnowledgeBaseBuilder(device='cpu')
    info = builder.build_vector_store(sample_chunks, "../data/knowledge_base")
    print(f"Built knowledge base: {info}")
