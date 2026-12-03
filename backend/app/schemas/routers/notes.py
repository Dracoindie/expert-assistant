from datetime import datetime, timezone
from typing import Optional
from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from app.db.mongo import get_db
from app.dependencies import get_current_user

router = APIRouter(prefix="/api/notes", tags=["Notes"])


class NoteCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=160)
    content: str = Field(..., min_length=1, max_length=10000)
    tags: list[str] = Field(default_factory=list)
    category_id: Optional[str] = None


class NoteUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=1, max_length=160)
    content: Optional[str] = Field(default=None, min_length=1, max_length=10000)
    tags: Optional[list[str]] = None
    category_id: Optional[str] = None


def serialize_note(doc: dict) -> dict:
    return {
        "id": str(doc["_id"]),
        "title": doc["title"],
        "content": doc["content"],
        "tags": doc.get("tags", []),
        "category_id": doc.get("category_id"),
        "owner_id": doc["owner_id"],
        "created_at": doc["created_at"],
        "updated_at": doc["updated_at"],
    }


@router.get("")
async def list_notes(current_user: dict = Depends(get_current_user)):
    db = get_db()
    cursor = db.notes.find({"owner_id": current_user["id"]}).sort("created_at", -1)
    docs = await cursor.to_list(length=200)
    return [serialize_note(d) for d in docs]


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_note(payload: NoteCreate, current_user: dict = Depends(get_current_user)):
    db = get_db()
    now = datetime.now(timezone.utc)
    doc = {
        **payload.model_dump(),
        "owner_id": current_user["id"],
        "created_at": now,
        "updated_at": now,
    }
    res = await db.notes.insert_one(doc)
    doc["_id"] = res.inserted_id
    return serialize_note(doc)


@router.patch("/{note_id}")
async def update_note(
    note_id: str,
    payload: NoteUpdate,
    current_user: dict = Depends(get_current_user),
):
    if not ObjectId.is_valid(note_id):
        raise HTTPException(status_code=400, detail="Invalid note ID.")
    updates = {k: v for k, v in payload.model_dump(exclude_unset=True).items()}
    if not updates:
        raise HTTPException(status_code=400, detail="No fields provided for update.")
    updates["updated_at"] = datetime.now(timezone.utc)

    db = get_db()
    doc = await db.notes.find_one_and_update(
        {"_id": ObjectId(note_id), "owner_id": current_user["id"]},
        {"$set": updates},
        return_document=True,
    )
    if not doc:
        raise HTTPException(status_code=404, detail="Note not found.")
    return serialize_note(doc)


@router.delete("/{note_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_note(note_id: str, current_user: dict = Depends(get_current_user)):
    if not ObjectId.is_valid(note_id):
        raise HTTPException(status_code=400, detail="Invalid note ID.")
    db = get_db()
    res = await db.notes.delete_one({"_id": ObjectId(note_id), "owner_id": current_user["id"]})
    if res.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Note not found.")