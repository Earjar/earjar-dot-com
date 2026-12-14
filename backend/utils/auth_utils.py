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

def clean_profile(name: str | None, tester_type: str | None, daw: str | None) -> dict:
    """ trims and checks the profile fields asked for at sign up and on the beta form """
    profile = {"name": (name or "").strip(), "tester_type": (tester_type or "").strip(), "daw": (daw or "").strip()}
    if not all(profile.values()):
        raise HTTPException(status_code=400, detail="Please fill in your name, what you are and your DAW")
    if len(profile["name"]) > 128 or len(profile["tester_type"]) > 64 or len(profile["daw"]) > 64:
        raise HTTPException(status_code=400, detail="One of your details is too long")
    return profile

def public_user(user: dict) -> dict:
    """ the user fields sent to the frontend """
    return {
        "id": user["id"], "email": user["email"], "name": user["name"], "isAdmin": user["is_admin"],
        "testerType": user["tester_type"], "daw": user["daw"], "operatingSystem": user["operating_system"]
    }

async def require_admin(user: dict = Depends(require_user)) -> dict:
    if not user["is_admin"]:
        raise HTTPException(status_code=403, detail="Admins only")
    return user
