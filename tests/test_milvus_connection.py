
from backend.app.integrations.vector_db.milvus import MilvusDBClient


def test_milvus_connection():
    milvus = MilvusDBClient()

    try:
        collections = milvus.list_collections()

        print("Milvus Connection: SUCCESS")
        print("Collections:", collections)

        assert isinstance(collections, list)

    finally:
        milvus.close()


if __name__ == "__main__":
    test_milvus_connection()
    print("All Milvus Connection Tests Passed")
