from mem0 import Memory
from dotenv import load_dotenv
import os

load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")

config = {
    "llm": {
        "provider": "gemini",
        "config": {
            "model": "gemini-3.5-flash-lite",
            "api_key": api_key
        }
    },

    "embedder": {
        "provider": "gemini",
        "config": {
            "model": "gemini-embedding-2",
            "api_key": api_key,
            "embedding_dims": 3072
        }
    },

    "vector_store": {
        "provider": "qdrant",
        "config": {
            "host": "localhost",
            "port": 6333,
            "collection_name": "personal_ai_memory",
            "embedding_model_dims": 3072
        }
    }
}

memory = Memory.from_config(config)
memory = None


def get_memory():
    global memory

    if memory is None:
        memory = Memory.from_config(config)

    return memory


def search_memory(query):
    results = get_memory().search(
        query=query,
        filters={"user_id": "yuvraj"}
    )

    return [item["memory"] for item in results["results"]]


def save_memory(user_input):
    return get_memory().add(
        user_input,
        user_id="yuvraj",
        infer=True
    )