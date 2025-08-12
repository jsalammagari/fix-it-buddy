"""
Reranker module for the Fix-It Buddy project.
This module implements cross-encoder reranking to improve retrieval quality.
"""

import logging
from typing import List, Dict, Any, Optional, Union, Tuple
import torch

from langchain_core.documents import Document
from sentence_transformers import CrossEncoder

from api.config import config

logger = logging.getLogger(__name__)

class Reranker:
    """Cross-encoder reranker to improve retrieval quality."""
    
    def __init__(self, model_name: Optional[str] = None):
        """
        Initialize the reranker.
        
        Args:
            model_name: Name of the cross-encoder model to use
        """
        self.model_name = model_name or config.reranker_model
        
        try:
            # Load the reranker model
            self.model = CrossEncoder(self.model_name)
            logger.info(f"Loaded reranker model: {self.model_name}")
        except Exception as e:
            logger.error(f"Error loading reranker model {self.model_name}: {e}")
            # Set model to None to indicate it failed to load
            self.model = None
    
    def rerank(self, 
               query: str, 
               documents: List[Document], 
               top_k: Optional[int] = None) -> List[Document]:
        """
        Rerank documents based on relevance to the query.
        
        Args:
            query: Query string
            documents: List of documents to rerank
            top_k: Number of documents to return after reranking
            
        Returns:
            Reranked documents
        """
        if not documents:
            return []
            
        if self.model is None:
            logger.warning("Reranker model is not available. Skipping reranking.")
            return documents[:top_k] if top_k else documents
        
        try:
            # Create pairs of query and document text
            pairs = [(query, doc.page_content) for doc in documents]
            
            # Compute similarity scores
            scores = self.model.predict(pairs)
            
            # Add scores to document metadata
            for i, doc in enumerate(documents):
                doc.metadata['rerank_score'] = float(scores[i])
            
            # Sort by score in descending order
            reranked_docs = sorted(documents, key=lambda x: x.metadata['rerank_score'], reverse=True)
            
            # Limit to top_k if specified
            if top_k:
                reranked_docs = reranked_docs[:top_k]
                
            logger.info(f"Reranked {len(documents)} documents to {len(reranked_docs)} results")
            return reranked_docs
            
        except Exception as e:
            logger.error(f"Error reranking documents: {e}")
            # Return original documents on error
            return documents[:top_k] if top_k else documents
