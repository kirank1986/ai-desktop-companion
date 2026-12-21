"""LLM brain: real conversation with fallback chain.

Modes (``config.LLM_MODE``), tried in order until one answers:
  1. cloud  — Groq (default; needs key + internet, ~0.5 s per turn)
  2. cloud-fallback — Gemini free tier (needs its own key; skipped
     when no fallback key is set)
  3. local  — llama.cpp server on the LAN (Pi 5 / Jetson / PC)
  4. rules  — small scripted fallback (time, joke, hello...), always works

The brain keeps conversation history so follow-ups resolve against
earlier turns ("what about tomorrow?" after a Hyderabad weather question).

Only the Python standard library is used for HTTP (``urllib``), so the
brain has no heavy dependencies and is fully testable on any host — the
tests inject a fake ``request_fn`` instead of hitting the network.

No API key is stored here or anywhere in this repo; it comes from the
``COMPANION_LLM_API_KEY`` environment variable (or ``.env``).
"""

from __future__ import annotations

import json
import random
import urllib.error
import urllib.request
from datetime import datetime

try:
    from . import config
except ImportError:  # run as a script: python3 pi/brain.py
    import config  # type: ignore

# ---------------------------------------------------------------------------
# Rule-based fallback — the safety net, not the product. Deliberately small
# and honest: it only claims what it can actually answer offline.
# ---------------------------------------------------------------------------

JOKES = [
    "Why did the robot go on holiday? It needed to recharge its batteries.",
    "I told a joke about a microSD card once. It was pretty formatted.",
    "Why do programmers prefer dark mode? Because light attracts bugs.",
    "My servos asked for a day off. I told them to keep it together.",
]

_RULE_TRIGGERS = ("time", "date", "day", "joke", "hello", "hi", "hey",
                   "your name", "who are you", "help", "thank")


def rule_reply(text: str, now: datetime | None = None) -> str | None:
    """Scripted reply for a few offline-answerable intents.

    Returns None when the text is not something rules can answer — the
    caller then says the LLM is unreachable instead of guessing.
    """
    now = now or datetime.now()
    t = text.lower().strip()

    if any(w in t for w in ("what time", "the time", "time is it")):
        return f"It's {now.strftime('%I:%M %p')}."
    if "date" in t or "today" in t:
        return f"Today is {now.strftime('%A, %d %B %Y')}."
    if "day is it" in t or "what day" in t:
        return f"It's {now.strftime('%A')}."
    if "joke" in t:
        return random.choice(JOKES)
    if t in ("hello", "hi", "hey", "hello there", "hi there") or t.startswith(("hello ", "hi ")):
        return "Hello! Good to see you. What would you like to talk about?"
    if "your name" in t or "who are you" in t:
        return ("I'm Chitty, your little desktop companion. I can chat, "
                "tell you the time, or tell you a joke.")
    if "thank" in t:
        return "You're welcome!"
    if "help" in t or "what can you do" in t:
        return ("I can chat with you, tell you the time and date, or tell "
                "you a joke. Just say 'hey chitty' and talk to me.")
    return None


# ---------------------------------------------------------------------------
# LLM transport — OpenAI-compatible chat completions over stdlib urllib.
# ---------------------------------------------------------------------------

def _chat_completion(base_url: str, model: str, api_key: str,
                     messages: list[dict], timeout_s: float,
                     max_tokens: int, temperature: float,
                     request_fn=None) -> str:
    """One chat-completions call. Returns the assistant's reply text.

    ``request_fn`` is an injectable transport used by the tests; when
    None, a real HTTPS POST is made.
    """
    payload = {
        "model": model,
        "messages": messages,
        "max_tokens": max_tokens,
        "temperature": temperature,
    }
    if request_fn is not None:
        return request_fn(base_url, payload)

    url = base_url.rstrip("/") + "/chat/completions"
    body = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=body, method="POST")
    req.add_header("Content-Type", "application/json")
    if api_key:
        req.add_header("Authorization", f"Bearer {api_key}")
    try:
        with urllib.request.urlopen(req, timeout=timeout_s) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", "replace")[:300]
        raise LLMError(f"LLM API returned HTTP {e.code}: {detail}") from e
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        raise LLMError(f"LLM API unreachable: {e}") from e
    try:
        return data["choices"][0]["message"]["content"].strip()
    except (KeyError, IndexError, TypeError) as e:
        raise LLMError(f"Unexpected LLM response shape: {data!r:.200}") from e


class LLMError(Exception):
    """Raised when an LLM backend cannot answer."""


# ---------------------------------------------------------------------------
# Brain
# ---------------------------------------------------------------------------

