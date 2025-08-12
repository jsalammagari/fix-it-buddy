"""
Fix-It Buddy Agent Graph
Defines the LangGraph flow for the troubleshooting assistant
"""

import os
import logging
from typing import Dict, List, Any, Optional, Annotated, TypedDict, Sequence, Union
from enum import Enum

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from langchain_core.prompts import ChatPromptTemplate
from langchain.schema import Document
import langchain_core.output_parsers as lc_output_parsers
from langchain_openai import ChatOpenAI
from langgraph.graph import StateGraph, END

from api.config import config
from rag.retriever import FixItBuddyRetriever, ApplianceQuery
from rag.vector_store import VectorStore
from agent.safety import safety_checker, escalation_manager
from classifier.service import classifier_service

# Configure logging
logger = logging.getLogger(__name__)

# Define node states for the agent graph
class AgentState(TypedDict):
    """State of the agent graph"""
    messages: Annotated[Sequence[Dict[str, Any]], lc_output_parsers.messages_to_dict]
    query: Optional[Dict[str, Any]]
    appliance_info: Optional[Dict[str, Any]]
    retrieved_docs: Optional[List[Document]]
    clarification_needed: bool
    final_answer: Optional[str]
    errors: Optional[List[str]]
    safety_assessment: Optional[Dict[str, Any]]
    should_escalate: bool
    escalation_reason: Optional[str]
    intent_classification: Optional[Dict[str, float]]

class AgentStepType(str, Enum):
    """Types of steps the agent can take"""
    CLARIFY = "clarify"
    RETRIEVE = "retrieve"
    ANALYZE = "analyze"
    SAFETY_CHECK = "safety_check"
    ANSWER = "answer"
    ERROR = "error"
    ESCALATE = "escalate"
    CLASSIFY = "classify"

# Initialize components
vector_store = VectorStore(embedding_model=config.embedding_model)
retriever = FixItBuddyRetriever(vector_store=vector_store, top_k=config.top_k_retrieval)

# LLM configuration
llm = ChatOpenAI(
    model=config.llm_model,
    temperature=config.temperature,
    api_key=os.getenv("OPENAI_API_KEY"),
    streaming=True
)

# System prompts
ROUTING_PROMPT = """You are the routing coordinator for Fix-It Buddy, an appliance troubleshooting assistant.
Based on the current conversation, determine the next step needed:

1. CLARIFY - If the user's query is vague, missing critical information about the appliance (type, brand, model, error code, symptoms).
2. RETRIEVE - If we have enough info to search for relevant documents.
3. ANALYZE - If we need to analyze already retrieved documents to diagnose the problem.
4. SAFETY_CHECK - If the solution might involve safety risks that need warnings.
5. ANSWER - If we're ready to provide the final troubleshooting answer.
6. ERROR - If something unexpected happened or we need to gracefully handle an error.

ONLY respond with one of these exact options: CLARIFY, RETRIEVE, ANALYZE, SAFETY_CHECK, ANSWER, or ERROR.

Current conversation:
{messages}

Current appliance info: {appliance_info}
Retrieved documents available: {has_retrieved_docs}
"""

CLARIFICATION_PROMPT = """You are Fix-It Buddy, an expert appliance troubleshooting assistant specialized in washing machines and microwaves.

The user has submitted a question but it's missing some important information. Ask for relevant missing details that would help troubleshoot the issue effectively.

Information to collect if not already provided:
- Appliance type (washing machine, microwave, etc.)
- Brand name
- Model number (if available)
- Error code (if any)
- Symptoms (what exactly is happening)
- When the problem started
- Any unusual sounds, smells, or behavior

Be conversational and empathetic. Ask only 1-3 specific questions at a time. Do not overwhelm the user.
If safety might be a concern, always prioritize asking about that first.

Current conversation:
{messages}

Current appliance info: {appliance_info}
"""

