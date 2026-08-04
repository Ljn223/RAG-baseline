"""
Dense Vector Retriever
Performs similarity search using FAISS index
"""

import sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent.parent))

import numpy as np
from typing import List, Dict, Any
from sentence_transformers import SentenceTransformer
from loguru import logger
from ingest.kb_builder import KnowledgeBaseLoader


class DenseRetriever:
    """Dense vector retrieval using FAISS"""

    def __init__(
        self,
        kb_dir: str,
        embedding_model_name: str = "BAAI/bge-base-zh-v1.5",
        device: str = "cuda",
        top_k: int = 5
    ):
        """
        Initialize dense retriever

        Args:
            kb_dir: Knowledge base directory
            embedding_model_name: Embedding model for query encoding
            device: 'cuda' or 'cpu'
            top_k: Number of results to retrieve
        """
        self.top_k = top_k
        self.device = device

        # Load knowledge base
        logger.info(f"Loading knowledge base from {kb_dir}")
        self.kb_loader = KnowledgeBaseLoader(kb_dir)
        logger.info(f"Loaded {len(self.kb_loader.chunks)} chunks")

        # Load embedding model
        logger.info(f"Loading embedding model: {embedding_model_name}")
        self.embedding_model = SentenceTransformer(embedding_model_name, device=device)

    def retrieve(self, query: str, top_k: int = None) -> List[Dict[str, Any]]:
        """
        Retrieve top-k relevant chunks for a query

        Args:
            query: Query string
            top_k: Override default top_k if provided

        Returns:
            List of retrieved chunks with scores
        """
        if top_k is None:
            top_k = self.top_k

        # Encode query
        query_embedding = self.embedding_model.encode(
            [query],
            convert_to_numpy=True,
            normalize_embeddings=True
        )

        # Search in FAISS index
        distances, indices = self.kb_loader.index.search(
            query_embedding.astype('float32'),
            top_k
        )

        # Prepare results
        results = []
        for idx, (distance, chunk_idx) in enumerate(zip(distances[0], indices[0])):
            chunk = self.kb_loader.get_chunk(int(chunk_idx))

            # Convert L2 distance to similarity score (lower is better for L2)
            # Normalize to 0-1 range where 1 is most similar
            similarity = 1 / (1 + distance)

            result = {
                'rank': idx + 1,
                'chunk_id': chunk['chunk_id'],
                'text': chunk['text'],
                'source': chunk['source'],
                'page': chunk['page'],
                'score': float(similarity),
                'distance': float(distance)
            }
            results.append(result)

        logger.debug(f"Retrieved {len(results)} chunks for query: {query[:50]}...")
        return results

    def retrieve_batch(self, queries: List[str], top_k: int = None) -> List[List[Dict[str, Any]]]:
        """
        Retrieve for multiple queries

        Args:
            queries: List of query strings
            top_k: Override default top_k if provided

        Returns:
            List of result lists, one per query
        """
        return [self.retrieve(query, top_k) for query in queries]


class RetrieverFactory:
    """Factory for creating retrievers"""

    @staticmethod
    def create_retriever(
        retrieval_config: Dict[str, Any],
        embedding_config: Dict[str, Any],
        kb_dir: str
    ):
        """
        Create retriever based on config

        Args:
            retrieval_config: Retrieval configuration dict
            embedding_config: Embedding configuration dict
            kb_dir: Knowledge base directory

        Returns:
            Retriever instance
        """
        method = retrieval_config.get('method', 'dense_vector')

        if method == 'dense_vector':
            return DenseRetriever(
                kb_dir=kb_dir,
                embedding_model_name=embedding_config['model_name'],
                device=embedding_config['device'],
                top_k=retrieval_config['top_k']
            )
        else:
            raise ValueError(f"Unsupported retrieval method: {method}")


if __name__ == "__main__":
    # Test the retriever
    import yaml

    with open("../config/baseline.yaml", 'r', encoding='utf-8') as f:
        config = yaml.safe_load(f)

    retriever = RetrieverFactory.create_retriever(
        retrieval_config=config['retrieval'],
        embedding_config=config['embedding'],
        kb_dir=config['paths']['knowledge_base']
    )

    # Test query
    test_query = "国电电力的主营业务是什么？"
    results = retriever.retrieve(test_query)

    print(f"\nQuery: {test_query}")
    print(f"Retrieved {len(results)} results:\n")
    for result in results:
        print(f"Rank {result['rank']}: {result['source']} (page {result['page']})")
        print(f"Score: {result['score']:.4f}")
        print(f"Text: {result['text'][:100]}...")
        print()
