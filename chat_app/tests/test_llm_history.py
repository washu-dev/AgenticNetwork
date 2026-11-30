"""How the planner's LLM client records the assistant's turn in its history."""

from __future__ import annotations

from openai.types.chat import ChatCompletionMessage

from chat_app.planner.llm_client import _message_to_dict


def _message(tool_calls):
    return ChatCompletionMessage.model_validate({"role": "assistant", "content": None, "tool_calls": tool_calls})


def test_gemini_thought_signature_is_sent_back():
    # Gemini 3 on Vertex's OpenAI-compatible API refuses the next request with
    # "Function call is missing a thought_signature" unless this comes back.
    msg = _message([{
        "id": "call_1", "type": "function",
        "function": {"name": "list_agents", "arguments": "{}"},
        "extra_content": {"google": {"thought_signature": "sig-abc"}},
    }])
    out = _message_to_dict(msg)
    assert out["tool_calls"][0]["extra_content"] == {"google": {"thought_signature": "sig-abc"}}
    assert out["tool_calls"][0]["function"] == {"name": "list_agents", "arguments": "{}"}


def test_calls_without_extra_content_are_unchanged():
    out = _message_to_dict(_message([{
        "id": "call_1", "type": "function", "function": {"name": "list_agents", "arguments": "{}"},
    }]))
    assert out == {"role": "assistant", "tool_calls": [
        {"id": "call_1", "type": "function", "function": {"name": "list_agents", "arguments": "{}"}},
    ]}


def test_only_the_call_the_planner_runs_is_recorded():
    # The planner runs the first call and answers only it; an unanswered second call
    # would make the next request invalid.
    out = _message_to_dict(_message([
        {"id": "a", "type": "function", "function": {"name": "list_agents", "arguments": "{}"}},
        {"id": "b", "type": "function", "function": {"name": "describe_agent", "arguments": "{}"}},
    ]))
    assert [c["id"] for c in out["tool_calls"]] == ["a"]
