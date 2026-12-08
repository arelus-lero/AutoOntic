"""Claude provider: request shape, response parsing, refusals and token accounting (mocked client)."""

from types import SimpleNamespace

import pytest

from src.ontodisco.pipeline import llm_client_kwargs, load_config
from src.ontodisco.utils.openai_utils import LLMTripletExtractor


class _FakeMessages:
    def __init__(self, response):
        self.response, self.calls = response, []

    def create(self, **kwargs):
        self.calls.append(kwargs)
        return self.response


def _response(text='{"ok": true}', stop_reason="end_turn"):
    return SimpleNamespace(
        stop_reason=stop_reason,
        content=[SimpleNamespace(type="thinking", thinking="..."), SimpleNamespace(type="text", text=text)],
        usage=SimpleNamespace(input_tokens=1000, output_tokens=200),
    )


def _extractor(response):
    ex = LLMTripletExtractor.__new__(LLMTripletExtractor)
    ex.provider, ex.effort, ex.model = "anthropic", "medium", "claude-opus-5-5"
    ex.messages, ex.save_messages = [], False
    ex.prompt_tokens_num = ex.completion_tokens_num = 0
    ex.current_cost = 0
    ex.input_price, ex.output_price = 4.0, 20.0
    import threading
    ex._token_lock = threading.Lock()
    fake = _FakeMessages(response)
    ex.client = SimpleNamespace(beta=SimpleNamespace(messages=fake))
    return ex, fake


def test_request_shape_and_parsing():
    ex, fake = _extractor(_response())
    assert ex.get_completion("sys", "user") == {"ok": True}
    (call,) = fake.calls
    assert "temperature" not in call
    assert call["system"] == "sys" and call["messages"] == [{"role": "user", "content": "user"}]
    assert call["output_config"] == {"effort": "medium"}
    assert call["fallbacks"] == "default" and call["betas"] == ["server-side-fallback-2026-07-01"]
    assert (ex.prompt_tokens_num, ex.completion_tokens_num) == (1000, 200)
    assert ex.current_cost == 1000 * 4.0 + 200 * 20.0


def test_refusal_raises():
    ex, _ = _extractor(_response(stop_reason="refusal"))
    with pytest.raises(RuntimeError, match="refused"):
        ex._anthropic_completion([{"role": "user", "content": "u"}])


def test_pt_aneel_config_uses_claude(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    config = load_config("configs/pt_aneel.yaml")
    assert config.llm.provider == "claude_cli" and config.llm.model.startswith("claude-")
    kwargs = llm_client_kwargs(config)  # no key needed: the Claude CLI login is used
    assert kwargs["api_key"] is None and kwargs["provider"] == "claude_cli"


def test_openai_still_requires_key(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    with pytest.raises(RuntimeError):
        llm_client_kwargs(load_config("configs/pt.yaml"))


def test_real_client_construction():
    pytest.importorskip("anthropic")
    ex = LLMTripletExtractor(api_key="test", model="claude-haiku-5-5", provider="anthropic", language="pt")
    assert ex.input_price == 0.10
