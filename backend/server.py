from contextlib import asynccontextmanager
from fastapi import FastAPI, APIRouter, Header, HTTPException, Depends
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
from pymongo import UpdateOne
import asyncio
import os
import sys
import logging
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional
import secrets
import uuid
from datetime import datetime, timezone

ROOT_DIR = Path(__file__).resolve().parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from menu_seed import CATEGORIES, build_seed_items, _slug as slugify

load_dotenv(ROOT_DIR / '.env')

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

_client: Optional[AsyncIOMotorClient] = None
_client_loop_id: Optional[int] = None
_seeded: bool = False
_seed_lock = asyncio.Lock()


def get_mongo_client() -> AsyncIOMotorClient:
    """Return an AsyncIOMotorClient bound to the active event loop."""
    global _client, _client_loop_id
    mongo_url = os.environ.get('MONGO_URL', '').strip()
    if not mongo_url:
        raise HTTPException(status_code=503, detail="Database is not configured (MONGO_URL missing)")
    try:
        loop_id = id(asyncio.get_running_loop())
    except RuntimeError:
        loop_id = None
    if _client is None or (_client_loop_id is not None and loop_id is not None and _client_loop_id != loop_id):
        if _client is not None:
            _client.close()
        _client = AsyncIOMotorClient(mongo_url, serverSelectionTimeoutMS=5000)
        _client_loop_id = loop_id
    return _client


def get_db():
    db_name = os.environ.get('DB_NAME', '').strip() or 'lovely_events'
    return get_mongo_client()[db_name]


async def ensure_seeded():
    """Idempotently seed menu items without overwriting existing records."""
    global _seeded
    if _seeded:
        return
    async with _seed_lock:
        if _seeded:
            return
        db = get_db()
        await db.menu_items.create_index("id", unique=True)
        seed_items = build_seed_items()
        if seed_items:
            await db.menu_items.bulk_write(
                [UpdateOne({"id": item["id"]}, {"$setOnInsert": item}, upsert=True) for item in seed_items],
                ordered=False,
            )
            await db.menu_items.bulk_write(
                [
                    UpdateOne(
                        {"id": item["id"], "$or": [{"image": None}, {"image": ""}, {"image": {"$exists": False}}]},
                        {"$set": {"image": item["image"]}},
                    )
                    for item in seed_items
                ],
                ordered=False,
            )
        _seeded = True


@asynccontextmanager
async def lifespan(_app: FastAPI):
    if os.environ.get('MONGO_URL', '').strip():
        try:
            await ensure_seeded()
        except Exception as exc:
            logger.warning("Startup menu seeding deferred: %s", exc)
    yield
    global _client, _client_loop_id
    if _client is not None:
        _client.close()
        _client = None
        _client_loop_id = None


app = FastAPI(lifespan=lifespan)
api_router = APIRouter(prefix="/api")


class StatusCheck(BaseModel):
    model_config = ConfigDict(extra="ignore")
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    client_name: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class StatusCheckCreate(BaseModel):
    client_name: str


class InquiryCreate(BaseModel):
    name: str
    phone: str
    event_type: str
    event_date: str
    message: str = ""

class Inquiry(BaseModel):
    model_config = ConfigDict(extra="ignore")
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    phone: str
    event_type: str
    event_date: str
    message: str = ""
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


@api_router.get("/")
async def root():
    return {"message": "Hello World"}


@api_router.get("/health")
async def health_check():
    db = get_db()
    await db.command("ping")
    return {"status": "ok", "database": "connected"}


@api_router.post("/status", response_model=StatusCheck)
async def create_status_check(input: StatusCheckCreate):
    db = get_db()
    status_dict = input.model_dump()
    status_obj = StatusCheck(**status_dict)

    doc = status_obj.model_dump()
    doc['timestamp'] = doc['timestamp'].isoformat()

    _ = await db.status_checks.insert_one(doc)
    return status_obj


@api_router.get("/status", response_model=List[StatusCheck])
async def get_status_checks():
    db = get_db()
    status_checks = await db.status_checks.find({}, {"_id": 0}).to_list(1000)

    for check in status_checks:
        if isinstance(check['timestamp'], str):
            check['timestamp'] = datetime.fromisoformat(check['timestamp'])

    return status_checks


