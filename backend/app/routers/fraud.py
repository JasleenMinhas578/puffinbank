from uuid import UUID

from fastapi import APIRouter, Depends

from app.db import get_conn
from app.deps import get_current_user
from app.schemas import DecisionRequest
from app.services import fraud_review

router = APIRouter()


@router.get("/fraud/alerts")
def list_alerts(status: str = "open", user=Depends(get_current_user), conn=Depends(get_conn)):
    return fraud_review.list_alerts(conn, user, status)


@router.post("/fraud/alerts/{alert_id}/decision")
def decide_alert(alert_id: UUID, body: DecisionRequest, user=Depends(get_current_user), conn=Depends(get_conn)):
    return fraud_review.decide_alert(conn, user, alert_id, body.decision)
