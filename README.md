# AI Deal Intelligence Platform

MVP for an AI-assisted deal and document intelligence platform. Phase 1 includes deal management and the dashboard. Phase 2 adds document upload, local storage, extraction, metadata, preview, download, and deletion. Phase 3 adds local AI document indexing and RAG question answering with Ollama and ChromaDB. Phase 4 adds AI-powered risk extraction, review, filtering, and status management. Phase 5 completes the MVP with deterministic financial analytics.

## Stack

- Frontend: Next.js, React, TypeScript, Tailwind CSS, Recharts
- Backend: FastAPI, SQLAlchemy, SQLite locally, PostgreSQL-ready for production
- Documents: PyMuPDF, python-docx, Pandas, openpyxl
- AI: Ollama, ChromaDB, httpx
- Deployment: Vercel frontend, Render backend, optional Render PostgreSQL

## Project Structure

```text
frontend/          Next.js dashboard
backend/           FastAPI app, SQLAlchemy models, ingestion script
datasets/ma_data/  Sample M&A CSV
```

## Backend Setup

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

The API runs at `http://localhost:8000`. On startup it creates the configured database schema and seeds sample deals if the database is empty.

Useful endpoints:

```text
GET  /health
GET  /ready
GET  /api/deals
GET  /api/deals/metrics
GET  /api/deals/{deal_id}
POST /api/deals

POST   /api/documents/upload
GET    /api/documents/deal/{deal_id}
GET    /api/documents/{document_id}
GET    /api/documents/{document_id}/download
DELETE /api/documents/{document_id}
POST   /api/documents/{document_id}/index
GET    /api/documents/{document_id}/index-status

POST /api/deals/{deal_id}/index
POST /api/chat
GET  /api/ai/status

POST   /api/risks/analyze/document/{document_id}
POST   /api/risks/analyze/deal/{deal_id}
GET    /api/risks/deal/{deal_id}
GET    /api/risks/{risk_id}
PATCH  /api/risks/{risk_id}
DELETE /api/risks/{risk_id}

POST   /api/financials/upload
POST   /api/financials/from-document/{document_id}
GET    /api/financials/deal/{deal_id}
GET    /api/financials/deal/{deal_id}/overview
GET    /api/financials/{dataset_id}
DELETE /api/financials/{dataset_id}
GET    /api/financials/{dataset_id}/columns
PATCH  /api/financials/{dataset_id}/mapping
GET    /api/financials/{dataset_id}/preview
GET    /api/financials/{dataset_id}/summary
GET    /api/financials/{dataset_id}/trends
GET    /api/financials/{dataset_id}/comparison
GET    /api/financials/{dataset_id}/insights
```

## Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

The dashboard runs at `http://localhost:3000`.

## Dataset Ingestion

Import a CSV with the default Phase 1 mapping:

```bash
cd backend
PYTHONPATH=. python scripts/ingest_deals.py ../datasets/ma_data/sample_deals.csv
```

Expected columns:

```text
deal_name, acquirer, target, deal_value, currency, announcement_date,
completion_date, deal_type, status, industry, country, description
```

External datasets rarely agree on names. Adjust `DealColumnMapping` in `backend/app/services/ingestion.py` after inspecting the raw file.

## Environment

Copy `.env.example` into the backend or frontend as needed. Document upload uses `UPLOAD_DIR`, `MAX_UPLOAD_SIZE_MB`, and `ALLOWED_FILE_EXTENSIONS`.

Core deployment settings:

```text
ENVIRONMENT=development
DATABASE_URL=sqlite:///./data/app.db
CORS_ORIGINS=http://localhost:3000,http://127.0.0.1:3000
STORAGE_PROVIDER=local
UPLOAD_DIR=./uploads
NEXT_PUBLIC_API_URL=http://127.0.0.1:8000
```

For Render PostgreSQL, set `DATABASE_URL` to the internal database URL Render provides. Do not commit production credentials.

AI settings:

```text
AI_PROVIDER=ollama
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=qwen3:8b
OLLAMA_EMBEDDING_MODEL=nomic-embed-text
GROQ_API_KEY=
GROQ_BASE_URL=https://api.groq.com/openai/v1
GROQ_MODEL=openai/gpt-oss-120b
CHROMA_PERSIST_DIR=./chroma_db
CHROMA_COLLECTION_NAME=deal_documents
CHUNK_SIZE=1000
CHUNK_OVERLAP=200
RAG_TOP_K=5
RISK_ANALYSIS_BATCH_SIZE=5
RISK_MAX_RISKS_PER_BATCH=10
MAX_FINANCIAL_UPLOAD_SIZE_MB=25
FINANCIAL_PREVIEW_DEFAULT_LIMIT=50
FINANCIAL_PREVIEW_MAX_LIMIT=200
```

Before indexing or chatting, install and run Ollama locally, then pull the configured models:

