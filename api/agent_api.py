"""
Agent API endpoints for the Fix-It Buddy project.
Provides access to the LangGraph agent capabilities.
"""

import logging
from typing import Dict, Any, List, Optional, Union
from fastapi import APIRouter, HTTPException, BackgroundTasks, Query
from pydantic import BaseModel

from agent.graph import process_agent_message
from agent.safety import safety_checker, escalation_manager
from utils.metrics import log_retrieval_metrics, log_answer_metrics, log_safety_metrics

# Configure logging
logger = logging.getLogger(__name__)

# Create router
router = APIRouter(prefix="/agent", tags=["agent"])

class Message(BaseModel):
    """A message in a conversation"""
    role: str
    content: str

class AgentRequest(BaseModel):
    """Request to process through the agent"""
    message: str
    conversation_history: Optional[List[Dict[str, str]]] = None

class SafetyCheckRequest(BaseModel):
    """Request to check safety of a query"""
    query: str
    appliance_info: Optional[Dict[str, Any]] = None

class SafetyCheckResponse(BaseModel):
    """Response from safety check"""
    is_safe: bool
    risk_level: str
    concerns: List[Dict[str, Any]]
    requires_professional: bool
    safety_guidance: str
    escalation_reason: Optional[str] = None

class ResponseSafetyCheckRequest(BaseModel):
    """Request to check safety of a response"""
    query: str
    response: str
    appliance_info: Optional[Dict[str, Any]] = None

class ResponseSafetyCheckResponse(BaseModel):
    """Response from response safety check"""
    is_safe: bool
    addresses_concerns: bool
    includes_warnings: bool
    recommends_professional: bool
    dangerous_advice: Dict[str, Any]
    suggested_improvements: List[str]

class AgentResponse(BaseModel):
    """Response from the agent"""
    response: str
    needs_clarification: bool
    safety_assessment: Optional[Dict[str, Any]] = None
    is_escalated: bool = False

# Router for agent endpoints
router = APIRouter(prefix="/agent", tags=["agent"])

