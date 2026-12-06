from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI

load_dotenv()

model = ChatGoogleGenerativeAI(
    model="gemini-3.5-flash-lite",
    temperature=0,
    max_retries=2,
    timeout=60
)

response = model.invoke("What is Python? Answer in one sentence.")

print("Gemini response:")
print(response.content)