
import logging
import time

from backend.app.core.database import SessionLocal
from backend.app.repositories.vector_cleanup_job_repository import (
    VectorCleanupJobRepository,
)
from backend.app.integrations.vector_db.milvus import MilvusDBClient


logger = logging.getLogger(__name__)


class VectorCleanupWorker:

    STALE_AFTER_MINUTES = 10
    MAX_ATTEMPTS = 5
    POLLING_INTERVAL_SECONDS = 30
    BATCH_SIZE = 100

    @staticmethod
    def process_pending_jobs(
        batch_size: int = 100,
    ) -> dict:

        if batch_size <= 0:
            raise ValueError("batch_size must be positive.")

        stats = {
            "processed": 0,
            "completed": 0,
            "failed": 0,
            "ownership_lost": 0,
        }

        db = SessionLocal()
        milvus_client = None

        try:
            repository = VectorCleanupJobRepository(db)

            # Claim jobs and count each attempt at claim time.
            jobs = repository.claim_pending_jobs(
                limit=batch_size,
                stale_after_minutes=(
                    VectorCleanupWorker.STALE_AFTER_MINUTES
                ),
                max_attempts=VectorCleanupWorker.MAX_ATTEMPTS,
            )

            # Capture job data before committing.
            claimed_jobs = [
                {
                    "id": job.id,
                    "collection_name": job.collection_name,
                    "chunk_ids": list(job.chunk_ids),
                    "claim_token": job.claim_token,
                    "attempts": job.attempts,
                }
                for job in jobs
            ]

            # Persist claims and release database locks.
            db.commit()

            logger.info(
                "Claimed %s vector cleanup jobs.",
                len(claimed_jobs),
            )

            for job in claimed_jobs:

                stats["processed"] += 1

                job_id = job["id"]
                collection_name = job["collection_name"]
                chunk_ids = job["chunk_ids"]
                claim_token = job["claim_token"]
                current_attempts = job["attempts"]

                try:
                    if claim_token is None:
                        raise RuntimeError(
                            f"Cleanup job {job_id} has no claim token."
                        )

                    if milvus_client is None:
                        milvus_client = MilvusDBClient()

                    # Delete vectors from Milvus.
                    milvus_client.delete_chunks_by_ids(
                        collection_name=collection_name,
                        chunk_ids=chunk_ids,
                    )

                    # Complete only if we still own the job.
                    completed = repository.mark_completed(
                        job_id=job_id,
                        claim_token=claim_token,
                    )

                    if not completed:
                        db.rollback()
                        stats["ownership_lost"] += 1

                        logger.warning(
                            "Ownership lost for cleanup job %s.",
                            job_id,
                        )
                        continue

                    db.commit()
                    stats["completed"] += 1

                    logger.info(
                        "Cleanup job %s completed successfully.",
                        job_id,
                    )

                except Exception as exc:

                    db.rollback()

                    logger.exception(
                        "Cleanup failed for job %s.",
                        job_id,
                    )

                    if claim_token is None:
                        stats["ownership_lost"] += 1
                        continue

                    try:
                        recorded = repository.record_failure(
                            job_id=job_id,
                            claim_token=claim_token,
                            error=str(exc),
                            max_attempts=(
                                VectorCleanupWorker.MAX_ATTEMPTS
                            ),
                        )

                        if not recorded:
                            db.rollback()
                            stats["ownership_lost"] += 1

                            logger.warning(
                                "Failure update rejected for job %s: "
                                "ownership lost.",
                                job_id,
                            )
                            continue

                        db.commit()

                        # Attempts were already incremented at claim time.
                        if (
                            current_attempts
                            >= VectorCleanupWorker.MAX_ATTEMPTS
                        ):
                            stats["failed"] += 1

                        logger.warning(
                            "Cleanup job %s failure recorded. "
                            "Attempt %s/%s.",
                            job_id,
                            current_attempts,
                            VectorCleanupWorker.MAX_ATTEMPTS,
                        )

                    except Exception:
                        db.rollback()

                        logger.exception(
                            "Could not record failure for job %s.",
                            job_id,
                        )

            return stats

        finally:
            if milvus_client is not None:
                try:
                    milvus_client.close()
                except Exception:
                    logger.exception(
                        "Failed to close Milvus client."
                    )

            db.close()

    @staticmethod
    def run_forever(
        batch_size: int = BATCH_SIZE,
        polling_interval_seconds: int = POLLING_INTERVAL_SECONDS,
    ) -> None:

        if batch_size <= 0:
            raise ValueError("batch_size must be positive.")

        if polling_interval_seconds <= 0:
            raise ValueError(
                "polling_interval_seconds must be positive."
            )

        logger.info("Vector cleanup worker started.")

        try:
            while True:
                try:
                    stats = VectorCleanupWorker.process_pending_jobs(
                        batch_size=batch_size,
                    )

                    # Log each processing cycle.
                    if stats["processed"] > 0:
                        logger.info(
                            "Cleanup cycle finished: %s",
                            stats,
                        )

                    # If jobs were found, immediately check for more.
                    # Otherwise, wait before polling again.
                    if stats["processed"] == 0:
                        time.sleep(polling_interval_seconds)

                except Exception:
                    logger.exception(
                        "Vector cleanup worker cycle failed."
                    )
                    time.sleep(polling_interval_seconds)

        except KeyboardInterrupt:
            logger.info("Vector cleanup worker stopped.")


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format=(
            "%(asctime)s | %(levelname)s | "
            "%(name)s | %(message)s"
        ),
    )

    VectorCleanupWorker.run_forever()