@router.post("/process", response_model=AgentResponse)
async def process_message(request: AgentRequest, background_tasks: BackgroundTasks):
    """Process a message through the agent"""
    try:
        # Process the message through the agent graph
        result = await process_agent_message(request.query, request.chat_history)
        
        # Log metrics in the background
        if result.get("retrieved_docs"):
            background_tasks.add_task(
                log_retrieval_metrics,
                query=request.query,
                appliance_info=result.get("appliance_info", {}),
                docs=result.get("retrieved_docs", []),
                duration=result.get("retrieval_duration", 0)
            )
        
        background_tasks.add_task(
            log_answer_metrics,
            answer=result.get("final_answer", ""),
            retrieved_docs=result.get("retrieved_docs", []),
            clarification_needed=result.get("clarification_needed", False)
        )
        
        # Log safety metrics if safety assessment exists
        if result.get("safety_assessment"):
            background_tasks.add_task(
                log_safety_metrics,
                query=request.query,
                risk_level=result.get("safety_assessment", {}).get("risk_level", "low"),
                is_escalated=result.get("should_escalate", False),
                concerns=result.get("safety_assessment", {}).get("concerns", []),
                response=result.get("final_answer", "")
            )
        
        return AgentResponse(
            response=result.get("final_answer", ""),
            needs_clarification=result.get("clarification_needed", False),
            safety_assessment=result.get("safety_assessment"),
            is_escalated=result.get("should_escalate", False)
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing message: {str(e)}")

@router.post("/safety/check", response_model=SafetyCheckResponse)
async def check_query_safety(request: SafetyCheckRequest, background_tasks: BackgroundTasks):
    """Check the safety of a user query"""
    try:
        # Check safety of the query
        assessment = safety_checker.check_query(
            request.query, 
            request.appliance_info or {}
        )
        
        # Check if this should be escalated
        should_escalate, reason = safety_checker.should_escalate(
            request.query, 
            request.appliance_info or {}
        )
        
        # Log safety metrics in the background
        background_tasks.add_task(
            log_safety_metrics,
            query=request.query,
            risk_level=assessment.get("risk_level", "low"),
            is_escalated=should_escalate,
            concerns=assessment.get("concerns", []),
            response=None
        )
        
        return SafetyCheckResponse(
            is_safe=assessment.get("risk_level") in ["low", "medium"],
            risk_level=assessment.get("risk_level", "low"),
            concerns=assessment.get("concerns", []),
            requires_professional=assessment.get("requires_professional", False),
            safety_guidance=assessment.get("safety_guidance", ""),
            escalation_reason=reason if should_escalate else None
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error checking safety: {str(e)}")

@router.post("/safety/check-response", response_model=ResponseSafetyCheckResponse)
async def check_response_safety(request: ResponseSafetyCheckRequest):
    """Check the safety of an agent response"""
    try:
        # Check safety of the query first
        query_assessment = safety_checker.check_query(
            request.query, 
            request.appliance_info or {}
        )
        
        # Then check the response
        response_assessment = safety_checker.check_response(request.response, query_assessment)
        
        return ResponseSafetyCheckResponse(
            is_safe=response_assessment.get("is_safe", True),
            addresses_concerns=response_assessment.get("addresses_concerns", True),
            includes_warnings=response_assessment.get("includes_warnings", True),
            recommends_professional=response_assessment.get("recommends_professional", True),
            dangerous_advice=response_assessment.get("dangerous_advice", {"has_dangerous_advice": False}),
            suggested_improvements=response_assessment.get("suggested_improvements", [])
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error checking response safety: {str(e)}")

@router.get("/safety/guidance")
async def get_safety_guidance(
    query: str = Query(..., description="The user query to get safety guidance for"),
    appliance_type: str = Query(None, description="The type of appliance")
):
    """Get safety guidance for a particular query and appliance"""
    appliance_info = {"type": appliance_type} if appliance_type else {}
    
    try:
        # Get safety assessment
        assessment = safety_checker.check_query(query, appliance_info)
        
        # Generate guidance
        safety_guidance = assessment.get("safety_guidance", "Standard safety precautions apply.")
        risk_level = assessment.get("risk_level", "low")
        
        # Get prefix and suffix
        prefix = safety_checker.get_safety_prefix(assessment)
        suffix = safety_checker.get_safety_suffix(assessment)
        
        return {
            "safety_guidance": safety_guidance,
            "risk_level": risk_level,
            "safety_prefix": prefix,
            "safety_suffix": suffix,
            "requires_professional": assessment.get("requires_professional", False)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting safety guidance: {str(e)}")

@router.get("/safety/escalation-message")
async def get_escalation_message(
    reason: str = Query(..., description="Reason for escalation"),
    query: str = Query(None, description="The user query"),
    appliance_type: str = Query(None, description="The type of appliance")
):
    """Get an escalation message for a particular reason and appliance"""
    appliance_info = {"type": appliance_type} if appliance_type else {}
    
    try:
        # If query is provided, get the assessment first
        if query:
            assessment = safety_checker.check_query(query, appliance_info)
        else:
            assessment = {"risk_level": "high", "appliance_info": appliance_info}
        
        # Generate escalation message
        escalation_message = escalation_manager.get_escalation_message(reason, assessment)
        
        return {"escalation_message": escalation_message}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting escalation message: {str(e)}")

@router.get("/health")
async def health_check() -> Dict[str, Any]:
    """Health check for agent API."""
    return {
        "status": "ok",
        "agent_type": "LangGraph-based troubleshooting agent",
        "capabilities": [
            "Appliance information extraction",
            "Clarification questions",
            "Context retrieval",
            "Safety assessment",
            "Guided troubleshooting"
        ]
    }
