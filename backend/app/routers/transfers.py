from fastapi import APIRouter, Depends

from app.db import get_conn
from app.deps import get_current_user
from app.schemas import TransferRequest
from app.services import transfers as transfers_service

router = APIRouter()


@router.post("/transfers")
def create_transfer(body: TransferRequest, user=Depends(get_current_user), conn=Depends(get_conn)):
    return transfers_service.create_transfer(
        conn,
        user,
        from_account_id=body.from_account_id,
        to_account_number=body.to_account_number,
        amount_cents=body.amount_cents,
        idempotency_key=body.idempotency_key,
        description=body.description,
    )
