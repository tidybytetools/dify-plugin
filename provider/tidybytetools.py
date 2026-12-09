from __future__ import annotations

from typing import Any

import requests
from dify_plugin import ToolProvider
from dify_plugin.errors.tool import ToolProviderCredentialValidationError


class TidyByteToolsProvider(ToolProvider):
    def _validate_credentials(self, credentials: dict[str, Any]) -> None:
        token = str((credentials or {}).get("apify_api_token") or "").strip()
        if not token:
            raise ToolProviderCredentialValidationError("Add your own Apify API token.")
        try:
            r = requests.get("https://api.apify.com/v2/users/me",
                             headers={"Authorization": f"Bearer {token}"}, timeout=20)
        except requests.RequestException as exc:
            raise ToolProviderCredentialValidationError("Could not reach Apify to check the token.") from exc
        if r.status_code in (401, 403):
            raise ToolProviderCredentialValidationError("Apify rejected this token.")
        if not r.ok:
            raise ToolProviderCredentialValidationError(f"Apify returned HTTP {r.status_code} while checking the token.")
