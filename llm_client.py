"""
Shared LLM client — routes all calls through the OpenRouter API.

Carried forward from Module 1. You do not need to modify this file.
"""

import os
from openai import OpenAI


def get_llm_client() -> OpenAI:
    """
    Return an OpenAI client pre-configured to route through OpenRouter.

    OPENROUTER_API_KEY is injected automatically in GitHub Codespaces via
    the org-level secret. When running locally, add it to a .env file
    and call load_dotenv() before importing this module.
    """
    openrouter_api_key = os.environ.get("OPENROUTER_API_KEY")
    if not openrouter_api_key:
        raise EnvironmentError(
            "OPENROUTER_API_KEY is not set. "
            "In Codespaces it is injected automatically. "
            "Locally, add it to a .env file."
        )
    return OpenAI(
        api_key=openrouter_api_key,
        base_url=os.environ.get("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1"),
        default_headers={    )


# The Coder agent produces structured output at scale — use the
# cost-efficient model. Complex reasoning stays with gpt-4o in Lab 2.3.
MODEL_CODER = "openai/gpt-6-luna"
