"""
Vector store implementation for the Fix-It Buddy project.
This module handles document embedding and storage in ChromaDB.
"""

import logging
from typing import List, Dict, Any, Optional, Union
import os

import chromadb
from chromadb.utils import embedding_functions
from langchain_community.vectorstores import Chroma
from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.embeddings.openai import OpenAIEmbeddings

from api.config import config, COLLECTIONS

logger = logging.getLogger(__name__)

class VectorStore:
    """Vector store for document embeddings using ChromaDB."""
    
    def __init__(self, embedding_model: Optional[str] = None):
        """
        Initialize the vector store.
        
        Args:
            embedding_model: Name of the embedding model to use
        """
        self.embedding_model = embedding_model or config.embedding_model
        self.client = chromadb.HttpClient(host=config.chroma_host, port=config.chroma_port)
        self.embeddings = self._get_embeddings()
        
        # Initialize collections
        self._init_collections()
        
    def _get_embeddings(self) -> Embeddings:
        """
        Get embeddings model based on configuration.
        
        Returns:
            Embeddings model
        """
        # Check for OpenAI API key if using OpenAI embeddings
        if "openai" in self.embedding_model.lower():
            if not os.getenv("OPENAI_API_KEY"):
                logger.warning("OPENAI_API_KEY not set. Falling back to local embeddings.")
                self.embedding_model = "BAAI/bge-small-en-v1.5"
            else:
                # Use OpenAI embeddings
                return OpenAIEmbeddings()
        
        # Default to HuggingFace embeddings
        try:
            return HuggingFaceEmbeddings(
                model_name=self.embedding_model,
                model_kwargs={'device': 'cpu'},
                encode_kwargs={'normalize_embeddings': True}
            )
        except Exception as e:
            logger.error(f"Error loading embedding model {self.embedding_model}: {e}")
            # Fallback to a very basic model that should always work
            logger.info("Falling back to all-MiniLM-L6-v2 embedding model")
            return HuggingFaceEmbeddings(
                model_name="sentence-transformers/all-MiniLM-L6-v2",
                model_kwargs={'device': 'cpu'},
                encode_kwargs={'normalize_embeddings': True}
            )
    
    def _init_collections(self) -> None:
        """Initialize ChromaDB collections."""
        try:
            # Check and create collections if they don't exist
            existing_collections = set(c.name for c in self.client.list_collections())
            
            for purpose, name in COLLECTIONS.items():
                if name not in existing_collections:
                    logger.info(f"Creating collection '{name}' for {purpose}")
                    self.client.create_collection(name=name)
                else:
                    logger.info(f"Collection '{name}' already exists")
        except Exception as e:
            logger.error(f"Error initializing collections: {e}")
            raise
    
    def _get_langchain_vectorstore(self, collection_name: str) -> Chroma:
        """
        Get a LangChain Chroma vector store for a collection.
        
        Args:
            collection_name: Name of the ChromaDB collection
            
        Returns:
            Chroma vector store
        """
        return Chroma(
            client=self.client,
            collection_name=collection_name,
            embedding_function=self.embeddings
        )
    
    def add_documents(self, 
                      documents: List[Document], 
                      collection_name: str) -> List[str]:
        """
        Add documents to the vector store.
        
        Args:
            documents: List of Document objects
            collection_name: Name of the collection to add documents to
            
        Returns:
            List of document IDs
        """
        try:
            # Get the vector store for the collection
            vectorstore = self._get_langchain_vectorstore(collection_name)
            
            # Add documents to the vector store
            ids = vectorstore.add_documents(documents)
            logger.info(f"Added {len(documents)} documents to collection '{collection_name}'")
            return ids
        except Exception as e:
            logger.error(f"Error adding documents to collection '{collection_name}': {e}")
            raise
    
    def similarity_search(self, 
                          query: str, 
                          collection_name: str,
                          k: int = 5,
                          filter: Optional[Dict[str, Any]] = None) -> List[Document]:
        """
        Perform similarity search on the vector store.
        
        Args:
            query: Query text
            collection_name: Name of the collection to search
            k: Number of results to return
            filter: Metadata filter
            
        Returns:
            List of Document objects
        """
        try:
            # Get the vector store for the collection
            vectorstore = self._get_langchain_vectorstore(collection_name)
            
            # Perform similarity search
            results = vectorstore.similarity_search(
                query=query,
                k=k,
                filter=filter
            )
            logger.info(f"Found {len(results)} results for query: '{query}'")
            return results
        except Exception as e:
            logger.error(f"Error searching collection '{collection_name}' for '{query}': {e}")
            # Return empty list on error
            return []
