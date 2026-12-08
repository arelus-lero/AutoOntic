"""Build LLMTripletExtractor kwargs from a pipeline config (no heavy imports)."""

import logging
import os

logger = logging.getLogger(__name__)


def llm_client_kwargs(config) -> dict:
    """LLMTripletExtractor kwargs from config.llm and the environment.

    The key env var is required for OpenAI-compatible providers; for
    ``provider: anthropic`` it is optional (the SDK falls back to the
    credentials of ``ant auth login``)."""
    llm = config.llm
    api_key = os.environ.get(llm.api_key_env) if llm.api_key_env else None
    provider = getattr(llm, "provider", "openai")
    if not api_key and provider not in ("anthropic", "claude_cli"):
        raise RuntimeError(f"Environment variable {llm.api_key_env!r} (config.llm.api_key_env) is not set")
    proxy = os.environ.get(llm.proxy_key_env) if llm.proxy_key_env else None
    if llm.proxy_key_env and not proxy:
        logger.warning("config.llm.proxy_key_env=%r is set but that environment variable is empty -- "
                       "proceeding without a proxy", llm.proxy_key_env)
    return {"api_key": api_key, "model": llm.model, "base_url": llm.base_url, "proxy": proxy,
            "language": config.language, "provider": provider, "effort": getattr(llm, "effort", None),
            "cli_path": getattr(llm, "cli_path", None),
            "cli_timeout": getattr(llm, "cli_timeout", None),
            "usage_limit_probe_seconds": getattr(llm, "usage_limit_probe_seconds", None),
            "usage_limit_max_wait_hours": getattr(llm, "usage_limit_max_wait_hours", None)}
