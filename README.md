# Personal AI Assistant

**Python · Gemini · Pydantic · Mem0 · Qdrant · Docker**

A terminal assistant that can look up the weather in a city you mentioned yesterday, calculate a result and save it as a note. The agent loop is plain Python. You can see each decision, tool call and result in the terminal.

[Run locally](#run-locally) · [Test memory](#test-memory-across-restarts) · [Read the loop](main.py) · [Explore the tools](tools.py)

## One request, two tools

Here’s an example of the terminal output. The wording of the final answer can vary.

```text
You: Calculate 25% of 4800 and save the result as a note.
[TOOL] calculate
[OBSERVE] 1200.0
[TOOL] save_note
[OBSERVE] Note saved successfully.
AI: 25% of 4800 is 1200. I've saved it in your notes.
```

## How a turn works

```mermaid
flowchart TD
    Q["User message"] --> M["Search memory and extract new facts"]
    M --> G["Send conversation to Gemini"]
    G --> D{"Pydantic action"}
    D -->|TOOL| T["Run a registered Python function"]
    T --> O["Append the observation"]
    O --> G
    D -->|OUTPUT| A["Print the answer"]
```

[The prompt](prompts.py) describes when to request a tool. [The schema](schemas.py) defines the response fields. [The dispatcher](main.py) accepts six registered function names. Each turn allows up to five model decisions, including the final answer.

| Tool | Example request | What runs |
| --- | --- | --- |
| `calculate` | What is 18% of 500? | Python parses two numeric operands and one of `+`, `-`, `*`, `/` using the AST module. |
| `get_current_datetime` | What day is it? | Reads the computer’s local clock. |
| `get_weather` | How windy is Chennai? | Requests current conditions from wttr.in. |
| `web_search` | Find recent Python release news. | DDGS returns up to three results with links. |
| `save_note` | Save a note titled DSA with the text “Review heaps”. | Writes a title, content and timestamp to a local JSON file. |
| `get_notes` | Show my notes. | Reads the saved entries. |

## Run locally

Use Python, Git, Docker with Compose and a Gemini API key. Start Docker Desktop before running the app. The commands below use Windows PowerShell.

```powershell
git clone https://github.com/Yuvraj0904/Personal-ai-agent.git
cd Personal-ai-agent
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Create a local `.env` in the project root and replace the placeholder with your key.

```dotenv
GEMINI_API_KEY=your_api_key
```

```powershell
docker compose up -d
docker compose ps
python main.py
```

Type `exit` to finish. Use `docker compose stop` to stop the database while keeping the volume.

## Test memory across restarts

1. Say **My current city is Chennai.** Then type `exit`.
2. Run `python main.py` again and ask **What is my current city?**
3. Ask **What is the weather in my city?** Look for `[TOOL] get_weather` and check the city in the observation.

| Information | Where it lives | After restart |
| --- | --- | --- |
| Conversation and tool observations | Python list in [main.py](main.py) | Cleared |
| Extracted personal facts | [Mem0](memory.py) with Qdrant’s [Docker volume](docker-compose.yml) | Retained when the volume is kept |
| Explicit notes | Local `notes.json` | Retained when the file is kept |

## Limits and troubleshooting

- **Single user.** The memory module uses one fixed user ID. Use synthetic examples for demos. Prompts, retrieved facts and tool observations can reach Gemini. Weather and search queries go to external services.
- **Connection refused on startup.** The current module initializes Mem0 during import. Check the [local Qdrant dashboard](http://localhost:6333/dashboard) before starting Python.
- **Slow replies.** Memory search and extraction run sequentially before the answer. Conversation history grows during the session.
- **Embedding warnings.** A batch can return fewer vectors than expected and skip entity ranking. Verify recall by asking again after a restart.

Built by [Yuvraj Singh](https://github.com/Yuvraj0904).