```bash
ollama pull qwen3:8b
ollama pull nomic-embed-text
```

To use Groq for AI answers and risk analysis, set these in `backend/.env`:

```text
AI_PROVIDER=groq
GROQ_API_KEY=<your Groq API key>
GROQ_MODEL=openai/gpt-oss-120b
```

Groq is used for LLM generation. Document indexing and vector search still use Ollama embeddings through `OLLAMA_EMBEDDING_MODEL`, so keep Ollama available when indexing or asking questions over indexed documents.

## Render Deployment

1. Push the repository to GitHub.
2. Create a PostgreSQL database on Render.
3. Create a Render Web Service from the repository.
4. Use `render.yaml`, or configure manually:
   - Build command: `pip install -r backend/requirements.txt`
   - Start command: `cd backend && uvicorn app.main:app --host 0.0.0.0 --port $PORT`
   - Health check path: `/health`
5. Set backend environment variables:
   - `ENVIRONMENT=production`
   - `DATABASE_URL=<Render PostgreSQL internal database URL>`
   - `CORS_ORIGINS=https://your-vercel-app.vercel.app`
   - `STORAGE_PROVIDER=local`
   - `UPLOAD_DIR=/opt/render/project/src/uploads`
   - `CHROMA_PERSIST_DIR=/opt/render/project/src/chroma_db`
   - AI settings if available: `AI_PROVIDER=groq`, `GROQ_API_KEY=<Groq API key>`, `GROQ_MODEL=openai/gpt-oss-120b`, plus `OLLAMA_BASE_URL=<reachable Ollama URL>` and `OLLAMA_EMBEDDING_MODEL=nomic-embed-text` for embeddings
6. For durable uploaded files and Chroma indexes, attach a Render persistent disk and point `UPLOAD_DIR` and `CHROMA_PERSIST_DIR` at disk-backed paths.
7. Verify `https://your-render-service.onrender.com/health` and `/ready`.

## Vercel Deployment

1. Import the repository into Vercel.
2. Set Project Root Directory to `frontend`.
3. Set `NEXT_PUBLIC_API_URL=https://your-render-service.onrender.com`.
4. Deploy the frontend.
5. Add the Vercel URL to backend `CORS_ORIGINS`.
6. Redeploy the backend after updating CORS.

## Production AI

The Render backend will not automatically reach an Ollama process running on your laptop. AI features are optional:

- Without a reachable AI provider, deal management, documents, risks CRUD, and financial analytics continue to work.
- `AI_PROVIDER=groq` uses Groq for chat answers and risk extraction.
- Document indexing and vector search require a reachable Ollama embedding endpoint because this MVP stores Chroma vectors generated from `OLLAMA_EMBEDDING_MODEL`.
- To use Ollama for everything, configure `AI_PROVIDER=ollama` and `OLLAMA_BASE_URL` to a reachable Ollama server.

## Storage Strategy

`STORAGE_PROVIDER=local` is the only implemented provider in this MVP. In production, local storage should be backed by a Render persistent disk. A future object storage provider can be added behind `backend/app/services/storage_service.py` without rewriting document or financial upload logic.

## Implemented Scope

Implemented:

- Monorepo project structure
- FastAPI app with CORS and health check
- SQLite and SQLAlchemy setup
- Company and Deal models
- Sample data seeding
- Configurable CSV ingestion script
- Deal list, create, detail, and metrics endpoints
- Basic responsive dashboard with cards, filters, table, badges, and chart
- Deal workspace route at `/deals/{id}`
- Document model related to deals
- Safe local document storage under `backend/uploads/deals/{deal_id}`
- PDF, DOCX, CSV, and XLSX extraction
- Document upload, list, detail, download, and delete endpoints
- Documents tab with upload, status, preview, download, and delete actions
- Separate document indexing status fields
- Deterministic text chunking service
- Ollama embedding and generation services
- Persistent ChromaDB vector store scoped by `deal_id`
- Document index/re-index endpoints and UI controls
- Deal-wide document indexing endpoint
- RAG chat endpoint returning grounded answers and sources
- AI Assistant tab in the deal workspace
- Risk model and `/api/risks` endpoints
- Ollama-backed structured risk extraction with JSON validation
- Deterministic risk deduplication for repeat analysis
- Risks tab with summary cards, filters, detail view, delete, and status management
- Analyze Deal and Analyze Document risk actions
- Financial dataset model and `/api/financials` endpoints
- Direct CSV/XLSX financial uploads and dataset creation from existing CSV/XLSX documents
- Column mapping for canonical financial fields
- Deterministic summaries, trends, company comparison, ratios, and rule-based insights
- Financials tab with upload, dataset selector, mapping controls, KPI cards, charts, insights, and preview

The MVP is complete through Phase 5. No autonomous agents, web research, arbitrary code execution, or paid APIs are used.
