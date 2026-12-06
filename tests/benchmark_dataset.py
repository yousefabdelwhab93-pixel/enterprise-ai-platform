
from uuid import uuid5, NAMESPACE_DNS


TOPICS = {
    "artificial_intelligence": {
        "name": "Artificial Intelligence",
        "concepts": [
            "intelligent agents",
            "knowledge representation",
            "reasoning systems",
            "decision making",
            "AI applications",
            "expert systems",
            "problem solving",
            "autonomous systems",
            "planning algorithms",
            "intelligent automation",
        ],
    },
    "machine_learning": {
        "name": "Machine Learning",
        "concepts": [
            "supervised learning",
            "unsupervised learning",
            "classification models",
            "regression algorithms",
            "feature engineering",
            "model evaluation",
            "cross validation",
            "overfitting prevention",
            "training datasets",
            "hyperparameter tuning",
        ],
    },
    "deep_learning": {
        "name": "Deep Learning",
        "concepts": [
            "neural networks",
            "convolutional layers",
            "recurrent networks",
            "transformer architecture",
            "backpropagation",
            "activation functions",
            "gradient descent",
            "attention mechanisms",
            "deep neural models",
            "representation learning",
        ],
    },
    "nlp": {
        "name": "Natural Language Processing",
        "concepts": [
            "text tokenization",
            "named entity recognition",
            "sentiment analysis",
            "language modeling",
            "text classification",
            "machine translation",
            "semantic analysis",
            "text normalization",
            "word embeddings",
            "language understanding",
        ],
    },
    "computer_vision": {
        "name": "Computer Vision",
        "concepts": [
            "image classification",
            "object detection",
            "image segmentation",
            "feature extraction",
            "image augmentation",
            "visual recognition",
            "convolutional networks",
            "image preprocessing",
            "object tracking",
            "visual representation",
        ],
    },
    "vector_databases": {
        "name": "Vector Databases",
        "concepts": [
            "vector indexing",
            "similarity search",
            "cosine similarity",
            "HNSW indexing",
            "IVF indexing",
            "vector storage",
            "nearest neighbor search",
            "embedding dimensions",
            "approximate search",
            "vector retrieval",
        ],
    },
    "rag_systems": {
        "name": "Retrieval Augmented Generation",
        "concepts": [
            "document retrieval",
            "context augmentation",
            "retrieval pipelines",
            "hybrid search",
            "semantic chunking",
            "reranking models",
            "retriever evaluation",
            "context windows",
            "grounded generation",
            "RAG evaluation",
        ],
    },
    "cloud_computing": {
        "name": "Cloud Computing",
        "concepts": [
            "cloud infrastructure",
            "virtual machines",
            "container orchestration",
            "cloud storage",
            "distributed systems",
            "load balancing",
            "scalable services",
            "cloud networking",
            "resource allocation",
            "service availability",
        ],
    },
    "cybersecurity": {
        "name": "Cybersecurity",
        "concepts": [
            "network security",
            "access control",
            "encryption algorithms",
            "threat detection",
            "security monitoring",
            "identity management",
            "vulnerability assessment",
            "authentication systems",
            "intrusion detection",
            "data protection",
        ],
    },
    "software_engineering": {
        "name": "Software Engineering",
        "concepts": [
            "software architecture",
            "API design",
            "unit testing",
            "integration testing",
            "database design",
            "code maintainability",
            "design patterns",
            "version control",
            "continuous integration",
            "system reliability",
        ],
    },
}


TEMPLATES = [
    "{concept} is an important area of {topic}. It is commonly used to improve system performance and solve practical engineering problems.",
    "In {topic}, engineers use {concept} to build reliable applications. The implementation depends on the system requirements and available resources.",
    "A practical application of {concept} involves designing, testing, and evaluating solutions within the broader field of {topic}.",
    "Understanding {concept} helps developers make better technical decisions when building modern {topic} systems.",
    "The performance of {concept} can be evaluated using experiments, measurable metrics, and representative datasets in {topic}.",
    "Modern systems apply {concept} to improve efficiency, scalability, and reliability across different {topic} applications.",
    "One challenge associated with {concept} is selecting suitable configurations for the target {topic} workload.",
    "Researchers study {concept} to understand its advantages, limitations, and practical applications in {topic}.",
    "The design of {concept} should consider accuracy, computational cost, and maintainability in {topic} projects.",
    "Engineers compare different approaches to {concept} before selecting a solution for a specific {topic} application.",
]


def generate_benchmark_chunks(chunks_per_topic: int = 100) -> list[dict]:
    """Generate deterministic benchmark chunks."""

    chunks = []

    for topic_id, topic_data in TOPICS.items():
        topic_name = topic_data["name"]
        concepts = topic_data["concepts"]

        for index in range(chunks_per_topic):
            concept = concepts[index % len(concepts)]
            template = TEMPLATES[index % len(TEMPLATES)]

            text = template.format(
                concept=concept,
                topic=topic_name,
            )

            # Add controlled variation to avoid identical records.
            variation = index // len(TEMPLATES)

            text += (
                f" Experiment reference {variation}. "
                f"Technical record number {index + 1}."
            )

            chunk_id = str(
                uuid5(
                    NAMESPACE_DNS,
                    f"benchmark:{topic_id}:{index}",
                )
            )

            chunks.append({
                "chunk_id": chunk_id,
                "topic_id": topic_id,
                "topic_name": topic_name,
                "chunk_index": index,
                "text": text,
            })

    return chunks


def main():
    chunks = generate_benchmark_chunks()

    print("Benchmark Dataset Generated")
    print("Total chunks:", len(chunks))
    print("Total topics:", len(TOPICS))

    for topic_id, topic_data in TOPICS.items():
        count = sum(
            1 for chunk in chunks
            if chunk["topic_id"] == topic_id
        )

        print(f"{topic_data['name']}: {count} chunks")

    print("\nSample chunk:")
    print(chunks[0]["text"])

    assert len(chunks) == 1000
    assert len({chunk["chunk_id"] for chunk in chunks}) == 1000


if __name__ == "__main__":
    main()
