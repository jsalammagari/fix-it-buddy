"""
Retriever module for the Fix-It Buddy project.
This module handles document retrieval from ChromaDB.
"""

import logging
from typing import List, Dict, Any, Optional, Union, Tuple

from langchain_core.documents import Document
from langchain_core.retrievers import BaseRetriever
from langchain_core.callbacks.manager import CallbackManagerForRetrieverRun
from pydantic import BaseModel, Field

from vector_store import VectorStore
from api.config import COLLECTIONS, config

logger = logging.getLogger(__name__)

class ApplianceQuery(BaseModel):
    """Model for appliance query parameters."""
    query: str = Field(..., description="User query text")
    appliance_type: Optional[str] = Field(None, description="Type of appliance (e.g., 'washer', 'microwave')")
    brand: Optional[str] = Field(None, description="Brand of appliance")
    model: Optional[str] = Field(None, description="Model number of appliance")
    error_code: Optional[str] = Field(None, description="Error code reported by appliance")

class FixItBuddyRetriever(BaseRetriever):
    """Custom retriever for Fix-It Buddy that combines multiple sources."""
    
    vector_store: VectorStore
    top_k: int = 5
    
    class Config:
        arbitrary_types_allowed = True
    
    def _get_relevant_documents(
        self, query: str, *, run_manager: CallbackManagerForRetrieverRun
    ) -> List[Document]:
        """
        Get documents relevant to the query.
        
        Args:
            query: User query
            run_manager: Callback manager
            
        Returns:
            List of relevant documents
        """
        return self.get_relevant_documents_for_query(query)
    
    def get_relevant_documents_for_query(
        self, query: str, filters: Optional[Dict[str, Any]] = None
    ) -> List[Document]:
        """
        Get documents relevant to a query with optional filters.
        
        Args:
            query: User query
            filters: Optional metadata filters
            
        Returns:
            List of relevant documents
        """
        results = []
        
        # Query each collection
        for purpose, collection_name in COLLECTIONS.items():
            try:
                # Get documents from the collection
                docs = self.vector_store.similarity_search(
                    query=query,
                    collection_name=collection_name,
                    k=self.top_k,
                    filter=filters
                )
                
                # Add source collection to metadata
                for doc in docs:
                    doc.metadata["collection"] = collection_name
                
                results.extend(docs)
                
            except Exception as e:
                logger.error(f"Error querying {collection_name}: {e}")
                continue
        
        # Sort by relevance score if available
        if results and 'score' in results[0].metadata:
            results.sort(key=lambda x: x.metadata.get('score', 0), reverse=True)
        
        # Limit to top_k results overall
        return results[:self.top_k]
    
    def query(self, appliance_query: ApplianceQuery) -> Tuple[List[Document], Dict[str, Any]]:
        """
        Query the retriever with structured appliance query.
        
        Args:
            appliance_query: Structured query with appliance details
            
        Returns:
            Tuple of (documents, query_info)
        """
        # Extract query components
        query_text = appliance_query.query
        
        # Build metadata filters
        filters = {}
        if appliance_query.appliance_type:
            filters["appliance_type"] = appliance_query.appliance_type
        if appliance_query.brand:
            filters["brand"] = appliance_query.brand
        if appliance_query.model:
            filters["model"] = appliance_query.model
        if appliance_query.error_code:
            filters["error_codes"] = appliance_query.error_code
        
        # Log query details
        query_info = {
            "query_text": query_text,
            "filters": filters,
            "top_k": self.top_k
        }
        logger.info(f"Executing query: {query_info}")
        
        # Get relevant documents
        documents = self.get_relevant_documents_for_query(query_text, filters)
        
        return documents, query_info
