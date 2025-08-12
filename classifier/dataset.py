"""
Dataset generation and management for Fix-It Buddy classifier model.
This module handles the creation, augmentation, and management of training data
for the intent classification model.
"""

import json
import os
import csv
import random
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple
import logging
from tqdm import tqdm

# Define intent categories
INTENT_CATEGORIES = [
    "troubleshooting",   # Asking for help with a specific issue
    "information",       # Asking for general information about appliances
    "clarification",     # Asking for clarification on steps or instructions
    "part_identification", # Asking to identify a specific part
    "error_code",        # Asking about a specific error code
    "maintenance",       # Asking about regular maintenance
    "safety",            # Asking about safety concerns
    "comparison",        # Comparing different models or brands
    "irrelevant"         # Off-topic or irrelevant queries
]

# Define appliance types
APPLIANCE_TYPES = [
    "washing_machine",
    "microwave",
    "refrigerator",
    "dishwasher",
    "dryer",
    "oven",
    "stove",
    "vacuum",
    "air_conditioner",
    "heater"
]

# Configure logging
logger = logging.getLogger(__name__)

class DatasetManager:
    """Manager for classifier training datasets."""
    
    def __init__(self, data_dir: str = "data/classifier"):
        """Initialize the dataset manager."""
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        
        self.raw_data_file = self.data_dir / "raw_examples.jsonl"
        self.training_file = self.data_dir / "training_data.csv"
        self.validation_file = self.data_dir / "validation_data.csv"
        self.test_file = self.data_dir / "test_data.csv"
        
    def add_example(self, text: str, intent: str, appliance_type: Optional[str] = None, metadata: Optional[Dict[str, Any]] = None) -> None:
        """
        Add a single example to the raw dataset.
        
        Args:
            text: The example text
            intent: The intent category
            appliance_type: Optional appliance type
            metadata: Optional additional metadata
        """
        if intent not in INTENT_CATEGORIES:
            raise ValueError(f"Intent '{intent}' not in valid categories: {INTENT_CATEGORIES}")
        
        if appliance_type and appliance_type not in APPLIANCE_TYPES:
            raise ValueError(f"Appliance type '{appliance_type}' not in valid types: {APPLIANCE_TYPES}")
        
        example = {
            "text": text,
            "intent": intent,
            "appliance_type": appliance_type,
            "metadata": metadata or {}
        }
        
        with open(self.raw_data_file, "a") as f:
            f.write(json.dumps(example) + "\n")
    
    def add_examples_batch(self, examples: List[Dict[str, Any]]) -> None:
        """
        Add multiple examples to the raw dataset.
        
        Args:
            examples: List of example dictionaries
        """
        with open(self.raw_data_file, "a") as f:
            for example in examples:
                intent = example.get("intent")
                appliance_type = example.get("appliance_type")
                
                if intent not in INTENT_CATEGORIES:
                    logger.warning(f"Skipping example with invalid intent: {intent}")
                    continue
                
                if appliance_type and appliance_type not in APPLIANCE_TYPES:
                    logger.warning(f"Skipping example with invalid appliance type: {appliance_type}")
                    continue
                
                f.write(json.dumps(example) + "\n")
    
    def count_examples(self) -> Dict[str, int]:
        """Count the number of examples per intent category."""
        counts = {intent: 0 for intent in INTENT_CATEGORIES}
        total = 0
        
        if not os.path.exists(self.raw_data_file):
            return {"total": 0, **counts}
        
        with open(self.raw_data_file, "r") as f:
            for line in f:
                try:
                    data = json.loads(line)
                    intent = data.get("intent")
                    if intent in counts:
                        counts[intent] += 1
                        total += 1
                except json.JSONDecodeError:
                    continue
        
        return {"total": total, **counts}
    
    def split_dataset(self, train_ratio: float = 0.8, val_ratio: float = 0.1, test_ratio: float = 0.1) -> Tuple[int, int, int]:
        """
        Split the raw data into training, validation, and test sets.
        
        Args:
            train_ratio: Portion for training
            val_ratio: Portion for validation
            test_ratio: Portion for testing
            
        Returns:
            Tuple of counts (training, validation, test)
        """
        if not os.path.exists(self.raw_data_file):
            logger.warning("No raw data file found.")
            return 0, 0, 0
        
        # Read all examples
        examples = []
        with open(self.raw_data_file, "r") as f:
            for line in f:
                try:
                    example = json.loads(line)
                    examples.append(example)
                except json.JSONDecodeError:
                    continue
        
        # Shuffle examples
        random.shuffle(examples)
        
        # Calculate splits
        total = len(examples)
        train_end = int(total * train_ratio)
        val_end = train_end + int(total * val_ratio)
        
        train_examples = examples[:train_end]
        val_examples = examples[train_end:val_end]
        test_examples = examples[val_end:]
        
        # Write to CSV files
        self._write_csv(self.training_file, train_examples)
        self._write_csv(self.validation_file, val_examples)
        self._write_csv(self.test_file, test_examples)
        
        return len(train_examples), len(val_examples), len(test_examples)
    
    def _write_csv(self, file_path: Path, examples: List[Dict[str, Any]]) -> None:
        """Write examples to a CSV file."""
        with open(file_path, "w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["text", "intent", "appliance_type"])
            
            for example in examples:
                writer.writerow([
                    example["text"],
                    example["intent"],
                    example.get("appliance_type", "")
                ])
    
    def generate_synthetic_examples(self, count_per_intent: int = 50) -> int:
        """
        Generate synthetic examples for training.
        
        Args:
            count_per_intent: Number of examples to generate per intent category
            
        Returns:
            Total number of examples generated
        """
        from langchain_openai import ChatOpenAI
        from langchain_core.prompts import ChatPromptTemplate
        import os
        
        # Get API key from environment
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            logger.error("OpenAI API key not found in environment.")
            return 0
        
        # Initialize LLM
        llm = ChatOpenAI(
            model="gpt-3.5-turbo",
            temperature=0.7,
            api_key=api_key
        )
        
        # Create prompt template
        prompt = ChatPromptTemplate.from_template("""
        Generate {count} realistic user queries for a home appliance troubleshooting assistant.
        All examples should be for the intent category: {intent}
        
        If specified, all examples should be about this appliance type: {appliance_type}
        
        Format your response as a JSON array of objects, where each object has:
        - "text": The user query
        - "intent": "{intent}"
        - "appliance_type": The appliance type the query is about (if applicable)
        
        Examples should be diverse in phrasing, complexity, and specificity.
        Make sure the intent of each example clearly matches the category.
        
        JSON format:
        [
            {{"text": "Example query 1", "intent": "{intent}", "appliance_type": "washing_machine"}},
            {{"text": "Example query 2", "intent": "{intent}", "appliance_type": "microwave"}}
        ]
        """)
        
        total_generated = 0
        
        for intent in tqdm(INTENT_CATEGORIES, desc="Generating examples"):
            # First, generate examples with specific appliance types
            for appliance_type in random.sample(APPLIANCE_TYPES, 3):  # Pick 3 random appliance types
                try:
                    # Format the prompt
                    formatted_prompt = prompt.format_messages(
                        count=count_per_intent // 3,  # Divide count among appliance types
                        intent=intent,
                        appliance_type=appliance_type
                    )
                    
                    # Get response from LLM
                    response = llm.invoke(formatted_prompt)
                    
                    # Parse the JSON response
                    content = response.content
                    # Find JSON array in the response
                    start = content.find("[")
                    end = content.rfind("]") + 1
                    
                    if start >= 0 and end > start:
                        json_str = content[start:end]
                        examples = json.loads(json_str)
                        
                        # Add to dataset
                        self.add_examples_batch(examples)
                        total_generated += len(examples)
                    
                except Exception as e:
                    logger.error(f"Error generating examples for {intent} - {appliance_type}: {e}")
        
        return total_generated


# Example usage functions
def generate_initial_dataset(count_per_intent: int = 50) -> None:
    """Generate an initial dataset for classifier training."""
    manager = DatasetManager()
    
    # Add some seed examples manually
    seed_examples = [
        {"text": "My washing machine won't drain water", "intent": "troubleshooting", "appliance_type": "washing_machine"},
        {"text": "What does error code E4 mean on my Samsung fridge?", "intent": "error_code", "appliance_type": "refrigerator"},
        {"text": "How often should I clean the lint filter in my dryer?", "intent": "maintenance", "appliance_type": "dryer"},
        {"text": "Is it safe to use aluminum foil in a microwave?", "intent": "safety", "appliance_type": "microwave"},
        {"text": "What's the difference between front load and top load washers?", "intent": "comparison", "appliance_type": "washing_machine"},
        {"text": "What's the metal coil at the back of my refrigerator?", "intent": "part_identification", "appliance_type": "refrigerator"},
        {"text": "Can you explain what the defrost cycle does?", "intent": "information", "appliance_type": "refrigerator"},
        {"text": "I don't understand what you mean by 'heating element'", "intent": "clarification", "appliance_type": "oven"},
        {"text": "Tell me about the latest crypto trends", "intent": "irrelevant", "appliance_type": None}
    ]
    
    manager.add_examples_batch(seed_examples)
    
    # Generate synthetic examples
    logger.info("Generating synthetic examples...")
    num_generated = manager.generate_synthetic_examples(count_per_intent)
    logger.info(f"Generated {num_generated} synthetic examples")
    
    # Count examples by category
    counts = manager.count_examples()
    logger.info(f"Dataset counts: {counts}")
    
    # Split dataset
    train, val, test = manager.split_dataset()
    logger.info(f"Split dataset: {train} training, {val} validation, {test} test examples")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    generate_initial_dataset()
