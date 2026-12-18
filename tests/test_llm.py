from langchain_core.language_models import GenericFakeChatModel
from langchain_core.messages import AIMessage

from tenk_assistant import llm


def test_asks_returns_model_text(monkeypatch):
    # build the fake model
    fake = GenericFakeChatModel(messages=iter([AIMessage(content="hello")]))

    # swaps get_model() with monkeypatch
    monkeypatch.setattr(llm, "get_model", lambda: fake)

    assert llm.ask("anything") == "hello"
