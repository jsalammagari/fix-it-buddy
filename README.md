# Fix-It Buddy

Smart Troubleshooting Assistant for Home Appliances

## Overview

Fix-It Buddy is an AI-powered troubleshooting assistant that helps users diagnose and fix common home appliance problems. Using a combination of Retrieval-Augmented Generation (RAG), vector database technology, agentic AI workflows, and machine learning classifiers, it provides accurate and step-by-step solutions for appliance issues with a strong emphasis on safety and user experience.

### Key Features

- **Natural Language Interface**: Describe your appliance problem in plain English
- **Smart Retrieval**: Uses RAG to find the most relevant repair guides and manuals
- **Dynamic Agentic Workflow**: Employs LangGraph for complex multi-step reasoning and decision making
- **Transformer-Based Intent Classification**: Automatically categorizes user queries for more accurate responses
- **Adaptive Conversation**: Asks clarifying questions to better diagnose the problem
- **Comprehensive Safety Rails**: Identifies dangerous scenarios, provides appropriate warnings, and escalates to professional help when needed
- **Step-by-Step Solutions**: Provides clear, actionable troubleshooting steps
- **Metrics Logging**: Tracks retrieval quality, answer effectiveness, and safety statistics
- **Dynamic Web UI**: Offers a responsive and engaging user interface

## Project Structure

```
fix-it-buddy/
├── api/                # FastAPI application
│   ├── main.py         # Main FastAPI app
│   ├── config.py       # Configuration settings
│   ├── chat_api.py     # Chat endpoints
│   ├── agent_api.py    # Agentic endpoints & safety features
│   ├── search_api.py   # Search endpoints
│   └── ingestion_api.py # Document ingestion endpoints
├── agent/              # LangGraph agent components
│   ├── graph.py        # Agent workflow definition
│   └── safety.py       # Safety rails & escalation logic
├── rag/                # Retrieval components
│   ├── ingest.py       # Document processing
│   ├── retriever.py    # Document retrieval
│   ├── reranker.py     # Result reranking
│   └── vector_store.py # ChromaDB integration
├── classifier/         # ML classifier components
│   ├── model.py        # Transformer model definition
│   ├── dataset.py      # Dataset generation & management
│   └── service.py      # Inference service
├── utils/              # Utility functions
│   └── metrics.py      # Metrics logging & analysis
├── data/               # Data storage
│   ├── raw/            # Original manuals, forums, etc.
│   ├── processed/      # Processed, chunked documents 
│   └── classifier/     # Classifier training data
├── web/                # Web interface
│   ├── index.html      # Main UI
│   ├── css/            # Stylesheets
│   └── js/             # JavaScript files
├── logs/               # System and metrics logs
├── tests/              # Test suite
├── docker-compose.yml  # Container orchestration
└── Dockerfile          # Container definition
```

## Getting Started

### Prerequisites

- Docker and Docker Compose
- Python 3.9+ with pip
- Node.js 14+ (for frontend development)

### Installation

1. Clone the repository:

```bash
git clone https://github.com/yourusername/fix-it-buddy.git
cd fix-it-buddy
```

2. Create a `.env` file based on the example:

```bash
cp .env.example .env
# Edit .env with your configuration
```

3. Start the application:

```bash
docker-compose up
```

4. Access the API documentation at http://localhost:9000/docs
5. Access the web interface at http://localhost:9000/

## Technology Stack

### Backend
- **API Framework**: FastAPI on port 9000
- **Vector Database**: ChromaDB on port 9001
- **LLM**: Llama-3.1-8B/Mistral-7B
- **Embeddings**: BGE embeddings
- **Agent Framework**: LangChain & LangGraph for orchestration
- **Containerization**: Docker & Docker Compose
- **ML Classification**: DistilBERT with HuggingFace Transformers
- **Safety System**: Custom rules-based safety rails with risk assessment

### Frontend
- **UI**: HTML5, CSS3, JavaScript
- **Animation**: GSAP, Lottie
- **Icons**: FontAwesome
- **Typography**: Google Fonts

### ML & Data
- **Frameworks**: PyTorch, Transformers
- **Fine-tuning**: PEFT (LoRA) - planned
- **Data Processing**: Unstructured, PyPDF, LangChain Document Loaders
- **Metrics**: Custom analytics for retrieval, answer quality, and safety

### DevOps
- **Version Control**: Git
- **CI/CD**: Planned

## Current Development Status

- ✅ Core RAG pipeline with ChromaDB integration
- ✅ Document ingestion and retrieval
- ✅ LangGraph agent workflow implementation
- ✅ Intent classification model with dataset generation
- ✅ Safety rails and escalation logic
- ✅ Web UI with chat interface
- ✅ Comprehensive metrics logging
- 🔄 QA dataset creation for fine-tuning (in progress)
- ⏳ LLM fine-tuning with LoRA (planned)
- ⏳ Feedback loop and self-improvement (planned)

## License

[MIT License](LICENSE)
