import asyncio
import traceback
import asyncpg
from datetime import datetime, timezone
from typing import Any, Dict
from fastapi import APIRouter, Body, Depends, HTTPException, Request
from fastapi.responses import JSONResponse
from fastapi.encoders import jsonable_encoder
from classes.logger import CustomLogger
from clients.cloud_fare_client import get_file_url, INSTALLERS_BUCKET_NAME
from db.table_utils import shop_items, license_keys, system_log
from utils.auth_utils import require_user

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

@shop_route.get("/licenses")
async def fetch_my_licenses(request: Request, user: dict = Depends(require_user)):
    db_pool: asyncpg.Pool = request.app.state.db_pool
    try:
        keys = await license_keys.get(db_pool, {"user_id": user["id"]})
        return JSONResponse({
            "success": True,
            "message": "Fetched licenses",
            "data": jsonable_encoder([
                {"shopItemId": key["shop_item_id"], "name": key["shop_item_name"], "licenseKey": key["license_key"],
                 "revoked": key["revoked_at"] is not None, "createdAt": key["created_at"]}
                for key in keys
            ])
        }, status_code=200)

    except Exception:
        traceback.print_exc()
        return JSONResponse({
            "success": False,
            "message": "Failed to fetch licenses",
            "data": []
        }, status_code=500)

@shop_route.get("/download/{shop_item_id}")
async def download_plugin(request: Request, shop_item_id: str, user: dict = Depends(require_user)):
    db_pool: asyncpg.Pool = request.app.state.db_pool
    try:
        key = next((key for key in await license_keys.get(db_pool, {"user_id": user["id"]}) if key["shop_item_id"] == shop_item_id), None)
        if key is None or key["revoked_at"] is not None:
            await system_log.insert(db_pool, {
                "request_id": request.state.request_id, "level": "warning", "action": "download.denied",
                "user_id": user["id"], "entity_type": "shop_item", "entity_id": shop_item_id
            })
            raise HTTPException(status_code=403, detail="You don't own a license for this plugin")
        if not key["download_key"]:
            raise HTTPException(status_code=404, detail="This plugin isn't ready for download yet")

        url = await asyncio.to_thread(get_file_url, key["download_key"], 600, INSTALLERS_BUCKET_NAME)
        await system_log.insert(db_pool, {
            "request_id": request.state.request_id, "action": "download.started",
            "user_id": user["id"], "entity_type": "shop_item", "entity_id": shop_item_id
        })
        return JSONResponse({
            "success": True,
            "message": "Download ready",
            "data": {"url": url}
        }, status_code=200)

    except HTTPException:
        raise

    except Exception:
        traceback.print_exc()
        return JSONResponse({
            "success": False,
            "message": "Failed to start download",
            "data": []
        }, status_code=500)

@shop_route.post("/licenses/activate")
async def activate_license(request: Request, payload: Dict[str, Any] = Body(...)):
    """ called by the plugin itself with { licenseKey, shopItemId } to unlock it """
    db_pool: asyncpg.Pool = request.app.state.db_pool
    try:
        rows = await license_keys.get(db_pool, {"license_key": payload.get("licenseKey") or ""})
        key = rows[0] if rows else None
        if key is None or key["revoked_at"] is not None or key["shop_item_id"] != payload.get("shopItemId"):
            await system_log.insert(db_pool, {
                "request_id": request.state.request_id, "level": "warning", "action": "license.activation_failed",
                "entity_type": "shop_item", "entity_id": payload.get("shopItemId"),
                "details": {"key_ending": (payload.get("licenseKey") or "")[-4:]}
            })
            raise HTTPException(status_code=403, detail="Invalid license key")

        await license_keys.update(db_pool, {"license_key": key["license_key"], "redeemed_at": datetime.now(timezone.utc)})
        request.state.user_id = key["user_id"]
        await system_log.insert(db_pool, {
            "request_id": request.state.request_id, "action": "license.activated", "user_id": key["user_id"],
            "entity_type": "license_key", "entity_id": key["id"], "details": {"shop_item_id": key["shop_item_id"]}
        })
        return JSONResponse({
            "success": True,
            "message": "License activated",
            "data": {"shopItemId": key["shop_item_id"]}
        }, status_code=200)

    except HTTPException:
        raise

    except Exception:
        traceback.print_exc()
        return JSONResponse({
            "success": False,
            "message": "Failed to activate license",
            "data": []
        }, status_code=500)