@api_router.post("/inquiries", response_model=Inquiry)
async def create_inquiry(input: InquiryCreate):
    db = get_db()
    inquiry_dict = input.model_dump()
    inquiry_obj = Inquiry(**inquiry_dict)

    doc = inquiry_obj.model_dump()
    doc['created_at'] = doc['created_at'].isoformat()

    await db.inquiries.insert_one(doc)
    return inquiry_obj


@api_router.get("/inquiries", response_model=List[Inquiry])
async def get_inquiries():
    db = get_db()
    inquiries = await db.inquiries.find({}, {"_id": 0}).sort("created_at", -1).to_list(1000)

    for inquiry in inquiries:
        if isinstance(inquiry['created_at'], str):
            inquiry['created_at'] = datetime.fromisoformat(inquiry['created_at'])

    return inquiries


class MenuItemUpdate(BaseModel):
    name: Optional[str] = None
    subcategory: Optional[str] = None
    image: Optional[str] = None
    price: Optional[str] = None
    available: Optional[bool] = None


class MenuItemCreate(BaseModel):
    name: str
    category: str
    subcategory: Optional[str] = None
    image: Optional[str] = None
    price: Optional[str] = None
    available: bool = True


def require_admin(x_admin_key: Optional[str] = Header(default=None)):
    admin_key = os.environ.get('ADMIN_KEY', '')
    if not admin_key:
        raise HTTPException(status_code=503, detail="Admin authentication is not configured")
    if not x_admin_key or not secrets.compare_digest(x_admin_key, admin_key):
        raise HTTPException(status_code=401, detail="Invalid admin key")


@api_router.get("/menu")
async def get_menu():
    await ensure_seeded()
    db = get_db()
    items = await db.menu_items.find({}, {"_id": 0}).sort("sort", 1).to_list(2000)
    return {"categories": [{"id": c, "label": l} for c, l in CATEGORIES], "items": items}


@api_router.get("/admin/verify", dependencies=[Depends(require_admin)])
async def verify_admin():
    return {"ok": True}


@api_router.put("/menu/{item_id}", dependencies=[Depends(require_admin)])
async def update_menu_item(item_id: str, update: MenuItemUpdate):
    await ensure_seeded()
    db = get_db()
    changes = update.model_dump(exclude_unset=True)
    if "price" in changes and changes["price"] is not None:
        changes["price"] = changes["price"].strip() or None
    if "image" in changes and changes["image"] is not None:
        changes["image"] = changes["image"].strip() or None
    if not changes:
        raise HTTPException(status_code=400, detail="No changes provided")
    result = await db.menu_items.find_one_and_update(
        {"id": item_id}, {"$set": changes}, projection={"_id": 0}, return_document=True
    )
    if not result:
        raise HTTPException(status_code=404, detail="Menu item not found")
    return result


@api_router.post("/menu", dependencies=[Depends(require_admin)])
async def create_menu_item(item: MenuItemCreate):
    await ensure_seeded()
    db = get_db()
    if item.category not in {c for c, _ in CATEGORIES}:
        raise HTTPException(status_code=400, detail="Unknown category")
    parts = [item.category] + ([slugify(item.subcategory)] if item.subcategory else []) + [slugify(item.name)]
    item_id = "-".join(parts)
    if await db.menu_items.find_one({"id": item_id}):
        raise HTTPException(status_code=409, detail="Item already exists")
    last = await db.menu_items.find_one({}, {"sort": 1}, sort=[("sort", -1)])
    doc = item.model_dump()
    doc.update({"id": item_id, "sort": (last["sort"] + 1) if last else 0})
    await db.menu_items.insert_one(doc)
    doc.pop("_id", None)
    return doc


app.include_router(api_router)

_raw_origins = os.environ.get('CORS_ORIGINS', '*')
_cors_origins = [origin.strip().rstrip('/') for origin in _raw_origins.split(',') if origin.strip()] or ['*']

app.add_middleware(
    CORSMiddleware,
    allow_credentials=_cors_origins != ['*'],
    allow_origins=_cors_origins,
    allow_methods=["*"],
    allow_headers=["*"],
)
