
import json
import sys
from pathlib import Path
from settings import (
    SAVE_FILE,
    QUESTION_TIME,
    PLAYER_DAMAGE,
    MONSTER_DAMAGE,
    POINTS_PER_CORRECT_ANSWER,
)


class TimerManager:
    def __init__(self, duration=QUESTION_TIME):
        self._duration = float(duration)
        self.__remaining_time = float(duration)
        self._active = False

    @property
    def remaining_time(self):
        return max(0.0, self.__remaining_time)

    @property
    def expired(self):
        return self.__remaining_time <= 0.0

    def start(self, duration=None):
        if duration is not None:
            self._duration = float(duration)
        self.__remaining_time = self._duration
        self._active = True

    def stop(self):
        self._active = False

    def update(self, dt):
        if self._active:
            self.__remaining_time = max(0.0, self.__remaining_time - dt)
            if self.__remaining_time <= 0:
                self._active = False


class ScoreManager:
    def __init__(self):
        self.__score = 0

    @property
    def score(self):
        return self.__score

    def reset(self):
        self.__score = 0

    def add_correct_answer(self):
        self.__score += POINTS_PER_CORRECT_ANSWER


class SaveManager:
    """Loads and stores the best score in a small JSON file."""

    def __init__(self, path=SAVE_FILE):
        self.path = Path(path)
        self.high_score = self.load_high_score()

    def _load_browser_high_score(self):
        if sys.platform != "emscripten":
            return None
        try:
            from platform import window
            value = window.localStorage.getItem("arithmetrix_high_score")
            return int(value) if value is not None else None
        except Exception:
            return None

    def _save_browser_high_score(self, score):
        if sys.platform != "emscripten":
            return
        try:
            from platform import window
            window.localStorage.setItem("arithmetrix_high_score", str(int(score)))
        except Exception:
            pass

    def load_high_score(self):
        browser_score = self._load_browser_high_score()
        if browser_score is not None:
            return browser_score
        try:
            if self.path.exists():
                data = json.loads(self.path.read_text(encoding="utf-8"))
                return int(data.get("high_score", 0))
        except (OSError, ValueError, json.JSONDecodeError):
            pass
        return 0

    def save_high_score(self, score):
        score = int(score)
        if score > self.high_score:
            self.high_score = score
            self._save_browser_high_score(self.high_score)
            self.path.write_text(
                json.dumps({"high_score": self.high_score}, indent=2),
                encoding="utf-8",
            )
        return self.high_score


class BattleSystem:
    """Resolves the turn-based rule: correct -> player attacks; else -> monster attacks."""

    def resolve_answer(self, player, monster, is_correct):
        if is_correct:
            player.attack()
            damage = monster.take_damage(PLAYER_DAMAGE)
            return "correct", damage

        monster.attack()
        damage = player.take_damage(MONSTER_DAMAGE)
        if not player.alive:
            player.die()
        return "wrong", damage

    def resolve_timeout(self, player, monster):
        monster.attack()
        damage = player.take_damage(MONSTER_DAMAGE)
        if not player.alive:
            player.die()
        return damage
