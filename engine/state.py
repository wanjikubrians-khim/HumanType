import threading
import time
from typing import Optional, Dict, Any
from engine.keyboard import get_keyboard_backend
from engine.typer import HumanTyper

class TypingSessionManager:
    def __init__(self):
        self._lock = threading.Lock()
        self._thread: Optional[threading.Thread] = None
        self._typer: Optional[HumanTyper] = None
        self._keyboard = None
        self._stats: Dict[str, Any] = {
            "state": "idle",  # idle, countdown, typing, paused, completed, cancelled, error
            "countdown": 0,
            "chars_typed": 0,
            "total_chars": 0,
            "words_typed": 0,
            "total_words": 0,
            "percent": 0.0,
            "elapsed_seconds": 0.0,
            "remaining_seconds": 0.0,
            "current_wpm": 0.0,
            "typos_made": 0,
            "message": "Ready"
        }

    def _get_keyboard(self):
        if self._keyboard is None:
            self._keyboard = get_keyboard_backend()
        return self._keyboard

    def get_status(self) -> Dict[str, Any]:
        with self._lock:
            return dict(self._stats)

    def _update_stats(self, **kwargs):
        with self._lock:
            self._stats.update(kwargs)

    def start(
        self,
        text: str,
        target_wpm: float = 55.0,
        variance: float = 0.35,
        typo_rate: float = 0.02,
        thinking_pauses: bool = True,
        countdown_seconds: int = 5
    ) -> bool:
        with self._lock:
            if self._stats["state"] in ("countdown", "typing", "paused"):
                return False  # Already in progress

            self._stats = {
                "state": "countdown",
                "countdown": countdown_seconds,
                "chars_typed": 0,
                "total_chars": len(text),
                "words_typed": 0,
                "total_words": len(text.split()),
                "percent": 0.0,
                "elapsed_seconds": 0.0,
                "remaining_seconds": round((len(text) / (target_wpm * 5 / 60)), 1),
                "current_wpm": target_wpm,
                "typos_made": 0,
                "message": f"Switch to your document! Starting in {countdown_seconds}s..."
            }

        self._thread = threading.Thread(
            target=self._worker,
            args=(text, target_wpm, variance, typo_rate, thinking_pauses, countdown_seconds),
            daemon=True
        )
        self._thread.start()
        return True

    def pause(self) -> bool:
        with self._lock:
            if self._typer and self._stats["state"] == "typing":
                self._typer.pause()
                self._stats["state"] = "paused"
                self._stats["message"] = "Typing paused"
                return True
        return False

    def resume(self) -> bool:
        with self._lock:
            if self._typer and self._stats["state"] == "paused":
                self._typer.resume()
                self._stats["state"] = "typing"
                self._stats["message"] = "Typing resumed"
                return True
        return False

    def cancel(self) -> bool:
        with self._lock:
            if self._typer:
                self._typer.cancel()
            self._stats["state"] = "cancelled"
            self._stats["message"] = "Typing cancelled by user"
            return True

    def _worker(
        self,
        text: str,
        target_wpm: float,
        variance: float,
        typo_rate: float,
        thinking_pauses: bool,
        countdown_seconds: int
    ):
        try:
            # Countdown phase
            for remaining in range(countdown_seconds, 0, -1):
                with self._lock:
                    if self._stats["state"] == "cancelled":
                        return
                    self._stats["countdown"] = remaining
                    self._stats["message"] = f"Switch to your document! Starting in {remaining}s..."
                time.sleep(1.0)

            with self._lock:
                if self._stats["state"] == "cancelled":
                    return
                self._stats["state"] = "typing"
                self._stats["countdown"] = 0
                self._stats["message"] = "Typing in progress..."

            kb = self._get_keyboard()

            def on_progress(stats: dict):
                with self._lock:
                    if self._stats["state"] not in ("cancelled", "completed"):
                        self._stats.update({
                            "chars_typed": stats["chars_typed"],
                            "words_typed": stats["words_typed"],
                            "percent": stats["percent"],
                            "elapsed_seconds": stats["elapsed_seconds"],
                            "remaining_seconds": stats["remaining_seconds"],
                            "current_wpm": stats["current_wpm"],
                            "typos_made": stats["typos_made"],
                            "state": stats["status"]
                        })

            self._typer = HumanTyper(
                keyboard=kb,
                target_wpm=target_wpm,
                variance=variance,
                typo_rate=typo_rate,
                thinking_pauses=thinking_pauses,
                on_progress=on_progress
            )

            self._typer.type_text(text)

            with self._lock:
                if self._stats["state"] == "cancelled":
                    self._stats["message"] = "Typing aborted."
                else:
                    self._stats["state"] = "completed"
                    self._stats["percent"] = 100.0
                    self._stats["remaining_seconds"] = 0.0
                    self._stats["message"] = "Document finished typing successfully!"

        except Exception as e:
            with self._lock:
                self._stats["state"] = "error"
                self._stats["message"] = f"Error: {str(e)}"


# Global manager instance
session_manager = TypingSessionManager()
