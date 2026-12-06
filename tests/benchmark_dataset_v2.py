
from uuid import uuid5, NAMESPACE_DNS


TOPICS = {
    "artificial_intelligence": {
        "name": "Artificial Intelligence",
        "concepts": [
            ("Machine Intelligence", "systems designed to perform tasks that normally require human intelligence"),
            ("Knowledge Representation", "methods for storing facts, relationships, and rules in a machine-readable form"),
            ("Expert Systems", "rule-based systems that use domain knowledge to support decisions"),
            ("Search Algorithms", "algorithms that explore possible states to find a suitable solution"),
            ("Planning", "methods for selecting and organizing actions to achieve a target goal"),
            ("Reasoning", "the process of deriving conclusions from available facts and rules"),
            ("Intelligent Agents", "software entities that observe an environment and take actions"),
            ("Decision Making", "the process of selecting actions based on objectives and available information"),
            ("Natural Language Understanding", "the ability to interpret meaning from human language"),
            ("AI Evaluation", "methods used to measure the quality and reliability of intelligent systems"),
        ],
    },
    "machine_learning": {
        "name": "Machine Learning",
        "concepts": [
            ("Supervised Learning", "learning from labeled examples to predict known target values"),
            ("Unsupervised Learning", "discovering patterns in data without predefined labels"),
            ("Classification", "predicting a discrete category for an input sample"),
            ("Regression", "predicting a continuous numerical value"),
            ("Feature Engineering", "transforming raw data into useful model input features"),
            ("Overfitting", "when a model learns training-specific patterns that do not generalize"),
            ("Cross Validation", "evaluating a model across multiple training and validation splits"),
            ("Regularization", "penalizing model complexity to reduce overfitting"),
            ("Model Selection", "choosing a suitable algorithm based on validation performance"),
            ("Data Leakage", "using information during training that would not be available at prediction time"),
        ],
    },
    "deep_learning": {
        "name": "Deep Learning",
        "concepts": [
            ("Neural Networks", "computational models built from interconnected layers of artificial neurons"),
            ("Backpropagation", "the algorithm used to calculate gradients through network layers"),
            ("Gradient Descent", "an optimization method that updates parameters to reduce model loss"),
            ("Activation Functions", "functions that introduce non-linearity into neural networks"),
            ("Convolutional Networks", "neural architectures designed to learn spatial patterns"),
            ("Recurrent Networks", "architectures that process sequential information using recurrent connections"),
            ("Transformers", "architectures that use attention mechanisms to process contextual relationships"),
            ("Dropout", "a regularization technique that randomly disables units during training"),
            ("Batch Normalization", "a technique that stabilizes training by normalizing intermediate activations"),
            ("Transfer Learning", "reusing a pretrained model for a related downstream task"),
        ],
    },
    "nlp": {
        "name": "Natural Language Processing",
        "concepts": [
            ("Tokenization", "splitting text into smaller units such as words, subwords, or tokens"),
            ("Stemming", "reducing words to approximate root forms using heuristic rules"),
            ("Lemmatization", "mapping words to their linguistically valid base forms"),
            ("Word Embeddings", "representing words as numerical vectors"),
            ("Named Entity Recognition", "identifying entities such as people, organizations, and locations"),
            ("Text Classification", "assigning predefined categories to text"),
            ("Language Modeling", "estimating the probability of token sequences"),
            ("Semantic Similarity", "measuring how closely two text segments relate in meaning"),
            ("Attention Mechanism", "weighting relevant parts of an input when producing a representation"),
            ("Text Normalization", "standardizing text before downstream processing"),
        ],
    },
    "computer_vision": {
        "name": "Computer Vision",
        "concepts": [
            ("Image Classification", "assigning a category to an entire image"),
            ("Object Detection", "locating and classifying multiple objects within an image"),
            ("Image Segmentation", "assigning labels to individual pixels or image regions"),
            ("Convolution", "applying filters to extract local visual patterns"),
            ("Pooling", "reducing spatial dimensions while retaining useful information"),
            ("Feature Maps", "representations produced by convolutional layers"),
            ("Data Augmentation", "creating modified training images to improve generalization"),
            ("Transfer Learning", "adapting pretrained visual models to a new dataset"),
            ("Non Maximum Suppression", "removing redundant overlapping detection boxes"),
            ("Intersection over Union", "measuring overlap between predicted and reference regions"),
        ],
    },
    "vector_databases": {
        "name": "Vector Databases",
        "concepts": [
            ("Vector Embeddings", "dense numerical representations of objects such as text or images"),
            ("Similarity Search", "retrieving vectors that are close to a query under a distance metric"),
            ("HNSW", "a graph-based approximate nearest neighbor indexing algorithm"),
            ("IVF_FLAT", "an index that partitions vectors into clusters before searching"),
            ("FLAT Index", "an exact search method that compares a query against stored vectors"),
            ("Cosine Similarity", "a similarity measure based on the angle between two vectors"),
            ("Metadata Filtering", "restricting search results using structured attributes"),
            ("Approximate Nearest Neighbors", "methods that trade some search accuracy for improved speed"),
            ("Index Parameters", "configuration values that affect search speed, memory, and recall"),
            ("Recall at K", "the fraction of relevant items retrieved within the top K results"),
        ],
    },
    "rag_systems": {
        "name": "Retrieval Augmented Generation",
        "concepts": [
            ("Document Ingestion", "the process of importing and preparing source documents"),
            ("Text Chunking", "splitting documents into smaller passages for retrieval"),
            ("Chunk Overlap", "sharing text between adjacent chunks to preserve context"),
            ("Dense Retrieval", "retrieving passages using vector representations"),
            ("BM25", "a lexical ranking method based on term frequency and inverse document frequency"),
            ("Hybrid Retrieval", "combining lexical and semantic retrieval signals"),
            ("Reranking", "reordering retrieved passages using a more precise relevance model"),
            ("Context Construction", "selecting and organizing retrieved passages for a language model"),
            ("Grounded Generation", "generating answers based on retrieved source information"),
            ("Retrieval Evaluation", "measuring the relevance and coverage of retrieved passages"),
        ],
    },
    "cloud_computing": {
        "name": "Cloud Computing",
        "concepts": [
            ("Virtual Machines", "software-based computing environments running isolated operating systems"),
            ("Containers", "lightweight packages that include an application and its dependencies"),
            ("Container Orchestration", "automating deployment, scaling, and management of containers"),
            ("Object Storage", "storing data as objects with associated metadata"),
            ("Load Balancing", "distributing incoming requests across multiple service instances"),
            ("Auto Scaling", "adjusting computing capacity according to demand"),
            ("Serverless Computing", "running application functions without managing server infrastructure"),
            ("Cloud Networking", "connecting cloud resources through virtual network components"),
            ("Monitoring", "collecting metrics and events to observe service health"),
            ("High Availability", "designing systems to remain operational during component failures"),
        ],
    },
    "cybersecurity": {
        "name": "Cybersecurity",
        "concepts": [
            ("Authentication", "verifying the identity of a user or system"),
            ("Authorization", "determining which resources an authenticated identity can access"),
            ("Encryption", "transforming readable data into protected ciphertext"),
            ("Hashing", "mapping input data to a fixed-length digest"),
            ("Access Control", "enforcing policies that restrict access to resources"),
            ("Network Security", "protecting network infrastructure and transmitted information"),
            ("Threat Modeling", "identifying potential threats and analyzing their impact"),
            ("Security Logging", "recording security-relevant events for investigation"),
            ("Vulnerability Management", "identifying, prioritizing, and addressing security weaknesses"),
            ("Incident Response", "organizing actions to detect, contain, and recover from security incidents"),
        ],
    },
    "software_engineering": {
        "name": "Software Engineering",
        "concepts": [
            ("API Design", "defining interfaces through which software components communicate"),
            ("Unit Testing", "testing individual functions or components in isolation"),
            ("Integration Testing", "checking whether multiple components work correctly together"),
            ("Database Transactions", "grouping database operations into reliable units of work"),
            ("Caching", "storing frequently accessed data to reduce repeated computation"),
            ("Dependency Injection", "providing required dependencies to a component from outside"),
            ("Microservices", "structuring an application as a set of independently deployable services"),
            ("CI/CD", "automating software integration, testing, and delivery"),
            ("Error Handling", "detecting and managing unexpected application conditions"),
            ("Observability", "understanding system behavior through logs, metrics, and traces"),
        ],
    },
}


