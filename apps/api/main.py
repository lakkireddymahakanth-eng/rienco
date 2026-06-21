from fastapi import FastAPI

from routers.appointments import router as appointments_router
from routers.consent import router as consent_router
from routers.customers import router as customers_router
from routers.discounts import router as discounts_router
from routers.inbound import router as inbound_router
from routers.profiles import router as profiles_router
from routers.quotes import router as quotes_router
from routers.sequences import router as sequences_router
from routers.strategy import router as strategy_router

app = FastAPI(title="SunPath AI API")

app.include_router(customers_router, prefix="/customers", tags=["customers"])
app.include_router(quotes_router, prefix="/quotes", tags=["quotes"])
app.include_router(profiles_router, prefix="/profiles", tags=["profiles"])
app.include_router(strategy_router, prefix="/strategy", tags=["strategy"])
app.include_router(sequences_router, prefix="/sequences", tags=["sequences"])
app.include_router(discounts_router, prefix="/discounts", tags=["discounts"])
app.include_router(consent_router, prefix="/consent", tags=["consent"])
app.include_router(inbound_router, prefix="/inbound", tags=["inbound"])
app.include_router(appointments_router, prefix="/appointments", tags=["appointments"])


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
