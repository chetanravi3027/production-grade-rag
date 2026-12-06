
from app.loader import load_pdf
from app.chunking import split_text
from app.vector_store import create_vector_store

text = load_pdf("data/raw/sample.pdf")

chunks = split_text(text)

vector_store = create_vector_store(chunks)

print("Vector database created successfully!")
print("Total chunks stored:", len(chunks))

query = "What programming languages does the candidate know?"

results = vector_store.similarity_search(query, k=2)

print("\nSearch results:")

for index, document in enumerate(results, start=1):
    print(f"\nResult {index}:")
    print(document.page_content[:500])

vector_store.client.close()
