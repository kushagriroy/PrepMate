# Deployment Guide

See [infrastructure/azure/README.md](../infrastructure/azure/README.md) for Azure AKS, ACR, PostgreSQL, and Blob Storage provisioning commands, and [README.md](../README.md) for local Docker Compose startup.

## Environment Modes

1. **Full Microservices (Docker Compose / AKS)**:
   - `KAFKA_ENABLED=true`, `REDIS_ENABLED=true`
   - `DATABASE_URL=postgresql+psycopg://...`
   - Separate `backend` API container and `ml-worker` consumer container.
2. **Standalone Local Dev (No Docker)**:
   - Uses local SQLite or PostgreSQL, local filesystem `./storage`, and in-process background task draining so every API workflow remains runnable without external brokers.
3. **LLM Evaluation**:
   - Set `LLM_PROVIDER=openai` (or `gemini`) and `LLM_API_KEY=<key>` for hybrid LLM + rule-based scoring.
   - Leave `LLM_PROVIDER=rule_based` (default) for deterministic offline scoring with zero external API keys required.
