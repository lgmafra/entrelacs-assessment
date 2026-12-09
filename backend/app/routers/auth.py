from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.config import get_settings
from app.database import get_db
from app.deps import get_current_user
from app.models import User
from app.schemas import LoginIn, UserOut
from app.security import create_access_token, verify_password

router = APIRouter(prefix="/auth", tags=["auth"])


def user_out(user: User) -> UserOut:
    return UserOut(
        id=user.id,
        name=user.name,
        email=user.email,
        role=user.role.value,
        organization_name=user.organization.name,
        team_name=user.team.name if user.team is not None else None,
    )


@router.post("/login", response_model=UserOut)
def login(payload: LoginIn, response: Response, session: Session = Depends(get_db)) -> UserOut:
    email = payload.email.strip().lower()
    user = session.scalar(
        select(User)
        .where(User.email == email)
        .options(selectinload(User.organization), selectinload(User.team))
    )
    password_hash = user.password_hash if user is not None else None
    password_ok = verify_password(payload.password, password_hash)
    if user is None or not password_ok:
        raise HTTPException(status_code=401, detail="Invalid email or password.")

    settings = get_settings()
    response.set_cookie(
        key=settings.cookie_name,
        value=create_access_token(user.id),
        httponly=True,
        samesite="lax",
        secure=settings.cookie_secure,
        max_age=settings.jwt_ttl_seconds,
        path="/",
    )
    return user_out(user)


@router.post("/logout", status_code=204)
def logout(response: Response) -> None:
    settings = get_settings()
    response.delete_cookie(
        key=settings.cookie_name,
        path="/",
        samesite="lax",
        secure=settings.cookie_secure,
        httponly=True,
    )


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)) -> UserOut:
    return user_out(user)
