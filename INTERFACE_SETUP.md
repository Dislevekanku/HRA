# Step 2 – Polish the External Interface (API + Basic UI)

This guide covers the new session-based API endpoints and React frontend.

## Overview

The external interface now includes:
1. **Session-based API endpoints** for managing research conversations
2. **Simple React frontend** with three-panel layout

## API Endpoints

### `POST /api/session/start`

Start a new research session.

**Request:**
```json
{
  "user_id": "user_123",
  "project_id": "project_456",
  "goal": "Research metformin effectiveness"
}
```

**Response:**
```json
{
  "session_id": "uuid-here",
  "user_id": "user_123",
  "created_at": "2024-01-01T00:00:00Z"
}
```

### `POST /api/session/{session_id}/message`

Send a message in a session and get the agent's response.

**Request:**
```json
{
  "message": "What is the evidence for metformin in diabetes?",
  "mode": "literature_review"
}
```

**Response:**
```json
{
  "reply": "Summary of research findings...",
  "events": [
    {
      "type": "search",
      "agent": "SearchAgent",
      "query": "metformin diabetes",
      "papers_found": 10
    }
  ],
  "tools_used": [
    {
      "tool": "search_pubmed",
      "status": "success",
      "results": 10
    }
  ],
  "evidence_items": [...],
  "papers": [...],
  "citations": [...],
  "session_id": "uuid-here"
}
```

### `GET /api/session/{session_id}/history`

Retrieve the full conversation history for a session.

**Response:**
```json
{
  "session_id": "uuid-here",
  "history": [
    {
      "role": "user",
      "content": "What is the evidence for metformin?",
      "timestamp": "2024-01-01T00:00:00Z"
    },
    {
      "role": "assistant",
      "content": "Summary...",
      "timestamp": "2024-01-01T00:01:00Z",
      "metadata": {...}
    }
  ],
  "current_task": "Research metformin effectiveness"
}
```

## Frontend Setup

### Prerequisites

- Node.js 18+ and npm
- Backend API running on port 8080

### Installation

1. Navigate to frontend directory:
```bash
cd frontend
```

2. Install dependencies:
```bash
npm install
```

3. (Optional) Create `.env` file:
```env
VITE_API_URL=http://localhost:8080
```

4. Start development server:
```bash
npm run dev
```

The frontend will be available at http://localhost:3000

### Frontend Features

**Left Panel - Sessions:**
- List of all research sessions
- Create new sessions
- Switch between sessions

**Center Panel - Chat:**
- Interactive chat interface
- Send research questions
- View agent responses
- Real-time conversation history

**Right Panel - Evidence & Tools:**
- **Tools Used**: Shows which tools were called (PubMed search, evidence extraction, etc.)
- **Events**: Agent actions and workflow steps
- **Evidence Items**: Structured evidence extracted from papers
- **Citations**: Paper references with links

## Testing the Interface

### 1. Start Backend

```bash
python run.py
# Or
uvicorn agent_app.api.fastapi_app:app --host 0.0.0.0 --port 8080 --reload
```

### 2. Start Frontend

```bash
cd frontend
npm run dev
```

### 3. Test in Browser

1. Open http://localhost:3000
2. Click "+ New Session" to create a session
3. Type a research question: "What is the evidence for metformin in diabetes?"
4. Click "Send"
5. View the response in the chat and evidence in the right panel

### 4. Test API Directly

```bash
# Start a session
curl -X POST http://localhost:8080/api/session/start \
  -H "Content-Type: application/json" \
  -d '{"user_id": "test_user", "goal": "Test research"}'

# Send a message (replace SESSION_ID)
curl -X POST http://localhost:8080/api/session/SESSION_ID/message \
  -H "Content-Type: application/json" \
  -d '{"message": "What is the evidence for metformin?", "mode": "literature_review"}'

# Get history
curl http://localhost:8080/api/session/SESSION_ID/history
```

## Production Build

### Build Frontend

```bash
cd frontend
npm run build
```

This creates `frontend/dist/` with production-ready files.

### Serve with FastAPI

The FastAPI app will automatically serve the frontend from `frontend/dist/` in production mode (when `ENV != "dev"`).

### Docker Deployment

The Dockerfile already includes the frontend build step. To rebuild:

```bash
docker build -t health-research-agent .
docker run -p 8080:8080 \
  -e GEMINI_API_KEY=... \
  -e SUPABASE_URL=... \
  -e SUPABASE_ANON_KEY=... \
  health-research-agent
```

## Architecture

### Session Management

- Sessions are stored in Supabase `sessions` table
- Each session maintains conversation history
- Sessions can be resumed across browser sessions

### Message Flow

1. User sends message → `POST /api/session/{id}/message`
2. Backend appends to session history
3. Orchestrator runs research workflow
4. Results stored in session metadata
5. Response includes reply, evidence, tools, citations

### Frontend State

- React state manages current session, messages, evidence
- Axios handles API communication
- Real-time updates as responses arrive

## Next Steps

- [ ] Add authentication (user login)
- [ ] Add project management
- [ ] Add export functionality (PDF, JSON)
- [ ] Add search/filter for sessions
- [ ] Add real-time updates (WebSocket)
- [ ] Add dark mode
- [ ] Add responsive design for mobile

