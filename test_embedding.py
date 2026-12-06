
from app.loader import load_pdf
from app.chunking import split_text
from app.embeddings import get_embedding_model

pdf_path = "data/raw/sample.pdf"

text = load_pdf(pdf_path)

chunks = split_text(text)

model = get_embedding_model()

vectors = model.embed_documents(chunks)

print("Total chunks:", len(chunks))
print("Total embeddings:", len(vectors))

if vectors:
    print("Vector dimensions:", len(vectors[0]))
    print("First 10 vector values:", vectors[0][:10])
