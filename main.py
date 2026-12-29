from dotenv import load_dotenv
from openai import OpenAI
import os
from prompts import SYSTEM_PROMPT
from schemas import AgentResponse
from schemas import NoteInput
from memory import save_memory
from memory import search_memory
from tools import (
    calculate,
    get_weather,
    get_current_datetime,
    web_search,
    save_note,
    get_notes
)

available_tools = {
    "calculate": calculate,
    "get_weather": get_weather,
    "get_current_datetime": get_current_datetime,
    "web_search": web_search,
    "save_note": save_note,
    "get_notes": get_notes
}

load_dotenv()

client = OpenAI(
    api_key=os.getenv("GEMINI_API_KEY"),
    base_url="https://generativelanguage.googleapis.com/v1beta/openai/"
)


def generate_response(messages):
    response = client.chat.completions.parse(
        model="gemini-3.5-flash-lite",
        response_format=AgentResponse,
        messages=messages
    )

    return response.choices[0].message.parsed
def execute_tool(tool_name, tool_input):
    try:
        if tool_name not in available_tools:
            return "Tool not found"

        tool = available_tools[tool_name]

        if tool_name in ["get_current_datetime", "get_notes"]:
            return tool()

        if tool_name == "save_note":
            if not isinstance(tool_input, NoteInput):
                return "Invalid note input"

            return tool(tool_input.title, tool_input.content)

        if not isinstance(tool_input, str) or not tool_input.strip():
            return "Invalid tool input"

        return tool(tool_input)

    except Exception as e:
        return f"Tool execution failed: {e}"
def main():
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT}
    ]

    while True:
        # 1. Accept user input
        user_query = input("You: ").strip()

        if user_query.lower() == "exit":
            break

        if not user_query:
            continue

        # 2. Retrieve long-term memories
        try:
            memories = search_memory(user_query)
            memory_context = "\n".join(memories)
        except Exception as e:
            print("[MEMORY ERROR]", e)
            memory_context = ""

        # 3. Save relevant user information
        try:
            save_memory(user_query)
        except Exception as e:
            print("[MEMORY SAVE ERROR]", e)

        # 4. Append user message with memories
        messages.append({
            "role": "user",
            "content": (
                f"Relevant memories (background information only):\n"
                f"{memory_context}\n\n"
                f"User question: {user_query}"
            )
        })

        # 5. Agentic loop
        for _ in range(5):
            try:
                response = generate_response(messages)
            except Exception as e:
                print("[LLM ERROR]", e)
                print("AI: Unable to process your request. Please try again.")
                break

            if response is None:
                print("AI: Unable to generate a response.")
                break

            messages.append({
                "role": "assistant",
                "content": response.model_dump_json()
            })

            if response.action == "OUTPUT":
                print("AI:", response.response)
                break

            elif response.action == "TOOL":
                print("[TOOL]", response.tool)

                result = execute_tool(
                    response.tool,
                    response.tool_input
                )

                print("[OBSERVE]", result)

                messages.append({
                    "role": "user",
                    "content": f"OBSERVATION: {result}"
                })

        else:
            print("Maximum iteration limit reached.")



if __name__ == "__main__":
    main()