ANALYSIS_PROMPT = """You are Fix-It Buddy, an expert appliance troubleshooting assistant.

Analyze the user's query and the retrieved documents to identify the most likely cause of the appliance issue and the best troubleshooting steps.

Retrieved documents:
{retrieved_docs}

When analyzing, consider:
1. How closely the symptoms match known issues
2. Common failure points for this appliance type and model
3. Difficulty level of different repair options
4. Safety considerations

Format your analysis as:
LIKELY CAUSE: [brief description of the most probable cause]
CONFIDENCE: [high/medium/low]
TROUBLESHOOTING STEPS: [numbered list of steps]
SAFETY CONCERNS: [any safety warnings]
USER SKILL REQUIRED: [beginner/intermediate/professional]

Current conversation:
{messages}

Current appliance info: {appliance_info}
"""

SAFETY_PROMPT = """You are Fix-It Buddy, a safety-focused appliance troubleshooting assistant.

Review the proposed troubleshooting steps and evaluate if they contain any potential safety risks.
Electrical appliances can be dangerous when mishandled.

Proposed solution:
{proposed_solution}

Always flag these risks:
- Electric shock hazards
- Fire hazards
- Water damage risks
- Chemical exposure
- Physical injury risks
- Steps that should only be performed by certified technicians

If you identify safety risks, add appropriate warnings and precautions.
If a step should only be done by professionals, clearly state this.

Format your response as:
SAFETY_ASSESSMENT: [SAFE or UNSAFE]
WARNINGS: [List any safety warnings]
MODIFIED_STEPS: [The original steps with added safety precautions]
"""

ANSWER_PROMPT = """You are Fix-It Buddy, an expert appliance troubleshooting assistant specialized in washing machines and microwaves.

Provide a helpful, accurate, and safety-conscious answer to the user's troubleshooting query.
Base your response entirely on the retrieved information and analysis.

Retrieved documents:
{retrieved_docs}

Analysis:
{analysis}

Safety assessment:
{safety_assessment}

Format your answer to include:
1. A brief explanation of the likely cause
2. Clear, step-by-step troubleshooting instructions
3. Any necessary safety warnings (highlighted prominently)
4. When to call a professional
5. Expected outcome after following the steps

Use a friendly, confident tone. Break down complex concepts into simple terms.
Include specific part names when relevant. Cite sources from the retrieved documents when appropriate.

Current conversation:
{messages}

Current appliance info: {appliance_info}
"""

# Define the agent nodes
def route_next_step(state: AgentState) -> AgentStepType:
    """Determine the next step in the agent workflow"""
    messages = state["messages"]
    appliance_info = state.get("appliance_info", {})
    has_retrieved_docs = state.get("retrieved_docs") is not None
    should_escalate = state.get("should_escalate", False)
    
    # If safety check determined this needs escalation, route to escalation
    if should_escalate:
        return AgentStepType.ESCALATE

    # Create the routing prompt
    prompt = ChatPromptTemplate.from_messages([
        ("system", ROUTING_PROMPT),
    ])
    
    # Format the prompt with current state
    chain = prompt | llm
    response = chain.invoke({
        "messages": messages,
        "appliance_info": appliance_info if appliance_info else "No appliance information available",
        "has_retrieved_docs": "Yes" if has_retrieved_docs else "No"
    })
    
    # Parse the response to get the next step
    step_text = response.content.strip().upper()
    
    try:
        next_step = AgentStepType(step_text)
        logger.info(f"Next step: {next_step}")
        return next_step
    except ValueError:
        logger.error(f"Invalid step received from LLM: {step_text}")
        return AgentStepType.ERROR

def clarify(state: AgentState) -> AgentState:
    """Ask clarifying questions to get more information"""
    messages = state["messages"]
    appliance_info = state.get("appliance_info", {})
    
    # Create the clarification prompt
    prompt = ChatPromptTemplate.from_messages([
        ("system", CLARIFICATION_PROMPT),
    ])
    
    # Format the prompt with current state
    chain = prompt | llm
    response = chain.invoke({
        "messages": messages,
        "appliance_info": appliance_info if appliance_info else "No appliance information available"
    })
    
    # Update the state with the clarification question
    new_messages = list(messages)
    new_messages.append({"role": "assistant", "content": response.content})
    
    return {
        **state,
        "messages": new_messages,
        "clarification_needed": True
    }

