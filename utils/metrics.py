"""
Metrics tracking for Fix-It Buddy project.
Implements logging for retrieval quality, answer quality, usage patterns, and safety metrics.
"""

import logging
import time
import json
import os
from datetime import datetime
from typing import Dict, Any, List, Optional
import uuid
from pathlib import Path
from collections import Counter

# Configure logging
logger = logging.getLogger(__name__)

# Ensure logs directory exists
logs_dir = Path("logs")
logs_dir.mkdir(exist_ok=True)

# Define metrics file paths
RETRIEVAL_METRICS_FILE = logs_dir / "retrieval_metrics.jsonl"
ANSWER_METRICS_FILE = logs_dir / "answer_metrics.jsonl"
USAGE_METRICS_FILE = logs_dir / "usage_metrics.jsonl"
FEEDBACK_FILE = logs_dir / "feedback.jsonl"
SAFETY_METRICS_FILE = logs_dir / "safety_metrics.jsonl"

class MetricsLogger:
    """Logger for tracking various metrics in the Fix-It Buddy system."""
    
    @staticmethod
    def log_retrieval_metrics(
        query: str,
        appliance_info: Dict[str, Any],
        retrieved_docs: List[Dict[str, Any]],
        duration_ms: float,
        reranked: bool = False
    ) -> str:
        """
        Log metrics about the retrieval process.
        
        Args:
            query: The user's original query
            appliance_info: Information about the appliance
            retrieved_docs: List of retrieved documents (with metadata)
            duration_ms: Retrieval duration in milliseconds
            reranked: Whether reranking was applied
            
        Returns:
            str: The ID of the logged metrics entry
        """
        metrics_id = str(uuid.uuid4())
        timestamp = datetime.now().isoformat()
        
        metrics = {
            "id": metrics_id,
            "timestamp": timestamp,
            "query": query,
            "appliance_info": appliance_info,
            "num_docs_retrieved": len(retrieved_docs),
            "doc_sources": [doc.get("metadata", {}).get("source") for doc in retrieved_docs[:5]],
            "duration_ms": duration_ms,
            "reranked": reranked
        }
        
        with open(RETRIEVAL_METRICS_FILE, "a") as f:
            f.write(json.dumps(metrics) + "\n")
            
        logger.info(f"Logged retrieval metrics: {metrics_id}")
        return metrics_id
    
    @staticmethod
    def log_answer_metrics(
        query: str,
        answer: str,
        retrieval_id: Optional[str],
        appliance_info: Dict[str, Any],
        num_context_docs: int,
        duration_ms: float,
        clarification_needed: bool = False
    ) -> str:
        """
        Log metrics about the answer generation process.
        
        Args:
            query: The user's original query
            answer: The generated answer
            retrieval_id: ID of the associated retrieval metrics entry
            appliance_info: Information about the appliance
            num_context_docs: Number of context documents used
            duration_ms: Answer generation duration in milliseconds
            clarification_needed: Whether clarification was requested
            
        Returns:
            str: The ID of the logged metrics entry
        """
        metrics_id = str(uuid.uuid4())
        timestamp = datetime.now().isoformat()
        
        metrics = {
            "id": metrics_id,
            "timestamp": timestamp,
            "query": query,
            "answer_length": len(answer),
            "retrieval_id": retrieval_id,
            "appliance_info": appliance_info,
            "num_context_docs": num_context_docs,
            "duration_ms": duration_ms,
            "clarification_needed": clarification_needed
        }
        
        with open(ANSWER_METRICS_FILE, "a") as f:
            f.write(json.dumps(metrics) + "\n")
            
        logger.info(f"Logged answer metrics: {metrics_id}")
        return metrics_id
    
    @staticmethod
    def log_usage(
        session_id: str,
        action_type: str,
        metadata: Dict[str, Any]
    ) -> None:
        """
        Log general usage metrics.
        
        Args:
            session_id: Unique identifier for the user session
            action_type: Type of action (query, feedback, selection, etc.)
            metadata: Additional metadata about the action
        """
        timestamp = datetime.now().isoformat()
        
        metrics = {
            "timestamp": timestamp,
            "session_id": session_id,
            "action_type": action_type,
            "metadata": metadata
        }
        
        with open(USAGE_METRICS_FILE, "a") as f:
            f.write(json.dumps(metrics) + "\n")
    
    @staticmethod
    def log_feedback(
        answer_id: str,
        rating: int,
        feedback_text: Optional[str] = None,
        helpful: Optional[bool] = None
    ) -> None:
        """
        Log user feedback about an answer.
        
        Args:
            answer_id: ID of the answer metrics entry
            rating: Rating from 1-5
            feedback_text: Optional text feedback
            helpful: Whether the answer was helpful
        """
        timestamp = datetime.now().isoformat()
        
        feedback = {
            "timestamp": timestamp,
            "answer_id": answer_id,
            "rating": rating,
            "feedback_text": feedback_text,
            "helpful": helpful
        }
        
        with open(FEEDBACK_FILE, "a") as f:
            f.write(json.dumps(feedback) + "\n")
        
        logger.info(f"Logged feedback for answer: {answer_id}")
    
    @staticmethod
    def log_safety_metrics(
        query: str, 
        risk_level: str, 
        is_escalated: bool,
        concerns: List[Dict[str, Any]],
        response: Optional[str] = None
    ) -> None:
        """Log safety metrics"""
        try:
            # Create directories if they don't exist
            os.makedirs(os.path.dirname(SAFETY_METRICS_FILE), exist_ok=True)
            
            # Prepare metrics data
            metrics = {
                'timestamp': datetime.now().isoformat(),
                'query': query,
                'risk_level': risk_level,
                'is_escalated': is_escalated,
                'concern_count': len(concerns),
                'concern_categories': [concern.get('category', 'unknown') for concern in concerns],
                'response_length': len(response) if response else 0,
                'has_response': response is not None
            }
            
            # Write to file
            with open(SAFETY_METRICS_FILE, 'a') as file:
                file.write(json.dumps(metrics) + '\n')
                
            logger.info(f"Logged safety metrics for query: {query[:50]}...")
        except Exception as e:
            logger.error(f"Error logging safety metrics: {e}")

