from datetime import datetime, timezone

import bcrypt
from fastapi import APIRouter, HTTPException, Response, status
from pydantic import BaseModel, EmailStr, Field

from app.db.mongo import get_db
from app.dependencies import create_access_token

router = APIRouter(prefix="/api/auth", tags=["Auth"])


class RegisterPayload(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class LoginPayload(BaseModel):
    email: EmailStr
    password: str


@router.post("/register", status_code=status.HTTP_201_CREATED)
async def register(payload: RegisterPayload, response: Response):
    db = get_db()
    email = str(payload.email).lower()
    if await db.users.find_one({"email": email}):
        raise HTTPException(status_code=409, detail="An account with this email already exists.")

    password_hash = bcrypt.hashpw(payload.password.encode(), bcrypt.gensalt()).decode()
    now = datetime.now(timezone.utc)
    result = await db.users.insert_one(
        {
            "name": payload.name,
            "email": email,
            "password_hash": password_hash,
            "created_at": now,
            "updated_at": now,
        }
    )
    user_id = str(result.inserted_id)
    token = create_access_token(user_id)
    response.set_cookie(
        key="access_token",
        value=token,
        httponly=True,
        secure=False,
        samesite="lax",
        max_age=12 * 60 * 60,
    )
    return {"id": user_id, "name": payload.name, "email": email}


@router.post("/login")
async def login(payload: LoginPayload, response: Response):
    db = get_db()
    user = await db.users.find_one({"email": str(payload.email).lower()})
    if not user or not bcrypt.checkpw(
        payload.password.encode(),
        str(user["password_hash"]).encode(),
    ):
        raise HTTPException(status_code=401, detail="Invalid email or password.")

    user_id = str(user["_id"])
    token = create_access_token(user_id)
    response.set_cookie(
        key="access_token",
        value=token,
        httponly=True,
        secure=False,
        samesite="lax",
        max_age=12 * 60 * 60,
    )
    return {"id": user_id, "name": user["name"], "email": user["email"]}


@router.post("/logout")
async def logout(response: Response):
    response.delete_cookie("access_token")
    return {"status": "ok"}


from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Response, status
from pydantic import BaseModel, EmailStr, Field
from app.core.config import settings
from app.db.mongo import get_db
from app.dependencies import get_current_user
from app.services.auth_service import (
    create_access_token,
    hash_password,
    verify_password,
)

router = APIRouter(prefix="/api/auth", tags=["Authentication"])
COOKIE_NAME = "access_token"


class RegisterInput(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)


class LoginInput(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=1, max_length=128)


def set_auth_cookie(response: Response, user_id: str) -> None:
    token = create_access_token(user_id)
    response.set_cookie(
        key=COOKIE_NAME,
        value=token,
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite="lax",
        max_age=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        path="/",
    )


@router.post("/register", status_code=status.HTTP_201_CREATED)
async def register(payload: RegisterInput, response: Response):
    db = get_db()
    email = payload.email.strip().lower()
    existing = await db.users.find_one({"email": email})
    if existing:
        raise HTTPException(status_code=409, detail="Email is already registered.")

    now = datetime.now(timezone.utc)
    doc = {
        "full_name": payload.full_name.strip(),
        "email": email,
        "password_hash": hash_password(payload.password),
        "created_at": now,
    }
    res = await db.users.insert_one(doc)
    user_id = str(res.inserted_id)
    set_auth_cookie(response, user_id)
    return {"id": user_id, "full_name": doc["full_name"], "email": email, "created_at": now}


@router.post("/login")
async def login(payload: LoginInput, response: Response):
    db = get_db()
    email = payload.email.strip().lower()
    user = await db.users.find_one({"email": email})
    if not user or not verify_password(payload.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid email or password.")

    user_id = str(user["_id"])
    set_auth_cookie(response, user_id)
    return {
        "id": user_id,
        "full_name": user["full_name"],
        "email": user["email"],
        "created_at": user["created_at"],
    }


@router.post("/logout")
async def logout(response: Response):
    response.delete_cookie(key=COOKIE_NAME, path="/")
    return {"success": True}


@router.get("/me")
async def me(current_user: dict = Depends(get_current_user)):
    return current_user