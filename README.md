# FDM Banking RAG

Banking complaint assistant with a React and TypeScript frontend, FastAPI backend, and search/write agents connected through MCP. Proposed agent writes require human approval.

## First-time setup

Run backend commands from the project root. Use separate terminal tabs for processes that stay running.

Requirements: Python 3.13, Node.js 24, npm, Ollama, and access to the configured databases. Docker is needed only for the optional Jaeger setup.

### Backend

```bash
python3.13 -m venv .venv
./.venv/bin/python -m pip install -r requirements.txt
```

Create the backend configuration from the sample if you do not already have a root `.env`:

```bash
cp .envsample .env
```

Fill in the database connections, provider credentials, and other required settings. Existing database tables and policy/vector data must be available; these startup commands do not create or seed them. Keep real credentials out of Git.

### Frontend

```bash
cd frontend
npm ci
```

Create `frontend/.env` with:

```env
VITE_API_BASE_URL=http://127.0.0.1:8000
```

Vite reads this frontend file separately from the backend's root `.env`. Never put secrets in `VITE_` variables. Restart Vite after changing its environment settings.

## Start the application

### 1. FastAPI

From the project root:

```bash
./.venv/bin/python -m uvicorn src.api.main:app --reload --host 127.0.0.1 --port 8000
```

API documentation: http://127.0.0.1:8000/docs

### 2. React frontend

In another terminal:

```bash
cd frontend
npm run dev
```

Open the address printed by Vite, normally http://localhost:5173.

The frontend origin must be allowed in FastAPI's CORS configuration. The development actor headers sent by the frontend must match the values accepted by the backend.

The complaint list uses `GET /complaints` to load summaries. The existing single-complaint endpoint returns full details. FastAPI and Vite are enough to use the complaint list; agent operations also require the services below. Frontend conversation pages may still be placeholders.

## Start the agents

### 1. Ollama

Start the Ollama application, or run this if its server is not already running:

```bash
ollama serve
```

Ensure the model configured by the project is installed. Check available models with `ollama list`; install a missing model with `ollama pull MODEL_NAME`, replacing `MODEL_NAME` with the configured name.

### 2. MCP servers

Run each command in a separate terminal, from the project root:

```bash
# Complaint records — port 8001
./.venv/bin/python -m src.agent.mcp.complaint_records_server
```

```bash
# Policy research — port 8002
./.venv/bin/python -m src.agent.mcp.policy_research_server
```

```bash
# Complaint updates — port 8003
./.venv/bin/python -m src.agent.mcp.complaint_updates_server
```

```bash
# Complaint closure — port 8004
./.venv/bin/python -m src.agent.mcp.complaint_closure_server
```

These MCP servers call FastAPI, so keep the API running.

### 3. Terminal agent client

With FastAPI, Ollama, and the four MCP servers running:

```bash
./.venv/bin/python terminal_client.py
```

Enter an analyst request. Use `/new` to start a new conversation and `/exit` to leave. Review proposed writes before approving them.

## Optional: tracing with Jaeger

Start Docker Desktop, then run from the project root:

```bash
docker compose -f src/agent/observability/compose.observability.yaml up -d
```

If not already installed, install the observability dependencies:

```bash
./.venv/bin/python -m pip install -r src/agent/observability/requirements-observability.txt
```

Use the project's observability configuration to export traces. Open http://localhost:16686 and search for the `banking-agents` service. Model spans can show token usage when it is reported by the model integration.

## Stop the project

Press `Ctrl+C` in each running terminal. To stop Jaeger:

```bash
docker compose -f src/agent/observability/compose.observability.yaml down
```

## Common issues

- **HTML returned instead of JSON:** check `frontend/.env`, confirm the API URL, and restart Vite.
- **Cannot connect to the API:** confirm FastAPI is running on port 8000.
- **CORS error:** allow the actual Vite origin in FastAPI.
- **Actor validation error:** check the `X-Actor-Id`, `X-Actor-Role`, and `X-Actor-Type` headers against the backend requirements.
- **Agent connection error:** confirm Ollama and the relevant MCP servers are running.
- **Uncertain write result:** read the complaint and its history before retrying the write.
