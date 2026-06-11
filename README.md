# AI Job Hunter v2.0

Full-stack job search and CV optimization platform powered by LangGraph multi-agent pipelines, ChromaDB RAG, and NVIDIA NIM / DeepSeek LLMs.

## Features

- **Job Search** — Multi-source scraping (Bumeran, LinkedIn, Greenhouse, Lever, Remotive)
- **JD Parser** — Intelligent job description extraction and structuring
- **CV Analyzer** — Resume parsing with PDF ingestion and semantic chunking
- **ATS Scorer** — ATS compatibility scoring with detailed breakdown
- **CV Optimizer** — AI-powered resume rewriting with tracked diffs
- **Cover Letter Generator** — Tailored cover letters in English and Spanish
- **Interview Prep** — Role-specific STAR-method interview questions
- **Skill Gap Analysis** — Compare your skills against job requirements
- **Career Coaching** — Personalized career development recommendations
- **CV Generator** — Build a complete CV from scratch via AI
- **AI Job Tracker** — Full CRUD application tracking pipeline
- **PDF Export** — Download optimized CVs and cover letters as PDF

## Architecture

```
┌─────────────────────────────────┐
│  Frontend (Next.js 16 + React 19) │  Port 3000
│  shadcn/ui + Tailwind CSS v4     │
└──────────────┬──────────────────┘
               │ REST + SSE
┌──────────────▼──────────────────┐
│  Backend (FastAPI + Gunicorn)   │  Port 8000
│  Python 3.14                     │
└──────┬────────┬────────┬────────┘
       │        │        │
  SQLite   ChromaDB   LLM Providers
 (Tortoise  (RAG)     (NVIDIA NIM /
  ORM)                 DeepSeek)
```

### LangGraph Pipeline

A 9-node multi-agent pipeline orchestrates the job hunting workflow:

```
job_search → jd_parser → cv_analyzer → ats_scorer → cv_optimizer
                                                       │
                                           ┌───────────┘
                                           ▼
                                      cover_letter
                                           │
                                           ▼
                                    interview_prep
                                           │
                                      ┌────┴────┐
                                      ▼         ▼
                                  skill_gap  career_coaching
```

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Frontend | Next.js 16, React 19, TypeScript, Tailwind CSS v4, shadcn/ui, Recharts, TanStack Query |
| Backend | FastAPI, Gunicorn, Uvicorn, Python 3.14 |
| AI / Agents | LangGraph, LangChain, NVIDIA NIM, DeepSeek, sentence-transformers |
| RAG / Vector DB | ChromaDB, `paraphrase-multilingual-MiniLM-L12-v2` embeddings, NVDIA reranker |
| Database | SQLite (Tortoise ORM) |
| PDF | PyMuPDF, fpdf2, Jinja2 |
| Scraping | Playwright |
| DevOps | Docker Compose, Shell scripts, systemd |

## Quick Start

### Prerequisites

- Python 3.12+ with `pip`
- Node.js 20+
- API key: [NVIDIA NIM](https://build.nvidia.com) (free tier) or [DeepSeek](https://platform.deepseek.com)

### 1. Clone & configure

```bash
git clone https://github.com/DiegoLopez0208/job-hunter.git
cd job-hunter
cp .env.example .env
# Edit .env with your API key
```

### 2. Backend setup

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 3. Frontend setup

```bash
cd frontend
npm install
```

### 4. Run

```bash
# Development (starts backend + LLM proxy + frontend)
./dev.sh

# Or use Docker
docker compose up
```

Open [http://localhost:3000](http://localhost:3000). API docs at [http://localhost:8000/docs](http://localhost:8000/docs).

## Environment Variables

See `.env.example` for the full list. Key variables:

| Variable | Description |
|----------|-------------|
| `LLM_API_KEY` | DeepSeek API key (OpenAI-compatible) |
| `LLM_BASE_URL` | DeepSeek base URL (default: `https://api.deepseek.com/v1`) |
| `LLM_MODEL` | Model name (e.g. `deepseek-v4-pro`, `z-ai/glm-5.1`) |
| `NVIDIA_API_KEY` | NVIDIA NIM API key for embeddings/reranking |
| `EMBEDDING_MODEL` | Sentence-transformers model for ChromaDB |
| `DATABASE_URL` | SQLite path (default: `sqlite://app.db`) |
| `CHROMA_PATH` | ChromaDB persistence path (default: `./chroma_db`) |
| `CORS_ORIGINS` | Allowed origins (default: `["http://localhost:3000"]`) |

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/api/health` | Health check |
| `GET` | `/api/models` | List available LLM models |
| `GET` | `/api/test-llm` | Test LLM connectivity |
| `POST` | `/api/cv/upload` | Upload CV PDF |
| `POST` | `/api/cv/generate` | Generate CV from scratch |
| `POST` | `/api/cv/export-pdf` | Export optimized CV as PDF |
| `POST` | `/api/cv/adapt-pdf` | Adapt CV for a specific job |
| `POST` | `/api/jobs/search` | Search jobs from multiple sources |
| `POST` | `/api/score/score` | Score CV against JD |
| `GET` | `/api/pipeline/run` | Run full LangGraph pipeline (SSE streaming) |
| `GET/POST` | `/api/applications/` | List / create tracked applications |
| `PUT/DELETE` | `/api/applications/{id}` | Update / delete application |

## License

MIT
