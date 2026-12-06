
from app.loader import load_pdf

pdf_path = "data/raw/sample.pdf"

text = load_pdf(pdf_path)

print("PDF successfully loaded!")

print("Total characters:", len(text))

print("\nExtracted PDF content:\n")

print(text[:1000])
