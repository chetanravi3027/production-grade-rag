
from langchain_qdrant import QdrantVectorStore
from app.embeddings import get_embedding_model

embedding_model = get_embedding_model()

vector_store = QdrantVectorStore.from_existing_collection(
    embedding=embedding_model,
    path="data/qdrant_db",
    collection_name="rag_documents"
)

query = "Technical Skills Languages Java Python C C++ JavaScript TypeScript HTML CSS"

results = vector_store.similarity_search_with_score(
    query,
    k=3
)

for index, (document, score) in enumerate(results, start=1):
    print(f"\nResult {index}")
    print("Similarity score:", score)
    print("Content:")
    print(document.page_content[:600])

vector_store.client.close()
