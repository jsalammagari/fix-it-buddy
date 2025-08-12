import os
from typing import Dict, Any, Optional
from pydantic import BaseModel
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

class ModelConfig(BaseModel):
    """Configuration for machine learning models."""
    # LLM Config
    llm_provider: str = os.getenv("LLM_PROVIDER", "local")  # "openai" or "local"
    llm_model: str = os.getenv("LLM_MODEL", "mistral-7b-instruct")  # or "llama-3-8b" or "gpt-3.5-turbo"
    local_llm_path: Optional[str] = os.getenv("LOCAL_LLM_PATH", "models/llm_model.gguf")
    
    # Embedding Model
    embedding_model: str = os.getenv("EMBEDDING_MODEL", "BAAI/bge-small-en-v1.5")
    embedding_dim: int = 384  # BGE small dimension
    
    # Reranker Model
    reranker_model: str = os.getenv("RERANKER_MODEL", "cross-encoder/ms-marco-MiniLM-L-6-v2")
    
    # Classifier Model
    classifier_model: str = os.getenv("CLASSIFIER_MODEL", "distilbert-base-uncased")
    
    # RAG Config
    chunk_size: int = 500
    chunk_overlap: int = 100
    top_k_retrieval: int = 5
    
    # ChromaDB Config
    chroma_host: str = os.getenv("CHROMA_HOST", "localhost")
    chroma_port: int = int(os.getenv("CHROMA_PORT", 8001))
    
    @property
    def chroma_url(self) -> str:
        """Get the ChromaDB URL."""
        return f"http://{self.chroma_host}:{self.chroma_port}"
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert config to dictionary."""
        return self.model_dump()

# Create default configuration
config = ModelConfig()

# Collection names for ChromaDB
COLLECTIONS = {
    "manuals": "appliance_manuals",
    "error_codes": "error_codes",
    "troubleshooting": "troubleshooting_steps",
}

# Appliance types
APPLIANCE_TYPES = ["washer", "microwave"]  # Focus MVP on these two

# Default system prompt template for the assistant
SYSTEM_PROMPT = """
You are a cautious appliance troubleshooting assistant. Use only the provided context.
If missing model or error code, ask concise clarifying questions.
Always include safety notes. If steps involve electricity, recommend unplugging and consider escalation.
"""
