from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.db.mongo import close_mongo_connection, connect_to_mongo, mongo
from app.schemas.routers import events, notes, preferences, tasks
from app.routers import auth, documents


@asynccontextmanager
async def lifespan(_: FastAPI):
    await connect_to_mongo()
    yield
    await close_mongo_connection()


app = FastAPI(title=settings.APP_NAME, version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.FRONTEND_ORIGIN],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization"],
)

app.include_router(auth.router)
app.include_router(tasks.router)
app.include_router(notes.router)
app.include_router(events.router)
app.include_router(preferences.router)
app.include_router(documents.router)


@app.get("/api/health", tags=["Health"])
async def health_check():
    if mongo.client is None:
        return {"status": "degraded", "database": "disconnected"}
    try:
        await mongo.client.admin.command("ping")
        return {"status": "ok", "database": "connected"}
    except Exception:
        return {"status": "degraded", "database": "disconnected"}
    await mongo.client.admin.command("ping")
    return {"status": "ok", "database": "connected"}