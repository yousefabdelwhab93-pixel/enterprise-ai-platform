
import unittest
import uuid

from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from backend.app.services.vector_cleanup_worker import VectorCleanupWorker


def create_job(attempts=0):
    return SimpleNamespace(
        id=uuid.uuid4(),
        collection_name="enterprise_knowledge",
        chunk_ids=["chunk-1", "chunk-2"],
        status="processing",
        attempts=attempts,
        claimed_at=None,
        claim_token=uuid.uuid4(),
        last_error=None,
    )


def claim_jobs(jobs):
    """Simulate the repository claiming jobs and incrementing attempts."""
    for job in jobs:
        job.attempts += 1
        job.status = "processing"
    return jobs


def mark_completed(job_id, claim_token, job):
    if job.id != job_id or job.claim_token != claim_token:
        return False

    job.status = "completed"
    job.claimed_at = None
    job.claim_token = None
    job.last_error = None

    return True


def record_failure(job_id, claim_token, error, max_attempts, job):
    if job.id != job_id or job.claim_token != claim_token:
        return False

    # Attempts are already incremented during claiming.
    job.last_error = error
    job.claimed_at = None
    job.claim_token = None

    if job.attempts >= max_attempts:
        job.status = "failed"
    else:
        job.status = "pending"

    return True


