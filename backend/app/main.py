
from contextlib import asynccontextmanager

from fastapi import FastAPI, Depends
from langfuse import Langfuse

from backend.app.api.routes.health import router as health_router
from backend.app.core.config import settings
from backend.app.schemas.common import HealthResponse
from backend.app.api.dependencies import get_app_name

from backend.app.api.routes import tenants
from backend.app.api.routes import users
from backend.app.api.routes import auth
from backend.app.api.routes import documents
from backend.app.api.routes import retrieval
from backend.app.api.routes import rag

from backend.app.integrations.embeddings.jina import JinaEmbeddingClient
from backend.app.integrations.reranking.jina import JinaRerankerClient
from backend.app.integrations.vector_db.milvus import MilvusDBClient
from backend.app.integrations.llm.inception import InceptionLLMClient
from backend.app.api.routes import dashboard


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    print("🚀 Application is starting...")

    # Initialize Jina Embedding Client
    jina_client = JinaEmbeddingClient(
        api_key=settings.JINA_API_KEY,
        model=settings.JINA_EMBEDDING_MODEL or "jina-embeddings-v3",
    )

    # Initialize Jina Reranker Client
    reranker_client = JinaRerankerClient(
        api_key=settings.JINA_API_KEY,
        model=settings.JINA_RERANKER_MODEL,
    )

    # Initialize Milvus Client
    milvus_client = MilvusDBClient()

    # Initialize Inception LLM Client
    llm_client = InceptionLLMClient(
        api_key=settings.INCEPTION_API_KEY,
        model=settings.INCEPTION_MODEL,
    )

    # Initialize Langfuse Client (Optional)
    langfuse_client = None

    if settings.LANGFUSE_ENABLED:
        if not settings.LANGFUSE_PUBLIC_KEY or not settings.LANGFUSE_SECRET_KEY:
            raise ValueError(
                "Langfuse is enabled, but API keys are missing."
            )

        langfuse_client = Langfuse(
            public_key=settings.LANGFUSE_PUBLIC_KEY,
            secret_key=settings.LANGFUSE_SECRET_KEY,
            base_url=settings.LANGFUSE_HOST,
        )

        print("✅ Langfuse Observability initialized.")
    else:
        print("ℹ️ Langfuse Observability is disabled.")

    # Store clients in application state
    app.state.jina_client = jina_client
    app.state.reranker_client = reranker_client
    app.state.milvus_client = milvus_client
    app.state.llm_client = llm_client
    app.state.langfuse_client = langfuse_client

    try:
        yield

    finally:
        # Shutdown
        print("🛑 Application is shutting down...")

        if langfuse_client is not None:
            langfuse_client.shutdown()

        milvus_client.close()


app = FastAPI(
    title=settings.APP_NAME,
    description="Bilingual AI Knowledge Retrieval and Support Automation API",
    version="0.1.0",
    lifespan=lifespan,
)


# Health Router
app.include_router(health_router)


# Tenants Router
app.include_router(
    tenants.router,
    prefix="/api/v1",
)


# Users Router
app.include_router(
    users.router,
    prefix="/api/v1",
)


# Authentication Router
app.include_router(
    auth.router,
    prefix="/api/v1",
)


# Documents Router
app.include_router(
    documents.router,
    prefix="/api/v1",
)


# Retrieval Router
app.include_router(
    retrieval.router,
    prefix="/api/v1",
)


# RAG Router
app.include_router(
    rag.router,
    prefix="/api/v1",
)


@app.get("/", response_model=HealthResponse)
def root(app_name: str = Depends(get_app_name)):
    return {
        "message": f"{app_name} is running!",
        "status": "success",
    }


# Dashboard Router
app.include_router(
    dashboard.router,
    prefix="/api/v1",
)