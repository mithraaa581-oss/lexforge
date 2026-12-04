"""The single place that talks to Google Gemini."""
import os
import time

import truststore
from dotenv import load_dotenv
from pydantic import BaseModel

# Use the operating system's certificate store (fixes SSL errors on office networks).
truststore.inject_into_ssl()
from google import genai  # noqa: E402  (must come after truststore)
from google.genai import types  # noqa: E402

load_dotenv()

MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
_client = None


def _get_client():
    """Create the Gemini client once and reuse it."""
    global _client
    if _client is None:
        key = os.getenv("GEMINI_API_KEY")
        if not key:
            raise RuntimeError("GEMINI_API_KEY is not set. Add it to the .env file.")
        _client = genai.Client(api_key=key)
    return _client


def ask_text(prompt: str) -> str:
    """Ask Gemini a plain question and return the text answer."""
    response = _get_client().models.generate_content(model=MODEL, contents=prompt)
    return response.text or ""


def ask_json(system: str, prompt: str, schema: type[BaseModel]) -> BaseModel:
    """Ask Gemini for JSON matching `schema` and return it as that Pydantic model.

    Tries up to 3 times, because network hiccups and malformed JSON do happen.
    """
    last_error = None
    for attempt in range(3):
        try:
            response = _get_client().models.generate_content(
                model=MODEL,
                contents=prompt,
                config=types.GenerateContentConfig(
                    system_instruction=system,
                    response_mime_type="application/json",
                    response_schema=schema,
                    temperature=0.1,
                ),
            )
            return schema.model_validate_json(response.text)
        except Exception as error:  # retry a few times, then give up
            last_error = error
            time.sleep(1 + attempt)
    raise RuntimeError(f"Gemini request failed after 3 attempts: {last_error}")
