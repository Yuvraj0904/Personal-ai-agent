# Personal AI Assistant

A terminal-based AI assistant built using Python and Gemini
that supports autonomous tool selection, multi-step task
execution and persistent conversational memory.

## Features

- Natural language conversations
- Structured outputs using Pydantic
- Autonomous tool selection
- Manual ReAct-style agentic loop
- Short-term conversation history
- Long-term memory using Mem0 and Qdrant
- Semantic memory retrieval
- Multi-tool execution
- Error handling and iteration limits

## Tech Stack

| Technology | Purpose |
|---|---|
| Python | Core application |
| Gemini API | Language model |
| OpenAI SDK | API interaction |
| Pydantic | Structured outputs |
| Mem0 | Memory management |
| Qdrant | Vector database |
| Docker | Database containerization |

## Available Tools

- Mathematical calculator
- Weather information
- Current date and time
- Web search
- Save notes
- Retrieve notes

## Installation

Clone the repository:

```bash
git clone https://github.com/Yuvraj0904/Personal-ai-agent.git
cd Personal-ai-agent
```

Create and activate a virtual environment on Windows:

```powershell
python -m venv venv
venv\Scripts\activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Create a `.env` file:

```env
GEMINI_API_KEY=your_api_key
```

Start Qdrant:

```bash
docker compose up -d
```

Run the application:

```bash
python main.py
```

## Example Interaction

```text
You: My favourite sport is cricket.
AI: Got it!

Application restarted

You: What is my favourite sport?
AI: Your favourite sport is cricket.
```

## Architecture

```mermaid
flowchart TD
    A[User Input] --> B[Memory Retrieval]
    B --> C[Memory Extraction and Storage]
    C --> D[Gemini]
    D --> E{Action}
    E -->|TOOL| F[Execute Tool]
    F --> G[Observe Result]
    G --> D
    E -->|OUTPUT| H[Final Response]
```

## Limitations

- Single-user implementation
- Sequential memory processing
- External API availability and rate limits
- Conversation history grows throughout the session
- Known Gemini batch embedding compatibility warning

## Learning Outcomes

This project explores structured outputs, function calling,
semantic search, vector databases, persistent memory and
manual agentic orchestration without LangChain or LangGraph.

## Author

Yuvraj Singh