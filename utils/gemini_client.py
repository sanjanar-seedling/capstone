import os
from typing import Optional


def _get_client():
    try:
        from groq import Groq
    except Exception:
        return None

    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        return None

    try:
        return Groq(api_key=api_key)
    except Exception:
        return None


def generate_text(prompt: str, model: Optional[str] = None, max_output_tokens: Optional[int] = None) -> Optional[str]:
    client = _get_client()
    if client is None:
        return None

    model_name = model or os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")

    try:
        response = client.chat.completions.create(
            model=model_name,
            messages=[
                {"role": "system", "content": "You are a precise assistant that returns only the requested output."},
                {"role": "user", "content": prompt},
            ],
            temperature=0,
            max_tokens=max_output_tokens,
        )
        choice = response.choices[0] if getattr(response, "choices", None) else None
        if choice is None:
            return None
        message = getattr(choice, "message", None)
        content = getattr(message, "content", None) if message is not None else None
        if isinstance(content, str):
            return content.strip()
        if content is not None:
            return str(content).strip()
        return None
    except Exception:
        return None