class Brain:
    """Conversation brain with history and an automatic fallback chain."""

    def __init__(self, mode: str | None = None, request_fn=None):
        self.mode = mode or config.LLM_MODE
        self._request_fn = request_fn  # test seam: fake HTTP transport
        self.history: list[dict] = []  # {"role": "user"/"assistant", ...}
        self.last_backend: str = "none"  # "cloud" | "cloud-fallback" | "local" | "rules" | "none"

    # -- history ------------------------------------------------------------
    def _messages(self, user_text: str) -> list[dict]:
        msgs = [{"role": "system", "content": config.SYSTEM_PROMPT}]
        msgs.extend(self.history)
        msgs.append({"role": "user", "content": user_text})
        return msgs

    def _remember(self, user_text: str, reply: str) -> None:
        self.history.append({"role": "user", "content": user_text})
        self.history.append({"role": "assistant", "content": reply})
        keep = config.MAX_HISTORY_TURNS * 2
        self.history = self.history[-keep:]

    def reset(self) -> None:
        """Forget the conversation (e.g. after a long idle period)."""
        self.history.clear()

    # -- backends -----------------------------------------------------------
    def _ask_cloud(self, user_text: str) -> str:
        if not config.LLM_API_KEY and self._request_fn is None:
            raise LLMError("No LLM API key set (COMPANION_LLM_API_KEY).")
        return _chat_completion(
            config.LLM_BASE_URL, config.LLM_MODEL, config.LLM_API_KEY,
            self._messages(user_text), config.LLM_TIMEOUT_S,
            config.LLM_MAX_TOKENS, config.LLM_TEMPERATURE,
            request_fn=self._request_fn,
        )

    def _ask_cloud_fallback(self, user_text: str) -> str:
        """Second cloud provider (Gemini free tier by default).

        Only attempted when a fallback key is set — or when a test
        transport is injected. Raises LLMError otherwise so the chain
        moves on to local/rules.
        """
        if not config.LLM_FALLBACK_API_KEY and self._request_fn is None:
            raise LLMError("No fallback LLM API key set "
                           "(COMPANION_LLM_FALLBACK_API_KEY).")
        return _chat_completion(
            config.LLM_FALLBACK_BASE_URL, config.LLM_FALLBACK_MODEL,
            config.LLM_FALLBACK_API_KEY,
            self._messages(user_text), config.LLM_TIMEOUT_S,
            config.LLM_MAX_TOKENS, config.LLM_TEMPERATURE,
            request_fn=self._request_fn,
        )

    def _ask_local(self, user_text: str) -> str:
        if not config.LLM_LOCAL_BASE_URL and self._request_fn is None:
            raise LLMError("No local LLM server configured "
                           "(COMPANION_LLM_LOCAL_BASE_URL).")
        return _chat_completion(
            config.LLM_LOCAL_BASE_URL, config.LLM_LOCAL_MODEL, "",
            self._messages(user_text), config.LLM_TIMEOUT_S,
            config.LLM_MAX_TOKENS, config.LLM_TEMPERATURE,
            request_fn=self._request_fn,
        )

    def _ask_rules(self, user_text: str) -> str:
        reply = rule_reply(user_text)
        if reply is None:
            return ("I'm offline right now, so I can only do simple things "
                    "like the time or a joke. Please check my internet "
                    "connection or API key and try again.")
        return reply

    # -- public -------------------------------------------------------------
    def reply(self, user_text: str) -> str:
        """Answer ``user_text``, trying backends in order.

        Sets ``last_backend`` so the caller (and the face) can show which
        brain answered — the user should be able to tell when the robot
        is thinking in the cloud vs. running on rules.
        """
        user_text = (user_text or "").strip()
        if not user_text:
            return "Sorry, I didn't catch that. Could you say it again?"

        attempts: list[tuple[str, callable]] = []
        if self.mode == "cloud":
            attempts = [("cloud", self._ask_cloud)]
            # Gemini fallback only when it can actually answer (key set,
            # or a test transport injected); otherwise skip it silently.
            if config.LLM_FALLBACK_API_KEY or self._request_fn is not None:
                attempts.append(("cloud-fallback", self._ask_cloud_fallback))
            attempts += [("local", self._ask_local),
                         ("rules", self._ask_rules)]
        elif self.mode == "local":
            attempts = [("local", self._ask_local),
                        ("rules", self._ask_rules)]
        else:  # "rules" — offline-only build
            attempts = [("rules", self._ask_rules)]

        errors = []
        for name, fn in attempts:
            try:
                answer = fn(user_text)
            except LLMError as e:
                errors.append(f"{name}: {e}")
                continue
            self.last_backend = name
            self._remember(user_text, answer)
            return answer

        # Unreachable in practice (rules never raises), but be explicit.
        self.last_backend = "none"
        return ("Something went wrong with all of my brains at once "
                f"({'; '.join(errors)}). Try again in a moment.")
