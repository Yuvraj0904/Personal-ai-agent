from dotenv import load_dotenv
from openai import OpenAI
import os
from prompts import SYSTEM_PROMPT
from schemas import AgentResponse

load_dotenv()

client = OpenAI(
    api_key=os.getenv("GEMINI_API_KEY"),
    base_url="https://generativelanguage.googleapis.com/v1beta/openai/"
)


def generate_response(user_input):
    response = client.chat.completions.parse(
        model="gemini-3.5-flash-lite",
        response_format=AgentResponse,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_input}
        ]
    )

    return response.choices[0].message.parsed


def main():
    while True:
        user_query = input("You: ").strip()

        if user_query.lower() == "exit":
            break

        if not user_query:
            continue

        response = generate_response(user_query)
        print("Action:", response.action)
        print("Tool:", response.tool)
        print("Tool Input:", response.tool_input)
        print("Response:", response.response)


if __name__ == "__main__":
    main()