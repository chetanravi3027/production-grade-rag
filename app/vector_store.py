
from langchain_qdrant import QdrantVectorStore
from langchain_core.documents import Document

from app.embeddings import get_embedding_model


def create_vector_store(chunks):
    embedding_model = get_embedding_model()

    documents = [
        Document(
            page_content=chunk,
            metadata={"chunk_id": index}
        )
        for index, chunk in enumerate(chunks)
    ]

    vector_store = QdrantVectorStore.from_documents(
        documents=documents,
        embedding=embedding_model,
        path="data/qdrant_db",
        collection_name="rag_documents"
    )

    return vector_store

