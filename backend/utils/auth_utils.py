from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from db.table_utils import users
from clients.redis_client import redis_client

# HTTPBearer also adds the "Authorize" button to /docs
bearer = HTTPBearer(auto_error=False)

async def require_user(request: Request, credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict:
    """ use as a route dependency: user: dict = Depends(require_user) """
    if credentials is None:
        raise HTTPException(status_code=401, detail="Please sign in")

    user_id = await redis_client.get(f"session:{credentials.credentials}")
    if user_id is None:
        raise HTTPException(status_code=401, detail="Your session has expired, please sign in again")

    rows = await users.get(request.app.state.db_pool, {"id": int(user_id)})
    if not rows:
        raise HTTPException(status_code=401, detail="Please sign in")

    # picked up by the request logging middleware in main.py
    request.state.user_id = rows[0]["id"]
    return rows[0]

async def require_admin(user: dict = Depends(require_user)) -> dict:
    if not user["is_admin"]:
        raise HTTPException(status_code=403, detail="Admins only")
    return user
