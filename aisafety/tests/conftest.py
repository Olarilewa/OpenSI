"""Offline-safe test setup: Inspect estimates tokens with tiktoken, which downloads its
vocabulary on first use. CI/sandboxes without that network access get a stub encoder.
This affects only token *estimates*, never scoring."""
import pytest

class _StubEnc:
    def encode(self, text, **kw): return text.split()

@pytest.fixture(autouse=True)
def _offline_tiktoken(monkeypatch):
    import tiktoken
    monkeypatch.setattr(tiktoken, "get_encoding", lambda name: _StubEnc())
    monkeypatch.setattr(tiktoken, "encoding_for_model", lambda name: _StubEnc())
