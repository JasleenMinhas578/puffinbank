"""Request bodies. FastAPI validates incoming JSON against these."""
from uuid import UUID

from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    email: str = Field(min_length=3, max_length=254)
    # bcrypt reads at most 72 bytes of a password.
    password: str = Field(min_length=1, max_length=72)


class PinRequest(BaseModel):
    email: str = Field(min_length=3, max_length=254)
    pin: str = Field(pattern=r"^\d{4,6}$")


class TransferRequest(BaseModel):
    from_account_id: UUID
    to_account_number: str = Field(min_length=1, max_length=34)
    # An integer number of cents. The service checks it is positive.
    amount_cents: int
    idempotency_key: str = Field(min_length=8, max_length=100, pattern=r"^[A-Za-z0-9._:-]+$")
    description: str = Field(default="", max_length=80, pattern=r"^[^\x00-\x1f]*$")


class OrderRequest(BaseModel):
    account_id: UUID
    fund_id: UUID
    side: str = Field(pattern="^(buy|sell)$")
    amount_cents: int
    idempotency_key: str = Field(min_length=8, max_length=100, pattern=r"^[A-Za-z0-9._:-]+$")


class DecisionRequest(BaseModel):
    decision: str = Field(pattern="^(approve|reject)$")


class ChatRequest(BaseModel):
    question: str = Field(min_length=1, max_length=500)


class AgentTurn(BaseModel):
    role: str = Field(pattern="^(user|assistant)$")
    content: str = Field(max_length=4000)


class AgentRequest(BaseModel):
    message: str = Field(min_length=1, max_length=1000)
    history: list[AgentTurn] = Field(default_factory=list, max_length=12)


class DisputeRequest(BaseModel):
    transaction_id: UUID
    reason: str = Field(min_length=5, max_length=500)
