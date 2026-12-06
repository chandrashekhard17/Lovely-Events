from fastapi import FastAPI, APIRouter, Header, HTTPException, Depends
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional
import secrets
from menu_seed import CATEGORIES, build_seed_items, _slug as slugify
import uuid
from datetime import datetime, timezone


ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

app = FastAPI()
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

@api_router.post("/status", response_model=StatusCheck)
async def create_status_check(input: StatusCheckCreate):
    status_dict = input.model_dump()
    status_obj = StatusCheck(**status_dict)
    
    doc = status_obj.model_dump()
    doc['timestamp'] = doc['timestamp'].isoformat()
    
    _ = await db.status_checks.insert_one(doc)
    return status_obj

@api_router.get("/status", response_model=List[StatusCheck])
async def get_status_checks():
    status_checks = await db.status_checks.find({}, {"_id": 0}).to_list(1000)
    
    for check in status_checks:
        if isinstance(check['timestamp'], str):
            check['timestamp'] = datetime.fromisoformat(check['timestamp'])
    
    return status_checks


@api_router.post("/inquiries", response_model=Inquiry)
async def create_inquiry(input: InquiryCreate):
    inquiry_dict = input.model_dump()
    inquiry_obj = Inquiry(**inquiry_dict)
    
    doc = inquiry_obj.model_dump()
    doc['created_at'] = doc['created_at'].isoformat()
    
    await db.inquiries.insert_one(doc)
    return inquiry_obj

@api_router.get("/inquiries", response_model=List[Inquiry])
async def get_inquiries():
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
    if not x_admin_key or not secrets.compare_digest(x_admin_key, os.environ['ADMIN_KEY']):
        raise HTTPException(status_code=401, detail="Invalid admin key")


@api_router.get("/menu")
async def get_menu():
    items = await db.menu_items.find({}, {"_id": 0}).sort("sort", 1).to_list(2000)
    return {"categories": [{"id": c, "label": l} for c, l in CATEGORIES], "items": items}


@api_router.get("/admin/verify", dependencies=[Depends(require_admin)])
async def verify_admin():
    return {"ok": True}


@api_router.put("/menu/{item_id}", dependencies=[Depends(require_admin)])
async def update_menu_item(item_id: str, update: MenuItemUpdate):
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


@app.on_event("startup")
async def seed_menu():
    await db.menu_items.create_index("id", unique=True)
    for item in build_seed_items():
        await db.menu_items.update_one({"id": item["id"]}, {"$setOnInsert": item}, upsert=True)
    if not await db.migrations.find_one({"name": "default_menu_images"}):
        for item in build_seed_items():
            await db.menu_items.update_one(
                {"id": item["id"], "$or": [{"image": None}, {"image": ""}]},
                {"$set": {"image": item["image"]}},
            )
        await db.migrations.insert_one({"name": "default_menu_images"})


app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()