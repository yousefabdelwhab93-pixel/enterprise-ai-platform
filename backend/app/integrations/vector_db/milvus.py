
from pymilvus import MilvusClient, DataType

from backend.app.core.config import settings


class MilvusDBClient:
    """Manage Milvus connections, collections, indexes, and vector search."""

    SUPPORTED_INDEXES = {"FLAT", "HNSW", "IVF_FLAT"}

    def __init__(
        self,
        uri: str | None = None,
        token: str | None = None,
    ):
        self.uri = uri or settings.MILVUS_URI
        self.token = (
            token if token is not None else settings.MILVUS_TOKEN
        )
        self._client: MilvusClient | None = None

    def connect(self) -> MilvusClient:
        """Create a connection only when it is first needed."""
        if self._client is None:
            config = {"uri": self.uri}

            if self.token:
                config["token"] = self.token

            self._client = MilvusClient(**config)

        return self._client

    def close(self) -> None:
        """Close the current connection."""
        if self._client is not None:
            self._client.close()
            self._client = None

    def list_collections(self) -> list[str]:
        return self.connect().list_collections()

    def has_collection(self, collection_name: str) -> bool:
        return self.connect().has_collection(collection_name)

    @staticmethod
    def _get_index_params(
        index_type: str,
        metric_type: str = "COSINE",
    ) -> dict:
        """Return index configuration for the selected index type."""

        index_type = index_type.upper()

        if index_type == "FLAT":
            params = {}

        elif index_type == "HNSW":
            params = {
                "M": 16,
                "efConstruction": 200,
            }

        elif index_type == "IVF_FLAT":
            params = {
                "nlist": 128,
            }

        else:
            raise ValueError(
                f"Unsupported index type: {index_type}"
            )

        return {
            "index_type": index_type,
            "metric_type": metric_type,
            "params": params,
        }

    def create_vector_collection(
        self,
        collection_name: str,
        index_type: str = "HNSW",
        embedding_dimension: int = 1024,
        metric_type: str = "COSINE",
    ) -> bool:
        """
        Create a collection for document chunk embeddings.

        Returns False if the collection already exists.
        """

        client = self.connect()

        index_type = index_type.upper()

        if index_type not in self.SUPPORTED_INDEXES:
            raise ValueError(
                f"Unsupported index type: {index_type}"
            )

        if embedding_dimension <= 0:
            raise ValueError(
                "Embedding dimension must be positive."
            )

        if client.has_collection(collection_name):
            return False

        schema = client.create_schema(
            auto_id=False,
            enable_dynamic_field=False,
        )

        schema.add_field(
            field_name="chunk_id",
            datatype=DataType.VARCHAR,
            is_primary=True,
            max_length=36,
        )

        schema.add_field(
            field_name="tenant_id",
            datatype=DataType.VARCHAR,
            max_length=36,
        )

        schema.add_field(
            field_name="document_id",
            datatype=DataType.VARCHAR,
            max_length=36,
        )

        schema.add_field(
            field_name="chunk_index",
            datatype=DataType.INT64,
        )

        schema.add_field(
            field_name="section_number",
            datatype=DataType.VARCHAR,
            max_length=50,
            nullable=True,
        )

        schema.add_field(
            field_name="embedding",
            datatype=DataType.FLOAT_VECTOR,
            dim=embedding_dimension,
        )

        index_params = client.prepare_index_params()

        index_config = self._get_index_params(
            index_type=index_type,
            metric_type=metric_type,
        )

        index_params.add_index(
            field_name="embedding",
            **index_config,
        )

        client.create_collection(
            collection_name=collection_name,
            schema=schema,
            index_params=index_params,
        )

        return True

    def load_collection(self, collection_name: str) -> None:
        """Load a collection into memory for searching."""
        self.connect().load_collection(
            collection_name=collection_name
        )

    def describe_collection(self, collection_name: str) -> dict:
        """Return collection schema and configuration."""
        return self.connect().describe_collection(
            collection_name=collection_name
        )

    def insert_chunks(
        self,
        collection_name: str,
        chunks: list[dict],
        embedding_dimension: int = 1024,
    ) -> dict:
        """
        Insert chunk embeddings and metadata into Milvus.
        """

        if not chunks:
            return {"insert_count": 0}

        required_fields = {
            "chunk_id",
            "tenant_id",
            "document_id",
            "chunk_index",
            "embedding",
        }

        for chunk in chunks:
            missing = required_fields - chunk.keys()

            if missing:
                raise ValueError(
                    f"Missing chunk fields: {missing}"
                )

            if len(chunk["embedding"]) != embedding_dimension:
                raise ValueError(
                    f"Expected {embedding_dimension} dimensions, "
                    f"got {len(chunk['embedding'])}."
                )

            if chunk.get("section_number") is None:
                chunk["section_number"] = None

        return self.connect().insert(
            collection_name=collection_name,
            data=chunks,
        )

    @staticmethod
    def _build_tenant_filter(tenant_id: str) -> str:
        """Build a filter that restricts search to one tenant."""

        if not tenant_id or not tenant_id.strip():
            raise ValueError("tenant_id is required.")

        safe_tenant_id = (
            tenant_id
            .replace("\\", "\\\\")
            .replace('"', '\\"')
        )

        return f'tenant_id == "{safe_tenant_id}"'

    def search_chunks(
        self,
        collection_name: str,
        query_embedding: list[float],
        tenant_id: str,
        index_type: str = "HNSW",
        limit: int = 5,
        embedding_dimension: int = 1024,
    ) -> list[dict]:
        """
        Search for similar chunks with tenant-level filtering.
        """

        if len(query_embedding) != embedding_dimension:
            raise ValueError(
                f"Expected query dimension {embedding_dimension}, "
                f"got {len(query_embedding)}."
            )

        if limit <= 0:
            raise ValueError("limit must be positive.")

        index_type = index_type.upper()

        if index_type == "FLAT":
            search_params = {}

        elif index_type == "HNSW":
            search_params = {"ef": 64}

        elif index_type == "IVF_FLAT":
            search_params = {"nprobe": 16}

        else:
            raise ValueError(
                f"Unsupported index type: {index_type}"
            )

        results = self.connect().search(
            collection_name=collection_name,
            data=[query_embedding],
            anns_field="embedding",
            filter=self._build_tenant_filter(tenant_id),
            search_params={
                "metric_type": "COSINE",
                "params": search_params,
            },
            limit=limit,
            output_fields=[
                "chunk_id",
                "tenant_id",
                "document_id",
                "chunk_index",
                "section_number",
            ],
        )

        return results[0] if results else []
