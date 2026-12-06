
from backend.app.integrations.vector_db.milvus import MilvusDBClient


def test_index_configurations():
    flat = MilvusDBClient._get_index_params("FLAT")
    hnsw = MilvusDBClient._get_index_params("HNSW")
    ivf = MilvusDBClient._get_index_params("IVF_FLAT")

    assert flat["index_type"] == "FLAT"
    assert hnsw["params"]["M"] == 16
    assert hnsw["params"]["efConstruction"] == 200
    assert ivf["params"]["nlist"] == 128

    print("FLAT Configuration: Passed")
    print("HNSW Configuration: Passed")
    print("IVF_FLAT Configuration: Passed")


def test_invalid_index():
    try:
        MilvusDBClient._get_index_params("INVALID")
    except ValueError:
        print("Invalid Index Validation: Passed")
    else:
        raise AssertionError("Invalid index was accepted.")


if __name__ == "__main__":
    test_index_configurations()
    test_invalid_index()
    print("All Milvus Index Configuration Tests Passed")
