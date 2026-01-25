# AI Consultant

An intelligent research paper consultation system that enables users to query and interact with academic papers through a conversational AI interface. The system uses semantic search, embeddings, and Google's Gemini AI to provide comprehensive answers based on research paper content.

## 🚀 Features

- **Semantic Search**: Advanced vector-based search using FAISS and HuggingFace embeddings
- **OCR Support**: Automatic text extraction from scanned PDFs using Tesseract OCR
- **Intelligent Classification**: Automatic metadata extraction (domain, region, intent) from papers
- **Hybrid Search**: Combines semantic similarity with metadata filtering for better results
- **Conversational AI**: Powered by Google Gemini 1.5 Flash for natural language responses
- **User Authentication**: Secure user registration and login system
- **Chat Management**: Multiple chat sessions with conversation history
- **Paper Summarization**: Special command to summarize entire research papers

## 🏗️ Architecture

The project consists of two main components:

1. **Backend API (Django)**: RESTful API for authentication, chat management, and AI processing
2. **Frontend UI (Streamlit)**: Interactive web interface for user interaction

### Key Technologies

- **Backend**: Django 4.2+
- **Frontend**: Streamlit
- **Vector Database**: FAISS
- **Embeddings**: HuggingFace BGE-base-en-v1.5
- **AI Model**: Google Gemini 1.5 Flash
- **PDF Processing**: PyPDF, PyMuPDF, pdf2image
- **OCR**: Tesseract OCR (pytesseract)

## 📋 Prerequisites

