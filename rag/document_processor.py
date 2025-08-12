"""
Document processor for the Fix-It Buddy project.
This module handles chunking and processing documents.
"""

import re
import logging
from typing import List, Dict, Any, Optional

from langchain_core.documents import Document
from langchain.text_splitter import RecursiveCharacterTextSplitter

logger = logging.getLogger(__name__)

class DocumentProcessor:
    """Process and chunk documents for RAG."""
    
    def __init__(self, 
                 chunk_size: int = 500, 
                 chunk_overlap: int = 100):
        """
        Initialize the document processor.
        
        Args:
            chunk_size: Size of document chunks
            chunk_overlap: Overlap between chunks
        """
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            length_function=len,
            separators=["\n\n", "\n", ". ", " ", ""]
        )
    
    def chunk_documents(self, documents: List[Document]) -> List[Document]:
        """
        Split documents into smaller chunks.
        
        Args:
            documents: List of Document objects
            
        Returns:
            List of chunked Document objects
        """
        try:
            chunked_documents = self.text_splitter.split_documents(documents)
            logger.info(f"Split {len(documents)} documents into {len(chunked_documents)} chunks")
            return chunked_documents
        except Exception as e:
            logger.error(f"Error chunking documents: {e}")
            raise
    
    def extract_metadata(self, documents: List[Document]) -> List[Document]:
        """
        Extract additional metadata from documents based on content patterns.
        
        Args:
            documents: List of Document objects
            
        Returns:
            Documents with enriched metadata
        """
        for doc in documents:
            content = doc.page_content
            
            # Try to extract brand from content
            brand_match = re.search(r'brand[:\s]+([A-Za-z0-9\s]+)', content, re.IGNORECASE)
            if brand_match:
                doc.metadata['brand'] = brand_match.group(1).strip()
            
            # Try to extract model number
            model_match = re.search(r'model[:\s]+([\w\d\-]+)', content, re.IGNORECASE)
            if model_match:
                doc.metadata['model'] = model_match.group(1).strip()
            
            # Try to extract error codes
            error_codes = re.findall(r'error[:\s]+(?:code[:\s]+)?([A-Z0-9]{1,5})', content, re.IGNORECASE)
            if error_codes:
                doc.metadata['error_codes'] = [code.strip() for code in error_codes]
                
            # Set section title if it can be identified from first line
            lines = content.split('\n')
            if lines and len(lines[0]) < 100:  # Reasonable title length
                doc.metadata['section_title'] = lines[0].strip()
        
        return documents
    
    def preprocess_content(self, documents: List[Document]) -> List[Document]:
        """
        Clean and normalize document content.
        
        Args:
            documents: List of Document objects
            
        Returns:
            Documents with preprocessed content
        """
        for doc in documents:
            content = doc.page_content
            
            # Remove excessive whitespace
            content = re.sub(r'\s+', ' ', content)
            
            # Remove non-printable characters
            content = re.sub(r'[^\x20-\x7E\n\t]', '', content)
            
            # Normalize spacing after punctuation
            content = re.sub(r'([.!?])([A-Za-z])', r'\1 \2', content)
            
            # Update document content
            doc.page_content = content.strip()
            
        return documents
    
    def process_documents(self, documents: List[Document]) -> List[Document]:
        """
        Process documents by extracting metadata, cleaning content, and chunking.
        
        Args:
            documents: List of Document objects
            
        Returns:
            Processed Document objects
        """
        documents = self.extract_metadata(documents)
        documents = self.preprocess_content(documents)
        documents = self.chunk_documents(documents)
        
        # Add chunk IDs
        for i, doc in enumerate(documents):
            doc.metadata['chunk_id'] = f"chunk_{i}"
            
        return documents
