from fastapi import APIRouter, Depends

from app.db import get_conn
from app.deps import get_current_user
from app.schemas import LoginRequest
from app.services import auth as auth_service

router = APIRouter()


@router.post("/auth/login")
def login(body: LoginRequest, conn=Depends(get_conn)):
    return auth_service.login(conn, body.email, body.password)


@router.get("/me")
def me(user=Depends(get_current_user), conn=Depends(get_conn)):
    return auth_service.get_me(conn, user)
