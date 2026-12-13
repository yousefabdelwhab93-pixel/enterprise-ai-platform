
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # Application
    APP_NAME: str = "Enterprise AI Knowledge & Support Platform"
    APP_ENV: str = "development"
    DEBUG: bool = True

    # Inception API
    INCEPTION_API_KEY: str = ""
    INCEPTION_MODEL: str = ""

    # Jina Embeddings & Reranking
    JINA_API_KEY: str = ""
    JINA_EMBEDDING_MODEL: str = ""
    JINA_RERANKER_MODEL: str = "jina-reranker-v2-base-multilingual"

    # Langfuse Observability
    LANGFUSE_ENABLED: bool = False
    LANGFUSE_SECRET_KEY: str = ""
    LANGFUSE_PUBLIC_KEY: str = ""
    LANGFUSE_HOST: str = "https://cloud.langfuse.com"

    # Milvus
    MILVUS_URI: str = "http://localhost:19530"
    MILVUS_TOKEN: str = ""
    MILVUS_COLLECTION_NAME: str = "enterprise_knowledge"

    # PostgreSQL
    DATABASE_URL: str = ""

    # Object Storage (MinIO / S3-compatible)
    STORAGE_ENDPOINT_URL: str = "http://localhost:9000"
    STORAGE_ACCESS_KEY: str = ""
    STORAGE_SECRET_KEY: str = ""
    STORAGE_BUCKET_NAME: str = "enterprise-documents"
    STORAGE_REGION: str = "us-east-1"

    # JWT Authentication
    JWT_SECRET_KEY: str = ""
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
