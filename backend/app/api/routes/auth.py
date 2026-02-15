from __future__ import annotations

from fastapi import APIRouter, Depends
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from app.core.deps import get_db, get_current_user
from app.core.responses import ok
from app.schemas.auth import RegisterRequest
from app.services.auth_service import AuthService


router = APIRouter()


@router.post("/register")
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    service = AuthService(db)
    user = service.register(email=payload.email, password=payload.password, full_name=payload.full_name)
    token = service.create_token_for_user(user)
    return ok({"token": {"access_token": token, "token_type": "bearer"}, "user": _user_dict(user)})


@router.post("/login")
def login(form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    service = AuthService(db)
    user = service.authenticate(email=form.username, password=form.password)
    token = service.create_token_for_user(user)
    return ok({"token": {"access_token": token, "token_type": "bearer"}, "user": _user_dict(user)})


@router.get("/me")
def me(user=Depends(get_current_user)):
    return ok(_user_dict(user))


def _user_dict(user):
    return {
        "id": user.id,
        "email": user.email,
        "full_name": user.full_name,
        "role": user.role,
        "is_active": user.is_active,
    }
