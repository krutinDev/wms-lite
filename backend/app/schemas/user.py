from __future__ import annotations

from pydantic import BaseModel, EmailStr, Field

from app.models.user import Role


class UserOut(BaseModel):
    id: int
    email: EmailStr
    full_name: str | None
    role: Role
    is_active: bool


class UserUpdateRoleRequest(BaseModel):
    role: Role


class UserUpdateActiveRequest(BaseModel):
    is_active: bool
