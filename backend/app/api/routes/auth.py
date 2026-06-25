"""
Authentication routes - login, current user, user management.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.security import (
    CurrentUser,
    Role,
    create_access_token,
    get_current_user,
    hash_password,
    require_roles,
    verify_password,
)
from app.models.user import User
from app.schemas.auth import LoginRequest, TokenResponse, UserCreate, UserOut

router = APIRouter()


@router.post("/token", response_model=TokenResponse, summary="OAuth2 token (login)")
def login_token(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
):
    """OAuth2 password flow (used by Swagger UI)."""
    user = db.query(User).filter(User.email == form_data.username).first()
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="User inactive")
    role = Role(user.role)
    token = create_access_token(user.email, role)
    return TokenResponse(
        access_token=token,
        expires_in=settings.JWT_EXPIRES_MINUTES * 60,
        role=role,
        user_id=user.id,
        full_name=user.full_name,
    )


@router.post("/login", response_model=TokenResponse, summary="JSON login")
def login_json(payload: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email).first()
    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    role = Role(user.role)
    token = create_access_token(user.email, role)
    return TokenResponse(
        access_token=token,
        expires_in=settings.JWT_EXPIRES_MINUTES * 60,
        role=role,
        user_id=user.id,
        full_name=user.full_name,
    )


@router.get("/me", response_model=UserOut, summary="Get current user")
def me(user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)):
    u = db.query(User).filter(User.id == user.id).first()
    return u


@router.post("/users", response_model=UserOut, status_code=201, summary="Create user (Admin only)")
def create_user(
    payload: UserCreate,
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(require_roles(Role.ADMIN)),
):
    if db.query(User).filter(User.email == payload.email).first():
        raise HTTPException(status_code=400, detail="Email already exists")
    u = User(
        email=payload.email,
        full_name=payload.full_name,
        hashed_password=hash_password(payload.password),
        role=payload.role.value,
    )
    db.add(u)
    db.commit()
    db.refresh(u)
    return u
