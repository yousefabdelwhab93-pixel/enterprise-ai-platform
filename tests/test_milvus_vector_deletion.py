
from uuid import uuid4

from backend.app.integrations.vector_db.milvus import MilvusDBClient


def test_milvus_vector_deletion():

    milvus = MilvusDBClient()

    # Use a unique collection to protect existing data.
    collection_name = f"test_delete_{uuid4().hex[:16]}"

    tenant_id = str(uuid4())
    document_id = str(uuid4())

    chunk_ids = [str(uuid4()) for _ in range(3)]

    collection_created = False

    try:
        # 1. Create an isolated test collection.
        created = milvus.create_vector_collection(
            collection_name=collection_name,
            index_type="FLAT",
            embedding_dimension=1024,
        )

        assert created is True
        collection_created = True

        # 2. Prepare three test vectors.
        chunks = []

        for index, chunk_id in enumerate(chunk_ids):

            embedding = [0.0] * 1024
            embedding[index] = 1.0

            chunks.append({
                "chunk_id": chunk_id,
                "tenant_id": tenant_id,
                "document_id": document_id,
                "chunk_index": index,
                "section_number": None,
                "embedding": embedding,
            })

        # 3. Insert vectors.
        result = milvus.insert_chunks(
            collection_name=collection_name,
            chunks=chunks,
        )

        print("Insert result:", result)

        milvus.connect().flush(
            collection_name=collection_name
        )

        # 4. Verify all three vectors exist.
        existing = milvus.connect().get(
            collection_name=collection_name,
            ids=chunk_ids,
            output_fields=["chunk_id"],
        )

        assert len(existing) == 3

        print("Initial insertion: Passed")

        # 5. Delete only the first vector.
        delete_result = milvus.delete_chunks_by_ids(
            collection_name=collection_name,
            chunk_ids=[chunk_ids[0]],
        )

        print("Delete result:", delete_result)

        milvus.connect().flush(
            collection_name=collection_name
        )

        # 6. Verify the deleted vector is gone.
        remaining = milvus.connect().get(
            collection_name=collection_name,
            ids=chunk_ids,
            output_fields=["chunk_id"],
        )

        remaining_ids = {
            item["chunk_id"] for item in remaining
        }

        assert chunk_ids[0] not in remaining_ids
        assert chunk_ids[1] in remaining_ids
        assert chunk_ids[2] in remaining_ids
        assert len(remaining_ids) == 2

        print("Specific vector deletion: Passed")
        print("Remaining vectors:", len(remaining_ids))

    finally:
        # 7. Remove only this temporary test collection.
        if collection_created:
            milvus.connect().drop_collection(
                collection_name=collection_name
            )

            print("Temporary collection removed.")

        milvus.close()


if __name__ == "__main__":
    test_milvus_vector_deletion()
