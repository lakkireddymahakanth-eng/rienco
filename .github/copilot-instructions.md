# Copilot Instructions

Follow `AGENTS.md` as the source of truth for the SunPath AI build.

- Keep discount logic in `apps/api/services/discount_engine.py`.
- Keep AI payload minimization in `apps/api/services/data_minimization.py`.
- Keep state-machine state names centralized in `apps/api/services/states.py` and the frontend shared type.
- Do not leak `Quote.cost_basis` to AI or customer-facing payloads.
