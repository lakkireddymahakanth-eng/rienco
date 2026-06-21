# Decisions Log

- 2026-06-21: Bootstrapped a monorepo scaffold for the SunPath AI project with separate frontend and backend areas, using FastAPI + SQLAlchemy for the API and Next.js for the web app.
- 2026-06-21: Added the initial database scaffold as SQLAlchemy model files under `apps/api/models`, plus a seed helper for representative customers, quotes, and sequence state.
- 2026-06-21: Added ghost-risk tests to lock in the cold-start heuristic and event deltas before building scheduler or consent logic.
- 2026-06-21: Implemented the GDPR slice with explicit service-layer consent withdrawal and customer erasure, using SQLite-backed tests to prove immediate sequence cancellation and full row cleanup.
