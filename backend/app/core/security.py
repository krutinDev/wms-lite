from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

import hmac
import base64
import hashlib
import os

from jose import jwt

from app.core.config import settings


def hash_password(password: str) -> str:
    """Хэшируем пароль через scrypt.

    Формат хранения:
        scrypt$N$r$p$salt_b64$hash_b64
    """

    salt = os.urandom(16)
    N = 2**14
    r = 8
    p = 1
    dklen = 32

    key = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=N, r=r, p=p, dklen=dklen)
    salt_b64 = base64.urlsafe_b64encode(salt).decode("ascii")
    key_b64 = base64.urlsafe_b64encode(key).decode("ascii")

    return f"scrypt${N}${r}${p}${salt_b64}${key_b64}"


def verify_password(plain_password: str, hashed_password: str) -> bool:
    try:
        scheme, n, r, p, salt_b64, key_b64 = hashed_password.split("$", 5)
        if scheme != "scrypt":
            return False

        salt = base64.urlsafe_b64decode(salt_b64.encode("ascii"))
        expected = base64.urlsafe_b64decode(key_b64.encode("ascii"))

        key = hashlib.scrypt(
            plain_password.encode("utf-8"),
            salt=salt,
            n=int(n),
            r=int(r),
            p=int(p),
            dklen=len(expected),
        )
        return hmac.compare_digest(key, expected)
    except Exception:
        return False


def create_access_token(subject: str, extra: dict[str, Any] | None = None) -> str:
    """Создаём JWT токен.

    subject: обычно user_id (в строковом виде)
    """

    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode: dict[str, Any] = {"sub": subject, "exp": expire}
    if extra:
        to_encode.update(extra)
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def decode_token(token: str) -> dict[str, Any]:
    return jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
