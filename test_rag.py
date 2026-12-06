
from dotenv import load_dotenv
from langchain_qdrant import QdrantVectorStore

from app.embeddings import get_embedding_model
from app.generation.chain import generate_answer

load_dotenv()

embedding_model = get_embedding_model()

vector_store = QdrantVectorStore.from_existing_collection(
    embedding=embedding_model,
    path="data/qdrant_db",
    collection_name="rag_documents"
)

try:
    question = "What programming languages does the candidate know?"

    documents = vector_store.similarity_search(
        question,
        k=3
    )

    print("\nRetrieved Sources:")

    for index, document in enumerate(documents, start=1):
        print(f"\nSource {index}")
        print("Chunk ID:", document.metadata.get("chunk_id"))
        print("Content:", document.page_content[:200])

    answer = generate_answer(question, documents)

    print("\nQuestion:", question)
    print("\nGemini Answer:\n")
    print(answer)

finally:
    vector_store.client.close()
