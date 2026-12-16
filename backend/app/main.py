from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.core.config import settings
from app.routes import auth, shops, uploads 

app = FastAPI(title="forecastiq")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGIN,
    allow_credentials=True,
    allow_methods=["POST", "GET", "PATCH"],
    allow_headers=["Authorization", "Content-Type"]
)

app.include_router(auth.router)
app.include_router(shops.router)
app.include_router(uploads.router)

@app.exception_handler(RequestValidationError)
async def validation_error_without_input(request: Request, exc: RequestValidationError) -> JSONResponse:
    errors = [{"type": e["type"], "loc": e["loc"], "msg": e["msg"]} for e in exc.errors()]
    return JSONResponse(status_code=422, content={"detail": errors})

@app.get("/health")
def health():
    return {"status": "ok"}