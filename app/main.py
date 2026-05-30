from fastapi import FastAPI

from app.routers import vendors, criticality, dependencies

app = FastAPI(title="SaaS Sentinel — Vendor Registry", version="0.1.0")

app.include_router(vendors.router)
app.include_router(criticality.router)
app.include_router(dependencies.router)


@app.get("/health")
async def health():
    return {"status": "ok"}
