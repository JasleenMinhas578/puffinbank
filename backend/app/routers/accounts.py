from uuid import UUID

from fastapi import APIRouter, Depends

from app.db import get_conn
from app.deps import get_current_user
from app.services import accounts as accounts_service

router = APIRouter()


@router.get("/accounts")
def list_accounts(user=Depends(get_current_user), conn=Depends(get_conn)):
    return accounts_service.list_accounts(conn, user)


@router.get("/accounts/{account_id}/transactions")
def list_transactions(
    account_id: UUID, limit: int = 50, user=Depends(get_current_user), conn=Depends(get_conn)
):
    return accounts_service.list_transactions(conn, user, account_id, limit)
