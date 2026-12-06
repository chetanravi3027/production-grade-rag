
from langchain_qdrant import QdrantVectorStore

from app.embeddings import get_embedding_model


# Step 1: Load our embedding model
embedding_model = get_embedding_model()


# Step 2: Connect to the existing Qdrant database
vector_store = QdrantVectorStore.from_existing_collection(
    embedding=embedding_model,
    path="data/qdrant_db",
    collection_name="rag_documents"
)


try:
    # Step 3: Retrieve the underlying Qdrant client
    client = vector_store.client

    # Step 4: Read all stored records in batches
    offset = None
    all_points = []

    while True:
        points, offset = client.scroll(
            collection_name="rag_documents",
            limit=100,
            offset=offset,
            with_payload=True,
            with_vectors=False
        )

        all_points.extend(points)

        if offset is None:
            break

    # Step 5: Sort records using their chunk IDs
    all_points.sort(
        key=lambda point: point.payload.get(
            "metadata", {}
        ).get("chunk_id", -1)
    )

    # Step 6: Display every chunk
    for point in all_points:

        payload = point.payload or {}

        metadata = payload.get("metadata", {})

        chunk_id = metadata.get("chunk_id", "unknown")

        content = payload.get("page_content", "")

        print("\n" + "=" * 60)

        print("CHUNK ID:", chunk_id)

        print("=" * 60)

        print(content)

    print("\nTotal stored records:", len(all_points))

finally:
    # Step 7: Close the database connection
    vector_store.client.close()
