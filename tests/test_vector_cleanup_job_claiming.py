
import unittest
import uuid

from datetime import datetime, timedelta, timezone

from sqlalchemy import create_engine, delete
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker

from backend.app.core.config import settings
from backend.app.models.vector_cleanup_job import VectorCleanupJob
from backend.app.repositories.vector_cleanup_job_repository import (
    VectorCleanupJobRepository,
)


TEST_DATABASE_NAME = "enterprise_ai_platform_test"
MAX_ATTEMPTS = 5


class TestVectorCleanupJobClaiming(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        database_url = make_url(settings.DATABASE_URL).set(
            database=TEST_DATABASE_NAME
        )

        if database_url.database != TEST_DATABASE_NAME:
            raise RuntimeError("Unsafe test database configuration.")

        cls.engine = create_engine(
            database_url,
            pool_pre_ping=True,
        )

        cls.SessionLocal = sessionmaker(
            bind=cls.engine,
            autoflush=False,
            expire_on_commit=False,
        )

    @classmethod
    def tearDownClass(cls):
        cls.engine.dispose()

    def create_test_job(
        self,
        status="pending",
        claimed_at=None,
        attempts=0,
        claim_token=None,
    ):
        session = self.SessionLocal()
        job_id = None

        try:
            job = VectorCleanupJob(
                collection_name="enterprise_knowledge",
                chunk_ids=[f"test-{uuid.uuid4()}"],
                status=status,
                claimed_at=claimed_at,
                attempts=attempts,
                claim_token=claim_token,
            )

            session.add(job)
            session.commit()

            job_id = job.id
            return job_id

        finally:
            session.close()

    def delete_test_job(self, job_id):
        if job_id is None:
            return

        with self.engine.begin() as connection:
            connection.execute(
                delete(VectorCleanupJob).where(
                    VectorCleanupJob.id == job_id
                )
            )

    def test_skip_locked_prevents_duplicate_claiming(self):
        job_id = None
        session_a = self.SessionLocal()
        session_b = self.SessionLocal()

        try:
            job_id = self.create_test_job()

            repository_a = VectorCleanupJobRepository(session_a)

            jobs_a = repository_a.claim_pending_jobs(
                limit=1,
                stale_after_minutes=10,
                max_attempts=MAX_ATTEMPTS,
            )

            self.assertEqual(len(jobs_a), 1)
            self.assertEqual(jobs_a[0].id, job_id)
            self.assertEqual(jobs_a[0].status, "processing")
            self.assertEqual(jobs_a[0].attempts, 1)
            self.assertIsNotNone(jobs_a[0].claimed_at)
            self.assertIsNotNone(jobs_a[0].claim_token)

            repository_b = VectorCleanupJobRepository(session_b)

            jobs_b = repository_b.claim_pending_jobs(
                limit=1,
                stale_after_minutes=10,
                max_attempts=MAX_ATTEMPTS,
            )

            self.assertEqual(len(jobs_b), 0)

            session_a.commit()
            session_b.commit()

        finally:
            session_a.rollback()
            session_b.rollback()
            session_a.close()
            session_b.close()
            self.delete_test_job(job_id)

    def test_completed_jobs_are_not_claimed(self):
        session = self.SessionLocal()
        job_id = None

        try:
            job_id = self.create_test_job(status="completed")

            repository = VectorCleanupJobRepository(session)
            jobs = repository.claim_pending_jobs(limit=10)

            self.assertFalse(
                any(current.id == job_id for current in jobs)
            )

            session.rollback()

        finally:
            session.close()
            self.delete_test_job(job_id)

    def test_recent_processing_job_is_not_reclaimed(self):
        job_id = None
        session = self.SessionLocal()

        try:
            recent_claim = (
                datetime.now(timezone.utc) - timedelta(minutes=5)
            )

            job_id = self.create_test_job(
                status="processing",
                claimed_at=recent_claim,
                attempts=1,
                claim_token=uuid.uuid4(),
            )

            repository = VectorCleanupJobRepository(session)

            jobs = repository.claim_pending_jobs(
                limit=10,
                stale_after_minutes=10,
                max_attempts=MAX_ATTEMPTS,
            )

            self.assertFalse(
                any(current.id == job_id for current in jobs)
            )

            session.rollback()

        finally:
            session.close()
            self.delete_test_job(job_id)

    def test_stale_processing_job_is_reclaimed(self):
        job_id = None
        session = self.SessionLocal()

        try:
            stale_claim = (
                datetime.now(timezone.utc) - timedelta(minutes=11)
            )

            job_id = self.create_test_job(
                status="processing",
                claimed_at=stale_claim,
                attempts=1,
                claim_token=uuid.uuid4(),
            )

            repository = VectorCleanupJobRepository(session)

            jobs = repository.claim_pending_jobs(
                limit=10,
                stale_after_minutes=10,
                max_attempts=MAX_ATTEMPTS,
            )

            reclaimed_job = next(
                (job for job in jobs if job.id == job_id),
                None,
            )

            self.assertIsNotNone(reclaimed_job)
            self.assertEqual(reclaimed_job.status, "processing")
            self.assertEqual(reclaimed_job.attempts, 2)
            self.assertGreater(reclaimed_job.claimed_at, stale_claim)
            self.assertIsNotNone(reclaimed_job.claim_token)

            session.rollback()

        finally:
            session.close()
            self.delete_test_job(job_id)

    def test_exhausted_stale_job_is_marked_failed(self):
        job_id = None
        session = self.SessionLocal()

        try:
            stale_claim = (
                datetime.now(timezone.utc) - timedelta(minutes=11)
            )

            job_id = self.create_test_job(
                status="processing",
                claimed_at=stale_claim,
                attempts=MAX_ATTEMPTS,
                claim_token=uuid.uuid4(),
            )

            repository = VectorCleanupJobRepository(session)

            jobs = repository.claim_pending_jobs(
                limit=10,
                stale_after_minutes=10,
                max_attempts=MAX_ATTEMPTS,
            )

            self.assertFalse(
                any(job.id == job_id for job in jobs)
            )

            session.commit()

            failed_job = session.get(VectorCleanupJob, job_id)

            self.assertEqual(failed_job.status, "failed")
            self.assertEqual(failed_job.attempts, MAX_ATTEMPTS)
            self.assertIsNone(failed_job.claimed_at)
            self.assertIsNone(failed_job.claim_token)
            self.assertIsNotNone(failed_job.last_error)

        finally:
            session.close()
            self.delete_test_job(job_id)


if __name__ == "__main__":
    unittest.main(verbosity=2)
