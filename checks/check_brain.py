"""Check the LLM brain: config, API key, fallback chain, no hardcoded key.

The brain must answer even with no key and no network (rule fallback),
and must never contain a hardcoded API key. The LLM itself is only
called when you pass ``--live`` (opt-in: it spends a real API call).

Sub-checks:
1. ``pi.config`` loads; ``LLM_MODE`` is one of cloud/local/rules.
2. No hardcoded key: no ``sk-…`` / ``sk-proj-…`` string in ``pi/*.py``
   or ``checks/*.py`` (the placeholder in ``.env.example`` is allowed).
3. Fallback chain works with a mocked transport (no network): a mocked
   cloud reply is used when the transport works, and the rule fallback
   answers "what time is it?" when the transport raises.
4. API key: present in the environment? Missing is a WARN, not a FAIL —
   the robot still works on rules — but it is reported clearly.
5. ``--live`` only: one real short LLM call (needs key + internet).

Usage:
    python3 checks/check_brain.py [--mock] [--live]
Exit: 0 = PASS, 1 = FAIL.
"""

from __future__ import annotations

import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from _common import Check, parse_args  # noqa: E402

try:
    from pi import brain, config  # noqa: E402
except ImportError as e:  # pragma: no cover
    print(f"FAIL: check_brain — cannot import pi.brain: {e}")
    raise SystemExit(1)

# OpenAI-style keys are `sk-` + 20 or more alphanumerics/underscores
# (optionally `sk-proj-…`); Gemini keys start `AIza…`. The pattern
# deliberately requires a long unbroken run, so ordinary words that
# merely contain "sk-" — e.g. "vosk-model-small-en-in" — do not match.
_KEY_RE = re.compile(r"sk-(?:proj-)?[A-Za-z0-9_]{20,}|AIza[0-9A-Za-z_-]{20,}")


def _fake_transport_ok(base_url, payload):
    return "Mocked LLM reply: hello from the cloud brain."


def _fake_transport_down(base_url, payload):
    raise brain.LLMError("mocked network failure")


def main() -> int:
    def extra(p):
        p.add_argument("--live", action="store_true",
                       help="also make one real LLM call (needs key + net)")
    args = parse_args("Check the LLM brain", extra)
    chk = Check("brain", args.mock)

    # 1. Config loads and the mode is valid.
    chk.sub("config loads, LLM_MODE is valid",
            config.LLM_MODE in ("cloud", "local", "rules"),
            f"mode={config.LLM_MODE!r} model={config.LLM_MODEL!r} "
            f"base={config.LLM_BASE_URL!r}")

    # 2. No hardcoded key in code.
    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    bad: list[str] = []
    for sub in ("pi", "checks"):
        d = os.path.join(project_root, sub)
        for name in sorted(os.listdir(d)):
            if not name.endswith(".py"):
                continue
            path = os.path.join(d, name)
            with open(path, errors="ignore") as f:
                for i, line in enumerate(f, 1):
                    if _KEY_RE.search(line):
                        bad.append(f"{sub}/{name}:{i}")
    chk.sub("no hardcoded API key in pi/*.py or checks/*.py",
            not bad,
            f"found key-like string in: {bad}" if bad else
            "keys come from COMPANION_LLM_API_KEY only")

    # 3. Fallback chain with a mocked transport (no network, ever).
    b = brain.Brain(request_fn=_fake_transport_ok)
    reply = b.reply("hello there")
    chk.sub("mocked cloud transport is used when it works",
            b.last_backend == "cloud" and "Mocked LLM reply" in reply,
            f"backend={b.last_backend} reply={reply!r}")
    b2 = brain.Brain(request_fn=_fake_transport_down)
    reply2 = b2.reply("what time is it?")
    chk.sub("rule fallback answers when the LLM is down",
            b2.last_backend == "rules" and "It's" in reply2,
            f"backend={b2.last_backend} reply={reply2!r}")
    b3 = brain.Brain(request_fn=_fake_transport_down)
    reply3 = b3.reply("explain quantum computing in detail")
    chk.sub("fallback is honest when rules cannot answer",
            b3.last_backend == "rules" and "offline" in reply3,
            f"reply={reply3!r}")
    chk.sub("conversation history is remembered",
            len(b.history) >= 2, f"{len(b.history)} history entries")

    # 4. API key presence (WARN, not FAIL — rules still work without it).
    key = os.environ.get("COMPANION_LLM_API_KEY", "")
    if key:
        chk.sub("API key present in environment", True,
                f"length {len(key)} chars (value not printed)")
    else:
        chk.warn("no API key in environment (COMPANION_LLM_API_KEY)",
                 "cloud LLM will not work; robot falls back to rules. "
                 "Set it per README 'API key setup' — never paste it "
                 "into a file in this repo")

    # 5. Live call — opt-in only.
    if args.live:
        if args.mock:
            chk.skip("live LLM call", "mock mode never touches the network")
        elif not key:
            chk.skip("live LLM call", "no API key set")
        else:
            try:
                live = brain.Brain()
                ans = live.reply("Say just the word 'pong'.")
                chk.sub("live LLM call answers", bool(ans.strip()),
                        f"backend={live.last_backend} reply={ans!r}")
            except Exception as e:  # noqa: BLE001
                chk.sub("live LLM call answers", False, str(e))
    else:
        chk.skip("live LLM call", "pass --live to spend one real API call")
    return chk.finish()


if __name__ == "__main__":
    raise SystemExit(main())
