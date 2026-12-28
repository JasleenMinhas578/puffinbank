"""Request bodies. FastAPI validates incoming JSON against these."""
from uuid import UUID

from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    email: str = Field(min_length=3, max_length=254)
    # bcrypt reads at most 72 bytes of a password.
    password: str = Field(min_length=1, max_length=72)


class TransferRequest(BaseModel):
    from_account_id: UUID
    to_account_number: str = Field(min_length=1, max_length=34)
    # An integer number of cents. The service checks it is positive.
    amount_cents: int
    idempotency_key: str = Field(min_length=8, max_length=100)


class DecisionRequest(BaseModel):
    decision: str = Field(pattern="^(approve|reject)$")
