import json
import sys
from collections import deque
from pathlib import Path


class QuestionHistory:
    """Avoids repeats during and between games for one local player profile."""

    def __init__(self, capacity=500, player_id="default", storage_path=None):
        self.capacity = max(10, int(capacity))
        self.player_id = str(player_id or "default")
        self._items = deque()
        self._fingerprints = set()
        self._prompts = {}
        self.storage_path = (
            Path(storage_path)
            if storage_path is not None
            else Path(__file__).resolve().parents[1] / "data" / "question_history.json"
        )
        self._load()

    @property
    def _browser_storage_key(self):
        return f"arithmetrix_question_history_{self.player_id}"

    def _load(self):
        stored = []
        try:
            if sys.platform == "emscripten":
                from platform import window
                raw = window.localStorage.getItem(self._browser_storage_key)
                stored = json.loads(raw) if raw else []
            elif self.storage_path.exists():
                payload = json.loads(self.storage_path.read_text(encoding="utf-8"))
                if isinstance(payload, dict):
                    stored = payload.get(self.player_id, [])
        except Exception:
            # Persistence is best-effort; the in-memory game must remain playable.
            stored = []

        if not isinstance(stored, list):
            return
        for item in stored:
            # Accept the previous fingerprint-only format for backward compatibility.
            if isinstance(item, str):
                fingerprint, prompt = item, ""
            elif isinstance(item, dict):
                fingerprint = item.get("fingerprint", "")
                prompt = item.get("prompt", "")
            else:
                continue
            if isinstance(fingerprint, str) and fingerprint and fingerprint not in self._fingerprints:
                self._items.append(fingerprint)
                self._fingerprints.add(fingerprint)
                if isinstance(prompt, str) and prompt:
                    self._prompts[fingerprint] = prompt
        self._trim_to_capacity()

    def _save(self):
        stored = [
            {"fingerprint": fingerprint, "prompt": self._prompts.get(fingerprint, "")}
            for fingerprint in self._items
        ]
        try:
            if sys.platform == "emscripten":
                from platform import window
                window.localStorage.setItem(
                    self._browser_storage_key,
                    json.dumps(stored, ensure_ascii=False),
                )
                return

            self.storage_path.parent.mkdir(parents=True, exist_ok=True)
            payload = {}
            if self.storage_path.exists():
                try:
                    existing = json.loads(self.storage_path.read_text(encoding="utf-8"))
                    if isinstance(existing, dict):
                        payload = existing
                except (OSError, json.JSONDecodeError):
                    payload = {}
            payload[self.player_id] = stored
            temporary_path = self.storage_path.with_suffix(self.storage_path.suffix + ".tmp")
            temporary_path.write_text(
                json.dumps(payload, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
            temporary_path.replace(self.storage_path)
        except Exception:
            # A storage failure should never interrupt a battle.
            return

    def _trim_to_capacity(self):
        while len(self._items) > self.capacity:
            oldest = self._items.popleft()
            self._fingerprints.discard(oldest)
            self._prompts.pop(oldest, None)

    def has_seen(self, question_or_fingerprint):
        fingerprint = getattr(question_or_fingerprint, "fingerprint", question_or_fingerprint)
        return fingerprint in self._fingerprints

    def remember(self, question):
        fingerprint = getattr(question, "fingerprint", "")
        if not fingerprint or fingerprint in self._fingerprints:
            return

        prompt = getattr(question, "prompt", "")
        self._items.append(fingerprint)
        self._fingerprints.add(fingerprint)
        if prompt:
            self._prompts[fingerprint] = str(prompt)
        self._trim_to_capacity()
        self._save()

    def recent(self, limit=80):
        limit = max(0, int(limit))
        if limit == 0:
            return []
        return list(self._items)[-limit:]

    def recent_prompts(self, limit=30):
        limit = max(0, int(limit))
        if limit == 0:
            return []
        prompts = [self._prompts.get(fingerprint, "") for fingerprint in self._items]
        return [prompt for prompt in prompts if prompt][-limit:]
