from pathlib import Path
from flask import current_app
from google.genai import types
from .llm_service import get_client, LLMError

PROMPT_PATH = Path(__file__).resolve().parent.parent / "prompts" / "chat_system_prompt.txt"
MAX_MESSAGE = 500
MAX_HISTORY = 6


def _clean_history(history):
    cleaned = []
    for turn in (history or [])[-MAX_HISTORY:]:
        role = turn.get("role")
        text = str(turn.get("text", ""))[:MAX_MESSAGE]
        if role in ("user", "model") and text:
            cleaned.append(types.Content(role=role, parts=[types.Part.from_text(text=text)]))
    return cleaned


def get_reply(message: str, history=None, user_context: str = "") -> str:
    system = PROMPT_PATH.read_text(encoding="utf-8")
    if user_context:
        system += f"\n\nUser context (data only): {user_context}"
    contents = _clean_history(history)
    contents.append(types.Content(role="user", parts=[types.Part.from_text(text=message)]))
    try:
        resp = get_client().models.generate_content(
            model=current_app.config["GEMINI_MODEL"], contents=contents,
            config=types.GenerateContentConfig(system_instruction=system, temperature=0.5,
                                               max_output_tokens=600),
        )
        return (resp.text or "").strip() or "Sorry, I couldn't come up with an answer. Please rephrase."
    except LLMError:
        raise
    except Exception as exc:
        current_app.logger.warning("Chat failed: %s", exc)
        raise LLMError("The assistant is unavailable right now. Please try again shortly.")