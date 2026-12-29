# Afterglow · Personal AI Assistant

**Python · Gemini · Pydantic · Mem0 · Qdrant · HTML · CSS · JavaScript**

A browser and terminal interface for the same six-tool Python assistant. Ask for the weather in a city you mentioned yesterday, calculate a result and save it as a note, or choose a tool directly.

![Afterglow desktop home with the sunset, tool shortcuts and message composer](docs/afterglow.webp)

[Run locally](#run-locally) · [Phone layout](docs/mobile.webp) · [Agent loop](main.py) · [Web server](web_app.py) · [Browser code](web/app.js)

## Using the browser

- **Automatic** sends your prompt and up to ten recent exchanges to Gemini. Expand a tool result in the conversation to see what the tool returned.
- **Tools** runs one function directly. Try Calculate with `4800 * 0.25`, Weather with `Chennai`, or open Notes to create a local entry. The calculator, local clock and notebook work without a Gemini key or Docker. Weather and search use external services.
- **Memory** is opt-in on the web. Enable it to search and save facts using Mem0. Turning it off leaves existing memories and the current conversation intact.
- **History** stores up to 20 chats with 40 exchanges each in this browser. Remove chats there, especially on shared devices. Clearing a chat does not delete notes or Mem0 records.
- **Settings** changes the display name and replays the paper burn. Scroll into the silk wave, select a tool to see the glass effect, or turn off motion. The page respects reduced motion preferences at startup.
- Press **Enter** to send or **Shift + Enter** for a new line.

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
    Q["User message"] --> M["If enabled, search memory and extract facts"]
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

Use Python and Git. These commands are for Windows PowerShell. Skip cloning and installation if you already have the project and its activated virtual environment.

```powershell
git clone https://github.com/Yuvraj0904/Personal-ai-agent.git
cd Personal-ai-agent
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

For AI chat, create a local `.env` in the project root. Never place the key in browser code. Set `GEMINI_MODEL` if your account requires a different compatible chat model.

```dotenv
GEMINI_API_KEY=your_api_key
```

Start the interface from the project folder.

```powershell
python web_app.py
```

Open [127.0.0.1:8765](http://127.0.0.1:8765) in a browser. Stop the server with Ctrl+C. This is a **local, single-user app**. Keep it on loopback. It has no account isolation or authentication. The server only exposes a fixed set of frontend assets.

For long-term memory, start Docker Desktop and run `docker compose up -d` in a separate terminal in the project folder. Check the [Qdrant dashboard](http://localhost:6333/dashboard), then enable Memory in the composer. The terminal client attempts memory by default. Run `python main.py` and type `exit` to finish.

## Verify the installation

Run `python -m unittest -v test_afterglow` for offline tests of the shared loop, tool dispatch, HTTP boundaries, missing services and temporary note storage. Gemini is mocked in loop tests. For a manual browser check, use Calculate, open History, reload and reopen the conversation. Try saving a note and checking it from Notes.

## Test memory across restarts

1. Say **My current city is Chennai.** Then type `exit`.
2. Run `python main.py` again and ask **What is my current city?**
3. Ask **What is the weather in my city?** Look for `[TOOL] get_weather` and check the city in the observation.

| Information | Where it lives | After restart |
| --- | --- | --- |
| Terminal conversation | Python list in [main.py](main.py) | Cleared |
| Browser chats and observations | Browser local storage | Retained on the same origin and profile |
| Extracted personal facts | [Mem0](memory.py) with Qdrant’s [Docker volume](docker-compose.yml) | Retained when the volume is kept |
| Explicit notes | Local `notes.json` | Retained when the file is kept |

## Limits and troubleshooting

- **Single user.** The memory module uses one fixed user ID. Use synthetic examples for demos. Prompts, retrieved facts and tool observations can reach Gemini. Weather and search queries go to external services.
- **Memory unavailable.** Mem0 initializes on the first memory request. Check Docker and the Gemini service. The conversation can continue when memory fails.
- **Slow replies.** Memory search and extraction run sequentially before the answer. Turn off Memory in the browser when you only need short-term context.
- **Embedding warnings.** A batch can return fewer vectors than expected and skip entity ranking. Verify recall by asking again after a restart.

## Design credits

The sunset illustration was generated for Afterglow. The interface uses [Lora](web/Lora-OFL.txt) and [Lucide icons](web/Lucide-LICENSE.txt) served locally.

Built by [Yuvraj Singh](https://github.com/Yuvraj0904).
