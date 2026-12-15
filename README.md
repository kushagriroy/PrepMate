# AI Interview Copilot — Backend & ML Data Processing Platform

A production-oriented, event-driven AI mock interview platform featuring FastAPI, PostgreSQL + Alembic, Apache Kafka (KRaft), Redis Streams with retry & dead-letter handling, a multi-stage ML/NLP pipeline (Faster-Whisper, Sentence Transformers / TF-IDF semantic similarity, hybrid rule + LLM evaluation, ReportLab PDF reports), a React + TypeScript + Tailwind + Recharts frontend, Docker Compose, Kubernetes manifests, and Azure AKS deployment configuration.

## Quick Start (Docker Compose)

1. Copy `.env.example` to `.env` and adjust secrets (`SECRET_KEY`, optional `LLM_API_KEY`):
   ```bash
   cp .env.example .env
   ```
2. Build and start all services (PostgreSQL, Redis, Kafka KRaft, FastAPI Backend, ML Worker, React Frontend):
   ```bash
   docker compose up --build
   ```
3. Access the application:
   - Frontend UI: `http://localhost:5173`
   - Backend Swagger API Docs: `http://localhost:8000/docs`
   - Seeded Demo Account: `demo.candidate@interviewcopilot.dev` / `DemoPass123!` (clearly marked `DEMO`)

## Local Development (Without Docker)

### Backend
```bash
cd backend
python -m venv .venv
# Activate (.venv\Scripts\activate on Windows or source .venv/bin/activate on Linux/macOS)
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

### Frontend
```bash
cd frontend
npm install
npm run dev
```

## Running Tests

### Backend (Pytest + HTTPX)
```bash
cd backend
pytest -v
```

### Frontend (Vitest + TypeScript Build)
```bash
cd frontend
npm run build
npm test
```

## Documentation
- [Architecture Overview](docs/architecture.md)
- [REST API Documentation](docs/api-documentation.md)
- [Deployment & Azure AKS Guide](infrastructure/azure/README.md)