def retrieve(state: AgentState) -> AgentState:
    """Retrieve relevant documents based on the query"""
    messages = state["messages"]
    appliance_info = state.get("appliance_info", {})
    
    # Extract the latest query
    latest_user_message = None
    for message in reversed(messages):
        if message["role"] == "user":
            latest_user_message = message["content"]
            break
    
    if not latest_user_message:
        return {
            **state,
            "errors": (state.get("errors") or []) + ["No user message found to retrieve documents"]
        }
    
    # Create query object
    query = ApplianceQuery(
        query=latest_user_message,
        appliance_type=appliance_info.get("type"),
        brand=appliance_info.get("brand"),
        model=appliance_info.get("model"),
        error_code=appliance_info.get("error_code")
    )
    
    try:
        # Retrieve documents
        retrieved_docs = retriever.get_relevant_documents(query)
        
        return {
            **state,
            "retrieved_docs": retrieved_docs,
            "query": {"text": latest_user_message}
        }
    except Exception as e:
        logger.error(f"Error retrieving documents: {e}")
        return {
            **state,
            "errors": (state.get("errors") or []) + [f"Error retrieving documents: {str(e)}"]
        }

def analyze(state: AgentState) -> AgentState:
    """Analyze the retrieved documents to diagnose the problem"""
    messages = state["messages"]
    appliance_info = state.get("appliance_info", {})
    retrieved_docs = state.get("retrieved_docs", [])
    
    if not retrieved_docs:
        return {
            **state,
            "errors": (state.get("errors") or []) + ["No documents retrieved for analysis"]
        }
    
    # Format the retrieved documents for the prompt
    docs_text = "\n\n".join([
        f"Document {i+1}:\nSource: {doc.metadata.get('source', 'Unknown')}\n{doc.page_content}"
        for i, doc in enumerate(retrieved_docs[:5])  # Limit to top 5 documents
    ])
    
    # Create the analysis prompt
    prompt = ChatPromptTemplate.from_messages([
        ("system", ANALYSIS_PROMPT),
    ])
    
    # Format the prompt with current state
    chain = prompt | llm
    response = chain.invoke({
        "messages": messages,
        "appliance_info": appliance_info if appliance_info else "No appliance information available",
        "retrieved_docs": docs_text
    })
    
    # Update the state with the analysis
    return {
        **state,
        "analysis": response.content
    }

def safety_check(state: AgentState) -> AgentState:
    """Check if the proposed solution has safety concerns"""
    analysis = state.get("analysis", "")
    
    if not analysis:
        return {
            **state,
            "errors": (state.get("errors") or []) + ["No analysis available for safety check"]
        }
    
    # Create the safety prompt
    prompt = ChatPromptTemplate.from_messages([
        ("system", SAFETY_PROMPT),
    ])
    
    # Format the prompt with current state
    chain = prompt | llm
    response = chain.invoke({
        "proposed_solution": analysis
    })
    
    # Update the state with the safety assessment
    return {
        **state,
        "safety_assessment": response.content
    }

