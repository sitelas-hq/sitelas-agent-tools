from typing import Any

from dify_plugin import ToolProvider
from dify_plugin.errors.tool import ToolProviderCredentialValidationError

from tools.common import client_for
from tools.sitelas_client import SitelasError


class SitelasProvider(ToolProvider):
    def _validate_credentials(self, credentials: dict[str, Any]) -> None:
        """The key is checked by reading whose it is: free, and it names a wrong key."""
        if not str(credentials.get("sitelas_api_key") or "").strip():
            raise ToolProviderCredentialValidationError(
                "Your Sitelas API key is missing: create one at sitelas.com, Dashboard, Account, API keys."
            )
        try:
            client_for(credentials).me()
        except SitelasError as err:
            raise ToolProviderCredentialValidationError(err.message) from err
