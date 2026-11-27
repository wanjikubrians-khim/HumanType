import time
import random
import re
from typing import Callable, Optional
from engine.keyboard import BaseKeyboard

QWERTY_NEIGHBORS = {
    'a': ['s', 'q', 'w', 'z'],
    'b': ['v', 'g', 'h', 'n'],
    'c': ['x', 'd', 'f', 'v'],
    'd': ['s', 'e', 'r', 'f', 'c', 'x'],
    'e': ['w', 'r', 's', 'd'],
    'f': ['d', 'r', 't', 'g', 'v', 'c'],
    'g': ['f', 't', 'y', 'h', 'b', 'v'],
    'h': ['g', 'y', 'u', 'j', 'n', 'b'],
    'i': ['u', 'o', 'k', 'j'],
    'j': ['h', 'u', 'i', 'k', 'm', 'n'],
    'k': ['j', 'i', 'o', 'l', 'm'],
    'l': ['k', 'o', 'p'],
    'm': ['n', 'j', 'k'],
    'n': ['b', 'h', 'j', 'm'],
    'o': ['i', 'p', 'l', 'k'],
    'p': ['o', 'l'],
    'q': ['w', 'a'],
    'r': ['e', 't', 'd', 'f'],
    's': ['a', 'w', 'e', 'd', 'x', 'z'],
    't': ['r', 'y', 'f', 'g'],
    'u': ['y', 'i', 'h', 'j'],
    'v': ['c', 'f', 'g', 'b'],
    'w': ['q', 'e', 'a', 's'],
    'x': ['z', 's', 'd', 'c'],
    'y': ['t', 'u', 'g', 'h'],
    'z': ['a', 's', 'x'],
}

COMMON_BIGRAMS = {
    'th', 'he', 'in', 'er', 'an', 're', 'on', 'at', 'en', 'nd',
    'ti', 'es', 'or', 'te', 'of', 'ed', 'is', 'it', 'al', 'ar',
    'st', 'to', 'nt', 'ng', 'se', 'ha', 'as', 'ou', 'io', 'le'
}


