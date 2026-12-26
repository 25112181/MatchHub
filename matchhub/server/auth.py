"""Đăng nhập bằng mật khẩu băm PBKDF2 và mã phiên có hạn."""

from __future__ import annotations

import hashlib
import hmac
import secrets
from datetime import datetime, timedelta
from typing import Callable

from fastapi import Depends, Header, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from .db import Login, User, get_db

ROUNDS = 200_000


def hash_password(password: str, salt: str | None = None) -> str:
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), ROUNDS)
    return f"{salt}${digest.hex()}"


def check_password(password: str, stored: str) -> bool:
    return hmac.compare_digest(hash_password(password, stored.split("$")[0]), stored)


def sign_in(db: Session, username: str, password: str) -> tuple[str, User]:
    user = db.scalar(select(User).where(User.username == username))
    if user is None or not check_password(password, user.password):
        raise HTTPException(401, "Sai tên đăng nhập hoặc mật khẩu.")
    token = secrets.token_urlsafe(32)
    db.add(Login(token=token, user_id=user.id, expires=datetime.now() + timedelta(hours=8)))
    db.commit()
    return token, user


def current_user(authorization: str = Header(""), db: Session = Depends(get_db)) -> User:
    login = db.get(Login, authorization.removeprefix("Bearer "))
    if login is None or login.expires < datetime.now():
        raise HTTPException(401, "Phiên đăng nhập đã hết hạn. Hãy đăng nhập lại.")
    user = db.get(User, login.user_id)
    assert user is not None
    return user


def need(role: str) -> Callable[..., User]:
    def check(user: User = Depends(current_user)) -> User:
        if user.role != role:
            raise HTTPException(403, "Tài khoản này không có quyền dùng chức năng này.")
        return user

    return check
