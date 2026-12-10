
import math

from pymilvus import MilvusClient, DataType

from backend.app.core.config import settings


class MilvusDBClient:
    """Manage Milvus connections, collections, indexes, and vector search."""

    SUPPORTED_INDEXES = {"FLAT", "HNSW", "IVF_FLAT"}
    SUPPORTED_METRICS = {"COSINE", "IP", "L2"}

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

    # --------------------------------------------------
    # Connection Management
    # --------------------------------------------------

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

    # --------------------------------------------------
    # Validation Helpers
    # --------------------------------------------------

    @staticmethod
    def _validate_index_type(index_type: str) -> str:
        if not isinstance(index_type, str):
            raise ValueError("index_type must be a string.")

        index_type = index_type.upper()

        if index_type not in MilvusDBClient.SUPPORTED_INDEXES:
            raise ValueError(
                f"Unsupported index type: {index_type}"
            )

        return index_type

    @staticmethod
    def _validate_metric_type(metric_type: str) -> str:
        if not isinstance(metric_type, str):
            raise ValueError("metric_type must be a string.")

        metric_type = metric_type.upper()

        if metric_type not in MilvusDBClient.SUPPORTED_METRICS:
            raise ValueError(
                f"Unsupported metric type: {metric_type}"
            )

        return metric_type

    @staticmethod
    def _validate_embedding(
        embedding: list[float],
        expected_dimension: int,
    ) -> None:
        if not isinstance(embedding, list):
            raise ValueError("Embedding must be a list.")

        if len(embedding) != expected_dimension:
            raise ValueError(
                f"Expected {expected_dimension} dimensions, "
                f"got {len(embedding)}."
            )

        for value in embedding:
            if (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not math.isfinite(value)
            ):
                raise ValueError(
                    "Embedding must contain only finite numeric values."
                )

    # --------------------------------------------------
    # Index Configuration
    # --------------------------------------------------

    @staticmethod
    def _get_index_params(
        index_type: str,
        metric_type: str = "COSINE",
    ) -> dict:
        """Return index configuration for the selected index type."""

        index_type = MilvusDBClient._validate_index_type(
            index_type
        )

        metric_type = MilvusDBClient._validate_metric_type(
            metric_type
        )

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

    # --------------------------------------------------
    # Collection Management
    # --------------------------------------------------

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

        if embedding_dimension <= 0:
            raise ValueError(
                "Embedding dimension must be positive."
            )

        index_type = self._validate_index_type(index_type)
        metric_type = self._validate_metric_type(metric_type)

        client = self.connect()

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

    # --------------------------------------------------
    # Vector Insertion
    # --------------------------------------------------

    def insert_chunks(
        self,
        collection_name: str,
        chunks: list[dict],
        embedding_dimension: int = 1024,
    ) -> dict:
        """
        Insert chunk embeddings and metadata into Milvus.

        Does not modify the original input dictionaries.
        """

        if not chunks:
            return {"insert_count": 0}

        if embedding_dimension <= 0:
            raise ValueError(
                "Embedding dimension must be positive."
            )

        required_fields = {
            "chunk_id",
            "tenant_id",
            "document_id",
            "chunk_index",
            "embedding",
        }

        normalized_chunks = []

        for chunk in chunks:
            if not isinstance(chunk, dict):
                raise ValueError(
                    "Each chunk must be a dictionary."
                )

            missing = required_fields - chunk.keys()

            if missing:
                raise ValueError(
                    f"Missing chunk fields: {missing}"
                )

            # Validate string identifiers.
            for field in (
                "chunk_id",
                "tenant_id",
                "document_id",
            ):
                value = chunk[field]

                if (
                    not isinstance(value, str)
                    or not value.strip()
                    or len(value) > 36
                ):
                    raise ValueError(
                        f"{field} must be a non-empty string "
                        "with a maximum length of 36."
                    )

            # Validate chunk index.
            chunk_index = chunk["chunk_index"]

            if (
                isinstance(chunk_index, bool)
                or not isinstance(chunk_index, int)
                or chunk_index < 0
            ):
                raise ValueError(
                    "chunk_index must be a non-negative integer."
                )

            # Validate embedding dimensions and values.
            self._validate_embedding(
                embedding=chunk["embedding"],
                expected_dimension=embedding_dimension,
            )

            # Validate optional section number.
            section_number = chunk.get("section_number")

            if section_number is not None:
                if (
                    not isinstance(section_number, str)
                    or len(section_number) > 50
                ):
                    raise ValueError(
                        "section_number must be a string "
                        "with a maximum length of 50."
                    )

            # Copy instead of modifying the original dictionary.
            normalized_chunk = dict(chunk)

            normalized_chunk["embedding"] = [
                float(value)
                for value in chunk["embedding"]
            ]

            normalized_chunk["section_number"] = section_number

            normalized_chunks.append(normalized_chunk)

        return self.connect().insert(
            collection_name=collection_name,
            data=normalized_chunks,
        )

    # --------------------------------------------------
    # Vector Deletion
    # --------------------------------------------------

    def delete_chunks_by_ids(
        self,
        collection_name: str,
        chunk_ids: list[str],
    ) -> dict:
        """Delete specific chunk vectors using their primary keys."""

        if not chunk_ids:
            return {"delete_count": 0}

        if any(
            not isinstance(chunk_id, str)
            or not chunk_id.strip()
            or len(chunk_id) > 36
            for chunk_id in chunk_ids
        ):
            raise ValueError(
                "chunk_ids must contain valid non-empty strings "
                "with a maximum length of 36."
            )

        return self.connect().delete(
            collection_name=collection_name,
            ids=chunk_ids,
        )

    # --------------------------------------------------
    # Tenant Filtering
    # --------------------------------------------------

    @staticmethod
    def _build_tenant_filter(tenant_id: str) -> str:
        """Build a filter that restricts search to one tenant."""

        if (
            not isinstance(tenant_id, str)
            or not tenant_id.strip()
            or len(tenant_id) > 36
        ):
            raise ValueError(
                "A valid tenant_id is required."
            )

        safe_tenant_id = (
            tenant_id
            .replace("\\", "\\\\")
            .replace('"', '\\"')
        )

        return f'tenant_id == "{safe_tenant_id}"'

    # --------------------------------------------------
    # Vector Search
    # --------------------------------------------------

    def search_chunks(
        self,
        collection_name: str,
        query_embedding: list[float],
        tenant_id: str,
        index_type: str = "HNSW",
        limit: int = 5,
        embedding_dimension: int = 1024,
        metric_type: str = "COSINE",
    ) -> list[dict]:
        """
        Search for similar chunks with mandatory tenant filtering.

        IMPORTANT:
        index_type and metric_type must match the collection's
        actual vector index configuration.
        """

        if embedding_dimension <= 0:
            raise ValueError(
                "Embedding dimension must be positive."
            )

        self._validate_embedding(
            embedding=query_embedding,
            expected_dimension=embedding_dimension,
        )

        if (
            isinstance(limit, bool)
            or not isinstance(limit, int)
            or limit <= 0
        ):
            raise ValueError(
                "limit must be a positive integer."
            )

        index_type = self._validate_index_type(index_type)
        metric_type = self._validate_metric_type(metric_type)

        # Search parameters must match the actual index type.
        if index_type == "FLAT":
            search_params = {}

        elif index_type == "HNSW":
            search_params = {
                "ef": max(64, limit),
            }

        elif index_type == "IVF_FLAT":
            search_params = {
                "nprobe": 16,
            }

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
                "metric_type": metric_type,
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
