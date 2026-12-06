
from fastapi import FastAPI
from pydantic import BaseModel, Field
from langchain_qdrant import QdrantVectorStore
from app.embeddings import get_embedding_model

# Create our API application
app = FastAPI()


# Home endpoint
@app.get("/")
def home():
    return {"message": "my RAG API is running"}


# Health-check endpoint
@app.get("/health")
def health_check():
    return {"status": "healthy"}


# Define the expected question format
class QuestionRequest(BaseModel):
    question: str = Field(min_length=1)


# Receive a question from the user

@app.post("/ask")
def ask_question(request: QuestionRequest):

    # Step 1: Get the user's question
    user_question = request.question

    # Step 2: Load the embedding model
    embedding_model = get_embedding_model()

    # Step 3: Connect to the existing Qdrant database
    vector_store = QdrantVectorStore.from_existing_collection(
        embedding=embedding_model,
        path="data/qdrant_db",
        collection_name="rag_documents"
    )

    # Step 4: Search for the 3 most relevant chunks
    retrieved_documents = vector_store.similarity_search(
        user_question,
        k=3
    )

    # Step 5: Extract text and chunk IDs
    results = []

    for document in retrieved_documents:
        results.append({
            "chunk_id": document.metadata.get("chunk_id"),
            "content": document.page_content
        })

    # Step 6: Return the results
    return {
        "question": user_question,
        "retrieved_chunks": results
    }

