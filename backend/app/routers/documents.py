from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from bson import ObjectId
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from pydantic import BaseModel

from app.core.config import settings
from app.db.mongo import get_db
from app.dependencies import get_current_user

router = APIRouter(prefix="/api/documents", tags=["Documents"])


class DocumentUpdate(BaseModel):
    title: Optional[str] = None


def serialize_document(doc: dict) -> dict:
    return {
        "id": str(doc["_id"]),
        "title": doc["title"],
        "filename": doc["filename"],
        "content_type": doc["content_type"],
        "size": doc["size"],
        "owner_id": doc["owner_id"],
        "created_at": doc["created_at"],
    }


@router.get("")
async def list_documents(current_user: dict = Depends(get_current_user)):
    db = get_db()
    cursor = db.documents.find({"owner_id": current_user["id"]}).sort("created_at", -1)
    docs = await cursor.to_list(length=200)
    return [serialize_document(doc) for doc in docs]


@router.post("", status_code=201)
async def upload_document(
    file: UploadFile = File(...),
    title: Optional[str] = None,
    current_user: dict = Depends(get_current_user),
):
    if not file.filename:
        raise HTTPException(status_code=400, detail="A filename is required.")

    upload_dir = Path(settings.UPLOAD_DIR)
    upload_dir.mkdir(parents=True, exist_ok=True)
    stored_name = f"{ObjectId()}_{file.filename}"
    destination = upload_dir / stored_name

    content = await file.read()
    destination.write_bytes(content)

    now = datetime.now(timezone.utc)
    doc = {
        "title": title or file.filename,
        "filename": file.filename,
        "stored_name": stored_name,
        "content_type": file.content_type or "application/octet-stream",
        "size": len(content),
        "owner_id": current_user["id"],
        "created_at": now,
    }
    db = get_db()
    result = await db.documents.insert_one(doc)
    doc["_id"] = result.inserted_id
    return serialize_document(doc)


@router.patch("/{document_id}")
async def update_document(
    document_id: str,
    payload: DocumentUpdate,
    current_user: dict = Depends(get_current_user),
):
    if not ObjectId.is_valid(document_id):
        raise HTTPException(status_code=400, detail="Invalid document ID.")
    updates = {k: v for k, v in payload.model_dump(exclude_unset=True).items() if v is not None}
    if not updates:
        raise HTTPException(status_code=400, detail="No fields provided for update.")

    db = get_db()
    doc = await db.documents.find_one_and_update(
        {"_id": ObjectId(document_id), "owner_id": current_user["id"]},
        {"$set": updates},
        return_document=True,
    )
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    return serialize_document(doc)


@router.delete("/{document_id}", status_code=204)
async def delete_document(
    document_id: str,
    current_user: dict = Depends(get_current_user),
):
    if not ObjectId.is_valid(document_id):
        raise HTTPException(status_code=400, detail="Invalid document ID.")
    db = get_db()
    doc = await db.documents.find_one(
        {"_id": ObjectId(document_id), "owner_id": current_user["id"]}
    )
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")

    result = await db.documents.delete_one({"_id": doc["_id"]})
    if result.deleted_count:
        Path(settings.UPLOAD_DIR, doc["stored_name"]).unlink(missing_ok=True)
