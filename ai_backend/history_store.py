import sqlite3
from contextlib import contextmanager
from pathlib import Path


class QuestionHistoryStore:
    """Persistent duplicate guard keyed by the player's stable local profile ID."""

    def __init__(self, database_path):
        self.database_path = Path(database_path)
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    @contextmanager
    def _connect(self):
        connection = sqlite3.connect(self.database_path)
        try:
            yield connection
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def _initialize(self):
        with self._connect() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS question_history (
                    session_id TEXT NOT NULL,
                    fingerprint TEXT NOT NULL,
                    category TEXT NOT NULL,
                    difficulty TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    prompt TEXT NOT NULL DEFAULT '',
                    PRIMARY KEY (session_id, fingerprint)
                )
                """
            )
            columns = {
                row[1] for row in connection.execute("PRAGMA table_info(question_history)").fetchall()
            }
            if "prompt" not in columns:
                connection.execute(
                    "ALTER TABLE question_history ADD COLUMN prompt TEXT NOT NULL DEFAULT ''"
                )
            connection.execute(
                "CREATE INDEX IF NOT EXISTS idx_question_history_session "
                "ON question_history(session_id, created_at)"
            )

    def has_seen(self, player_id, fingerprint):
        with self._connect() as connection:
            row = connection.execute(
                "SELECT 1 FROM question_history WHERE session_id=? AND fingerprint=?",
                (player_id, fingerprint),
            ).fetchone()
        return row is not None

    def recent(self, player_id, limit=80):
        with self._connect() as connection:
            rows = connection.execute(
                """
                SELECT fingerprint FROM question_history
                WHERE session_id=?
                ORDER BY created_at DESC, rowid DESC
                LIMIT ?
                """,
                (player_id, int(limit)),
            ).fetchall()
        return [row[0] for row in rows]

    def recent_prompts(self, player_id, limit=30):
        with self._connect() as connection:
            rows = connection.execute(
                """
                SELECT prompt FROM question_history
                WHERE session_id=? AND prompt <> ''
                ORDER BY created_at DESC, rowid DESC
                LIMIT ?
                """,
                (player_id, int(limit)),
            ).fetchall()
        return [row[0] for row in rows]

    def remember(self, player_id, fingerprint, category, difficulty, prompt=""):
        with self._connect() as connection:
            connection.execute(
                """
                INSERT OR IGNORE INTO question_history
                (session_id, fingerprint, category, difficulty, prompt)
                VALUES (?, ?, ?, ?, ?)
                """,
                (player_id, fingerprint, category, difficulty, prompt),
            )
