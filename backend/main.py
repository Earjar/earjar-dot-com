from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException
from contextlib import asynccontextmanager
from routes.payment_routes import payment_route
from routes.health import health_route
from routes.shop_routes import shop_route
from routes.auth_routes import auth_route
from routes.admin_routes import admin_route
from db.table_utils import system_log
from db.table_utils.setup import create_tables
from dotenv import load_dotenv
from classes.logger import CustomLogger
from clients.redis_client import redis_client
import os, ssl, json, time, uuid, uvicorn, asyncpg

print(f"Railway injected PORT={os.getenv('PORT')}", flush=True)

load_dotenv()

custom_logger = CustomLogger()
CLIENT_ORIGINS = json.loads(os.getenv("CLIENT_ORIGINS", "[]"))

DB_NAME = os.getenv("DB_NAME")
DB_USERNAME = os.getenv("DB_USERNAME")
DB_PASSWORD = os.getenv("DB_PASSWORD")
DB_HOST = os.getenv("DB_HOST")
DB_PORT = int(os.getenv("DB_PORT", 5432))

class TiDBConnection(asyncpg.Connection):
    """
    asyncpg resets each connection before returning it to the pool, and part of that
    reset is `CLOSE ALL`, which TiDB's PostgreSQL layer rejects with
    FeatureNotSupportedError. Every other reset statement works, so keep those.
    """
    def get_reset_query(self) -> str:
        return "\n".join(
            line for line in super().get_reset_query().splitlines()
            if line.strip() != "CLOSE ALL;"
        )

@asynccontextmanager
async def lifespan(app: FastAPI):
    db_pool: asyncpg.Pool | None = None

    try:
        custom_logger.info(f"Connecting to DB at {DB_HOST}:{DB_PORT} ...")
        db_pool = await asyncpg.create_pool(
            user=DB_USERNAME,
            password=DB_PASSWORD,
            database=DB_NAME,
            host=DB_HOST,
            port=DB_PORT,
            min_size=1,
            max_size=5,
            # TiDB Cloud requires TLS; a default context also verifies the server's certificate.
            # asyncpg autocommits any statement run outside an explicit transaction.
            ssl=ssl.create_default_context(),
            connection_class=TiDBConnection,
        )
        custom_logger.info("DB pool created successfully.")
        # await create_tables(db_pool)
        app.state.db_pool = db_pool

        await redis_client.ping()
        custom_logger.info("Redis connected successfully.")
        yield

    except Exception as exc:
        custom_logger.exception(str(exc))
        raise
    
    finally:
        if db_pool:
            await db_pool.close()
        await redis_client.aclose()

app = FastAPI(title="Earjar", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CLIENT_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)

@app.middleware("http")
async def log_request(request: Request, call_next):
    """ writes an action = 'request' row to system_log for every request, events logged by routes share its request_id """
    request.state.request_id = str(uuid.uuid4())
    start = time.perf_counter()
    status_code = 500
    try:
        response = await call_next(request)
        status_code = response.status_code
        response.headers["X-Request-ID"] = request.state.request_id
        return response
    finally:
        # preflight requests carry nothing worth keeping
        if request.method != "OPTIONS":
            try:
                await system_log.insert(app.state.db_pool, {
                    "request_id": request.state.request_id,
                    "level": "error" if status_code >= 500 else "warning" if status_code >= 400 else "info",
                    "action": "request",
                    "user_id": getattr(request.state, "user_id", None),
                    # railway sits in front of the app, so the client ip is the first x-forwarded-for entry
                    "ip": request.headers.get("x-forwarded-for", "").split(",")[0].strip() or (request.client.host if request.client else None),
                    "user_agent": (request.headers.get("user-agent") or "")[:512],
                    "details": {
                        "method": request.method,
                        "path": request.url.path,
                        "status": status_code,
                        "ms": round((time.perf_counter() - start) * 1000)
                    }
                })
            except Exception:
                custom_logger.exception("Failed to write request to system_log")

@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    # keep the same response shape as the routes instead of fastapi's { "detail": ... }
    return JSONResponse({
        "success": False,
        "message": exc.detail,
        "data": []
    }, status_code=exc.status_code)

app.include_router(health_route)
app.include_router(payment_route, prefix="/payment")
app.include_router(shop_route, prefix="/shop")
app.include_router(auth_route, prefix="/auth")
app.include_router(admin_route, prefix="/admin")

if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=int(os.getenv("PORT", 8080))
    )