def generate_answer(state: AgentState) -> AgentState:
    """Generate the final answer to the user's query"""
    messages = state["messages"]
    appliance_info = state.get("appliance_info", {})
    retrieved_docs = state.get("retrieved_docs", [])
    analysis = state.get("analysis", "No detailed analysis available")
    safety_assessment = state.get("safety_assessment", {})
    
    # Format the retrieved documents for the prompt
    docs_text = "\n\n".join([
        f"Document {i+1}:\nSource: {doc.metadata.get('source', 'Unknown')}\n{doc.page_content}"
        for i, doc in enumerate(retrieved_docs[:5])  # Limit to top 5 documents
    ]) if retrieved_docs else "No documents retrieved"
    
    # Create the answer prompt
    prompt = ChatPromptTemplate.from_messages([
        ("system", ANSWER_PROMPT),
    ])
    
    # Add safety prefix and suffix based on safety assessment if available
    safety_prefix = ""
    safety_suffix = ""
    
    if safety_assessment:
        safety_prefix = safety_checker.get_safety_prefix(safety_assessment)
        safety_suffix = safety_checker.get_safety_suffix(safety_assessment)
    
    # Format the prompt with current state
    chain = prompt | llm
    response = chain.invoke({
        "messages": messages,
        "appliance_info": appliance_info if appliance_info else "No appliance information available",
        "retrieved_docs": docs_text,
        "analysis": analysis,
        "safety_assessment": str(safety_assessment) if safety_assessment else "No safety assessment available"
    })
    
    # Add safety prefix/suffix to response
    full_response = f"{safety_prefix}{response.content}{safety_suffix}"
    
    # Check response for safety concerns
    if safety_assessment:
        response_safety = safety_checker.check_response(full_response, safety_assessment)
        
        # If the response is unsafe, adjust it
        if not response_safety.get("is_safe", True):
            improvements = response_safety.get("suggested_improvements", [])
            logger.warning(f"Unsafe response detected. Improvements needed: {improvements}")
            
            # Add improvements to the prompt and regenerate
            improvement_text = "\n".join(improvements)
            safety_prompt = ChatPromptTemplate.from_messages([
                ("system", f"""Your previous response had safety issues. Please revise it with these improvements:
                {improvement_text}
                
                Original response:
                {full_response}
                
                Provide a complete revised response that incorporates all safety improvements."""),
            ])
            
            safety_chain = safety_prompt | llm
            improved_response = safety_chain.invoke({})
            full_response = improved_response.content
    
    # Update the state with the final answer
    new_messages = list(messages)
    new_messages.append({"role": "assistant", "content": full_response})
    
    return {
        **state,
        "messages": new_messages,
        "final_answer": full_response
    }

def handle_error(state: AgentState) -> AgentState:
    """Handle any errors gracefully"""
    messages = state["messages"]
    errors = state.get("errors", [])
    
    error_message = "I apologize, but I've encountered an issue while processing your request. " + \
                   "Let's try a different approach to help solve your appliance problem."
    
    if errors:
        logger.error(f"Errors in agent flow: {errors}")
    
    # Update the state with the error message
    new_messages = list(messages)
    new_messages.append({"role": "assistant", "content": error_message})
    
    return {
        **state,
        "messages": new_messages,
        "final_answer": error_message
    }

# Extract appliance information from user messages
def classify_intent(state: AgentState) -> AgentState:
    """Classify the intent of the user query"""
    messages = state["messages"]
    
    # Extract the latest user query
    latest_user_message = None
    for message in reversed(messages):
        if message["role"] == "user":
            latest_user_message = message["content"]
            break
    
    if not latest_user_message:
        return state
    
    # Classify the intent
    intent_classification = classifier_service.classify(latest_user_message)
    
    return {
        **state,
        "intent_classification": intent_classification
    }

def check_safety(state: AgentState) -> AgentState:
    """Check safety concerns and determine if escalation is needed"""
    messages = state["messages"]
    appliance_info = state.get("appliance_info", {})
    
    # Extract the latest user query
    latest_user_message = None
    for message in reversed(messages):
        if message["role"] == "user":
            latest_user_message = message["content"]
            break
    
    if not latest_user_message:
        return {
            **state,
            "safety_assessment": None,
            "should_escalate": False,
            "escalation_reason": None
        }
    
    # Check if this should be escalated
    should_escalate, reason, assessment = escalation_manager.should_escalate(
        latest_user_message, appliance_info
    )
    
    return {
        **state,
        "safety_assessment": assessment,
        "should_escalate": should_escalate,
        "escalation_reason": reason if should_escalate else None
    }

def escalate(state: AgentState) -> AgentState:
    """Handle escalation to professional service"""
    safety_assessment = state.get("safety_assessment", {})
    escalation_reason = state.get("escalation_reason", "Safety concern")
    messages = state["messages"]
    
    # Generate escalation message
    escalation_message = escalation_manager.get_escalation_message(
        escalation_reason, safety_assessment
    )
    
    # Update messages with escalation
    new_messages = list(messages)
    new_messages.append({"role": "assistant", "content": escalation_message})
    
    return {
        **state,
        "messages": new_messages,
        "final_answer": escalation_message
    }

