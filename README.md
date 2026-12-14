# MedGuide AI — LangGraph + Ollama + Pinecone + FastAPI

MedGuide AI is an educational medical assistant built using **LangGraph, Ollama, Pinecone, FastAPI, and Vanilla JavaScript**.

It uses a locally running LLM for chat responses, local sentence-transformer embeddings for knowledge retrieval, and optional Tavily web search for external information.

Users can interact with the assistant through text or microphone input.

> **Important:** This is an educational reference implementation, not a clinically validated diagnostic system or HIPAA-compliant deployment. It does not diagnose medical conditions.

## Features

- **Local LLM:** Generate responses using Ollama without OpenAI API credits.
- **Knowledge Retrieval (RAG):** Retrieve relevant information from the bundled historical Gale Encyclopedia of Medicine (2002, Volume 1 A–B).
- **Local Embeddings:** Use Sentence Transformers (`all-MiniLM-L6-v2`) to generate text embeddings.
- **Vector Database:** Store and retrieve document embeddings using Pinecone.
- **Agentic Workflow:** Use LangGraph to coordinate retrieval, routing, optional web search, and response generation.
- **Web Search:** Optional Tavily integration for external information.
- **Voice Input:** Convert microphone recordings into text using Faster-Whisper locally.
- **Read Answer:** Use the browser's built-in speech synthesis to read responses aloud.
- **Web Interface:** Responsive frontend built with HTML, CSS, and Vanilla JavaScript.

## Technology Stack

| Component | Technology |
|---|---|
| Backend | Python, FastAPI |
| Agent Framework | LangGraph |
| LLM | Ollama (`llama3.2:3b`) |
| Embedding Model | Sentence Transformers (`all-MiniLM-L6-v2`) |
| Vector Database | Pinecone |
| Speech-to-Text | Faster-Whisper |
| Web Search | Tavily (optional) |
| Frontend | HTML, CSS, Vanilla JavaScript |
| Server | Uvicorn |

## Requirements

- Python 3.11 or 3.12
- Conda or Python virtual environment
- Ollama installed on your system
- Pinecone API key
- Tavily API key (optional)
- Internet connection for downloading models and accessing Pinecone/Tavily
- Microphone access for voice input

**No OpenAI API key is required.**

## Installation and Setup

### 1. Clone the repository

```bash
git clone <your-repository-url>
cd Medical-Agentic-Chatbot
```

### 2. Create and activate Conda environment

```bash
conda create -n project python=3.11 -y
conda activate project
```

### 3. Install Python dependencies

```bash
pip install -r requirements.txt
```

Ensure the required packages are included in `requirements.txt`, including:

- `langchain-ollama`
- `sentence-transformers`
- `faster-whisper`
- `pinecone`
- `fastapi`
- `uvicorn`
- `langgraph`
- `python-multipart`

### 4. Install and configure Ollama

Download Ollama from:

https://ollama.com/download

Pull the chat model:

```bash
ollama pull llama3.2:3b
```

Verify that the model is available:

```bash
ollama list
```

Ollama normally runs as a background service on Windows. If it is not running, start it using:

```bash
ollama serve
```

### 5. Configure environment variables

Create a `.env` file in the project root.

Example:

```env
PINECONE_API_KEY=your_pinecone_api_key
PINECONE_INDEX=medical-agent-local

TAVILY_API_KEY=your_tavily_api_key

API_TOKEN=

ALLOWED_ORIGINS=http://127.0.0.1:8000
```

Tavily is optional. If you do not configure its API key, external web search will be disabled.

The embedding model runs locally and does not require an API key.

### 6. Prepare the Pinecone index

The local embedding model `all-MiniLM-L6-v2` generates vectors with **384 dimensions**.

Therefore, the Pinecone index must also use 384 dimensions.

Use a new index rather than reusing the old 1536-dimensional index created for OpenAI embeddings.

Example configuration:

```python
dimension=384
metric="cosine"
```

Make sure your Pinecone index name matches the value configured in `.env`.

### 7. Ingest the medical reference PDF

Place your PDF in:

```text
data/medical_book.pdf
```

Run:

```bash
python ingest.py --pdf data/medical_book.pdf
```

This process:

1. Reads the PDF.
2. Extracts readable text from its pages.
3. Splits the content into smaller chunks.
4. Generates embeddings locally using Sentence Transformers.
5. Uploads the vectors and metadata to Pinecone.

Run ingestion after creating the index and whenever you update the source document.

### 8. Start the FastAPI server

