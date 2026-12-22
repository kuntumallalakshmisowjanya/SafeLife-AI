from datetime import datetime, timezone
from hashlib import sha256
from uuid import uuid4

import httpx
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from app.core.config import get_settings
from app.database.client import mongo
from app.routes.auth import get_current_user

router = APIRouter(prefix="/notifications", tags=["notifications"])


class NotificationPrepareRequest(BaseModel):
    recipient: str = Field(min_length=7, max_length=30)
    message: str = Field(min_length=5, max_length=1600)
    request_id: str | None = None


class NotificationSendRequest(BaseModel):
    notification_id: str
    recipient: str
    message: str
    approval_confirmed: bool


@router.post("/prepare")
async def prepare_notification(request: NotificationPrepareRequest, current_user: dict = Depends(get_current_user)):
    if mongo.database is None:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="MongoDB is not configured.")
    if request.request_id:
        owned_request = await mongo.database.emergency_requests.find_one({
            "request_id": request.request_id,
            "user_id": str(current_user["_id"]),
        }, {"_id": 1})
        if not owned_request:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Emergency request not found.")
    notification_id = str(uuid4())
    preview = {
        "notification_id": notification_id,
        "recipient": request.recipient,
        "message": request.message,
        "status": "prepared",
        "requires_approval": True,
    }
    now = datetime.now(timezone.utc)
    await mongo.database.notifications.insert_one({
        "_id": notification_id,
        "user_id": str(current_user["_id"]),
        "emergency_request_id": request.request_id,
        "request_id": request.request_id,
        "notification_type": "sms",
        "recipient_hash": sha256(request.recipient.encode("utf-8")).hexdigest(),
        "message_hash": sha256(request.message.encode("utf-8")).hexdigest(),
        "approval_status": "pending",
        "delivery_status": "prepared",
        "created_at": now,
        "updated_at": now,
    })
    return preview


@router.post("/send")
async def send_notification(request: NotificationSendRequest, current_user: dict = Depends(get_current_user)):
    if not request.approval_confirmed:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Explicit notification approval is required.")
    if mongo.database is None:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="MongoDB is not configured.")
    prepared = await mongo.database.notifications.find_one({
        "_id": request.notification_id,
        "user_id": str(current_user["_id"]),
    })
    if not prepared:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Prepared notification not found.")
    if prepared.get("approval_status") != "pending":
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Notification was already handled.")
    if (
        prepared.get("recipient_hash") != sha256(request.recipient.encode("utf-8")).hexdigest()
        or prepared.get("message_hash") != sha256(request.message.encode("utf-8")).hexdigest()
    ):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Message differs from the reviewed notification.")
    settings = get_settings()
    if not settings.twilio_account_sid or not settings.twilio_auth_token or not settings.twilio_from_number:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Twilio is not configured. Notification was not sent.")
    now = datetime.now(timezone.utc)
    claim = await mongo.database.notifications.update_one(
        {"_id": request.notification_id, "user_id": str(current_user["_id"]), "approval_status": "pending"},
        {"$set": {"approval_status": "approved", "delivery_status": "sending", "updated_at": now}},
    )
    if claim.modified_count != 1:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Notification was already handled.")
    url = f"https://api.twilio.com/2010-04-01/Accounts/{settings.twilio_account_sid}/Messages.json"
    try:
        async with httpx.AsyncClient(timeout=15) as client:
            response = await client.post(
                url,
                auth=(settings.twilio_account_sid, settings.twilio_auth_token),
                data={"To": request.recipient, "From": settings.twilio_from_number, "Body": request.message},
            )
    except httpx.RequestError as exc:
        await mongo.database.notifications.update_one(
            {"_id": request.notification_id, "user_id": str(current_user["_id"])},
            {"$set": {"delivery_status": "failed", "updated_at": datetime.now(timezone.utc)}},
        )
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="Notification provider could not be reached.") from exc
    if response.status_code >= 400:
        await mongo.database.notifications.update_one(
            {"_id": request.notification_id, "user_id": str(current_user["_id"])},
            {"$set": {"delivery_status": "failed", "updated_at": datetime.now(timezone.utc)}},
        )
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="Twilio rejected the notification.")
    payload = response.json()
    notification_id = payload.get("sid", str(uuid4()))
    await mongo.database.notifications.update_one(
        {"_id": request.notification_id, "user_id": str(current_user["_id"]), "approval_status": "approved"},
        {"$set": {
            "delivery_status": payload.get("status", "unknown"),
            "provider": "twilio",
            "provider_reference": notification_id,
            "updated_at": now,
        }},
    )
    return {"notification_id": request.notification_id, "status": payload.get("status", "unknown"), "provider": "twilio"}


@router.get("/status/{notification_id}")
async def notification_status(notification_id: str, current_user: dict = Depends(get_current_user)):
    if mongo.database is None:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="MongoDB is not configured.")
    document = await mongo.database.notifications.find_one({
        "_id": notification_id,
        "user_id": str(current_user["_id"]),
    })
    if not document:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Notification not found.")
    document["_id"] = str(document["_id"])
    document.pop("message", None)
    document.pop("recipient", None)
    return document
