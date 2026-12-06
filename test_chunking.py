
from app.loader import load_pdf
from app.chunking import split_text

pdf_path = "data/raw/sample.pdf"

text = load_pdf(pdf_path)

chunks = split_text(text)

print("Total characters:", len(text))
print("Total chunks created:", len(chunks))

if chunks:
    print("\nFirst chunk:\n")
    print(chunks[0])

    print("\nSecond chunk:\n")
    if len(chunks) > 1:
        print(chunks[1])
    else:
        print("Only one chunk was created.")
