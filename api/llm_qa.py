"""
LLM QA module for the Fix-It Buddy project.
This module implements the question answering functionality using language models.
"""

import logging
import os
from typing import List, Dict, Any, Optional, Union, Tuple
from pydantic import BaseModel, Field

from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.runnables import RunnablePassthrough
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage

from langchain_openai import ChatOpenAI
from langchain_community.llms import LlamaCpp
from langchain.chains import LLMChain
from langchain_core.documents import Document

from api.config import config, SYSTEM_PROMPT
from rag.retriever import ApplianceQuery, FixItBuddyRetriever

logger = logging.getLogger(__name__)

class TroubleshootingResponse(BaseModel):
    """Model for troubleshooting response."""
    likely_cause: str = Field(..., description="Likely cause of the issue")
    steps: List[str] = Field(..., description="Steps to resolve the issue")
    fallback: Optional[str] = Field(None, description="What to do if steps don't work")
    safety_notes: str = Field(..., description="Safety notes and precautions")
    citations: List[str] = Field(..., description="Citations for the information")
    requires_technician: bool = Field(False, description="Whether a technician is likely needed")

class QASystem:
    """QA system for appliance troubleshooting."""
    
    def __init__(self, retriever: Optional[FixItBuddyRetriever] = None):
        """
        Initialize the QA system.
        
        Args:
            retriever: Retriever to use for retrieving context
        """
        self.retriever = retriever
        self.llm = self._init_llm()
        self.prompt = self._create_prompt()
    
    def _init_llm(self):
        """
        Initialize the language model based on configuration.
        
        Returns:
            Language model
        """
        llm_provider = config.llm_provider
        
        try:
            if llm_provider == "openai":
                # Check for OpenAI API key
                if not os.getenv("OPENAI_API_KEY"):
                    logger.warning("OPENAI_API_KEY not set. Falling back to local LLM.")
                    llm_provider = "local"
                else:
                    # Use OpenAI
                    logger.info(f"Using OpenAI model: {config.llm_model}")
                    return ChatOpenAI(
                        model=config.llm_model,
                        temperature=0.2,  # Low temperature for factual responses
                        streaming=True
                    )
            
            if llm_provider == "local":
                # Use local LLM
                model_path = config.local_llm_path
                if not os.path.exists(model_path):
                    logger.error(f"Local LLM model not found at {model_path}")
                    raise FileNotFoundError(f"Model not found: {model_path}")
                
                logger.info(f"Using local LLM: {model_path}")
                return LlamaCpp(
                    model_path=model_path,
                    temperature=0.2,
                    max_tokens=1024,
                    n_ctx=2048,
                    verbose=True
                )
            
            raise ValueError(f"Unsupported LLM provider: {llm_provider}")
            
        except Exception as e:
            logger.error(f"Error initializing LLM: {e}")
            # For development, fall back to OpenAI if available
            if os.getenv("OPENAI_API_KEY"):
                logger.info("Falling back to OpenAI model")
                return ChatOpenAI(
                    model="gpt-3.5-turbo",
                    temperature=0.2
                )
            else:
                raise
    
    def _create_prompt(self) -> ChatPromptTemplate:
        """
        Create the prompt template for the QA system.
        
        Returns:
            Prompt template
        """
        template = ChatPromptTemplate.from_messages(
            [
                SystemMessage(content=SYSTEM_PROMPT),
                MessagesPlaceholder(variable_name="chat_history"),
                HumanMessage(content="""
                Issue: {query}
                Known: appliance={appliance_type} brand={brand} model={model} error_code={error_code}
                
                Context information:
                {context}
                
                Provide a helpful troubleshooting response with these sections:
                - Likely cause
                - Steps (numbered)
                - If this fails (what to do if steps don't work)
                - Safety notes
                - Citations
                
                Only suggest steps that are mentioned in the context. If this requires a professional technician, clearly state this.
                """)
            ]
        )
        
        return template
    
    def _format_context(self, documents: List[Document]) -> str:
        """
        Format retrieved documents into context string.
        
        Args:
            documents: Retrieved documents
            
        Returns:
            Formatted context string
        """
        if not documents:
            return "No relevant information found."
        
        context_parts = []
        
        for i, doc in enumerate(documents):
            # Extract metadata
            source = doc.metadata.get('source', 'Unknown source')
            section = doc.metadata.get('section_title', '')
            
            # Format context piece with citation
            context_parts.append(f"[doc-{i+1}] {section}\n{doc.page_content}\nSource: {source}\n")
        
        return "\n".join(context_parts)
    
    async def generate_answer(self, 
                             query: ApplianceQuery,
                             chat_history: Optional[List[Dict[str, str]]] = None) -> Dict[str, Any]:
        """
        Generate an answer to a query.
        
        Args:
            query: Appliance query
            chat_history: Optional chat history
            
        Returns:
            Answer to the query
        """
        if not chat_history:
            chat_history = []
            
        # Format chat history
        formatted_chat_history = []
        for message in chat_history:
            if message["role"] == "user":
                formatted_chat_history.append(HumanMessage(content=message["content"]))
            elif message["role"] == "assistant":
                formatted_chat_history.append(AIMessage(content=message["content"]))
        
        # Get context from retriever
        if self.retriever:
            documents, query_info = self.retriever.query(query)
            context = self._format_context(documents)
        else:
            context = "No retriever available."
            documents = []
        
        # Prepare inputs
        inputs = {
            "query": query.query,
            "appliance_type": query.appliance_type or "unknown",
            "brand": query.brand or "unknown",
            "model": query.model or "unknown",
            "error_code": query.error_code or "none",
            "context": context,
            "chat_history": formatted_chat_history
        }
        
        # Generate response
        try:
            logger.info(f"Generating answer for query: {query.query}")
            chain = LLMChain(llm=self.llm, prompt=self.prompt)
            response = await chain.arun(inputs)
            
            return {
                "answer": response,
                "context": [
                    {
                        "content": doc.page_content,
                        "metadata": doc.metadata
                    } for doc in documents
                ],
                "query_info": {
                    "query": query.query,
                    "appliance_type": query.appliance_type,
                    "brand": query.brand,
                    "model": query.model,
                    "error_code": query.error_code
                }
            }
            
        except Exception as e:
            logger.error(f"Error generating answer: {e}")
            return {
                "answer": "I'm sorry, I encountered an error while generating an answer.",
                "error": str(e)
            }
