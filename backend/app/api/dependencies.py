
from uuid import UUID

from fastapi import (
    Depends,
    HTTPException,
    Request,
    status,
)
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.core.config import Settings, settings
from backend.app.core.database import SessionLocal
from backend.app.core.security import decode_access_token
from backend.app.core.permissions import Permission
from backend.app.core.role_permissions import has_permission

from backend.app.models.user import User
from backend.app.models.tenant import Tenant

# Integrations
from backend.app.integrations.embeddings.jina import JinaEmbeddingClient
from backend.app.integrations.reranking.jina import JinaRerankerClient
from backend.app.integrations.vector_db.milvus import MilvusDBClient
from backend.app.integrations.llm.inception import InceptionLLMClient

# Retrieval Services
from backend.app.services.retrieval.dense_retrieval import (
    DenseRetrievalService,
)
from backend.app.services.retrieval.bm25_retrieval import (
    BM25RetrievalService,
)
from backend.app.services.retrieval.hybrid_retrieval import (
    HybridRetrievalService,
)
from backend.app.services.retrieval.reranking import (
    RerankingService,
)

# RAG Services
from backend.app.services.rag.context_builder import ContextBuilder
from backend.app.services.rag.rag_service import RAGService

# Evaluation Services
from backend.app.services.evaluation.evaluator import RetrievalEvaluator
from backend.app.services.evaluation.evaluation_runner import EvaluationRunner


# --------------------------------------------------
# Application Settings
# --------------------------------------------------

def get_settings() -> Settings:
    return settings


def get_app_name(app_settings: Settings = Depends(get_settings)):
    return app_settings.APP_NAME


# --------------------------------------------------
# Database Dependency
# --------------------------------------------------

def get_db():
    db = SessionLocal()

    try:
        yield db
    finally:
        db.close()


# --------------------------------------------------
# Authentication
# --------------------------------------------------

security = HTTPBearer()


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db),
):
    token = credentials.credentials

    try:
        payload = decode_access_token(token)

        user_id = UUID(payload["sub"])
        tenant_id = UUID(payload["tenant_id"])

    except (ValueError, KeyError, TypeError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Check if user exists and is active
    user = db.scalar(
        select(User).where(
            User.id == user_id,
            User.tenant_id == tenant_id,
            User.is_active.is_(True),
        )
    )

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or inactive",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Check if tenant exists and is active
    tenant = db.scalar(
        select(Tenant).where(
            Tenant.id == tenant_id,
            Tenant.is_active.is_(True),
        )
    )

    if not tenant:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Tenant not found or inactive",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return user


# --------------------------------------------------
# Tenant Access
# --------------------------------------------------

def require_tenant_access(
    tenant_id: UUID,
    current_user: User = Depends(get_current_user),
):
    if current_user.tenant_id != tenant_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to this tenant",
        )

    return current_user


# --------------------------------------------------
# Permission Dependency
# --------------------------------------------------

def require_permission(permission: Permission):

    def permission_checker(
        current_user: User = Depends(get_current_user),
    ):

        if not has_permission(current_user.role, permission):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You don't have permission to perform this action",
            )

        return current_user

    return permission_checker


# --------------------------------------------------
# Jina Embedding Client Dependency
# --------------------------------------------------

def get_jina_client(request: Request) -> JinaEmbeddingClient:
    return request.app.state.jina_client


# --------------------------------------------------
# Jina Reranker Client Dependency
# --------------------------------------------------

def get_reranker_client(request: Request) -> JinaRerankerClient:
    return request.app.state.reranker_client


# --------------------------------------------------
# Milvus Client Dependency
# --------------------------------------------------

def get_milvus_client(request: Request) -> MilvusDBClient:
    return request.app.state.milvus_client


# --------------------------------------------------
# Inception LLM Client Dependency
# --------------------------------------------------

def get_llm_client(request: Request) -> InceptionLLMClient:
    return request.app.state.llm_client


# --------------------------------------------------
# Langfuse Observability Dependency
# --------------------------------------------------

def get_langfuse_client(request: Request):
    return getattr(request.app.state, "langfuse_client", None)


# --------------------------------------------------
# Dense Retrieval Service Dependency
# --------------------------------------------------

def get_dense_retrieval_service(
    db: Session = Depends(get_db),
    jina_client: JinaEmbeddingClient = Depends(get_jina_client),
    milvus_client: MilvusDBClient = Depends(get_milvus_client),
) -> DenseRetrievalService:

    return DenseRetrievalService(
        db=db,
        embedding_client=jina_client,
        milvus_client=milvus_client,
    )


# --------------------------------------------------
# Hybrid Retrieval Service Dependency
# --------------------------------------------------

def get_hybrid_retrieval_service(
    db: Session = Depends(get_db),
    dense_service: DenseRetrievalService = Depends(
        get_dense_retrieval_service
    ),
) -> HybridRetrievalService:

    bm25_service = BM25RetrievalService(db)

    return HybridRetrievalService(
        dense_retrieval=dense_service,
        bm25_retrieval=bm25_service,
        rrf_k=60,
    )


# --------------------------------------------------
# Reranking Service Dependency
# --------------------------------------------------

def get_reranking_service(
    hybrid_service: HybridRetrievalService = Depends(
        get_hybrid_retrieval_service
    ),
    reranker: JinaRerankerClient = Depends(
        get_reranker_client
    ),
) -> RerankingService:

    return RerankingService(
        hybrid_retrieval=hybrid_service,
        reranker=reranker,
    )


# --------------------------------------------------
# RAG Service Dependency
# --------------------------------------------------

def get_rag_service(
    db: Session = Depends(get_db),
    reranking_service: RerankingService = Depends(
        get_reranking_service
    ),
    llm_client: InceptionLLMClient = Depends(
        get_llm_client
    ),
    langfuse_client=Depends(get_langfuse_client),
) -> RAGService:

    context_builder = ContextBuilder(db=db)

    return RAGService(
        reranking_service=reranking_service,
        context_builder=context_builder,
        llm_client=llm_client,
        langfuse_client=langfuse_client,
    )


# --------------------------------------------------
# Evaluation Runner Dependency
# --------------------------------------------------

def get_evaluation_runner(
    reranking_service: RerankingService = Depends(
        get_reranking_service
    ),
) -> EvaluationRunner:

    return EvaluationRunner(
        reranking_service=reranking_service,
        evaluator=RetrievalEvaluator(),
    )
