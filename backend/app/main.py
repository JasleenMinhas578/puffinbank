"""PuffinBank API. A fictional demo bank: all data is synthetic.

Routers are thin: they read the request and call a service function. The
service layer holds the rules (role checks, ownership checks, money movement),
so the agent in slice 4 can call the same functions and get the same checks.
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.errors import AppError, app_error_handler
from app.routers import accounts, assistant, auth, fraud, transfers

app = FastAPI(
    title="PuffinBank API",
    description="Fictional demo, synthetic data. No real customers, accounts or money.",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[get_settings().frontend_origin],
    allow_methods=["GET", "POST"],
    allow_headers=["Authorization", "Content-Type"],
)
app.add_exception_handler(AppError, app_error_handler)

app.include_router(auth.router, tags=["auth"])
app.include_router(accounts.router, tags=["banking"])
app.include_router(transfers.router, tags=["banking"])
app.include_router(fraud.router, tags=["fraud"])
app.include_router(assistant.router)


@app.get("/health", tags=["meta"])
def health():
    return {"status": "ok"}