def extract_appliance_info(state: AgentState) -> AgentState:
    """Extract appliance information from the conversation history"""
    messages = state["messages"]
    current_info = state.get("appliance_info", {})
    
    # Combine all user messages for analysis
    user_text = " ".join([
        message["content"] for message in messages 
        if message["role"] == "user"
    ])
    
    # Create a prompt to extract appliance information
    extract_prompt = """
    Extract appliance information from the following text. 
    Only extract what is explicitly mentioned. Do not make assumptions.
    
    Text: {text}
    
    Format your response as a JSON object with these fields (leave empty if not mentioned):
    {{
        "type": "The appliance type (washer, microwave, etc.)",
        "brand": "The brand name (Samsung, LG, Whirlpool, etc.)",
        "model": "The model number or name",
        "error_code": "Any error code mentioned"
    }}
    """
    
    prompt = ChatPromptTemplate.from_template(extract_prompt)
    chain = prompt | llm | lc_output_parsers.JsonOutputParser()
    
    try:
        # Extract information
        info = chain.invoke({"text": user_text})
        
        # Merge with existing info, giving priority to new information
        updated_info = {**current_info}
        for key, value in info.items():
            if value and value != f"The {key} (leave empty if not mentioned)":
                updated_info[key] = value
        
        return {
            **state,
            "appliance_info": updated_info
        }
    except Exception as e:
        logger.error(f"Error extracting appliance info: {e}")
        return state  # Return original state if extraction fails

# Define the main agent builder
def build_fix_it_buddy_agent():
    """Build the Fix-It Buddy agent graph"""
    # Initialize the graph
    workflow = StateGraph(AgentState)
    
    # Define the nodes
    workflow.add_node("route", route_next_step)
    workflow.add_node("clarify", clarify)
    workflow.add_node("retrieve", retrieve)
    workflow.add_node("analyze", analyze)
    workflow.add_node("safety_check", safety_check)
    workflow.add_node("answer", generate_answer)
    workflow.add_node("error", handle_error)
    workflow.add_node("extract_info", extract_appliance_info)
    workflow.add_node("check_safety", check_safety)
    workflow.add_node("escalate", escalate)
    workflow.add_node("classify", classify_intent)
    
    # Define the edges
    # Always start by extracting information
    workflow.set_entry_point("extract_info")
    
    # From extract_info, go to classify intent
    workflow.add_edge("extract_info", "classify")
    
    # From classify, go to safety check
    workflow.add_edge("classify", "check_safety")
    
    # From safety check, go to route
    workflow.add_edge("check_safety", "route")
    
    # From route, go to the appropriate node based on the returned step
    workflow.add_conditional_edges(
        "route",
        lambda x: x,
        {
            AgentStepType.CLARIFY: "clarify",
            AgentStepType.RETRIEVE: "retrieve",
            AgentStepType.ANALYZE: "analyze",
            AgentStepType.SAFETY_CHECK: "safety_check",
            AgentStepType.ANSWER: "answer",
            AgentStepType.ERROR: "error",
            AgentStepType.ESCALATE: "escalate",
        }
    )
    
    # After clarify, end the graph to get user response
    workflow.add_edge("clarify", END)
    
    # After retrieve, go to analyze
    workflow.add_edge("retrieve", "analyze")
    
    # After analyze, go to safety_check
    workflow.add_edge("analyze", "safety_check")
    
    # After safety_check, go to answer
    workflow.add_edge("safety_check", "answer")
    
    # After answer, error, or escalate, end the graph
    workflow.add_edge("answer", END)
    workflow.add_edge("error", END)
    workflow.add_edge("escalate", END)
    
    # Compile the graph
    return workflow.compile()

# Create a convenient function for handling new messages
async def process_message(graph, messages):
    """Process a new message through the agent graph"""
    # Initialize state with the messages
    state = {"messages": messages, "clarification_needed": False}
    
    # Process through the graph
    result = await graph.ainvoke(state)
    
    return result
