"""
Intent classification model for Fix-It Buddy.
Implements a transformer-based classifier to categorize user queries by intent.
"""

import os
import logging
import json
import pickle
from pathlib import Path
from typing import Dict, List, Any, Optional, Union, Tuple

import numpy as np
import pandas as pd
from sklearn.metrics import classification_report, accuracy_score, f1_score
from sklearn.model_selection import train_test_split
import torch
from torch.utils.data import Dataset, DataLoader
from transformers import (
    AutoTokenizer, 
    AutoModelForSequenceClassification, 
    TrainingArguments, 
    Trainer,
    EarlyStoppingCallback
)
from datasets import Dataset as HFDataset

from classifier.dataset import INTENT_CATEGORIES, DatasetManager

# Configure logging
logger = logging.getLogger(__name__)

class IntentClassificationModel:
    """Transformer-based model for classifying user query intents."""
    
    def __init__(
        self, 
        model_name: str = "distilbert-base-uncased",
        model_dir: str = "models/classifier",
        device: Optional[str] = None
    ):
        """
        Initialize the intent classifier model.
        
        Args:
            model_name: Base pretrained model to use
            model_dir: Directory to save/load model
            device: Device to use (cuda, cpu, etc.)
        """
        self.model_name = model_name
        self.model_dir = Path(model_dir)
        self.model_dir.mkdir(parents=True, exist_ok=True)
        
        # Determine device
        if device:
            self.device = device
        else:
            self.device = "cuda" if torch.cuda.is_available() else "cpu"
        
        # Set up label mapping
        self.id2label = {i: label for i, label in enumerate(INTENT_CATEGORIES)}
        self.label2id = {label: i for i, label in enumerate(INTENT_CATEGORIES)}
        
        # Initialize tokenizer and model (will be loaded or trained later)
        self.tokenizer = None
        self.model = None
        
    def train(
        self,
        train_csv: Union[str, Path],
        val_csv: Optional[Union[str, Path]] = None,
        epochs: int = 5,
        batch_size: int = 16,
        learning_rate: float = 5e-5
    ) -> Dict[str, Any]:
        """
        Train the intent classifier on the provided dataset.
        
        Args:
            train_csv: Path to training data CSV
            val_csv: Path to validation data CSV
            epochs: Number of training epochs
            batch_size: Batch size for training
            learning_rate: Learning rate
            
        Returns:
            Dictionary of training metrics
        """
        # Load datasets
        train_df = pd.read_csv(train_csv)
        
        # Prepare validation set
        if val_csv:
            val_df = pd.read_csv(val_csv)
        else:
            # Split training data if no validation set provided
            train_df, val_df = train_test_split(train_df, test_size=0.2)
        
        # Convert to HuggingFace datasets
        train_dataset = HFDataset.from_pandas(train_df)
        val_dataset = HFDataset.from_pandas(val_df)
        
        # Load tokenizer
        self.tokenizer = AutoTokenizer.from_pretrained(self.model_name)
        
        # Tokenize datasets
        tokenized_train = train_dataset.map(
            lambda examples: self._tokenize_function(examples),
            batched=True
        )
        tokenized_val = val_dataset.map(
            lambda examples: self._tokenize_function(examples),
            batched=True
        )
        
        # Load model
        self.model = AutoModelForSequenceClassification.from_pretrained(
            self.model_name,
            num_labels=len(INTENT_CATEGORIES),
            id2label=self.id2label,
            label2id=self.label2id
        )
        
        # Define training arguments
        training_args = TrainingArguments(
            output_dir=str(self.model_dir / "checkpoints"),
            evaluation_strategy="epoch",
            save_strategy="epoch",
            learning_rate=learning_rate,
            per_device_train_batch_size=batch_size,
            per_device_eval_batch_size=batch_size,
            num_train_epochs=epochs,
            weight_decay=0.01,
            load_best_model_at_end=True,
            metric_for_best_model="f1",
            push_to_hub=False,
        )
        
        # Set up early stopping
        early_stopping_callback = EarlyStoppingCallback(
            early_stopping_patience=2,
            early_stopping_threshold=0.01
        )
        
        # Define compute metrics function
        def compute_metrics(eval_pred):
            predictions, labels = eval_pred
            predictions = np.argmax(predictions, axis=1)
            return {
                "accuracy": accuracy_score(labels, predictions),
                "f1": f1_score(labels, predictions, average="weighted")
            }
        
        # Initialize trainer
        trainer = Trainer(
            model=self.model,
            args=training_args,
            train_dataset=tokenized_train,
            eval_dataset=tokenized_val,
            tokenizer=self.tokenizer,
            compute_metrics=compute_metrics,
            callbacks=[early_stopping_callback]
        )
        
        # Train model
        train_result = trainer.train()
        metrics = train_result.metrics
        
        # Evaluate model
        eval_result = trainer.evaluate()
        metrics.update(eval_result)
        
        # Save model and tokenizer
        trainer.save_model(str(self.model_dir))
        self.tokenizer.save_pretrained(str(self.model_dir))
        
        # Save metrics
        with open(self.model_dir / "metrics.json", "w") as f:
            json.dump(metrics, f, indent=2)
        
        # Save label mappings
        with open(self.model_dir / "labels.pkl", "wb") as f:
            pickle.dump((self.id2label, self.label2id), f)
        
        logger.info(f"Model trained and saved to {self.model_dir}")
        return metrics
    
    def load(self) -> None:
        """Load a saved model and tokenizer."""
        # Check if model exists
        model_path = self.model_dir
        if not (model_path / "pytorch_model.bin").exists():
            raise FileNotFoundError(f"No saved model found at {model_path}")
        
        # Load tokenizer
        self.tokenizer = AutoTokenizer.from_pretrained(str(model_path))
        
        # Load model
        self.model = AutoModelForSequenceClassification.from_pretrained(
            str(model_path)
        )
        self.model.to(self.device)
        
        # Load label mappings
        if (model_path / "labels.pkl").exists():
            with open(model_path / "labels.pkl", "rb") as f:
                self.id2label, self.label2id = pickle.load(f)
        
        logger.info(f"Model loaded from {model_path}")
    
    def predict(self, text: str) -> Dict[str, float]:
        """
        Predict the intent of a text query.
        
        Args:
            text: The query text to classify
            
        Returns:
            Dictionary mapping intent labels to confidence scores
        """
        if not self.model or not self.tokenizer:
            raise ValueError("Model not loaded. Call load() first.")
        
        # Tokenize input
        inputs = self.tokenizer(
            text,
            return_tensors="pt",
            padding=True,
            truncation=True,
            max_length=128
        ).to(self.device)
        
        # Get predictions
        self.model.eval()
        with torch.no_grad():
            outputs = self.model(**inputs)
        
        # Convert logits to probabilities
        logits = outputs.logits
        probabilities = torch.nn.functional.softmax(logits, dim=-1)[0]
        
        # Map to intent labels
        result = {
            self.id2label[i]: float(prob)
            for i, prob in enumerate(probabilities)
        }
        
        return result
    
    def predict_batch(self, texts: List[str]) -> List[Dict[str, float]]:
        """
        Predict the intent for a batch of text queries.
        
        Args:
            texts: List of query texts to classify
            
        Returns:
            List of dictionaries mapping intent labels to confidence scores
        """
        if not self.model or not self.tokenizer:
            raise ValueError("Model not loaded. Call load() first.")
        
        # Tokenize inputs
        inputs = self.tokenizer(
            texts,
            return_tensors="pt",
            padding=True,
            truncation=True,
            max_length=128
        ).to(self.device)
        
        # Get predictions
        self.model.eval()
        with torch.no_grad():
            outputs = self.model(**inputs)
        
        # Convert logits to probabilities
        logits = outputs.logits
        probabilities = torch.nn.functional.softmax(logits, dim=-1)
        
        # Map to intent labels
        results = []
        for probs in probabilities:
            result = {
                self.id2label[i]: float(prob)
                for i, prob in enumerate(probs)
            }
            results.append(result)
        
        return results
    
    def evaluate(self, test_csv: Union[str, Path]) -> Dict[str, Any]:
        """
        Evaluate the model on a test dataset.
        
        Args:
            test_csv: Path to test data CSV
            
        Returns:
            Dictionary of evaluation metrics
        """
        if not self.model or not self.tokenizer:
            raise ValueError("Model not loaded. Call load() first.")
        
        # Load test data
        test_df = pd.read_csv(test_csv)
        
        # Predict intents
        predictions = self.predict_batch(test_df["text"].tolist())
        predicted_labels = [
            max(pred.items(), key=lambda x: x[1])[0]
            for pred in predictions
        ]
        
        # Calculate metrics
        true_labels = test_df["intent"].tolist()
        report = classification_report(
            true_labels,
            predicted_labels,
            output_dict=True
        )
        
        accuracy = accuracy_score(true_labels, predicted_labels)
        f1 = f1_score(
            true_labels,
            predicted_labels,
            average="weighted"
        )
        
        metrics = {
            "accuracy": accuracy,
            "f1": f1,
            "classification_report": report
        }
        
        # Save evaluation results
        with open(self.model_dir / "evaluation.json", "w") as f:
            json.dump(metrics, f, indent=2)
        
        logger.info(f"Model evaluation saved to {self.model_dir / 'evaluation.json'}")
        return metrics
    
    def _tokenize_function(self, examples):
        """Tokenize the input texts."""
        # Get intent labels as integers
        labels = [self.label2id.get(intent, 0) for intent in examples["intent"]]
        
        # Tokenize texts
        tokenized = self.tokenizer(
            examples["text"],
            padding="max_length",
            truncation=True,
            max_length=128
        )
        
        # Add labels
        tokenized["labels"] = labels
        return tokenized


def train_classifier():
    """Train the intent classifier using the prepared dataset."""
    # Initialize dataset manager
    data_manager = DatasetManager()
    
    # Check if dataset exists
    if not os.path.exists(data_manager.training_file):
        logger.info("Training dataset not found. Generating dataset...")
        from classifier.dataset import generate_initial_dataset
        generate_initial_dataset()
    
    # Initialize and train model
    model = IntentClassificationModel()
    
    metrics = model.train(
        train_csv=data_manager.training_file,
        val_csv=data_manager.validation_file,
        epochs=5
    )
    
    logger.info(f"Training metrics: {metrics}")
    
    # Evaluate on test set
    eval_metrics = model.evaluate(data_manager.test_file)
    logger.info(f"Evaluation metrics: {eval_metrics}")
    
    return model


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    trained_model = train_classifier()
