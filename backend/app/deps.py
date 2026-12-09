from fastapi import Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.config import get_settings
from app.database import get_db
from app.models import User, UserRole
from app.security import read_user_id


def get_current_user(request: Request, session: Session = Depends(get_db)) -> User:
    token = request.cookies.get(get_settings().cookie_name)
    if not token:
        raise HTTPException(status_code=401, detail="Sign in required.")
    user_id = read_user_id(token)
    if user_id is None:
        raise HTTPException(status_code=401, detail="Sign in required.")
    user = session.scalar(
        select(User)
        .where(User.id == user_id)
        .options(selectinload(User.organization), selectinload(User.team))
    )
    if user is None:
        raise HTTPException(status_code=401, detail="Sign in required.")
    return user


def require_employee(user: User = Depends(get_current_user)) -> User:
    if user.role != UserRole.employee:
        raise HTTPException(status_code=403, detail="You do not have access to this resource.")
    return user


def require_hr(user: User = Depends(get_current_user)) -> User:
    if user.role != UserRole.hr:
        raise HTTPException(status_code=403, detail="You do not have access to this resource.")
    return user
