# RoadRunner Scene Assistant Backend

This repository contains the FastAPI service for an AI assistant that creates
and edits MATLAB RoadRunner scenes. The `/chat` endpoint sends each request to a
LangGraph agent backed by Google Gemini. The agent can call tools exposed by the
companion [MVP-MATLABxPython](https://github.com/SAMAKSH-MANDIL/MVP-MATLABxPython)
MCP server to generate roads and scenes, import OpenStreetMap data, and create
vehicle scenarios.

## Requirements

- Python 3.10 or later (use a version compatible with the installed LangChain
  packages)
- A Google Gemini API key
- The companion MATLAB/RoadRunner MCP server, MATLAB Engine for Python, and a
  configured RoadRunner project

## Setup

Create and activate a virtual environment, then install the Python packages:

```bash
python -m venv .venv
# Linux/macOS:
source .venv/bin/activate
# Windows PowerShell:
# .venv\Scripts\Activate.ps1

python -m pip install -r requirements.txt
```

Set `GOOGLE_API_KEY` in your environment or in a local `.env` file in this
directory. Do not commit credentials.

Before starting the API, edit the MCP server command and script path in
`client.py` so they point to the Python interpreter and `mcp_server.py` in your
local checkout of `MVP-MATLABxPython`. The current values are machine-specific
Windows paths. Configure the MATLAB and RoadRunner paths in that repository's
`mcp_server.py` as described in its README as well.

## Run

```bash
uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

The service is available at `http://127.0.0.1:8000`; FastAPI's interactive
documentation is at `http://127.0.0.1:8000/docs`. The server uses the configured
MCP subprocess when the agent initializes and requires MATLAB/RoadRunner to be
available for tool calls.

## Chat API

`POST /chat`

Request:

```json
{
  "message": "Build a straight 200m road with a car driving on it.",
  "thread_id": "demo-session"
}
```

Response:

```json
{
  "reply": "..."
}
```

The `thread_id` identifies the conversation checkpoint. Conversation state is
held in process memory, so it is lost when the service restarts and is not
shared between server processes. CORS is currently enabled only for the local
development origins listed in `main.py`; update that allowlist for a different
frontend origin.

## Project files

- `main.py` — FastAPI app, CORS configuration, and `POST /chat`
- `client.py` — Gemini model, LangGraph conversation/tool loop, and MCP client
- `requirements.txt` — Python package dependencies

This backend depends on the companion MCP server and MATLAB/RoadRunner setup;
installing the packages in this repository alone does not provide the scene
generation tools.
