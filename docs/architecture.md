# System Architecture — AI Interview Copilot

## 1. High-Level Architecture

```mermaid
flowchart TB
    User["Candidate Browser (React + TypeScript + MediaRecorder)"] -->|HTTPS / JWT| Nginx["Frontend Nginx / Ingress"]
    Nginx -->|/api/v1/*| API["FastAPI Backend"]
    API -->|SQLAlchemy + Alembic| PG[("PostgreSQL")]
    API -->|Local FS / Azure Blob| Storage[("Audio & Report Storage")]
    API -->|DomainEvent| Kafka["Apache Kafka (KRaft)"]
    Kafka -->|Consumer Group| Dispatcher["Kafka Event Dispatcher"]
    Dispatcher -->|XADD| Redis["Redis Streams (interview:jobs)"]
    Redis -->|XREADGROUP / XACK| Worker["ML Processing Worker"]
    Worker -->|Step 1| Whisper["Faster-Whisper STT"]
    Worker -->|Step 2| Cleaner["Text Cleaner & Observable Speech Metrics"]
    Worker -->|Step 3| NLP["Semantic Similarity & Concept Extraction"]
    Worker -->|Step 4| Eval["Hybrid Rule + LLM Evaluator"]
    Worker -->|Step 5| Report["Report Builder & ReportLab PDF"]
    Worker -->|Max Retries Exceeded| DLQ["Redis DLQ (interview:jobs:dlq)"]
```

## 2. Event-Driven Processing Flow

1. **Interview Lifecycle (`InterviewStarted`)**: Emitted when a user starts an interview (`POST /api/v1/interviews/{id}/start`).
2. **Audio Ingestion (`AudioUploaded`)**: `POST /api/v1/interviews/{id}/audio` validates file extension, MIME type, size limit, and magic header bytes, stores audio in Local FS or Azure Blob Storage, persists `Answer`, publishes `AudioUploaded`, and returns `202 Accepted` immediately.
3. **Transcription (`TranscriptGenerated`)**: Worker transcribes audio via `Faster-Whisper` preserving segment timestamps (`raw_transcript` preserved unmodified), then emits `TranscriptGenerated`.
4. **Preprocessing & Hybrid Evaluation**: Worker cleans text (`cleaned_transcript`), computes observable speech metrics (word count, sentence count, filler frequency, WPM), extracts keywords and concept similarity, and runs the weighted scoring engine (Technical 40%, Communication 25%, Relevance 20%, Structure 15%, or STAR-adapted weights for HR/Behavioral).
5. **Report Generation (`InterviewSubmitted` -> `ReportGenerated`)**: Submitting an interview triggers `report_generation`, builds the JSON report in `reports`, renders a multi-page PDF with embedded charts, and updates interview status to `completed`.

## 3. Reliability & Idempotency

- `processing_jobs` enforces a database unique constraint on `(event_id, job_type)`.
- Re-delivery of an already `completed` job is safely skipped (`skipped_idempotent`).
- Transient failures increment `retry_count` and re-enqueue up to `WORKER_MAX_RETRIES`, after which poison messages route to `interview:jobs:dlq` and mark the job `dead_lettered`.
