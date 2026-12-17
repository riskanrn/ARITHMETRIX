import asyncio
import json
import sys
import uuid
from pathlib import Path
from urllib.request import Request, urlopen

from settings import AI_BACKEND_URL
from .ai_question_specs import QuestionSpecBuilder


def get_or_create_player_id():
    """Return a stable local player ID for cross-game question history."""
    if sys.platform == "emscripten":
        try:
            from platform import window
            player_id = window.localStorage.getItem("arithmetrix_player_id")
            if player_id:
                return str(player_id)
            player_id = uuid.uuid4().hex
            window.localStorage.setItem("arithmetrix_player_id", player_id)
            return player_id
        except Exception:
            # Fall through to a temporary ID if browser storage is unavailable.
            pass

    player_id_path = Path(__file__).resolve().parents[1] / "data" / "player_id.txt"
    try:
        player_id_path.parent.mkdir(parents=True, exist_ok=True)
        if player_id_path.exists():
            player_id = player_id_path.read_text(encoding="utf-8").strip()
            if len(player_id) >= 8:
                return player_id
        player_id = uuid.uuid4().hex
        player_id_path.write_text(player_id, encoding="utf-8")
        return player_id
    except OSError:
        return uuid.uuid4().hex


class AIQuestionClient:
    """Calls the separate Python AI backend without blocking the Pygame loop.

    A generous request timeout allows a local Ollama model to cold-start.
    The Pygame loop itself remains responsive because desktop requests run in
    a worker thread and browser requests use asynchronous fetch.
    """

    def __init__(self, backend_url=None, timeout=100):
        self.backend_url = (backend_url if backend_url is not None else AI_BACKEND_URL).rstrip("/")
        self.timeout = timeout

    @property
    def enabled(self):
        return bool(self.backend_url)

    async def generate_question(self, difficulty, category, session_id, recent_fingerprints, recent_prompts=None):
        if not self.enabled:
            return None

        # session_id is a stable local player ID, not a one-game-only ID.
        payload = {
            "difficulty": difficulty,
            "category": category,
            "session_id": session_id,
            "recent_fingerprints": recent_fingerprints[-80:],
            "recent_prompts": (recent_prompts or [])[-30:],
        }

        if sys.platform == "emscripten":
            response_data = await self._post_browser(payload)
        else:
            response_data = await asyncio.to_thread(self._post_desktop, payload)

        spec = response_data.get("spec")
        question = QuestionSpecBuilder.build(category, difficulty, spec)

        expected_fingerprint = response_data.get("fingerprint")
        if expected_fingerprint and expected_fingerprint != question.fingerprint:
            raise ValueError("Question fingerprint did not match the backend response.")

        return question

    def _post_desktop(self, payload):
        url = f"{self.backend_url}/api/questions/generate"
        body = json.dumps(payload).encode("utf-8")
        request = Request(
            url,
            data=body,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urlopen(request, timeout=self.timeout) as response:
            return json.loads(response.read().decode("utf-8"))

    async def _post_browser(self, payload):
        # Pygbag exposes browser APIs through the platform.window bridge.
        from platform import window

        url = f"{self.backend_url}/api/questions/generate"
        options = {
            "method": "POST",
            "headers": {"Content-Type": "application/json"},
            "body": json.dumps(payload),
        }
        js_options = window.JSON.parse(json.dumps(options))
        response = await window.fetch(url, js_options)

        if not response.ok:
            detail = await response.text()
            raise RuntimeError(f"AI backend returned HTTP {response.status}: {detail}")

        body = await response.text()
        return json.loads(body)
