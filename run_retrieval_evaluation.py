
from langchain_qdrant import QdrantVectorStore

from app.embeddings import get_embedding_model
from app.evaluation.retrieval_metrics import recall_at_k


embedding_model = get_embedding_model()

vector_store = QdrantVectorStore.from_existing_collection(
    embedding=embedding_model,
    path="data/qdrant_db",
    collection_name="rag_documents"
)

try:
    question = "What programming languages does the candidate know?"

    relevant_ids = [0]

    documents = vector_store.similarity_search(
        question,
        k=3
    )

    retrieved_ids = [
        document.metadata.get("chunk_id")
        for document in documents
    ]

    print("Question:", question)
    print("Retrieved IDs:", retrieved_ids)
    print("Relevant IDs:", relevant_ids)

    for k in [1, 2, 3]:
        score = recall_at_k(
            retrieved_ids,
            relevant_ids,
            k
        )

        print(f"Recall@{k}: {score:.2f}")

finally:
    vector_store.client.close()
