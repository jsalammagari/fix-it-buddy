"""
Chat API endpoints for the Fix-It Buddy project.
"""

import logging
from typing import Dict, Any, List, Optional
from fastapi import APIRouter, HTTPException, BackgroundTasks
from pydantic import BaseModel, Field

from rag.retriever import ApplianceQuery, FixItBuddyRetriever
from rag.vector_store import VectorStore
from api.llm_qa import QASystem
from api.config import config

# Configure logging
logger = logging.getLogger(__name__)

# Create router
router = APIRouter(prefix="/chat", tags=["chat"])

class Message(BaseModel):
    """Model for chat message."""
    role: str = Field(..., description="Role of the message sender (user or assistant)")
    content: str = Field(..., description="Content of the message")

class ChatRequest(BaseModel):
    """Model for chat request."""
    query: str = Field(..., description="User query text")
    appliance_type: Optional[str] = Field(None, description="Type of appliance")
    brand: Optional[str] = Field(None, description="Brand of appliance")
    model: Optional[str] = Field(None, description="Model number of appliance")
    error_code: Optional[str] = Field(None, description="Error code reported by appliance")
    chat_history: Optional[List[Message]] = Field(None, description="Chat history")

class ChatResponse(BaseModel):
    """Model for chat response."""
    answer: str = Field(..., description="Assistant's answer")
    context: Optional[List[Dict[str, Any]]] = Field(None, description="Retrieved context")
    query_info: Dict[str, Any] = Field(..., description="Query information")

# Initialize components
vector_store = VectorStore(embedding_model=config.embedding_model)
retriever = FixItBuddyRetriever(vector_store=vector_store, top_k=config.top_k_retrieval)
qa_system = QASystem(retriever=retriever)

@router.post("/ask", response_model=ChatResponse)
async def ask(chat_request: ChatRequest) -> ChatResponse:
    """
    Ask a question to the troubleshooting assistant.
    """
    try:
        # Create appliance query
        appliance_query = ApplianceQuery(
            query=chat_request.query,
            appliance_type=chat_request.appliance_type,
            brand=chat_request.brand,
            model=chat_request.model,
            error_code=chat_request.error_code
        )
        
        # Format chat history
        chat_history = None
        if chat_request.chat_history:
            chat_history = [
                {
                    "role": msg.role,
                    "content": msg.content
                }
                for msg in chat_request.chat_history
            ]
        
        # Generate answer
        response = await qa_system.generate_answer(
            query=appliance_query,
            chat_history=chat_history
        )
        
        return ChatResponse(**response)
    
    except Exception as e:
        logger.error(f"Error processing chat request: {e}")
        raise HTTPException(status_code=500, detail=f"Error processing request: {str(e)}")

@router.get("/health")
async def health_check() -> Dict[str, Any]:
    """Health check for chat API."""
    return {
        "status": "ok",
        "model_info": {
            "llm_provider": config.llm_provider,
            "llm_model": config.llm_model,
            "embedding_model": config.embedding_model
        }
    }
