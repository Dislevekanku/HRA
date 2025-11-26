# Healthcare Research Agent - Frontend

Simple React frontend for the Healthcare Research Agent API.

## Setup

1. Install dependencies:
```bash
cd frontend
npm install
```

2. Create `.env` file (optional):
```env
VITE_API_URL=http://localhost:8080
```

3. Start development server:
```bash
npm run dev
```

The frontend will be available at http://localhost:3000

## Build for Production

```bash
npm run build
```

The built files will be in `frontend/dist/` and can be served by the FastAPI backend.

## Features

- **Left Panel**: Session management - create and switch between research sessions
- **Center Panel**: Chat interface - interact with the research agent
- **Right Panel**: Evidence panel showing:
  - Tools used during research
  - Events (agent actions)
  - Evidence items extracted from papers
  - Citations and paper references

