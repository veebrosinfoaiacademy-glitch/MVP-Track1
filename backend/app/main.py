import logging

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import inspect, text
from sqlalchemy.exc import SQLAlchemyError

from app.config import cors_origins, get_settings, is_production
from app.database import Base, SessionLocal, engine
from app.models import Company, Deal, Document, FinancialDataset, Risk  # noqa: F401
from app.routers import ai, chat, deals, documents, financials, risks
from app.services.ai_provider import AIProviderError, get_ai_provider
from app.services.groq_service import GroqError
from app.services.ingestion import seed_sample_data
from app.services.ollama_service import OllamaError
from app.services.storage_service import get_storage_service
from app.services.vector_store import VectorStore

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

settings = get_settings()
app = FastAPI(title=settings.app_name)

app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins(),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(deals.router, prefix=settings.api_prefix)
app.include_router(documents.router, prefix=settings.api_prefix)
app.include_router(chat.router, prefix=settings.api_prefix)
app.include_router(ai.router, prefix=settings.api_prefix)
app.include_router(risks.router, prefix=settings.api_prefix)
app.include_router(financials.router, prefix=settings.api_prefix)


@app.on_event("startup")
def startup() -> None:
    logger.info("Starting %s in %s mode", settings.app_name, settings.environment)
    Base.metadata.create_all(bind=engine)
    ensure_document_indexing_columns()
    logger.info("Database initialized using %s", engine.dialect.name)
    logger.info("Storage provider: %s", settings.storage_provider)
    storage_warning = get_storage_service().production_warning()
    if storage_warning:
        logger.warning(storage_warning)
    if is_production() and settings.chroma_persist_dir.is_relative_to("."):
        logger.warning("ChromaDB persistence uses a relative path in production; configure persistent storage for durable indexes.")
    with SessionLocal() as db:
        inserted = seed_sample_data(db)
        if inserted:
            logger.info("Seeded %s sample deals", inserted)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/ready")
def ready() -> JSONResponse:
    checks = {
        "status": "ready",
        "environment": settings.environment,
        "database": _database_status(),
        "storage": get_storage_service().status(),
        "vector_store": VectorStore().status(),
        "ai": _ai_status(),
    }
    ready_status = checks["database"] == "available" and checks["storage"] == "available"
    if not ready_status:
        checks["status"] = "not_ready"
    return JSONResponse(status_code=status.HTTP_200_OK if ready_status else status.HTTP_503_SERVICE_UNAVAILABLE, content=checks)


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    logger.exception("Unhandled error on %s %s", request.method, request.url.path)
    detail = "An internal server error occurred." if is_production() else str(exc)
    return JSONResponse(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, content={"detail": detail})


def ensure_document_indexing_columns() -> None:
    if engine.dialect.name != "sqlite":
        return
    inspector = inspect(engine)
    if "documents" not in inspector.get_table_names():
        return

    columns = {column["name"] for column in inspector.get_columns("documents")}
    statements = []
    if "indexing_status" not in columns:
        statements.append("ALTER TABLE documents ADD COLUMN indexing_status VARCHAR(40) NOT NULL DEFAULT 'not_indexed'")
    if "indexing_error" not in columns:
        statements.append("ALTER TABLE documents ADD COLUMN indexing_error TEXT")
    if "indexed_at" not in columns:
        statements.append("ALTER TABLE documents ADD COLUMN indexed_at DATETIME")

    if not statements:
        return

    with engine.begin() as connection:
        for statement in statements:
            connection.execute(text(statement))


def _database_status() -> str:
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return "available"
    except SQLAlchemyError:
        logger.exception("Database readiness check failed")
        return "unavailable"


def _ai_status() -> str:
    try:
        status_result = get_ai_provider().status()
        if status_result.llm_model == "available":
            return "available"
        return "unavailable"
    except (OllamaError, GroqError, AIProviderError):
        return "unavailable"