- Python 3.8+
- Tesseract OCR (for scanned PDF support)
  - **Windows**: Download from [GitHub](https://github.com/UB-Mannheim/tesseract/wiki)
  - **macOS**: `brew install tesseract`
  - **Linux**: `sudo apt-get install tesseract-ocr`
- Google Gemini API Key ([Get one here](https://makersuite.google.com/app/apikey))

## 🔧 Installation

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd AI_consultant/Consultant
   ```

2. **Create a virtual environment** (recommended)
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Set up environment variables**
   
   Create a `.env` file in the `Consultant` directory:
   ```env
   GEMINI_API_KEY=your_actual_api_key_here
   ```
   
   > ⚠️ **Important**: The `.env` file is already in `.gitignore` and will not be committed to version control.

5. **Prepare your research papers**
   
   Place your PDF files in the `papers/` directory. The system will automatically process them when creating the index.

6. **Create the FAISS index**
   ```bash
   python embed_papers.py
   ```
   
   This will:
   - Process all PDFs in the `papers/` directory
   - Extract text (with OCR for scanned PDFs)
   - Generate embeddings and create a FAISS vector index
   - Save the index to `faiss_papers_index/`

7. **Set up the database**
   ```bash
   python manage.py migrate
   ```

## 🎯 Usage

### Starting the Backend Server

1. **Run Django development server**
   ```bash
   python manage.py runserver
   ```
   
   The API will be available at `http://localhost:8000`

### Starting the Frontend

1. **In a new terminal, run Streamlit**
   ```bash
   streamlit run chatbot/streamlit_app.py
   ```
   
   The UI will open in your browser at `http://localhost:8501`

### Using the Application

1. **Register/Login**: Create an account or login with existing credentials
2. **Create a Chat**: Click "New Chat" to start a conversation
3. **Ask Questions**: Type your query about the research papers
4. **Get Answers**: The AI will search through papers and provide comprehensive answers

### Special Commands

- **Summarize a Paper**: Type `summarize [paper title]` to get a complete summary of a specific paper

## 📁 Project Structure

```
Consultant/
├── chatbot/                 # Django app for chat functionality
│   ├── models.py           # Chat and Message models
│   ├── views.py            # API endpoints
│   ├── streamlit_app.py    # Streamlit frontend
│   └── urls.py             # URL routing
├── Consultant/             # Django project settings
│   ├── settings.py        # Configuration
│   └── urls.py            # Main URL config
├── papers/                 # Directory for research PDFs
├── faiss_papers_index/     # Generated FAISS vector index
├── embed_papers.py        # Paper embedding and indexing script
├── requirements.txt       # Python dependencies
├── manage.py             # Django management script
└── .env                  # Environment variables (not in git)
```

## 🔍 How It Works

### 1. Paper Processing (`embed_papers.py`)

- **Text Extraction**: 
  - Digital PDFs: Direct text extraction using PyPDF
  - Scanned PDFs: Automatic detection and OCR processing
  
- **Metadata Extraction**: 
  - Domain classification (edtech, healthcare, finance, etc.)
  - Region classification (southeast_asia, north_america, etc.)
  - Intent classification (challenges, opportunities, solutions, etc.)

- **Embedding Generation**: 
  - Text chunks are embedded using BGE-base-en-v1.5
  - Stored in FAISS vector database for fast similarity search

### 2. Query Processing (`views.py`)

- **Query Classification**: Analyzes user query for domain, region, and intent
- **Hybrid Search**: 
  - Semantic similarity search using embeddings
  - Metadata filtering for better relevance
  - Combines both approaches for optimal results
- **Context Retrieval**: Retrieves top-k relevant chunks from papers

### 3. Response Generation

- **Gemini Integration**: Uses Google Gemini 1.5 Flash for generating responses
- **Context-Aware**: Includes conversation history and retrieved paper excerpts
- **Comprehensive Answers**: Provides detailed, academic-level responses

## 🎨 Features in Detail

### OCR Capabilities

The system automatically detects scanned PDFs and uses OCR to extract text:
- Image preprocessing for better OCR accuracy
- Automatic thresholding and noise removal
- Support for multi-page scanned documents

### Metadata Classification

Papers are automatically classified into:
- **Domains**: edtech, healthcare, finance, technology, sustainability, manufacturing, retail, transportation
- **Regions**: southeast_asia, north_america, europe, asia_pacific, middle_east, africa, latin_america
- **Intents**: challenges, opportunities, solutions, trends, analysis, implementation

### Hybrid Search Algorithm

1. Query is split into chunks for better matching
2. Semantic similarity search retrieves candidate chunks
3. Metadata matching provides bonus scores
4. Hybrid scoring combines both approaches
5. Top relevant chunks are selected based on relevance threshold

## 🔒 Security

- User authentication with Django's built-in system
- API keys stored securely in `.env` file (not committed to git)
- Session-based authentication for API requests
- CSRF protection for API endpoints

## 📝 API Endpoints

- `POST /chatbot/register/` - User registration
- `POST /chatbot/login/` - User login
- `GET /chatbot/chats/` - List user's chats
- `POST /chatbot/chats/new/` - Create new chat
- `GET /chatbot/chats/{id}/` - Get chat messages
- `POST /chatbot/chats/{id}/send/` - Send message
- `POST /chatbot/chats/{id}/delete/` - Delete chat

## 🛠️ Configuration

### Embedding Model

The default embedding model is `BAAI/bge-base-en-v1.5`. To change it, modify:
- `embed_papers.py`: Line 308
- `views.py`: Line 155

### Search Parameters

Adjust search behavior in `views.py`:
- `k=20`: Number of initial results retrieved
- `top_k=10`: Final number of results
- `relevance_threshold=0.8`: Minimum relevance score

### Chunking Parameters

Modify text splitting in `embed_papers.py`:
- `chunk_size=1000`: Size of text chunks
- `chunk_overlap=200`: Overlap between chunks

## 🐛 Troubleshooting

### OCR Not Working

1. Ensure Tesseract OCR is installed
2. Verify Tesseract is in your system PATH
3. Check that `pytesseract` is installed: `pip install pytesseract`

### Index Creation Fails

1. Ensure PDFs are in the `papers/` directory
2. Check that PDFs are not corrupted
3. Verify sufficient disk space for index storage

### API Connection Errors

1. Ensure Django server is running on port 8000
2. Check that `GEMINI_API_KEY` is set correctly in `.env`
3. Verify network connectivity

## 📦 Dependencies

Key dependencies (see `requirements.txt` for complete list):
- `django>=4.2.0`
- `streamlit>=1.24.0`
- `langchain>=0.1.0`
- `faiss-cpu>=1.7.4`
- `sentence-transformers>=2.2.2`
- `google-generativeai>=0.3.0`
- `pytesseract>=0.3.10`
- `opencv-python>=4.8.0`
- `PyMuPDF>=1.23.0`

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## 📄 License

This project is open source and available under the MIT License.

## 🙏 Acknowledgments

- HuggingFace for embedding models
- Google for Gemini AI
- FAISS team for vector search
- Django and Streamlit communities

## 📧 Support

For issues, questions, or contributions, please open an issue on GitHub.

---

**Note**: This project is designed for research and educational purposes. Ensure you have proper permissions to use and process the research papers in your `papers/` directory.