DOCUMENT_TYPES = [
    "technical guide",
    "engineering design note",
    "implementation report",
    "troubleshooting record",
    "architecture review",
    "research summary",
    "operational procedure",
    "performance evaluation",
    "developer documentation",
    "case study",
]

INDUSTRIES = [
    "healthcare",
    "financial services",
    "e-commerce",
    "education",
    "telecommunications",
    "manufacturing",
    "enterprise software",
    "cloud platforms",
    "customer support",
    "data analytics",
]

CONCERNS = [
    "scalability and increasing workload",
    "latency and response time",
    "data quality and consistency",
    "security and access restrictions",
    "resource utilization and cost",
    "reliability under unexpected failures",
    "maintainability and system updates",
    "evaluation quality and measurable outcomes",
    "integration with existing services",
    "performance under high request volume",
]


def generate_benchmark_chunks(chunks_per_topic=1000):
    """
    Generate a deterministic synthetic benchmark dataset.

    Each topic contains multiple concepts and contextual variations.
    IDs remain stable between runs.
    """

    if chunks_per_topic <= 0:
        raise ValueError("chunks_per_topic must be greater than zero")

    chunks = []

    for topic_id, topic in TOPICS.items():
        concepts = topic["concepts"]

        for index in range(chunks_per_topic):
            concept_name, explanation = concepts[index % len(concepts)]

            variation = index // len(concepts)

            document_type = DOCUMENT_TYPES[
                variation % len(DOCUMENT_TYPES)
            ]

            industry = INDUSTRIES[
                (variation // len(DOCUMENT_TYPES)) % len(INDUSTRIES)
            ]

            concern = CONCERNS[
                (variation // (len(DOCUMENT_TYPES) * len(INDUSTRIES)))
                % len(CONCERNS)
            ]

            text = (
                f"Document type: {document_type}. "
                f"Domain: {topic['name']}. "
                f"Application industry: {industry}. "
                f"Technical subject: {concept_name}. "
                f"Explanation: {concept_name} refers to {explanation}. "
                f"Engineering context: This document examines how "
                f"{concept_name.lower()} is applied in {industry}. "
                f"Implementation consideration: The engineering team must "
                f"consider {concern}. "
                f"Evaluation note: The implementation should be assessed "
                f"using measurable results, documented assumptions, "
                f"and repeatable experiments. "
                f"Record reference: {topic_id}-{index:05d}."
            )

            chunk_id = str(
                uuid5(
                    NAMESPACE_DNS,
                    f"benchmark-v2:{topic_id}:{index}"
                )
            )

            chunks.append({
                "chunk_id": chunk_id,
                "topic_id": topic_id,
                "topic_name": topic["name"],
                "chunk_index": index,
                "text": text,
            })

    return chunks


def main():
    chunks = generate_benchmark_chunks()

    topic_counts = {}

    for chunk in chunks:
        topic_id = chunk["topic_id"]
        topic_counts[topic_id] = topic_counts.get(topic_id, 0) + 1

    print(f"Total chunks: {len(chunks)}")
    print(f"Total topics: {len(topic_counts)}")
    print("\nChunks per topic:")

    for topic_id, count in topic_counts.items():
        print(f"{topic_id}: {count}")

    unique_ids = {chunk["chunk_id"] for chunk in chunks}

    assert len(unique_ids) == len(chunks), "Duplicate chunk IDs found!"

    print("\nUnique IDs: OK")
    print("\nSample chunk:")
    print(chunks[0]["text"])


if __name__ == "__main__":
    main()
