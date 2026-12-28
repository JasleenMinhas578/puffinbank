from uuid import UUID

from fastapi import APIRouter, Depends

from app.db import get_conn
from app.deps import get_current_user
from app.schemas import AgentRequest, ChatRequest, DecisionRequest, DisputeRequest, OrderRequest
from app.services import agent, audit_view, cards, chat, disputes, fraud_model, investing, llm

router = APIRouter()


@router.post("/chat", tags=["ai"])
def ask(body: ChatRequest, user=Depends(get_current_user), conn=Depends(get_conn)):
    llm.check_budget(conn, user.id)
    return chat.answer(conn, user, body.question)


@router.post("/agent", tags=["ai"])
def run_agent(body: AgentRequest, user=Depends(get_current_user), conn=Depends(get_conn)):
    llm.check_budget(conn, user.id)
    return agent.run(conn, user, body.message, [turn.model_dump() for turn in body.history])


@router.get("/funds", tags=["investing"])
def funds(user=Depends(get_current_user), conn=Depends(get_conn)):
    return investing.list_funds(conn)


@router.get("/portfolio", tags=["investing"])
def portfolio(user=Depends(get_current_user), conn=Depends(get_conn)):
    return investing.get_portfolio(conn, user)


@router.post("/orders", tags=["investing"])
def order(body: OrderRequest, user=Depends(get_current_user), conn=Depends(get_conn)):
    return investing.place_order(conn, user, body.account_id, body.fund_id, body.side, body.amount_cents, body.idempotency_key)


@router.post("/cards/{card_id}/freeze", tags=["banking"])
def freeze(card_id: UUID, user=Depends(get_current_user), conn=Depends(get_conn)):
    return cards.freeze_card(conn, user, card_id)


@router.post("/cards/{card_id}/unfreeze-request", tags=["banking"])
def ask_to_unfreeze(card_id: UUID, user=Depends(get_current_user), conn=Depends(get_conn)):
    return cards.request_unfreeze(conn, user, card_id)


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
def audit(limit: int = 100, show: str = "all", role: str = "", days: int = 0, q: str = "",
          user=Depends(get_current_user), conn=Depends(get_conn)):
    return audit_view.list_audit(conn, user, limit, show, role, days, q[:100])


@router.get("/admin/model", tags=["admin"])
def model_overview(user=Depends(get_current_user), conn=Depends(get_conn)):
    return fraud_model.overview(conn, user)


@router.post("/admin/model/train", tags=["admin"])
def model_train(user=Depends(get_current_user), conn=Depends(get_conn)):
    return fraud_model.train(conn, user)


@router.post("/admin/model/use", tags=["admin"])
def model_use(version: int | None = None, user=Depends(get_current_user), conn=Depends(get_conn)):
    return fraud_model.choose(conn, user, version)


@router.get("/admin/summary", tags=["admin"])
def admin_summary(user=Depends(get_current_user), conn=Depends(get_conn)):
    return audit_view.summary(conn, user)
