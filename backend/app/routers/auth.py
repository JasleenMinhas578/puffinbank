from fastapi import APIRouter, Depends

from app.db import get_conn
from app.deps import get_current_user, get_visitor
from app.schemas import ChatRequest, LoginRequest, PinRequest
from app.services import chat
from app.services import auth as auth_service

router = APIRouter()


@router.post("/auth/login")
def login(body: LoginRequest, conn=Depends(get_conn), visitor=Depends(get_visitor)):
    return auth_service.login(conn, body.email, body.password, visitor)


@router.post("/auth/logout")
def logout(user=Depends(get_current_user), conn=Depends(get_conn)):
    return auth_service.logout(conn, user)


@router.post("/auth/pin")
def pin(body: PinRequest, conn=Depends(get_conn)):
    return auth_service.verify_pin(conn, body.email, body.pin)


@router.post("/public/chat", tags=["ai"])
def public_chat(body: ChatRequest, conn=Depends(get_conn), visitor=Depends(get_visitor)):
    """The support chat on the landing page. No login: general questions only."""
    return chat.answer_public(conn, body.question, visitor)


@router.get("/me")
def me(user=Depends(get_current_user), conn=Depends(get_conn)):
    return {**auth_service.get_me(conn, user), "limited": user.limited}
