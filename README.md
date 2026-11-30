# DocuMind — Full-Stack Hybrid RAG PDF Intelligence Platform

[![DocuMind CI](https://github.com/AtharvaDev05/RAG-Pdf-Chatbot/actions/workflows/ci.yml/badge.svg)](https://github.com/AtharvaDev05/RAG-Pdf-Chatbot/actions/workflows/ci.yml)
![Python 3.11+](https://img.shields.io/badge/Python-3.11+-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![React 19](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=black)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-4169E1?logo=postgresql&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)
![Google Gemini](https://img.shields.io/badge/Google-Gemini-4285F4?logo=googlegemini&logoColor=white)

DocuMind is an enterprise-grade, full-stack **Retrieval-Augmented Generation (RAG) platform** that enables users to upload PDF documents, manage document libraries, and interact through conversational AI with exact page-level citations.

The platform utilizes a **Hybrid Retrieval architecture** combining dense semantic embeddings with BM25 sparse keyword search, fused via **Reciprocal Rank Fusion (RRF)** and reranked using a **Cross-Encoder** transformer model. Powered by **Google Gemini** with real-time **Server-Sent Events (SSE) streaming** and **multi-turn conversational context**, DocuMind delivers factual, grounded, and low-latency document intelligence.

---

## 🚀 Key Features

### 🔍 Advanced Hybrid RAG & Retrieval
- **Hybrid Search (Dense + Sparse):** Blends semantic vector embeddings with BM25 keyword matching via Reciprocal Rank Fusion ($RRF$) for accurate retrieval of exact terms, acronyms, and semantic concepts.
- **Cross-Encoder Reranking:** Integrates `cross-encoder/ms-marco-MiniLM-L-6-v2` for cross-attention scoring between the query and candidate passages prior to LLM generation.
- **Page-Aware Adaptive Chunking:** Extracts text page-by-page (PyMuPDF) with tuned recursive chunking (800 characters / 150 overlap) preserving 1-based page numbers.
- **Jaccard Deduplication:** Automatically detects and filters duplicate or near-identical text passages before LLM synthesis.
- **Multi-PDF Scoping:** Seamlessly query across a single document, a chosen subset, or the entire user document library.
- **Verified Page Citations:** Every answer displays verified citation badges with exact PDF page numbers, document filenames, relevance scores, and collapsible excerpt quotes.

### 🤖 LLM & Conversational Intelligence
- **Real-Time Token Streaming:** Powered by Google Gemini with FastAPI `StreamingResponse` (SSE) for instant typewriter-effect responses.
- **Multi-Turn Chat Memory:** Prior conversation turns are dynamically injected into the generation prompt, enabling natural follow-up questions without losing context.
- **Automated Conversation Titling:** Dynamically titles new conversations based on the initial query.
- **Executive Document Summarization:** One-click automated executive summaries covering purpose, findings, and critical metrics.
- **Dynamic Suggested Questions:** Automatically analyzes uploaded PDFs to recommend 4 exploratory questions for the user.
- **Automated Model Cascade:** Fault-tolerant fallback mechanism across Gemini model versions to protect against temporary rate limits or provider outages.

### 🗄️ Database, State & Document Management
- **Alembic-Versioned PostgreSQL:** Complete relational schema tracking `users`, `documents`, `conversations`, and `messages` with foreign keys and cascade rules.
- **Full Document Lifecycle:** Upload, view, rename, replace (re-index), and delete documents with automatic vector cleanup in ChromaDB.
- **Multi-Conversation Management:** Create, switch between, rename, and delete multiple conversation threads with persistent history across sessions.
- **Vector Store Isolation:** Embedded ChromaDB collection isolated by `user_id` and `document_id`.

### 🎨 Modern UI & Experience
- **Dual Theme System:** Full Light and Dark mode with an interactive toggle (☀️ / 🌙), persisted in `localStorage`.
- **Dynamic Responsive Design:** Modern glassmorphism (`backdrop-blur`), vibrant brand gradients, responsive sidebar navigation, and custom fluid scrollbars.
- **In-Chat Message Search:** Real-time search filter across all messages in the active thread.
- **Interactive Message Actions:** One-click Copy with tooltip feedback, Helpful/Unhelpful rating feedback, and Retry/Regenerate answers.
- **Chat Export:** Export complete conversation threads with structured citations as clean `.txt` files.
- **Rich Markdown:** Enhanced rendering with `remark-gfm` supporting tables, task lists, and styled code blocks.
- **Secure Authentication:** Dual authentication with email/password (bcrypt) and Google OAuth 2.0 / OpenID Connect issuing JWT tokens.

---

## 🏗️ System Architecture

```text
                               ┌──────────────────────────────────────────────┐
                               │       React 19 + Vite + Tailwind CSS         │
                               │   (Dark/Light Themes, SSE Stream, Markdown)  │
                               └──────────────────────┬───────────────────────┘
                                                      │ HTTP / SSE / Bearer JWT
                                                      ▼
                               ┌──────────────────────────────────────────────┐
                               │             FastAPI Backend (Port 8000)      │
                               └──────┬───────────────┬────────────────┬──────┘
                                      │               │                │
            ┌─────────────────────────┴────┐   ┌──────┴─────────┐   ┌──┴────────────────────────┐
            │         PostgreSQL           │   │    ChromaDB    │   │      AI & LLM Services    │
            │  (Alembic Schema & Migrations│   │ (Vector Store) │   │ (Gemini Streaming Cascade)│
            ├──────────────────────────────┤   └────────────────┘   ├───────────────────────────┤
            │ • users (Auth & Profiles)    │                        │ • SBERT (Dense Embeddings)│
            │ • documents (PDF Metadata)   │                        │ • BM25 (Keyword Retrieval)│
            │ • conversations (Threads)    │                        │ • Cross-Encoder Reranker  │
            │ • messages (Chat & Citations)│                        │ • Multi-turn Generation   │
            └──────────────────────────────┘                        └───────────────────────────┘
```

### 🩺 Health & Readiness Endpoint
- **`GET /health`:** Verifies live PostgreSQL connectivity (`SELECT 1`) and ChromaDB availability (`heartbeat()`), returning HTTP `200` (`{"status": "ok", "postgres": "ok", "chromadb": "ok"}`) when ready or HTTP `503` if any backing service is degraded.

---

## 🔄 End-to-End RAG Pipeline

```text
                                INGESTION PIPELINE
PDF Upload ──> Page Extraction (PyMuPDF) ──> Adaptive Chunking ──> Jaccard Deduplication
                                                                          │
PostgreSQL Metadata Store <── Page Number Tagging <── Embedding (SBERT) <─┘
                                                              │
                                                              ▼
                                                    ChromaDB Vector Store

────────────────────────────────────────────────────────────────────────────────────────

                                RETRIEVAL & GENERATION
                                    User Query
                                        │
                 ┌──────────────────────┴──────────────────────┐
                 ▼                                             ▼
        Dense Vector Search                           Sparse Keyword Search
      (ChromaDB Top-K Cosine)                              (BM25Okapi)
                 │                                             │
                 └──────────────────────┬──────────────────────┘
                                        ▼
                          Reciprocal Rank Fusion (RRF)
                                        │
                                        ▼
                        Cross-Encoder Reranker (ms-marco)
                                        │
                                        ▼
                  Context Assembly + Page Numbers + Chat History
                                        │
                                        ▼
                         Google Gemini Model Cascade
                                        │
                   ┌────────────────────┴────────────────────┐
                   ▼                                         ▼
         SSE Real-Time Stream                      PostgreSQL Turn Store
         (Typewriter Rendering)                   (Messages + Citations)
```

---

## 🛠️ Tech Stack

| Domain | Technologies |
| :--- | :--- |
| **Frontend** | React 19, Vite, Tailwind CSS v4, React Router v7, React Markdown, remark-gfm |
| **Backend** | Python 3.11+, FastAPI, Uvicorn, SQLAlchemy 2.0, Pydantic v2, Alembic |
| **Database** | PostgreSQL (Relational metadata & chat history), ChromaDB (Vector database) |
| **Embeddings & Reranking** | `sentence-transformers` (`all-MiniLM-L6-v2`), `rank-bm25`, `cross-encoder/ms-marco-MiniLM-L-6-v2` |
| **Language Model** | Google Gemini API (`google-genai` SDK) with automated model cascade |
| **Document Processing** | PyMuPDF (`fitz`), LangChain RecursiveCharacterTextSplitter |
| **Authentication** | JWT (python-jose), bcrypt, Google OAuth 2.0 (Authlib, Starlette Sessions) |

---

## 📁 Project Structure

```text
DocuMind/
│
├── backend/
│   ├── alembic/                      # Database migrations
│   │   ├── versions/                 # Version migration scripts
│   │   └── env.py
│   ├── alembic.ini
│   ├── app/
│   │   ├── core/
│   │   │   ├── database.py           # SQLAlchemy engine & session factory
│   │   │   └── security.py           # JWT generation, verification, password hashing
│   │   ├── models/
│   │   │   ├── db_models.py          # SQLAlchemy models (User, Document, Conversation, Message)
│   │   │   └── request_models.py     # Pydantic schemas for requests/responses
│   │   ├── routes/
│   │   │   ├── auth.py               # Register, login, me, Google OAuth
│   │   │   ├── documents.py          # Document list, rename, replace, delete, summarize
│   │   │   ├── conversations.py      # Conversation CRUD and thread history
│   │   │   ├── uploads.py            # PDF upload and processing pipeline
│   │   │   └── query.py              # Hybrid search, reranking, and SSE streaming query
│   │   ├── services/
│   │   │   ├── embedding.py          # Sentence Transformers embedding service
│   │   │   ├── hybrid_search.py      # Dense + BM25 keyword search with RRF fusion
│   │   │   ├── reranker.py           # Cross-Encoder passage reranking
│   │   │   ├── vector_store.py       # ChromaDB persistent store management
│   │   │   ├── llm.py                # Gemini integration, cascading, and streaming
│   │   │   └── evaluation.py         # Precision@K, Recall@K, and MRR metrics
│   │   ├── utils/
│   │   │   ├── pdf_reader.py         # PyMuPDF page-aware text extraction
│   │   │   └── text_splitter.py      # Adaptive chunking and token deduplication
│   │   └── main.py                   # FastAPI initialization and middleware
│   ├── requirements.txt
│   ├── test_block1.py                # Persistence & DB integration tests
│   ├── test_block2.py                # Multi-PDF & conversational context tests
│   ├── test_block3.py                # Hybrid search, reranking & evaluation tests
│   └── test_block4.py                # Streaming, summarization & suggested Qs tests
│
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── ChatHeader.jsx        # Glassmorphic header with search, theme & scope
│   │   │   ├── ChatInput.jsx         # Fluid input bar with send actions
│   │   │   ├── ChatMessage.jsx       # Markdown bubbles, action buttons, page citations
│   │   │   ├── ChatPlaceholder.jsx   # Suggested questions and quick summarize cards
│   │   │   ├── ChatWindow.jsx        # Message container with auto-scroll and filtering
│   │   │   ├── MainLayout.jsx        # Master persistent state coordinator
│   │   │   ├── ProtectedRoute.jsx    # Authentication route guard
│   │   │   ├── Sidebar.jsx           # Responsive chats & documents library tabs
│   │   │   └── UploadArea.jsx        # Drag-and-drop ingestion modal
│   │   ├── pages/
│   │   │   ├── Login.jsx             # Email and Google OAuth login
│   │   │   └── Register.jsx          # User registration
│   │   ├── utils/
│   │   │   └── api.js                # Centralized API and SSE streaming consumer
│   │   ├── App.jsx
│   │   ├── index.css                 # Tailwind v4 directives and dark mode variants
│   │   └── main.jsx
│   ├── package.json
│   └── vite.config.js
│
└── README.md
```

---

## ⚙️ Setup & Installation

### 🐳 Docker Quickstart (Recommended)

Run the entire stack (PostgreSQL 16, FastAPI + pre-cached ML models, and React/Nginx with SSE streaming) in one command:

1. **Create your environment file:**
   ```bash
   cp .env.example .env
   ```
   Open `.env` and set your `GEMINI_API_KEY` (and optional Google OAuth credentials).

2. **Build and launch all containers:**
   ```bash
   docker compose up --build
   ```

3. **Access the application:**
   - **Frontend UI:** `http://localhost:5173`
   - **Backend API & Docs:** `http://localhost:8000/docs`
   - **Health Check:** `http://localhost:8000/health`

---

### Manual Local Setup

#### Prerequisites
- Python 3.11+
- Node.js 18+ and npm
- PostgreSQL database server running locally or hosted

---

### 1. Backend Setup

1. **Navigate to the backend directory:**
   ```bash
   cd backend
   ```

2. **Create and activate a virtual environment:**
   ```bash
   # Windows (PowerShell)
   python -m venv venv
   .\venv\Scripts\Activate.ps1

   # Linux / macOS
   python3 -m venv venv
   source venv/bin/activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment variables:**
   Create a `.env` file inside `backend/`:
   ```env
   # Database
   DATABASE_URL=postgresql://postgres:root@localhost:5432/rag_pdf_chatbot

   # Security & Authentication
   JWT_SECRET_KEY=your_super_secret_jwt_key
   JWT_ALGORITHM=HS256
   JWT_ACCESS_TOKEN_EXPIRE_MINUTES=60
   SESSION_SECRET=your_starlette_session_secret

   # Google Gemini API
   GEMINI_API_KEY=your_gemini_api_key
   GEMINI_MODEL=gemini-3.6-flash
   GEMINI_FALLBACK_MODEL=gemini-3.8-flash

   # Google OAuth 2.0 (Optional for social login)
   GOOGLE_CLIENT_ID=your_google_client_id.apps.googleusercontent.com
   GOOGLE_CLIENT_SECRET=your_google_client_secret
   GOOGLE_REDIRECT_URI=http://127.0.0.1:8000/auth/google/callback

   # RAG Tuning
   TOP_K=5
   EMBEDDING_MODEL=all-MiniLM-L6-v2
   RERANKER_MODEL=cross-encoder/ms-marco-MiniLM-L-6-v2
   ```

5. **Run database migrations:**
   ```bash
   alembic upgrade head
   ```

6. **Start the FastAPI backend:**
   ```bash
   uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
   ```
   * Interactive API docs: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)

---

### 2. Frontend Setup

1. **Navigate to the frontend directory:**
   ```bash
   cd frontend
   ```

2. **Install npm dependencies:**
   ```bash
   npm install
   ```

3. **Configure environment (Optional):**
   Create a `.env` file inside `frontend/` if using a custom backend port:
   ```env
   VITE_API_BASE_URL=http://127.0.0.1:8000
   ```

4. **Start the Vite development server:**
   ```bash
   npm run dev
   ```
   * Frontend Application: [http://localhost:5173](http://localhost:5173)

---

## 🧪 Testing & Verification

Comprehensive automated test suites are included to verify functionality and prevent regressions across all layers:

```bash
cd backend

# Block 1: Relational persistence, documents & conversation CRUD
python test_block1.py

# Block 2: Multi-PDF scoping and multi-turn conversational context
python test_block2.py

# Block 3: Hybrid search, Cross-Encoder reranking, and evaluation metrics
python test_block3.py

# Block 4: SSE streaming responses, summarization, and suggested questions
python test_block4.py
```

---

## 📊 Retrieval Evaluation Metrics

DocuMind includes evaluation tooling (`app.services.evaluation`) measuring search and reranking performance across retrieval sets:

* **Precision@K:** Fraction of retrieved passages in top-K that are relevant.
* **Recall@K:** Fraction of all relevant passages captured in top-K.
* **Mean Reciprocal Rank (MRR):** Evaluates how high the first relevant document ranks across query distributions.

---

## 👨‍💻 Author

**Atharva Tamhankar**
* Full-Stack AI Engineer

---

## 📄 License

This project is licensed under the MIT License for educational and portfolio demonstration purposes.
