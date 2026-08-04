"""
Text Chunker
Splits documents into chunks using various strategies
"""

from typing import List, Dict, Any
from langchain_text_splitters import RecursiveCharacterTextSplitter
import tiktoken
from loguru import logger


class TextChunker:
    """Chunk text documents for RAG pipeline"""

    def __init__(
        self,
        chunk_size: int = 500,
        chunk_overlap: int = 50,
        encoding_name: str = "cl100k_base"
    ):
        """
        Initialize text chunker

        Args:
            chunk_size: Maximum tokens per chunk
            chunk_overlap: Overlap tokens between chunks
            encoding_name: Tokenizer encoding name
        """
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.encoding_name = encoding_name

        # Initialize tokenizer
        try:
            self.tokenizer = tiktoken.get_encoding(encoding_name)
        except Exception as e:
            logger.warning(f"Failed to load tiktoken encoding: {e}, using character-based splitting")
            self.tokenizer = None

        # Initialize LangChain text splitter
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            length_function=self._token_length if self.tokenizer else len,
            separators=["\n\n", "\n", "。", "；", "，", " ", ""]
        )

        logger.info(f"TextChunker initialized: chunk_size={chunk_size}, overlap={chunk_overlap}")

    def _token_length(self, text: str) -> int:
        """Calculate token length using tiktoken"""
        if self.tokenizer:
            return len(self.tokenizer.encode(text))
        return len(text)

    def chunk_documents(self, pages_data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Chunk extracted pages into smaller pieces

        Args:
            pages_data: List of page dicts from PDFProcessor

        Returns:
            List of chunk dicts with metadata
        """
        all_chunks = []

        for page_data in pages_data:
            text = page_data['text']
            page_num = page_data['page']
            source = page_data['source']

            # Split text into chunks
            chunks = self.text_splitter.split_text(text)

            # Create chunk metadata
            for chunk_idx, chunk in enumerate(chunks):
                chunk_data = {
                    'text': chunk,
                    'source': source,
                    'page': page_num,
                    'chunk_id': f"{source}_p{page_num}_c{chunk_idx}",
                    'chunk_index': chunk_idx,
                    'total_chunks_in_page': len(chunks),
                    'token_count': self._token_length(chunk)
                }
                all_chunks.append(chunk_data)

        logger.info(f"Created {len(all_chunks)} chunks from {len(pages_data)} pages")

        # Log statistics
        if all_chunks:
            avg_tokens = sum(c['token_count'] for c in all_chunks) / len(all_chunks)
            logger.info(f"Average chunk size: {avg_tokens:.1f} tokens")

        return all_chunks


if __name__ == "__main__":
    # Test the chunker
    sample_pages = [
        {
            'text': '这是一个测试文档。' * 200,
            'page': 1,
            'source': 'test.pdf'
        }
    ]

    chunker = TextChunker(chunk_size=100, chunk_overlap=10)
    chunks = chunker.chunk_documents(sample_pages)
    print(f"Created {len(chunks)} chunks")
    if chunks:
        print(f"Sample chunk: {chunks[0]}")
