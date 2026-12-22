from datetime import datetime, timezone
from uuid import uuid4
from typing import Annotated

from fastapi import APIRouter, Depends, Header, HTTPException, Response, status
from jose import JWTError, jwt
from bson import ObjectId
from pymongo.errors import DuplicateKeyError
from fastapi import Request

from app.core.config import get_settings
from app.core.limiter import limiter
from app.core.security import create_access_token, hash_password, verify_password
from app.database.client import mongo
from app.schemas.auth import LoginRequest, PasswordChangeRequest, RegisterRequest, TokenResponse, UserResponse

router = APIRouter(prefix="/auth", tags=["authentication"])


def database_required() -> None:
    if mongo.database is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="MongoDB is not configured. Configure MONGODB_URI to enable authentication.",
        )


async def get_current_user(authorization: Annotated[str | None, Header()] = None) -> dict:
    database_required()
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required.")
    token = authorization.removeprefix("Bearer ").strip()
    settings = get_settings()
    try:
        payload = jwt.decode(token, settings.jwt_secret_key, algorithms=[settings.jwt_algorithm])
        user_id = payload.get("sub")
    except JWTError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired token.") from exc
    if not user_id:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token subject.")
    if not ObjectId.is_valid(user_id):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token subject.")
    document = await mongo.database.users.find_one({"_id": ObjectId(user_id)})
    if not document:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User no longer exists.")
    if document.get("account_status", "active") != "active":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="This account is deactivated.")
    return document


async def get_optional_current_user(authorization: Annotated[str | None, Header()] = None) -> dict | None:
    if not authorization:
        return None
    return await get_current_user(authorization)


async def require_admin(current_user: Annotated[dict, Depends(get_current_user)]) -> dict:
    if current_user.get("role") != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Administrator access required.")
    return current_user


@router.post("/register", status_code=status.HTTP_201_CREATED)
@limiter.limit("5/minute")
async def register(request: Request, response: Response, registration: RegisterRequest) -> dict:
    database_required()
    normalized_email = str(registration.email).lower()
    existing = await mongo.database.users.find_one({"email": normalized_email})
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="An account already uses this email.")
    now = datetime.now(timezone.utc)
    document = {
        "name": registration.name.strip(),
        "email": normalized_email,
        "phone": registration.phone,
        "password_hash": hash_password(registration.password),
        "role": "user",
        "account_status": "active",
        "last_login_at": None,
        "created_at": now,
        "updated_at": now,
    }
    try:
        result = await mongo.database.users.insert_one(document)
    except DuplicateKeyError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="An account already uses this email.") from exc
    return {
        "access_token": create_access_token(str(result.inserted_id)),
        "token_type": "bearer",
    }


@router.post("/login", response_model=TokenResponse)
@limiter.limit("5/minute")
async def login(request: Request, response: Response, login_request: LoginRequest) -> TokenResponse:
    database_required()
    normalized_email = str(login_request.email).lower()
    document = await mongo.database.users.find_one({"email": normalized_email})
    now = datetime.now(timezone.utc)
    if (
        not document
        or not verify_password(login_request.password, document["password_hash"])
        or document.get("account_status", "active") != "active"
    ):
        await mongo.database.login_logs.insert_one({
            "user_id": document["_id"] if document else None,
            "login_at": now,
            "login_status": "failed",
            "session_id": str(uuid4()),
            "authentication_method": "password",
        })
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Incorrect email or password.")
    session_id = str(uuid4())
    await mongo.database.login_logs.insert_one({
        "user_id": document["_id"],
        "login_at": now,
        "login_status": "success",
        "session_id": session_id,
        "authentication_method": "password",
    })
    await mongo.database.users.update_one(
        {"_id": document["_id"]},
        {"$set": {"last_login_at": now, "updated_at": now}},
    )
    return TokenResponse(access_token=create_access_token(str(document["_id"]), session_id=session_id))


@router.get("/me", response_model=UserResponse)
async def me(current_user: Annotated[dict, Depends(get_current_user)]) -> dict:
    return {
        "id": str(current_user["_id"]),
        "name": current_user["name"],
        "email": current_user["email"],
        "role": current_user.get("role", "user"),
    }


@router.post("/change-password")
async def change_password(
    password_change: PasswordChangeRequest,
    current_user: Annotated[dict, Depends(get_current_user)],
) -> dict[str, str]:
    if not verify_password(password_change.current_password, current_user["password_hash"]):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Current password is incorrect.")
    await mongo.database.users.update_one(
        {"_id": current_user["_id"]},
        {
            "$set": {
                "password_hash": hash_password(password_change.new_password),
                "updated_at": datetime.now(timezone.utc),
            }
        },
    )
    return {"message": "Password updated."}
