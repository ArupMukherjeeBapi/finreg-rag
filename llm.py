import os
from dotenv import load_dotenv
from mistralai.client import Mistral

load_dotenv()

MODEL = "open-mistral-nemo"

client = Mistral(api_key=os.environ["MISTRAL_API_KEY"])


def ask_llm(prompt: str, json_mode: bool = False) -> str:
    extra = {"response_format": {"type": "json_object"}} if json_mode else {}
    response = client.chat.complete(
        model=MODEL,
        messages=[{"role": "user", "content": prompt}],
        **extra,
    )
    return response.choices[0].message.content


EMBED_MODEL = "mistral-embed"


def embed_texts(texts: list[str]) -> list[list[float]]:
    response = client.embeddings.create(model=EMBED_MODEL, inputs=texts)
    return [item.embedding for item in response.data]


if __name__ == "__main__":
    print(ask_llm("Reply with exactly: hello from finreg-rag"))