class HumanTyper:
    def __init__(
        self,
        keyboard: BaseKeyboard,
        target_wpm: float = 55.0,
        variance: float = 0.35,
        typo_rate: float = 0.02,
        thinking_pauses: bool = True,
        on_progress: Optional[Callable[[dict], None]] = None
    ):
        self.keyboard = keyboard
        self.target_wpm = max(10.0, min(150.0, float(target_wpm)))
        self.variance = max(0.05, min(0.8, float(variance)))
        self.typo_rate = max(0.0, min(0.15, float(typo_rate)))
        self.thinking_pauses = thinking_pauses
        self.on_progress = on_progress

        # State controls
        self.is_paused = False
        self.is_cancelled = False
        self.is_running = False

    def pause(self):
        self.is_paused = True

    def resume(self):
        self.is_paused = False

    def cancel(self):
        self.is_cancelled = True

    def _calculate_char_delay(self, current_char: str, prev_char: str) -> float:
        """Calculate realistic delay for the current character based on human motor and cognitive models."""
        # Base delay in seconds: (60 seconds / (WPM * 5 chars per word))
        base_delay = 12.0 / self.target_wpm

        # Bigram acceleration for common muscle memory sequences
        bigram = (prev_char + current_char).lower()
        if bigram in COMMON_BIGRAMS:
            base_delay *= random.uniform(0.68, 0.82)
        elif current_char.isupper():
            # Shift key coordination adds slight latency
            base_delay *= random.uniform(1.20, 1.45)
        elif current_char in ('"', "'", '{', '}', '(', ')', '[', ']', '$', '%', '&', '*', '#'):
            # Reaching for awkward symbols
            base_delay *= random.uniform(1.30, 1.65)

        # Apply Gaussian noise
        std_dev = base_delay * self.variance
        delay = random.gauss(base_delay, std_dev)

        # Clamp to physiological human boundaries (min 35ms, max 600ms per normal keystroke)
        return max(0.035, min(0.65, delay))

    def _sleep_interruptible(self, duration: float):
        """Sleep in small slices to remain immediately responsive to pause/cancel and failsafe."""
        start = time.time()
        while time.time() - start < duration:
            if self.is_cancelled:
                return
            while self.is_paused and not self.is_cancelled:
                time.sleep(0.1)
            if self.keyboard.check_failsafe():
                self.is_cancelled = True
                return
            remaining = duration - (time.time() - start)
            time.sleep(min(0.03, max(0.001, remaining)))

    def type_text(self, text: str):
        """Type full text with authentic human characteristics, pauses, and typo corrections."""
        self.is_running = True
        self.is_paused = False
        self.is_cancelled = False

        total_chars = len(text)
        if total_chars == 0:
            self.is_running = False
            return

        words = re.findall(r'\S+|\n', text)
        total_words = len([w for w in words if w.strip()])

        chars_typed = 0
        words_typed = 0
        typos_made = 0
        start_time = time.time()
        prev_char = ' '
        word_counter_for_pause = 0
        pause_interval = random.randint(20, 45)

        for i, char in enumerate(text):
            if self.is_cancelled:
                break

            while self.is_paused and not self.is_cancelled:
                time.sleep(0.1)

            if self.keyboard.check_failsafe():
                self.is_cancelled = True
                break

            # Check for simulated typo
            char_lower = char.lower()
            should_make_typo = (
                self.typo_rate > 0 and
                char_lower in QWERTY_NEIGHBORS and
                random.random() < self.typo_rate and
                i < total_chars - 1  # Don't typo on very last char
            )

            if should_make_typo:
                typos_made += 1
                typo_char = random.choice(QWERTY_NEIGHBORS[char_lower])
                if char.isupper():
                    typo_char = typo_char.upper()

                # Type erroneous character
                self.keyboard.type_char(typo_char)

                # Human realization delay (150ms - 400ms)
                self._sleep_interruptible(random.uniform(0.15, 0.40))

                # Correct the error with Backspace
                self.keyboard.type_backspace()

                # Recovery pause before typing correct character (80ms - 220ms)
                self._sleep_interruptible(random.uniform(0.08, 0.22))

            # Type the actual character
            self.keyboard.type_char(char)
            chars_typed += 1

            if char in (' ', '\n') and prev_char not in (' ', '\n'):
                words_typed += 1
                word_counter_for_pause += 1

            # Determine inter-keystroke delay
            delay = self._calculate_char_delay(char, prev_char)
            self._sleep_interruptible(delay)

            # Check for cognitive / punctuation pauses if enabled
            if self.thinking_pauses:
                # Comma, semicolon, colon
                if char in (',', ';', ':'):
                    self._sleep_interruptible(random.uniform(0.25, 0.65))

                # End of sentence (. ! ?) followed by space or newline
                elif char in ('.', '!', '?') and (i + 1 < total_chars and text[i + 1] in (' ', '\n', '"', "'")):
                    self._sleep_interruptible(random.uniform(0.9, 2.4))

                # Paragraph break
                elif char == '\n' and prev_char == '\n':
                    self._sleep_interruptible(random.uniform(2.0, 4.5))

                # Periodic human micro-pause to collect thoughts
                elif word_counter_for_pause >= pause_interval:
                    self._sleep_interruptible(random.uniform(1.2, 3.2))
                    word_counter_for_pause = 0
                    pause_interval = random.randint(20, 45)

            prev_char = char

            # Progress notification
            if self.on_progress and (chars_typed % 5 == 0 or chars_typed == total_chars):
                elapsed = time.time() - start_time
                current_wpm = (words_typed / (elapsed / 60.0)) if elapsed > 1.0 else self.target_wpm
                remaining_chars = total_chars - chars_typed
                est_seconds_left = (remaining_chars / (chars_typed / elapsed)) if chars_typed > 0 and elapsed > 0 else 0

                stats = {
                    "chars_typed": chars_typed,
                    "total_chars": total_chars,
                    "words_typed": words_typed,
                    "total_words": total_words,
                    "percent": round((chars_typed / total_chars) * 100, 1),
                    "elapsed_seconds": round(elapsed, 1),
                    "remaining_seconds": round(est_seconds_left, 1),
                    "current_wpm": round(current_wpm, 1),
                    "typos_made": typos_made,
                    "status": "cancelled" if self.is_cancelled else ("paused" if self.is_paused else "typing")
                }
                self.on_progress(stats)

        self.is_running = False
