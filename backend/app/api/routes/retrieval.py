
from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    status,
)

from backend.app.api.dependencies import (
    get_current_user,
    require_permission,
    get_dense_retrieval_service,
    get_hybrid_retrieval_service,
    get_reranking_service,
)

from backend.app.core.permissions import Permission
from backend.app.models.user import User

from backend.app.schemas.retrieval import (
    RetrievalRequest,
    RetrievalResponse,
    RetrievalResult,
    RetrievedChunkResponse,
    HybridRetrievalResponse,
    HybridRetrievalResult,
    RerankedRetrievalResponse,
    RerankedRetrievalResult,
)

from backend.app.services.retrieval.dense_retrieval import (
    DenseRetrievalService,
)

from backend.app.services.retrieval.hybrid_retrieval import (
    HybridRetrievalService,
)

from backend.app.services.retrieval.reranking import (
    RerankingService,
)

from backend.app.integrations.reranking.jina import (
    JinaRerankerError,
)


router = APIRouter(
    prefix="/retrieval",
    tags=["Retrieval"],
)


# =========================
# DENSE KNOWLEDGE BASE SEARCH
# =========================

@router.post(
    "/search",
    response_model=RetrievalResponse,
    dependencies=[
        Depends(require_permission(Permission.KNOWLEDGE_QUERY))
    ],
)
def search_knowledge(
    request: RetrievalRequest,
    current_user: User = Depends(get_current_user),
    retrieval_service: DenseRetrievalService = Depends(
        get_dense_retrieval_service
    ),
):
    try:
        results = retrieval_service.search(
            query=request.query,
            tenant_id=current_user.tenant_id,
            limit=request.limit,
        )

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        ) from error

    formatted_results = [
        RetrievalResult(
            chunk=RetrievedChunkResponse.model_validate(result["chunk"]),
            distance=result["distance"],
            rank=result["rank"],
        )
        for result in results
    ]

    return RetrievalResponse(
        query=request.query.strip(),
        total=len(formatted_results),
        results=formatted_results,
    )


# =========================
# HYBRID KNOWLEDGE BASE SEARCH
# =========================

@router.post(
    "/hybrid-search",
    response_model=HybridRetrievalResponse,
    dependencies=[
        Depends(require_permission(Permission.KNOWLEDGE_QUERY))
    ],
)
def search_knowledge_hybrid(
    request: RetrievalRequest,
    current_user: User = Depends(get_current_user),
    retrieval_service: HybridRetrievalService = Depends(
        get_hybrid_retrieval_service
    ),
):
    try:
        results = retrieval_service.search(
            query=request.query,
            tenant_id=current_user.tenant_id,
            limit=request.limit,
        )

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        ) from error

    formatted_results = [
        HybridRetrievalResult(
            chunk=RetrievedChunkResponse.model_validate(result["chunk"]),
            score=result["score"],
            rank=result["rank"],
            dense_rank=result["dense_rank"],
            bm25_rank=result["bm25_rank"],
        )
        for result in results
    ]

    return HybridRetrievalResponse(
        query=request.query.strip(),
        total=len(formatted_results),
        results=formatted_results,
    )


# =========================
# RERANKED KNOWLEDGE BASE SEARCH
# =========================

@router.post(
    "/reranked-search",
    response_model=RerankedRetrievalResponse,
    dependencies=[
        Depends(require_permission(Permission.KNOWLEDGE_QUERY))
    ],
)
def search_knowledge_reranked(
    request: RetrievalRequest,
    current_user: User = Depends(get_current_user),
    retrieval_service: RerankingService = Depends(
        get_reranking_service
    ),
):
    try:
        results = retrieval_service.search(
            query=request.query,
            tenant_id=current_user.tenant_id,
            limit=request.limit,
            candidate_limit=max(request.limit * 4, 20),
        )

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        ) from error

    except JinaRerankerError as error:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Reranking provider request failed.",
        ) from error

    formatted_results = [
        RerankedRetrievalResult(
            chunk=RetrievedChunkResponse.model_validate(result["chunk"]),
            score=result["score"],
            rerank_score=result["rerank_score"],
            rank=result["rank"],
            dense_rank=result["dense_rank"],
            bm25_rank=result["bm25_rank"],
        )
        for result in results
    ]

    return RerankedRetrievalResponse(
        query=request.query.strip(),
        total=len(formatted_results),
        results=formatted_results,
    )
