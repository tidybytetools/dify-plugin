from __future__ import annotations

import json
from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from apify_client_lite import ToolInputError, clamp_cost, clean_text, clean_urls, run_actor  # noqa: F401

ACTOR = "email-verifier"


def build_input(p: dict[str, Any]) -> dict[str, Any]:
    emails = clean_text(p.get("emails"), "emails")
    lines = [e.strip() for e in emails.replace(",", "\n").splitlines() if e.strip()]
    if len(lines) > 1000:
        raise ToolInputError("At most 1000 emails per call.")
    return {"emailsText": "\n".join(lines), "checkDns": True}


class VerifyEmailsTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        token = (self.runtime.credentials or {}).get("apify_api_token")
        try:
            items = run_actor(token, ACTOR, build_input(tool_parameters), clamp_cost(tool_parameters.get("max_cost_usd")))
        except ToolInputError as exc:
            yield self.create_text_message(f"Error: {exc}")
            return
        yield self.create_json_message({"count": len(items), "items": items})
        yield self.create_text_message(json.dumps(items, ensure_ascii=False)[:20000])
