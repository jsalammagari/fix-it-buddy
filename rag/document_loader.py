"""
Document loaders for the Fix-It Buddy project.
This module handles loading documents from various sources.
"""

import os
import logging
from typing import List, Dict, Any, Optional, Union
from pathlib import Path

from langchain_community.document_loaders import (
    PyPDFLoader,
    UnstructuredMarkdownLoader,
    BSHTMLLoader,
    TextLoader
)
from langchain_core.documents import Document

logger = logging.getLogger(__name__)

class DocumentLoader:
    """Base document loader for appliance manuals and troubleshooting guides."""
    
    def __init__(self, data_dir: str = "data/raw"):
        """
        Initialize the document loader.
        
        Args:
            data_dir: Directory containing the raw documents
        """
        self.data_dir = Path(data_dir)
        if not self.data_dir.exists():
            logger.warning(f"Data directory {self.data_dir} does not exist. Creating it.")
            self.data_dir.mkdir(parents=True, exist_ok=True)
    
    def load_document(self, file_path: Union[str, Path]) -> List[Document]:
        """
        Load a document from a file.
        
        Args:
            file_path: Path to the document file
        
        Returns:
            List of Document objects
        """
        file_path = Path(file_path)
        if not file_path.exists():
            raise FileNotFoundError(f"File {file_path} not found")
        
        # Determine file type and use appropriate loader
        suffix = file_path.suffix.lower()
        try:
            if suffix == '.pdf':
                loader = PyPDFLoader(str(file_path))
            elif suffix in ['.md', '.markdown']:
                loader = UnstructuredMarkdownLoader(str(file_path))
            elif suffix in ['.html', '.htm']:
                loader = BSHTMLLoader(str(file_path))
            elif suffix in ['.txt', '.text', '.csv']:
                loader = TextLoader(str(file_path))
            else:
                raise ValueError(f"Unsupported file type: {suffix}")
                
            documents = loader.load()
            logger.info(f"Loaded {len(documents)} document(s) from {file_path}")
            return documents
        except Exception as e:
            logger.error(f"Error loading document {file_path}: {e}")
            raise
    
    def load_directory(self, 
                       directory: Union[str, Path], 
                       appliance_type: Optional[str] = None,
                       recursive: bool = False) -> List[Document]:
        """
        Load all documents from a directory.
        
        Args:
            directory: Directory containing the documents
            appliance_type: Type of appliance (e.g., 'washer', 'microwave')
            recursive: Whether to load documents from subdirectories
            
        Returns:
            List of Document objects
        """
        directory = Path(directory)
        if not directory.exists():
            raise FileNotFoundError(f"Directory {directory} not found")
        
        documents = []
        pattern = '*.*'
        
        # Get all files in the directory
        if recursive:
            files = directory.glob(pattern)
        else:
            files = directory.glob(pattern)
        
        # Load each file
        for file_path in files:
            if file_path.is_file():
                try:
                    # Add metadata about appliance type if provided
                    docs = self.load_document(file_path)
                    
                    # Add metadata to each document
                    for doc in docs:
                        # Extract filename without extension as potential model identifier
                        filename = file_path.stem
                        
                        # Initialize or update metadata
                        if not hasattr(doc, 'metadata') or doc.metadata is None:
                            doc.metadata = {}
                        
                        doc.metadata.update({
                            'source': str(file_path),
                            'filename': filename,
                        })
                        
                        # Add appliance type if provided
                        if appliance_type:
                            doc.metadata['appliance_type'] = appliance_type
                    
                    documents.extend(docs)
                except Exception as e:
                    logger.error(f"Error loading {file_path}: {e}")
                    continue
        
        logger.info(f"Loaded {len(documents)} document(s) from directory {directory}")
        return documents
