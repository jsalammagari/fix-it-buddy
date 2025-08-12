"""
Retrieval API endpoints for the Fix-It Buddy project.
"""

import logging
from typing import Dict, Any, List, Optional
from fastapi import APIRouter, HTTPException, Query

from pydantic import BaseModel, Field

from rag.retriever import FixItBuddyRetriever, ApplianceQuery
from rag.vector_store import VectorStore
from api.config import config

# Configure logging
logger = logging.getLogger(__name__)

# Create router
router = APIRouter(prefix="/retrieval", tags=["retrieval"])

class DocumentResponse(BaseModel):
    """Model for document response."""
    content: str = Field(..., description="Document content")
    metadata: Dict[str, Any] = Field(..., description="Document metadata")

class SearchResponse(BaseModel):
    """Model for search response."""
    query: str = Field(..., description="Original query")
    documents: List[DocumentResponse] = Field(..., description="Retrieved documents")
    appliance_type: Optional[str] = Field(None, description="Appliance type used in search")
    brand: Optional[str] = Field(None, description="Brand used in search")
    model: Optional[str] = Field(None, description="Model used in search")
    error_code: Optional[str] = Field(None, description="Error code used in search")

# Initialize vector store and retriever
vector_store = VectorStore(embedding_model=config.embedding_model)
retriever = FixItBuddyRetriever(vector_store=vector_store, top_k=config.top_k_retrieval)

@router.get("/search", response_model=SearchResponse)
async def search(
    query: str = Query(..., description="User query text"),
    appliance_type: Optional[str] = Query(None, description="Type of appliance"),
    brand: Optional[str] = Query(None, description="Brand of appliance"),
    model: Optional[str] = Query(None, description="Model number of appliance"),
    error_code: Optional[str] = Query(None, description="Error code reported by appliance"),
    top_k: int = Query(5, description="Number of results to return")
) -> SearchResponse:
    """
    Search for documents related to an appliance issue.
    """
    try:
        # Override top_k if specified
        retriever.top_k = top_k
        
        # Create appliance query
        appliance_query = ApplianceQuery(
            query=query,
            appliance_type=appliance_type,
            brand=brand,
            model=model,
            error_code=error_code
        )
        
        # Get relevant documents
        documents, query_info = retriever.query(appliance_query)
        
        # Convert documents to response format
        document_responses = [
            DocumentResponse(
                content=doc.page_content,
                metadata=doc.metadata
            )
            for doc in documents
        ]
        
        # Return search response
        return SearchResponse(
            query=query,
            documents=document_responses,
            appliance_type=appliance_type,
            brand=brand,
            model=model,
            error_code=error_code
        )
    
    except Exception as e:
        logger.error(f"Error searching for '{query}': {e}")
        raise HTTPException(status_code=500, detail=f"Error searching: {str(e)}")
