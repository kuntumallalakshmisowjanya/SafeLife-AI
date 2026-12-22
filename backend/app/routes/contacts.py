from datetime import datetime, timezone
from typing import Annotated

from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, status

from app.database.client import mongo
from app.routes.auth import get_current_user
from app.schemas.contacts import ContactCreate

router = APIRouter(prefix="/contacts", tags=["contacts"])


@router.get("")
async def list_contacts(current_user: Annotated[dict, Depends(get_current_user)]):
    cursor = mongo.database.emergency_contacts.find({"user_id": str(current_user["_id"])}).sort("created_at", -1)
    contacts = []
    async for document in cursor:
        document["id"] = str(document["_id"])
        document["name"] = document.get("contact_name", document.get("name", ""))
        document["phone"] = document.get("phone_number", document.get("phone", ""))
        document.pop("_id", None)
        contacts.append(document)
    return {"contacts": contacts}


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_contact(request: ContactCreate, current_user: Annotated[dict, Depends(get_current_user)]):
    now = datetime.now(timezone.utc)
    document = request.model_dump(by_alias=False)
    document.update({"user_id": str(current_user["_id"]), "created_at": now, "updated_at": now})
    result = await mongo.database.emergency_contacts.insert_one(document)
    document["id"] = str(result.inserted_id)
    document["name"] = document["contact_name"]
    document["phone"] = document["phone_number"]
    document.pop("_id", None)
    return document


@router.delete("/{contact_id}")
async def delete_contact(contact_id: str, current_user: Annotated[dict, Depends(get_current_user)]):
    try:
        object_id = ObjectId(contact_id)
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid contact identifier.") from exc
    result = await mongo.database.emergency_contacts.delete_one({"_id": object_id, "user_id": str(current_user["_id"])})
    if result.deleted_count == 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Emergency contact not found.")
    return {"deleted": True}
