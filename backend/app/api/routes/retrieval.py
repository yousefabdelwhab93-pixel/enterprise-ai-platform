
from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    status,
)
from sqlalchemy.orm import Session

from backend.app.api.dependencies import (
    get_current_user,
    require_permission,
    get_dense_retrieval_service,
)
from backend.app.core.permissions import Permission
from backend.app.models.user import User

from backend.app.schemas.retrieval import (
    RetrievalRequest,
    RetrievalResponse,
    RetrievalResult,
    RetrievedChunkResponse,
)

from backend.app.services.retrieval.dense_retrieval import (
    DenseRetrievalService,
)


router = APIRouter(
    prefix="/retrieval",
    tags=["Retrieval"],
)


# =========================
# KNOWLEDGE BASE SEARCH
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
