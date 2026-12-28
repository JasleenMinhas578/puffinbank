"""The model gateway. Every call to a language model goes through here.

It does three jobs:
1. Tries the primary provider with a timeout, then falls back once to the second.
2. Speaks one request format. Gemini and Groq both accept the OpenAI-style
   "chat completions" format, so only the address, key and model name differ.
3. Records every call in llm_calls: provider, model, tokens, latency, estimated cost.
"""
import time
from dataclasses import dataclass

import httpx
import psycopg

from app.config import get_settings
from app.errors import AppError, TooManyRequests

TIMEOUT_SECONDS = 15


class ModelUnavailable(AppError):
    status_code = 503
    code = "model_unavailable"


@dataclass(frozen=True)
class Provider:
    name: str
    base_url: str
    model: str
    # US dollars per million tokens. Approximate list prices, used only to
    # estimate cost; both providers are used on their free tiers here.
    input_price: float
    output_price: float

    def key(self) -> str:
        settings = get_settings()
        return {"gemini": settings.gemini_api_key, "groq": settings.groq_api_key}[self.name]


# Order matters: the first is the primary, the second is the fallback.
PROVIDERS = [
    Provider("gemini", "https://generativelanguage.googleapis.com/v1beta/openai", "gemini-3.5-flash-lite", 0.10, 0.40),
    Provider("groq", "https://api.groq.com/openai/v1", "openai/gpt-oss-120b", 0.15, 0.60),
]

EMBEDDING_MODEL = "gemini-embedding-001"
EMBEDDING_DIMENSIONS = 768


def _portable(messages: list[dict]) -> list[dict]:
    """Keep only the standard fields, so a conversation started on one provider can continue on the other."""
    clean = []
    for message in messages:
        item = {"role": message["role"], "content": message.get("content") or ""}
        if message.get("tool_calls"):
            item["tool_calls"] = [
                {"id": call["id"], "type": "function",
                 "function": {"name": call["function"]["name"], "arguments": call["function"]["arguments"]}}
                for call in message["tool_calls"]
            ]
        if message.get("tool_call_id"):
            item["tool_call_id"] = message["tool_call_id"]
        clean.append(item)
    return clean


# Free model quotas are small and shared by every visitor, so each user gets a budget.
# Counted from the llm_calls log, which already records every call.
CALLS_PER_MINUTE, CALLS_PER_HOUR = 20, 150


def check_budget(conn, user_id) -> None:
    used = conn.execute(
        "SELECT count(*) FILTER (WHERE created_at > now() - interval '1 minute') AS minute, count(*) AS hour "
        "FROM llm_calls WHERE user_id = %s AND created_at > now() - interval '1 hour'", (user_id,),
    ).fetchone()
    if used["minute"] >= CALLS_PER_MINUTE or used["hour"] >= CALLS_PER_HOUR:
        raise TooManyRequests("You have asked a lot in a short time. Wait a minute and try again.")


def chat(
    conn: psycopg.Connection,
    user_id,
    messages: list[dict],
    tools: list[dict] | None = None,
    json_reply: bool = False,
    max_tokens: int = 900,
) -> dict:
    """Send a conversation to a model. Returns the assistant's message as a dict."""
    for provider in PROVIDERS:
        key = provider.key()
        if not key:
            continue
        # A message produced by this provider is sent back untouched (it may carry
        # provider-specific fields); otherwise only the portable fields are sent.
        outgoing = [m if m.get("_provider") == provider.name else p for m, p in zip(messages, _portable(messages))]
        outgoing = [{k: v for k, v in m.items() if k != "_provider"} for m in outgoing]
        body: dict = {"model": provider.model, "messages": outgoing, "max_tokens": max_tokens}
        if tools:
            body["tools"] = tools
        if json_reply:
            body["response_format"] = {"type": "json_object"}

        started = time.monotonic()
        try:
            response = httpx.post(
                f"{provider.base_url}/chat/completions",
                headers={"Authorization": f"Bearer {key}"},
                json=body,
                timeout=TIMEOUT_SECONDS,
            )
            if response.status_code == 400 and json_reply:
                # Some models fail strict JSON mode on a refusal. Ask once more without it;
                # the caller parses the reply itself and treats anything unparsable as "no answer".
                body.pop("response_format")
                response = httpx.post(
                    f"{provider.base_url}/chat/completions",
                    headers={"Authorization": f"Bearer {key}"}, json=body, timeout=TIMEOUT_SECONDS,
                )
            response.raise_for_status()
            data = response.json()
            message = data["choices"][0]["message"]
        except (httpx.HTTPError, KeyError, IndexError, ValueError) as error:
            reason = f"HTTP {error.response.status_code}" if isinstance(error, httpx.HTTPStatusError) else type(error).__name__
            # Log the failure (status code or error type only, never the text, which could hold a key).
            conn.execute(
                "INSERT INTO llm_calls (user_id, provider, model, latency_ms, ok, error) VALUES (%s, %s, %s, %s, false, %s)",
                (user_id, provider.name, provider.model, int((time.monotonic() - started) * 1000), reason),
            )
            continue  # the one automatic fallback

        latency_ms = int((time.monotonic() - started) * 1000)
        usage = data.get("usage") or {}
        tokens_in = int(usage.get("prompt_tokens") or 0)
        tokens_out = int(usage.get("completion_tokens") or 0)
        cost = (tokens_in * provider.input_price + tokens_out * provider.output_price) / 1_000_000
        conn.execute(
            "INSERT INTO llm_calls (user_id, provider, model, input_tokens, output_tokens, cost_usd, latency_ms) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s)",
            (user_id, provider.name, provider.model, tokens_in, tokens_out, cost, latency_ms),
        )
        message["_provider"] = provider.name
        return message

    raise ModelUnavailable("The assistant is unavailable right now. Nothing was changed. Try again in a minute.")


def embed(texts: list[str], for_query: bool) -> list[list[float]]:
    """Turn texts into vectors with the embeddings API. No local model needed."""
    key = get_settings().gemini_api_key
    try:
        response = httpx.post(
            f"https://generativelanguage.googleapis.com/v1beta/models/{EMBEDDING_MODEL}:batchEmbedContents",
            headers={"x-goog-api-key": key},
            json={"requests": [
                {
                    "model": f"models/{EMBEDDING_MODEL}",
                    "content": {"parts": [{"text": text}]},
                    "taskType": "RETRIEVAL_QUERY" if for_query else "RETRIEVAL_DOCUMENT",
                    "outputDimensionality": EMBEDDING_DIMENSIONS,
                }
                for text in texts
            ]},
            timeout=TIMEOUT_SECONDS,
        )
        response.raise_for_status()
        return [item["values"] for item in response.json()["embeddings"]]
    except (httpx.HTTPError, KeyError, ValueError):
        raise ModelUnavailable("Policy search is unavailable right now. Try again in a minute.")
