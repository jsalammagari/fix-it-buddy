"""
Data ingestion script for the Fix-It Buddy project.
This script loads, processes, and indexes documents into ChromaDB.
"""

import argparse
import logging
import os
from pathlib import Path
from typing import Dict, List, Optional, Set

from langchain_core.documents import Document
from tqdm import tqdm

from document_loader import DocumentLoader
from document_processor import DocumentProcessor
from vector_store import VectorStore
from api.config import COLLECTIONS, APPLIANCE_TYPES, config

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

def ingest_documents(
    data_dir: str = "data/raw",
    collection_mapping: Optional[Dict[str, str]] = None,
    appliance_type: Optional[str] = None,
) -> None:
    """
    Ingest documents into ChromaDB.
    
    Args:
        data_dir: Directory containing the raw documents
        collection_mapping: Mapping of directory names to collection names
        appliance_type: Type of appliance (e.g., 'washer', 'microwave')
    """
    # Initialize components
    loader = DocumentLoader(data_dir=data_dir)
    processor = DocumentProcessor(
        chunk_size=config.chunk_size,
        chunk_overlap=config.chunk_overlap
    )
    vector_store = VectorStore(embedding_model=config.embedding_model)
    
    # Use default collection mapping if not provided
    if collection_mapping is None:
        collection_mapping = {
            "manuals": COLLECTIONS["manuals"],
            "error_codes": COLLECTIONS["error_codes"],
            "troubleshooting": COLLECTIONS["troubleshooting"],
        }
    
    # Process each directory in the mapping
    for directory, collection_name in collection_mapping.items():
        dir_path = Path(data_dir) / directory
        if not dir_path.exists():
            logger.warning(f"Directory {dir_path} does not exist. Creating it.")
            dir_path.mkdir(parents=True, exist_ok=True)
            continue
            
        logger.info(f"Processing documents in {dir_path}...")
        
        try:
            # Load documents
            documents = loader.load_directory(
                directory=dir_path, 
                appliance_type=appliance_type,
                recursive=True
            )
            
            if not documents:
                logger.info(f"No documents found in {dir_path}")
                continue
                
            logger.info(f"Loaded {len(documents)} documents from {dir_path}")
            
            # Process documents
            processed_docs = processor.process_documents(documents)
            logger.info(f"Processed into {len(processed_docs)} chunks")
            
            # Add to vector store
            if processed_docs:
                vector_store.add_documents(processed_docs, collection_name)
                logger.info(f"Added documents to collection '{collection_name}'")
        
        except Exception as e:
            logger.error(f"Error processing {dir_path}: {e}")
            continue

def main() -> None:
    """Main entry point for the ingestion script."""
    parser = argparse.ArgumentParser(description="Ingest documents into ChromaDB")
    parser.add_argument("--data-dir", type=str, default="data/raw", 
                        help="Directory containing the raw documents")
    parser.add_argument("--appliance-type", type=str, choices=APPLIANCE_TYPES, 
                        help="Type of appliance (e.g., 'washer', 'microwave')")
    args = parser.parse_args()
    
    # Create data directories if they don't exist
    data_path = Path(args.data_dir)
    for subdir in ["manuals", "error_codes", "troubleshooting"]:
        (data_path / subdir).mkdir(parents=True, exist_ok=True)
    
    # Start ingestion
    logger.info(f"Starting document ingestion from {args.data_dir}...")
    ingest_documents(
        data_dir=args.data_dir,
        appliance_type=args.appliance_type
    )
    logger.info("Document ingestion complete!")

if __name__ == "__main__":
    main()
