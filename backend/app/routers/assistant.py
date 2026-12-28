from uuid import UUID

from fastapi import APIRouter, Depends

from app.db import get_conn
from app.deps import get_current_user
from app.schemas import AgentRequest, ChatRequest, DecisionRequest, DisputeRequest
from app.services import agent, audit_view, cards, chat, disputes

router = APIRouter()


@router.post("/chat", tags=["ai"])
def ask(body: ChatRequest, user=Depends(get_current_user), conn=Depends(get_conn)):
    return chat.answer(conn, user, body.question)


@router.post("/agent", tags=["ai"])
def run_agent(body: AgentRequest, user=Depends(get_current_user), conn=Depends(get_conn)):
    return agent.run(conn, user, body.message, [turn.model_dump() for turn in body.history])


@router.post("/cards/{card_id}/freeze", tags=["banking"])
def freeze(card_id: UUID, user=Depends(get_current_user), conn=Depends(get_conn)):
    return cards.freeze_card(conn, user, card_id)


@router.post("/cards/{card_id}/unfreeze", tags=["banking"])
def unfreeze(card_id: UUID, user=Depends(get_current_user), conn=Depends(get_conn)):
    return cards.unfreeze_card(conn, user, card_id)


@router.post("/disputes", tags=["banking"])
def open_dispute(body: DisputeRequest, user=Depends(get_current_user), conn=Depends(get_conn)):
    return disputes.open_dispute(conn, user, body.transaction_id, body.reason)


@router.get("/approvals", tags=["approvals"])
def list_approvals(status: str = "pending", user=Depends(get_current_user), conn=Depends(get_conn)):
    return cards.list_approvals(conn, user, status)


@router.post("/approvals/{approval_id}/decision", tags=["approvals"])
def decide_approval(approval_id: UUID, body: DecisionRequest, user=Depends(get_current_user), conn=Depends(get_conn)):
    return cards.decide_approval(conn, user, approval_id, body.decision)


@router.get("/admin/audit", tags=["admin"])
def audit(limit: int = 100, user=Depends(get_current_user), conn=Depends(get_conn)):
    return audit_view.list_audit(conn, user, limit)