```bash
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Open the application:

**Web Application:** http://127.0.0.1:8000

**API Documentation:** http://127.0.0.1:8000/docs

**Health Check:** http://127.0.0.1:8000/api/health

## Project Structure

```text
Medical-Agentic-Chatbot/
│
├── app/
│   ├── config.py          # Environment and application settings
│   ├── knowledge.py       # Local embeddings and Pinecone retrieval
│   ├── agent.py           # LangGraph agent and Ollama integration
│   └── main.py            # FastAPI application and API endpoints
│
├── data/
│   └── medical_book.pdf   # Medical reference PDF
│
├── templates/
│   └── index.html         # Chat interface
│
├── static/
│   ├── app.js             # Chat, microphone and browser speech controls
│   └── style.css          # Frontend styling
│
├── ingest.py              # PDF processing and vector ingestion
├── requirements.txt
├── .env
└── README.md
```

## Application Workflow

```text
                 User
                   |
                   v
             Web Interface
                   |
          +--------+--------+
          |                 |
       Text Input       Voice Input
          |                 |
          |             Microphone
          |                 |
          |            Faster-Whisper
          |                 |
          +--------+--------+
                   |
                   v
              FastAPI
                   |
                   v
              LangGraph
                   |
                   v
             Ollama LLM
                   |
          +--------+--------+
          |                 |
     Knowledge Base     Web Search
          |                 |
       Pinecone           Tavily
          |                 |
          +--------+--------+
                   |
                   v
             Final Answer
                   |
                   v
              Web UI
                   |
                   v
          Browser Speech Synthesis
```

## API Endpoints

| Endpoint | Method | Description |
|---|---|---|
| `/` | GET | Serves the web application |
| `/api/health` | GET | Checks application configuration |
| `/api/chat` | POST | Processes text questions using LangGraph |
| `/api/transcribe` | POST | Converts uploaded audio into text |

The read-aloud feature uses browser speech synthesis, so it does not require a separate backend TTS endpoint.

## Troubleshooting

### Ollama connection error

Check whether Ollama is running:

```bash
ollama list
```

If necessary, start the Ollama service:

```bash
ollama serve
```

Verify that the model is installed:

```bash
ollama pull llama3.2:3b
```

### Pinecone dimension mismatch

If you see a vector dimension mismatch:

- Verify that your embedding model produces 384-dimensional vectors.
- Verify that your Pinecone index uses 384 dimensions.
- Use a fresh index if your existing index was created for 1536-dimensional embeddings.
- Run ingestion again.

### Microphone not working

- Allow microphone permissions in your browser.
- Use localhost or HTTPS.
- Ensure your browser supports `MediaRecorder`.
- Check that the Faster-Whisper dependency is installed.

### Speech transcription error

Check that Faster-Whisper is installed:

```bash
pip install faster-whisper
```

The first transcription may take longer because the model needs to be downloaded.

### No knowledge base results

- Ensure `data/medical_book.pdf` exists.
- Run `python ingest.py --pdf data/medical_book.pdf`.
- Check that ingestion completed successfully.
- Verify the Pinecone index name and dimension.
- Ensure the backend and ingestion script use the same embedding model and index.

### SSL certificate error on Windows

If Python reports an invalid `SSL_CERT_FILE` path, check your certificate configuration.

```bash
python -c "import certifi; print(certifi.where())"
```

In PowerShell, you can set the certificate path for the current session:

```powershell
$env:SSL_CERT_FILE = python -c "import certifi; print(certifi.where())"
```

Restart the FastAPI server afterward.

## Security and Production Limitations

This project is a functional educational scaffold, not a production medical device.

Before deploying it for real-world patient use:

- Implement proper authentication and authorization.
- Add encrypted, database-backed conversation storage and retention controls.
- Implement request throttling and input validation.
- Add observability, automated testing, and security monitoring.
- Implement clinically reviewed emergency triage and evaluation.
- Use current, authoritative medical references.
- Verify licensing before hosting or indexing the Gale Encyclopedia PDF.
- Obtain privacy, security, and legal reviews.
- Secure deployment behind HTTPS.
- Avoid sending identifiable patient information to third-party services without appropriate consent and agreements.

The Gale Encyclopedia of Medicine (2002) is a historical reference and may contain outdated medical information. AI-generated responses can be inaccurate. This application does not diagnose, treat, or rule out medical conditions.

For severe or emergency symptoms, seek immediate professional medical care.

---

**MedGuide AI — Local LLM-powered medical education assistant.**
:::