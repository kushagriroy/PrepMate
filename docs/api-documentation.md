# API Documentation — AI Interview Copilot

Base URL: `/api/v1` (Swagger UI available at `/docs`, OpenAPI JSON at `/openapi.json`).

## Authentication

| Method | Endpoint | Description | Auth |
| --- | --- | --- | --- |
| `POST` | `/api/v1/auth/register` | Register candidate account, returns JWT | Public |
| `POST` | `/api/v1/auth/login` | Authenticate user, returns JWT | Public |
| `POST` | `/api/v1/auth/logout` | Acknowledge logout | Bearer JWT |
| `GET` | `/api/v1/auth/me` | Return authenticated user profile | Bearer JWT |

## Interviews

| Method | Endpoint | Description | Auth |
| --- | --- | --- | --- |
| `POST` | `/api/v1/interviews` | Create interview & generate questions | Bearer JWT |
| `GET` | `/api/v1/interviews` | Paginated & filtered interview history (`page`, `page_size`, `category`, `status`, `date_from`, `date_to`) | Bearer JWT |
| `GET` | `/api/v1/interviews/{id}` | Get interview details and questions | Owner / Admin |
| `POST` | `/api/v1/interviews/{id}/start` | Mark interview `in_progress` and emit `InterviewStarted` | Owner / Admin |
| `POST` | `/api/v1/interviews/{id}/submit` | Submit interview (`202 Accepted`), emit `InterviewSubmitted` | Owner / Admin |
| `DELETE` | `/api/v1/interviews/{id}` | Delete interview session and cascaded records | Owner / Admin |

## Questions & Answers

| Method | Endpoint | Description | Auth |
| --- | --- | --- | --- |
| `GET` | `/api/v1/interviews/{id}/questions` | List questions in sequence order | Owner / Admin |
| `POST` | `/api/v1/interviews/{id}/answers` | Submit text answer (`202 Accepted`) | Owner / Admin |
| `POST` | `/api/v1/interviews/{id}/audio` | Multipart audio upload (`file`, `question_id`) -> `202 Accepted` + `job_id` | Owner / Admin |
| `POST` | `/api/v1/interviews/{id}/next-question` | Generate adaptive difficulty-adjusted follow-up question | Owner / Admin |

## Processing & Reports

| Method | Endpoint | Description | Auth |
| --- | --- | --- | --- |
| `GET` | `/api/v1/interviews/{id}/status` | Poll pipeline stage, progress %, and background job states | Owner / Admin |
| `GET` | `/api/v1/jobs/{id}` | Inspect single `ProcessingJob` status and retry count | Owner / Admin |
| `GET` | `/api/v1/interviews/{id}/report` | Retrieve structured JSON performance report | Owner / Admin |
| `GET` | `/api/v1/interviews/{id}/report/pdf` | Download rendered PDF performance report | Owner / Admin |

## Analytics & Health

| Method | Endpoint | Description | Auth |
| --- | --- | --- | --- |
| `GET` | `/api/v1/analytics/dashboard` | User-scoped KPIs, weakest topics, trend, filler stats | Bearer JWT |
| `GET` | `/api/v1/analytics/performance` | Breakdown by category, difficulty, domain, score trend | Bearer JWT |
| `GET` | `/health` | Liveness probe | Public |
| `GET` | `/ready` | Database readiness probe | Public |
