"""
PDF Document Processor
Handles PDF parsing, text extraction, and preparation for chunking
"""

import os
from pathlib import Path
from typing import List, Dict, Any
import PyPDF2
import pdfplumber
from loguru import logger


class PDFProcessor:
    """Process PDF documents and extract text content"""

    def __init__(self, use_pdfplumber: bool = True):
        """
        Initialize PDF processor

        Args:
            use_pdfplumber: If True, use pdfplumber (better for tables),
                          else use PyPDF2 (faster but less accurate)
        """
        self.use_pdfplumber = use_pdfplumber
        logger.info(f"PDFProcessor initialized with {'pdfplumber' if use_pdfplumber else 'PyPDF2'}")

    def extract_text_from_pdf(self, pdf_path: str) -> List[Dict[str, Any]]:
        """
        Extract text from PDF file page by page

        Args:
            pdf_path: Path to PDF file

        Returns:
            List of dicts with page number, text, and metadata
        """
        if not os.path.exists(pdf_path):
            raise FileNotFoundError(f"PDF file not found: {pdf_path}")

        logger.info(f"Processing PDF: {pdf_path}")

        if self.use_pdfplumber:
            return self._extract_with_pdfplumber(pdf_path)
        else:
            return self._extract_with_pypdf2(pdf_path)

    def _extract_with_pdfplumber(self, pdf_path: str) -> List[Dict[str, Any]]:
        """Extract text using pdfplumber (better for tables)"""
        pages_data = []

        with pdfplumber.open(pdf_path) as pdf:
            for page_num, page in enumerate(pdf.pages, start=1):
                text = page.extract_text()

                if text:
                    pages_data.append({
                        'page': page_num,
                        'text': text.strip(),
                        'source': Path(pdf_path).name,
                        'total_pages': len(pdf.pages)
                    })

        logger.info(f"Extracted {len(pages_data)} pages from {Path(pdf_path).name}")
        return pages_data

    def _extract_with_pypdf2(self, pdf_path: str) -> List[Dict[str, Any]]:
        """Extract text using PyPDF2 (faster but less accurate)"""
        pages_data = []

        with open(pdf_path, 'rb') as file:
            pdf_reader = PyPDF2.PdfReader(file)
            total_pages = len(pdf_reader.pages)

            for page_num, page in enumerate(pdf_reader.pages, start=1):
                text = page.extract_text()

                if text:
                    pages_data.append({
                        'page': page_num,
                        'text': text.strip(),
                        'source': Path(pdf_path).name,
                        'total_pages': total_pages
                    })

        logger.info(f"Extracted {len(pages_data)} pages from {Path(pdf_path).name}")
        return pages_data

    def process_directory(self, pdf_dir: str) -> List[Dict[str, Any]]:
        """
        Process all PDF files in a directory

        Args:
            pdf_dir: Directory containing PDF files

        Returns:
            List of all extracted pages from all PDFs
        """
        pdf_dir = Path(pdf_dir)
        if not pdf_dir.exists():
            raise FileNotFoundError(f"Directory not found: {pdf_dir}")

        all_pages = []
        pdf_files = list(pdf_dir.glob("*.pdf"))

        logger.info(f"Found {len(pdf_files)} PDF files in {pdf_dir}")

        for pdf_file in pdf_files:
            try:
                pages = self.extract_text_from_pdf(str(pdf_file))
                all_pages.extend(pages)
            except Exception as e:
                logger.error(f"Failed to process {pdf_file.name}: {str(e)}")
                continue

        logger.info(f"Total pages extracted: {len(all_pages)}")
        return all_pages


if __name__ == "__main__":
    # Test the processor
    processor = PDFProcessor(use_pdfplumber=True)
    pages = processor.process_directory("../data/raw_pdfs")
    print(f"Processed {len(pages)} pages")
    if pages:
        print(f"Sample page: {pages[0]}")
