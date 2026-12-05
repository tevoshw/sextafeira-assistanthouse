from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI

load_dotenv()

model_lite = ChatGoogleGenerativeAI(model="gemini-3.5-flash-lite", max_retries = 0)
print(f'Model load')