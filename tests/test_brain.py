"""Tests for the LLM brain: history/follow-ups, fallback chain, rules.

No network, no API key, no hardware — the cloud/local backends are
exercised through an injected fake ``request_fn`` transport.
Run:  python3 -m pytest tests/ -v   (or bash tests/run_tests.sh)
"""
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from pi.brain import Brain, rule_reply  # noqa: E402


def fake_llm(expected_history_snippets):
    """A fake transport that echoes the last user message and records
    the messages it was sent, so tests can assert on history."""
    seen = []

    def request_fn(base_url, payload):
        seen.append(payload)
        user_msgs = [m["content"] for m in payload["messages"]
                     if m["role"] == "user"]
        # Follow-up resolution check: the fake "LLM" answers using the
        # conversation so far, the way a real model would.
        if len(user_msgs) >= 2 and "tomorrow" in user_msgs[-1].lower():
            return f"Echo-with-context: earlier you said {user_msgs[0]!r}, " \
                   f"now you ask {user_msgs[-1]!r}"
        return f"Echo: {user_msgs[-1]}"

    request_fn.seen = seen
    return request_fn


def test_rule_reply_time_and_joke():
    assert "10:30" in rule_reply("what time is it?",
                                 now=__import__("datetime").datetime(2026, 12, 21, 10, 30))
    assert rule_reply("tell me a joke")  # any joke is fine
    assert rule_reply("what is the capital of France?") is None


def test_cloud_reply_and_history_follow_up():
    fn = fake_llm(None)
    brain = Brain(mode="cloud", request_fn=fn)
    first = brain.reply("What's the weather in Hyderabad?")
    assert "Hyderabad" in first
    assert brain.last_backend == "cloud"
    # Follow-up: "tomorrow" only makes sense with the earlier turn.
    second = brain.reply("What about tomorrow?")
    assert "Hyderabad" in second  # the fake LLM saw the history
    # The history actually sent on the second call contains turn 1.
    sent = fn.seen[-1]["messages"]
    texts = [m["content"] for m in sent]
    assert any("Hyderabad" in t for t in texts)
    assert texts[-1] == "What about tomorrow?"


def test_history_is_bounded():
    fn = fake_llm(None)
    brain = Brain(mode="cloud", request_fn=fn)
    for i in range(20):
        brain.reply(f"message {i}")
    # 8 turns kept = 16 messages max.
    assert len(brain.history) <= 16


def test_groq_is_default_llm_with_gemini_fallback():
    from pi import config
    assert config.LLM_BASE_URL == "https://api.groq.com/openai/v1"
    assert config.LLM_MODEL == "llama-3.3-70b-versatile"
    assert "generativelanguage.googleapis.com" in config.LLM_FALLBACK_BASE_URL
    assert config.LLM_FALLBACK_MODEL == "gemini-2.0-flash"
    # No key is hardcoded in the repo — both default to "" unless the
    # environment provides one (see pi/config.py).


def test_cloud_failure_falls_back_to_gemini():
    # Groq down, Gemini up: the fallback answers and is reported.
    def fn(base_url, payload):
        from pi.brain import LLMError
        if "groq" in base_url:
            raise LLMError("simulated Groq outage")
        return "Gemini says hello"

    brain = Brain(mode="cloud", request_fn=fn)
    reply = brain.reply("hello there")
    assert brain.last_backend == "cloud-fallback"
    assert "Gemini" in reply


def test_cloud_failure_falls_back_to_rules():
    def failing_fn(base_url, payload):
        from pi.brain import LLMError
        raise LLMError("simulated outage")

    brain = Brain(mode="cloud", request_fn=failing_fn)
    reply = brain.reply("what time is it?")
    assert brain.last_backend == "rules"
    assert "It's" in reply


def test_cloud_failure_unanswerable_by_rules_says_so():
    def failing_fn(base_url, payload):
        from pi.brain import LLMError
        raise LLMError("simulated outage")

    brain = Brain(mode="cloud", request_fn=failing_fn)
    reply = brain.reply("explain quantum computing")
    assert brain.last_backend == "rules"
    assert "offline" in reply.lower()


def test_empty_input():
    brain = Brain(mode="rules")
    assert "didn't catch" in brain.reply("   ")


def test_reset_forgets_context():
    fn = fake_llm(None)
    brain = Brain(mode="cloud", request_fn=fn)
    brain.reply("What's the weather in Hyderabad?")
    brain.reset()
    assert brain.history == []
    reply = brain.reply("What about tomorrow?")
    assert "Hyderabad" not in reply  # no context left to resolve it
