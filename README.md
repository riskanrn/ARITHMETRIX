# ARITHMETRIX AI — Python, OOP, Pygame, FastAPI, Ollama, and Pygbag

This project preserves the existing ARITHMETRIX math-battle game and its object-oriented structure.

## Core architecture

- Game: Python + Pygame.
- OOP: `Character` → `Player` / `Monster`; `Question` → arithmetic, fraction, and geometry subclasses.
- Game systems: `QuestionFactory`, `BattleSystem`, `TimerManager`, `ScoreManager`, `SaveManager`, and `GameManager`.
- AI backend: FastAPI.
- Local model runtime: Ollama through its OpenAI-compatible Chat Completions endpoint.
- Browser build: Pygbag.

## AI question generation

The default provider is Ollama with `qwen3.5:4b`.

1. The game requests a question from FastAPI.
2. FastAPI sends a structured JSON request to Ollama.
3. The model proposes a question kind and numeric values only.
4. `QuestionSpecBuilder` validates the specification.
5. Python calculates the answer, creates the answer choices, and writes the explanation.
6. The backend and game history reject previously seen fingerprints and send recent prompts to the model to reduce near-duplicates.
7. If Ollama is unavailable, slow, returns invalid data, or produces a repeated question, the local `QuestionFactory` keeps the game playable.

The AI never supplies the trusted answer key. Python calculates it.

Supported categories:
- Arithmetic: addition, subtraction, multiplication, division, and mixed operations.
- Fractions: addition, subtraction, multiplication, and division.
- Geometry: square, rectangle, triangle, and circle calculations.

The game gives the first local-model request up to 12 seconds. If it is still not ready, an offline question is shown so gameplay does not freeze. AI requests continue asynchronously for later questions.

## Install Ollama

1. Install Ollama for Windows from https://ollama.com/download.
2. Run `setup_ollama.bat` from the project root.
3. The script creates the Ollama `.env` configuration and downloads `qwen3.5:4b`.
4. If the machine has limited memory, use `qwen3.5:2b` instead. Download it with `ollama pull qwen3.5:2b`, then update `AI_MODEL` in `ai_backend/.env`.

Ollama local usage does not require a login, account, or real API key. Internet is needed for the initial application/model download; local inference can work offline after installation.

## Configuration

The default `ai_backend/.env.example` contains:

```env
AI_PROVIDER=ollama
AI_BASE_URL=http://127.0.0.1:11434/v1
AI_MODEL=qwen3.5:4b
AI_TIMEOUT=90
AI_API_KEY=ollama
CORS_ALLOW_ORIGINS=http://localhost:8000,http://127.0.0.1:8000
```

`AI_API_KEY=ollama` is a harmless compatibility placeholder, not a secret. Ollama itself does not require an API key for local use.

Do not share `.env`. The distributable ZIP intentionally excludes `.env` and runtime databases.

## Run locally

### 1. Start Ollama

Open the Ollama desktop application. Check installed models with:

```bash
ollama list
```

### 2. Start FastAPI

Double-click `run_backend.bat`.

Open http://127.0.0.1:8001/health. When Ollama is ready, the response should include:

```json
{
  "status": "ok",
  "ai_enabled": true,
  "provider": "ollama",
  "model": "qwen3.5:4b",
  "ollama_reachable": true,
  "model_available": true
}
```

If the model is missing, run `ollama pull qwen3.5:4b`. If Ollama is unreachable, open the Ollama application and retry.

### 3. Start the game

Browser version:

```bash
run_web.bat
```

Open the local URL printed by Pygbag, normally http://localhost:8000.

Desktop version:

```bash
run_desktop.bat
```

Keep Ollama and the FastAPI backend running while playing.

## Question history across games

A stable local player ID is stored for each browser profile or desktop installation.

- Browser: question fingerprints and prompts in `localStorage`.
- Desktop: question history and player ID in the game data folder.
- Backend: AI-generated question history in SQLite, keyed by the same player ID.

This reduces exact repeats and helps the model avoid near-repeats across later games on the same browser profile or desktop installation. Clearing browser site data, deleting the desktop data folder, or switching devices creates a new history. No finite question bank can guarantee every generated question will be unique forever.

## OOP additions

| Class | Responsibility |
|---|---|
| `AIQuestionClient` | Requests questions asynchronously from FastAPI |
| `QuestionHistory` | Tracks recent questions within and between games |
| `QuestionSpecBuilder` | Validates AI specifications and calculates correct answers |
| `AIProvider` | Abstract provider interface |
| `OpenAICompatibleProvider` | Shared adapter for compatible chat-completion APIs |
| `OllamaProvider` | Local Ollama provider; checks server and installed model |
| `QuestionHistoryStore` | SQLite-backed duplicate tracking per local player |

## Web deployment

The browser game and the AI backend are separate processes. Publishing the Pygbag build does not publish Ollama or FastAPI.

For a public website, host FastAPI and Ollama on a server with sufficient compute and expose only a secured HTTPS backend endpoint. Do not expose Ollama's port `11434` directly to the public internet. Add authentication, rate limiting, and usage controls before serving multiple players.

The included configuration is for local development:
- Game: `http://localhost:8000`
- FastAPI: `http://127.0.0.1:8001`
- Ollama: `http://127.0.0.1:11434`

See `PANDUAN_AI_OLLAMA_ID.md` for the Indonesian setup guide.
