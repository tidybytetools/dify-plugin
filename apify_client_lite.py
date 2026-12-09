"""Small, safe wrapper around one Apify endpoint: run-sync-get-dataset-items.

Rules: only our allowlisted Actors, only the user's own token, a hard cost cap
(maxTotalChargeUsd) on every run, bounded timeouts, one retry on 429/5xx,
and error messages that never echo the token.
"""
from __future__ import annotations

import time
from typing import Any

import requests

APIFY_API = "https://api.apify.com/v2"
ACTORS = {
    "email-verifier": "tidybytetools~email-verifier",
    "pdf-table-pull": "tidybytetools~pdf-table-pull",
    "doc-to-markdown": "tidybytetools~doc-to-markdown",
    "markdown-rag-chunker": "tidybytetools~markdown-rag-chunker",
    "json-repair": "tidybytetools~json-repair",
}
RUN_TIMEOUT_SECS = 120
MAX_TEXT = 200_000
MAX_URLS = 20


class ToolInputError(ValueError):
    """Bad input from the user or the model. Safe to show."""


def clamp_cost(value: Any, default: float = 0.5) -> float:
    try:
        v = float(value)
    except (TypeError, ValueError):
        return default
    return max(0.01, min(v, 5.0))


def clean_text(value: Any, field: str, required: bool = True) -> str:
    text = "" if value is None else str(value)
    if required and not text.strip():
        raise ToolInputError(f"{field} is empty.")
    if len(text) > MAX_TEXT:
        raise ToolInputError(f"{field} is too long ({len(text)} characters, max {MAX_TEXT}).")
    return text


def clean_urls(value: Any, field: str) -> list[str]:
    raw = value if isinstance(value, list) else str(value or "").replace(",", "\n").splitlines()
    urls = [u.strip() for u in raw if str(u).strip()]
    if not urls:
        raise ToolInputError(f"{field}: give at least one https:// link.")
    if len(urls) > MAX_URLS:
        raise ToolInputError(f"{field}: at most {MAX_URLS} links per call.")
    for u in urls:
        if not u.lower().startswith(("https://", "http://")):
            raise ToolInputError(f"{field}: '{u[:80]}' is not an http(s) link.")
    return urls


def run_actor(token: str, actor: str, actor_input: dict, max_cost_usd: float,
              session: requests.Session | None = None, max_items: int = 200) -> list[dict]:
    if not token or not str(token).strip():
        raise ToolInputError("Add your own Apify API token in the plugin credentials.")
    if actor not in ACTORS:
        raise ToolInputError("Unknown tool.")
    s = session or requests
    url = f"{APIFY_API}/acts/{ACTORS[actor]}/run-sync-get-dataset-items"
    params = {"timeout": RUN_TIMEOUT_SECS, "maxTotalChargeUsd": f"{max_cost_usd:.2f}",
              "limit": max_items, "clean": "true", "format": "json"}
    headers = {"Authorization": f"Bearer {str(token).strip()}", "Content-Type": "application/json",
               "Accept": "application/json", "User-Agent": "tidybytetools-dify-plugin/0.0.1"}
    last = None
    for attempt in range(2):
        try:
            r = s.post(url, params=params, json=actor_input, headers=headers, timeout=RUN_TIMEOUT_SECS + 30)
        except requests.RequestException as exc:
            last = f"Could not reach Apify ({type(exc).__name__})."
            time.sleep(2)
            continue
        if r.status_code in (401, 403):
            raise ToolInputError("Apify rejected the token. Check the token in the plugin credentials.")
        if r.status_code == 402:
            raise ToolInputError("Your Apify account is out of credit or the cost cap was hit.")
        if r.status_code == 408:
            raise ToolInputError(f"The run took longer than {RUN_TIMEOUT_SECS}s. Try a smaller input.")
        if r.status_code == 429 or r.status_code >= 500:
            last = f"Apify is busy (HTTP {r.status_code}). Try again in a minute."
            time.sleep(3)
            continue
        if not r.ok:
            raise ToolInputError(f"Apify returned HTTP {r.status_code}.")
        try:
            data = r.json()
        except ValueError:
            raise ToolInputError("Apify returned a response that is not JSON.")
        if not isinstance(data, list):
            raise ToolInputError("Apify returned an unexpected response.")
        return data[:max_items]
    raise ToolInputError(last or "Apify call failed.")
