"""
Classifier service for integration with the Fix-It Buddy agent.
Provides API access to the intent classifier.
"""

import logging
import os
from typing import Dict, Any, List, Optional

from classifier.model import IntentClassificationModel

# Configure logging
logger = logging.getLogger(__name__)

class ClassifierService:
    """Service wrapper for the intent classifier model."""
    
    _instance = None
    
    @classmethod
    def get_instance(cls) -> 'ClassifierService':
        """Get or create the singleton classifier service instance."""
        if cls._instance is None:
            cls._instance = ClassifierService()
        return cls._instance
    
    def __init__(self):
        """Initialize the classifier service."""
        self.model = None
        self.model_loaded = False
    
    def initialize(self, model_dir: str = "models/classifier") -> None:
        """
        Initialize and load the classifier model.
        
        Args:
            model_dir: Directory where the model is saved
        """
        try:
            self.model = IntentClassificationModel(model_dir=model_dir)
            self.model.load()
            self.model_loaded = True
            logger.info("Classifier model loaded successfully")
        except FileNotFoundError:
            logger.warning(
                "Classifier model not found. Using fallback classification. "
                "Run the classifier training script to train a model."
            )
            self.model_loaded = False
        except Exception as e:
            logger.error(f"Error loading classifier model: {e}")
            self.model_loaded = False
    
    def classify(self, text: str) -> Dict[str, float]:
        """
        Classify the intent of a text query.
        
        Args:
            text: The query text to classify
            
        Returns:
            Dictionary mapping intent labels to confidence scores
        """
        if not self.model_loaded:
            return self._fallback_classify(text)
        
        try:
            return self.model.predict(text)
        except Exception as e:
            logger.error(f"Error classifying text: {e}")
            return self._fallback_classify(text)
    
    def classify_batch(self, texts: List[str]) -> List[Dict[str, float]]:
        """
        Classify the intent for a batch of text queries.
        
        Args:
            texts: List of query texts to classify
            
        Returns:
            List of dictionaries mapping intent labels to confidence scores
        """
        if not self.model_loaded:
            return [self._fallback_classify(text) for text in texts]
        
        try:
            return self.model.predict_batch(texts)
        except Exception as e:
            logger.error(f"Error batch classifying texts: {e}")
            return [self._fallback_classify(text) for text in texts]
    
    def get_top_intent(self, text: str) -> str:
        """
        Get the top predicted intent for a text query.
        
        Args:
            text: The query text to classify
            
        Returns:
            The most likely intent label
        """
        predictions = self.classify(text)
        return max(predictions.items(), key=lambda x: x[1])[0]
    
    def _fallback_classify(self, text: str) -> Dict[str, float]:
        """
        Fallback classification when model is not available.
        Uses simple keyword matching for basic intents.
        
        Args:
            text: The query text to classify
            
        Returns:
            Dictionary mapping intent labels to confidence scores
        """
        text = text.lower()
        
        # Define keywords for each intent
        intent_keywords = {
            "troubleshooting": ["not working", "broken", "fix", "issue", "problem", "help", "doesn't work", "stopped", "error"],
            "information": ["what is", "how does", "explain", "information", "tell me about"],
            "clarification": ["what do you mean", "confused", "didn't understand", "clarify", "explain"],
            "part_identification": ["part", "component", "where is", "which part", "identify"],
            "error_code": ["error code", "error message", "code", "e1", "e2", "f1", "c1"],
            "maintenance": ["clean", "maintain", "maintenance", "service", "filter", "regular"],
            "safety": ["safe", "danger", "warning", "hazard", "precaution", "risk", "hurt"],
            "comparison": ["better", "compare", "difference", "vs", "versus", "or", "which one"],
            "irrelevant": []  # Default category if nothing else matches
        }
        
        # Count keyword matches
        scores = {intent: 0.0 for intent in intent_keywords}
        for intent, keywords in intent_keywords.items():
            for keyword in keywords:
                if keyword in text:
                    scores[intent] += 0.2  # Increase score for each keyword match
        
        # Normalize scores
        total = sum(scores.values())
        if total > 0:
            scores = {k: v/total for k, v in scores.items()}
        
        # If no matches, assign to irrelevant
        if total == 0:
            scores["irrelevant"] = 1.0
        
        return scores


# Initialize service on module import
classifier_service = ClassifierService.get_instance()

def initialize_classifier():
    """Initialize the classifier service."""
    classifier_service.initialize()
