from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.core.database import engine, Base

Base.metadata.create_all(bind=engine)

app = FastAPI(title="forecastiq")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGIN,
    allow_credentials=True,
    allow_methods=["POST", "GET", "PATCH"],
    allow_headers=["Authorization", "Content-Type"]
)

@app.get("/health")
def health():
    return {"status": "ok"}