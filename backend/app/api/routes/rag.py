
from uuid import UUID

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    status,
)

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.api.dependencies import (
    get_current_user,
    require_permission,
    get_rag_service,
    get_evaluation_runner,
    get_db,
)

from backend.app.core.permissions import Permission
from backend.app.models.user import User
from backend.app.models.document_chunk import DocumentChunk

from backend.app.schemas.rag import (
    RAGRequest,
    RAGResponse,
    RAGSource,
)

from backend.app.schemas.evaluation import (
    EvaluationRequest,
    EvaluationResponse,
)

from backend.app.services.rag.rag_service import RAGService

from backend.app.services.evaluation.dataset import EvaluationSample
from backend.app.services.evaluation.evaluation_runner import EvaluationRunner

from backend.app.integrations.reranking.jina import JinaRerankerError


router = APIRouter(
    prefix="/rag",
    tags=["RAG"],
)


# --------------------------------------------------
# RAG Ask Endpoint
# --------------------------------------------------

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


# --------------------------------------------------
# RAG Evaluation Endpoint
# --------------------------------------------------

@router.post(
    "/evaluate",
    response_model=EvaluationResponse,
    dependencies=[
        Depends(require_permission(Permission.EVALUATION_RUN))
    ],
)
def evaluate_rag(
    request: EvaluationRequest,
    current_user: User = Depends(get_current_user),
    evaluation_runner: EvaluationRunner = Depends(get_evaluation_runner),
    db: Session = Depends(get_db),
):
    try:
        # Validate candidate limit
        if request.candidate_limit < request.limit:
            raise ValueError(
                "candidate_limit must be greater than or equal to limit."
            )

        # Convert request samples to evaluation samples
        dataset = [
            EvaluationSample(
                question=sample.question,
                reference_answer=sample.reference_answer,
                relevant_chunk_ids=sample.relevant_chunk_ids,
                relevance_scores=sample.relevance_scores,
            )
            for sample in request.samples
        ]

        # Validate dataset
        for sample in dataset:
            sample.validate()

        # Parse and validate Ground Truth Chunk IDs
        relevant_ids = {
            UUID(chunk_id)
            for sample in dataset
            for chunk_id in sample.relevant_chunk_ids
        }

        if relevant_ids:
            existing_ids = set(
                db.scalars(
                    select(DocumentChunk.id).where(
                        DocumentChunk.id.in_(relevant_ids),
                        DocumentChunk.tenant_id == current_user.tenant_id,
                    )
                ).all()
            )

            missing_ids = relevant_ids - existing_ids

            if missing_ids:
                raise ValueError(
                    "Some relevant chunk IDs do not exist or do not belong "
                    "to the current tenant."
                )

        # Run evaluation
        result = evaluation_runner.run(
            dataset=dataset,
            tenant_id=current_user.tenant_id,
            limit=request.limit,
            candidate_limit=request.candidate_limit,
        )

        return EvaluationResponse(**result)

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
            detail="Evaluation provider request failed.",
        ) from error