# Timer context manager for measuring performance
class Timer:
    """Context manager for timing operations."""
    
    def __init__(self, description: str = "Operation"):
        self.description = description
        self.start_time = None
        self.end_time = None
    
    def __enter__(self):
        self.start_time = time.time()
        return self
    
    def __exit__(self, *args):
        self.end_time = time.time()
        logger.debug(f"{self.description} took {self.duration_ms:.2f}ms")
    
    @property
    def duration_ms(self) -> float:
        """Get the duration in milliseconds."""
        if self.start_time is None:
            return 0
        end = self.end_time if self.end_time is not None else time.time()
        return (end - self.start_time) * 1000

# Helper functions for analysis

def calculate_average_retrieval_time() -> float:
    """Calculate the average retrieval time from logs."""
    durations = []
    
    if not os.path.exists(RETRIEVAL_METRICS_FILE):
        return 0
    
    with open(RETRIEVAL_METRICS_FILE, "r") as f:
        for line in f:
            try:
                data = json.loads(line)
                durations.append(data.get("duration_ms", 0))
            except json.JSONDecodeError:
                continue
    
    return sum(durations) / len(durations) if durations else 0

def calculate_average_answer_time() -> float:
    """Calculate the average answer generation time from logs."""
    durations = []
    
    if not os.path.exists(ANSWER_METRICS_FILE):
        return 0
    
    with open(ANSWER_METRICS_FILE, "r") as f:
        for line in f:
            try:
                data = json.loads(line)
                durations.append(data.get("duration_ms", 0))
            except json.JSONDecodeError:
                continue
    
    return sum(durations) / len(durations) if durations else 0

def get_clarification_rate() -> float:
    """Calculate the rate at which clarification was needed."""
    total = 0
    clarifications = 0
    
    if not os.path.exists(ANSWER_METRICS_FILE):
        return 0
    
    with open(ANSWER_METRICS_FILE, "r") as f:
        for line in f:
            try:
                data = json.loads(line)
                total += 1
                clarifications += 1 if data.get("clarification_needed") else 0
            except json.JSONDecodeError:
                continue
    
    return clarifications / total if total else 0

def get_average_feedback_rating() -> float:
    """Calculate average feedback rating"""
    try:
        ratings = []
        with open(FEEDBACK_FILE, 'r') as file:
            for line in file:
                data = json.loads(line)
                if data.get('rating') is not None:
                    ratings.append(data['rating'])
        
        if not ratings:
            return 0.0
        
        return sum(ratings) / len(ratings)
    except (FileNotFoundError, json.JSONDecodeError):
        return 0.0

def get_safety_metrics_summary() -> Dict[str, Any]:
    """Get summary of safety metrics"""
    try:
        metrics = []
        with open(SAFETY_METRICS_FILE, 'r') as file:
            for line in file:
                metrics.append(json.loads(line))
        
        if not metrics:
            return {
                "total_checks": 0,
                "risk_level_distribution": {},
                "escalation_rate": 0,
                "concern_categories": {}
            }
        
        # Calculate metrics
        risk_levels = [m["risk_level"] for m in metrics]
        risk_level_counter = Counter(risk_levels)
        total_checks = len(metrics)
        
        # Escalation rate
        escalated_count = sum(1 for m in metrics if m.get("is_escalated", False))
        escalation_rate = escalated_count / total_checks if total_checks > 0 else 0
        
        # Concern categories
        all_categories = []
        for m in metrics:
            all_categories.extend(m.get("concern_categories", []))
        category_counter = Counter(all_categories)
        
        return {
            "total_checks": total_checks,
            "risk_level_distribution": dict(risk_level_counter),
            "escalation_rate": escalation_rate,
            "concern_categories": dict(category_counter)
        }
    except (FileNotFoundError, json.JSONDecodeError):
        return {
            "total_checks": 0,
            "risk_level_distribution": {},
            "escalation_rate": 0,
            "concern_categories": {}
        }

def get_metrics_summary() -> Dict[str, Any]:
    """Get a summary of all metrics."""
    retrieval_count = 0
    answer_count = 0
    feedback_count = 0
    
    if os.path.exists(RETRIEVAL_METRICS_FILE):
        with open(RETRIEVAL_METRICS_FILE, "r") as f:
            retrieval_count = sum(1 for _ in f)
    
    if os.path.exists(ANSWER_METRICS_FILE):
        with open(ANSWER_METRICS_FILE, "r") as f:
            answer_count = sum(1 for _ in f)
    
    if os.path.exists(FEEDBACK_FILE):
        with open(FEEDBACK_FILE, "r") as f:
            feedback_count = sum(1 for _ in f)
    
    return {
        "retrieval_metrics": {
            "count": retrieval_count,
            "avg_duration_ms": calculate_average_retrieval_time()
        },
        "answer_metrics": {
            "count": answer_count,
            "avg_duration_ms": calculate_average_answer_time(),
            "clarification_rate": get_clarification_rate()
        },
        "feedback_metrics": {
            "count": feedback_count,
            "avg_rating": get_average_feedback_rating()
        }
    }
