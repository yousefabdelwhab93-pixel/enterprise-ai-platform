
from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    status,
)

from backend.app.api.dependencies import (
    get_current_user,
    require_permission,
    get_rag_service,
)

from backend.app.core.permissions import Permission
from backend.app.models.user import User

from backend.app.schemas.rag import (
    RAGRequest,
    RAGResponse,
    RAGSource,
)

from backend.app.services.rag.rag_service import RAGService

from backend.app.integrations.reranking.jina import JinaRerankerError


router = APIRouter(
    prefix="/rag",
    tags=["RAG"],
)


@router.post(
    "/ask",
    response_model=RAGResponse,
    dependencies=[
        Depends(require_permission(Permission.KNOWLEDGE_QUERY))
    ],
)
def ask_knowledge(
    request: RAGRequest,
    current_user: User = Depends(get_current_user),
    rag_service: RAGService = Depends(get_rag_service),
):
    try:
        result = rag_service.ask(
            question=request.question.strip(),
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

    except RuntimeError as error:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="AI provider request failed.",
        ) from error

    return RAGResponse(
        question=result["question"],
        answer=result["answer"],
        total_sources=result["total_sources"],
        sources=[
            RAGSource(**source)
            for source in result["sources"]
        ],
    )
