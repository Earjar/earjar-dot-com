import traceback
import asyncpg
from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse
from classes.logger import CustomLogger
from db.table_utils import shop_items

custom_logger = CustomLogger()
shop_route = APIRouter()

@shop_route.get("/items")
async def fetch_shop_items(request: Request):
    db_pool: asyncpg.Pool = request.app.state.db_pool
    try:
        items = await shop_items.get(db_pool, {})
        return JSONResponse({
            "success": True,
            "message": "Fetched shop items",
            "data": items
        }, status_code=200)

    except Exception:
        traceback.print_exc()
        return JSONResponse({
            "success": False,
            "message": "Failed to fetch shop items",
            "data": []
        }, status_code=500)
