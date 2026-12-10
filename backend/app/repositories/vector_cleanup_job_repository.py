
import uuid

from sqlalchemy import select, func, or_, update
from sqlalchemy.orm import Session

from backend.app.models.vector_cleanup_job import VectorCleanupJob


class VectorCleanupJobRepository:

    def __init__(self, db: Session):
        self.db = db

    def create_job(
        self,
        collection_name: str,
        chunk_ids: list[str],
    ) -> VectorCleanupJob | None:

        if not chunk_ids:
            return None

        job = VectorCleanupJob(
            collection_name=collection_name,
            chunk_ids=chunk_ids,
        )

        self.db.add(job)
        self.db.flush()

        return job

    def get_pending_jobs(
        self,
        limit: int = 100,
    ) -> list[VectorCleanupJob]:

        if limit <= 0:
            raise ValueError("limit must be positive.")

        statement = (
            select(VectorCleanupJob)
            .where(VectorCleanupJob.status == "pending")
            .order_by(VectorCleanupJob.created_at)
            .limit(limit)
        )

        return list(self.db.scalars(statement).all())

    def claim_pending_jobs(
        self,
        limit: int = 100,
        stale_after_minutes: int = 10,
        max_attempts: int = 5,
    ) -> list[VectorCleanupJob]:

        if limit <= 0:
            raise ValueError("limit must be positive.")

        if stale_after_minutes <= 0:
            raise ValueError(
                "stale_after_minutes must be positive."
            )

        if max_attempts <= 0:
            raise ValueError("max_attempts must be positive.")

        stale_cutoff = (
            func.now()
            - func.make_interval(
                0, 0, 0, 0, 0, stale_after_minutes, 0
            )
        )

        # Mark exhausted jobs as failed.
        # This includes jobs abandoned by a crashed worker.
        exhausted_jobs = (
            update(VectorCleanupJob)
            .where(
                VectorCleanupJob.attempts >= max_attempts,
                or_(
                    VectorCleanupJob.status == "pending",
                    (
                        (VectorCleanupJob.status == "processing")
                        & (
                            (VectorCleanupJob.claimed_at.is_(None))
                            | (VectorCleanupJob.claimed_at < stale_cutoff)
                        )
                    ),
                ),
            )
            .values(
                status="failed",
                claimed_at=None,
                claim_token=None,
                last_error=func.coalesce(
                    VectorCleanupJob.last_error,
                    "Maximum cleanup attempts reached.",
                ),
            )
            .execution_options(synchronize_session=False)
        )

        self.db.execute(exhausted_jobs)

        # Claim only jobs that still have available attempts.
        statement = (
            select(VectorCleanupJob)
            .where(
                VectorCleanupJob.attempts < max_attempts,
                or_(
                    VectorCleanupJob.status == "pending",
                    (
                        (VectorCleanupJob.status == "processing")
                        & (
                            (VectorCleanupJob.claimed_at.is_(None))
                            | (VectorCleanupJob.claimed_at < stale_cutoff)
                        )
                    ),
                ),
            )
            .order_by(VectorCleanupJob.created_at)
            .limit(limit)
            .with_for_update(skip_locked=True)
        )

        jobs = list(self.db.scalars(statement).all())

        for job in jobs:
            job.status = "processing"
            job.claimed_at = func.now()
            job.claim_token = uuid.uuid4()

            # Count the attempt at claim time so worker crashes
            # are included in the retry limit.
            job.attempts += 1

        self.db.flush()

        return jobs

    def heartbeat(
        self,
        job_id: uuid.UUID,
        claim_token: uuid.UUID,
    ) -> bool:

        statement = (
            update(VectorCleanupJob)
            .where(
                VectorCleanupJob.id == job_id,
                VectorCleanupJob.status == "processing",
                VectorCleanupJob.claim_token == claim_token,
            )
            .values(
                claimed_at=func.now(),
            )
            .execution_options(
                synchronize_session=False,
            )
        )

        result = self.db.execute(statement)

        return result.rowcount == 1

    def mark_completed(
        self,
        job_id: uuid.UUID,
        claim_token: uuid.UUID,
    ) -> bool:

        job = self._get_owned_job(
            job_id=job_id,
            claim_token=claim_token,
        )

        if job is None:
            return False

        job.status = "completed"
        job.last_error = None
        job.claimed_at = None
        job.claim_token = None

        self.db.flush()

        return True

    def record_failure(
        self,
        job_id: uuid.UUID,
        claim_token: uuid.UUID,
        error: str,
        max_attempts: int = 5,
    ) -> bool:

        if max_attempts <= 0:
            raise ValueError("max_attempts must be positive.")

        job = self._get_owned_job(
            job_id=job_id,
            claim_token=claim_token,
        )

        if job is None:
            return False

        # Attempts were already incremented when this job was claimed.
        job.last_error = error
        job.claimed_at = None
        job.claim_token = None

        if job.attempts >= max_attempts:
            job.status = "failed"
        else:
            job.status = "pending"

        self.db.flush()

        return True

    def _get_owned_job(
        self,
        job_id: uuid.UUID,
        claim_token: uuid.UUID,
    ) -> VectorCleanupJob | None:

        statement = (
            select(VectorCleanupJob)
            .where(
                VectorCleanupJob.id == job_id,
                VectorCleanupJob.status == "processing",
                VectorCleanupJob.claim_token == claim_token,
            )
            .with_for_update()
        )

        return self.db.scalar(statement)
