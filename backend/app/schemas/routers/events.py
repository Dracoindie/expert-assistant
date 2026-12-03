from datetime import datetime, timezone
from typing import Optional
from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from app.db.mongo import get_db
from app.dependencies import get_current_user

router = APIRouter(prefix="/api/events", tags=["Events"])


class EventCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=160)
    description: Optional[str] = Field(default=None, max_length=1000)
    starts_at: str
    ends_at: Optional[str] = None
    location: Optional[str] = Field(default=None, max_length=160)


class EventUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=1, max_length=160)
    description: Optional[str] = Field(default=None, max_length=1000)
    starts_at: Optional[str] = None
    ends_at: Optional[str] = None
    location: Optional[str] = Field(default=None, max_length=160)


def serialize_event(doc: dict) -> dict:
    return {
        "id": str(doc["_id"]),
        "title": doc["title"],
        "description": doc.get("description"),
        "starts_at": doc["starts_at"],
        "ends_at": doc.get("ends_at"),
        "location": doc.get("location"),
        "owner_id": doc["owner_id"],
        "created_at": doc["created_at"],
    }


@router.get("")
async def list_events(current_user: dict = Depends(get_current_user)):
    db = get_db()
    cursor = db.events.find({"owner_id": current_user["id"]}).sort("starts_at", 1)
    docs = await cursor.to_list(length=200)
    return [serialize_event(d) for d in docs]


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_event(payload: EventCreate, current_user: dict = Depends(get_current_user)):
    db = get_db()
    now = datetime.now(timezone.utc)
    doc = {
        **payload.model_dump(),
        "owner_id": current_user["id"],
        "created_at": now,
    }
    res = await db.events.insert_one(doc)
    doc["_id"] = res.inserted_id
    return serialize_event(doc)


@router.patch("/{event_id}")
async def update_event(
    event_id: str,
    payload: EventUpdate,
    current_user: dict = Depends(get_current_user),
):
    if not ObjectId.is_valid(event_id):
        raise HTTPException(status_code=400, detail="Invalid event ID.")
    updates = {k: v for k, v in payload.model_dump(exclude_unset=True).items()}
    if not updates:
        raise HTTPException(status_code=400, detail="No fields provided for update.")

    db = get_db()
    doc = await db.events.find_one_and_update(
        {"_id": ObjectId(event_id), "owner_id": current_user["id"]},
        {"$set": updates},
        return_document=True,
    )
    if not doc:
        raise HTTPException(status_code=404, detail="Event not found.")
    return serialize_event(doc)


@router.delete("/{event_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_event(event_id: str, current_user: dict = Depends(get_current_user)):
    if not ObjectId.is_valid(event_id):
        raise HTTPException(status_code=400, detail="Invalid event ID.")
    db = get_db()
    res = await db.events.delete_one({"_id": ObjectId(event_id), "owner_id": current_user["id"]})
    if res.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Event not found.")