class TestVectorCleanupWorker(unittest.TestCase):

    @patch("backend.app.services.vector_cleanup_worker.MilvusDBClient")
    @patch("backend.app.services.vector_cleanup_worker.VectorCleanupJobRepository")
    @patch("backend.app.services.vector_cleanup_worker.SessionLocal")
    def test_successful_cleanup(
        self,
        mock_session_local,
        mock_repository_class,
        mock_milvus_class,
    ):
        db = MagicMock()
        mock_session_local.return_value = db

        job = create_job()
        original_claim_token = job.claim_token

        repository = mock_repository_class.return_value
        repository.claim_pending_jobs.side_effect = (
            lambda **kwargs: claim_jobs([job])
        )

        repository.mark_completed.side_effect = (
            lambda job_id, claim_token: mark_completed(
                job_id, claim_token, job
            )
        )

        milvus = mock_milvus_class.return_value

        result = VectorCleanupWorker.process_pending_jobs()

        repository.claim_pending_jobs.assert_called_once_with(
            limit=100,
            stale_after_minutes=10,
            max_attempts=5,
        )

        self.assertEqual(job.attempts, 1)

        milvus.delete_chunks_by_ids.assert_called_once_with(
            collection_name="enterprise_knowledge",
            chunk_ids=["chunk-1", "chunk-2"],
        )

        repository.mark_completed.assert_called_once_with(
            job_id=job.id,
            claim_token=original_claim_token,
        )

        self.assertEqual(db.commit.call_count, 2)

        self.assertEqual(job.status, "completed")
        self.assertIsNone(job.claimed_at)
        self.assertIsNone(job.claim_token)

        self.assertEqual(result["processed"], 1)
        self.assertEqual(result["completed"], 1)
        self.assertEqual(result["failed"], 0)
        self.assertEqual(result["ownership_lost"], 0)

        milvus.close.assert_called_once()
        db.close.assert_called_once()

    @patch("backend.app.services.vector_cleanup_worker.MilvusDBClient")
    @patch("backend.app.services.vector_cleanup_worker.VectorCleanupJobRepository")
    @patch("backend.app.services.vector_cleanup_worker.SessionLocal")
    def test_cleanup_failure(
        self,
        mock_session_local,
        mock_repository_class,
        mock_milvus_class,
    ):
        db = MagicMock()
        mock_session_local.return_value = db

        job = create_job()
        original_claim_token = job.claim_token

        repository = mock_repository_class.return_value
        repository.claim_pending_jobs.side_effect = (
            lambda **kwargs: claim_jobs([job])
        )

        repository.record_failure.side_effect = (
            lambda job_id, claim_token, error, max_attempts: (
                record_failure(
                    job_id, claim_token, error, max_attempts, job
                )
            )
        )

        milvus = mock_milvus_class.return_value
        milvus.delete_chunks_by_ids.side_effect = Exception(
            "Simulated Milvus failure"
        )

        result = VectorCleanupWorker.process_pending_jobs()

        repository.record_failure.assert_called_once_with(
            job_id=job.id,
            claim_token=original_claim_token,
            error="Simulated Milvus failure",
            max_attempts=5,
        )

        self.assertEqual(job.attempts, 1)
        self.assertEqual(job.status, "pending")
        self.assertIsNone(job.claimed_at)
        self.assertIsNone(job.claim_token)
        self.assertEqual(
            job.last_error,
            "Simulated Milvus failure",
        )

        self.assertEqual(result["processed"], 1)
        self.assertEqual(result["completed"], 0)
        self.assertEqual(result["failed"], 0)

        self.assertEqual(db.commit.call_count, 2)
        db.rollback.assert_called_once()

        milvus.close.assert_called_once()
        db.close.assert_called_once()

    @patch("backend.app.services.vector_cleanup_worker.MilvusDBClient")
    @patch("backend.app.services.vector_cleanup_worker.VectorCleanupJobRepository")
    @patch("backend.app.services.vector_cleanup_worker.SessionLocal")
    def test_maximum_attempts_reached(
        self,
        mock_session_local,
        mock_repository_class,
        mock_milvus_class,
    ):
        db = MagicMock()
        mock_session_local.return_value = db

        # The next claim should bring attempts from 4 to 5.
        job = create_job(attempts=4)

        repository = mock_repository_class.return_value
        repository.claim_pending_jobs.side_effect = (
            lambda **kwargs: claim_jobs([job])
        )

        repository.record_failure.side_effect = (
            lambda job_id, claim_token, error, max_attempts: (
                record_failure(
                    job_id, claim_token, error, max_attempts, job
                )
            )
        )

        milvus = mock_milvus_class.return_value
        milvus.delete_chunks_by_ids.side_effect = Exception(
            "Simulated Milvus failure"
        )

        result = VectorCleanupWorker.process_pending_jobs()

        self.assertEqual(job.attempts, 5)
        self.assertEqual(job.status, "failed")
        self.assertIsNone(job.claimed_at)
        self.assertIsNone(job.claim_token)

        self.assertEqual(result["processed"], 1)
        self.assertEqual(result["completed"], 0)
        self.assertEqual(result["failed"], 1)

        repository.record_failure.assert_called_once()

        self.assertEqual(db.commit.call_count, 2)
        db.rollback.assert_called_once()

        milvus.close.assert_called_once()
        db.close.assert_called_once()

    @patch("backend.app.services.vector_cleanup_worker.MilvusDBClient")
    @patch("backend.app.services.vector_cleanup_worker.VectorCleanupJobRepository")
    @patch("backend.app.services.vector_cleanup_worker.SessionLocal")
    def test_ownership_lost(
        self,
        mock_session_local,
        mock_repository_class,
        mock_milvus_class,
    ):
        db = MagicMock()
        mock_session_local.return_value = db

        job = create_job()
        original_claim_token = job.claim_token

        repository = mock_repository_class.return_value
        repository.claim_pending_jobs.side_effect = (
            lambda **kwargs: claim_jobs([job])
        )
        repository.mark_completed.return_value = False

        milvus = mock_milvus_class.return_value

        result = VectorCleanupWorker.process_pending_jobs()

        repository.mark_completed.assert_called_once_with(
            job_id=job.id,
            claim_token=original_claim_token,
        )

        self.assertEqual(result["processed"], 1)
        self.assertEqual(result["completed"], 0)
        self.assertEqual(result["ownership_lost"], 1)

        milvus.close.assert_called_once()
        db.close.assert_called_once()

    @patch("backend.app.services.vector_cleanup_worker.SessionLocal")
    def test_invalid_batch_size(self, mock_session_local):
        with self.assertRaises(ValueError):
            VectorCleanupWorker.process_pending_jobs(batch_size=0)

        mock_session_local.assert_not_called()


if __name__ == "__main__":
    unittest.main(verbosity=2)
