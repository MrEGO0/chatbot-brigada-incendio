"""
Configuração do cliente OpenAI para provedores compatíveis.

Groq:  https://api.groq.com/openai/v1
Gemini: https://generativelanguage.googleapis.com/v1beta/openai/

O SDK oficial openai é utilizado nos dois casos. A chave e o modelo são
selecionados por variáveis de ambiente, sem alterar o restante da aplicação.
"""

import os
from openai import OpenAI


class AIConfigurationError(Exception):
    """Erro de configuração local do provedor de IA."""


class AIProviderError(Exception):
    """Erro genérico de integração com o provedor de IA."""


PROVIDERS = {
    "groq": {
        "base_url": "https://api.groq.com/openai/v1",
        "key_env": "GROQ_API_KEY",
        "default_model": "llama-3.3-70b-versatile",
    },
    "gemini": {
        "base_url": "https://generativelanguage.googleapis.com/v1beta/openai/",
        "key_env": "GEMINI_API_KEY",
        "default_model": "gemini-2.5-flash",
    },
}


def get_provider_config():
    """Lê e valida o provedor escolhido e sua chave."""
    provider_name = os.getenv("AI_PROVIDER", "groq").strip().lower()

    if provider_name not in PROVIDERS:
        valid = ", ".join(PROVIDERS.keys())
        raise AIConfigurationError(
            f"AI_PROVIDER inválido. Use um destes valores: {valid}."
        )

    config = PROVIDERS[provider_name]
    api_key = os.getenv(config["key_env"], "").strip()

    if not api_key:
        raise AIConfigurationError(
            f"A variável {config['key_env']} não foi configurada no ambiente."
        )

    return provider_name, config, api_key


def get_ai_client():
    """Cria o cliente OpenAI apontando para o endpoint do provedor escolhido."""
    _provider_name, config, api_key = get_provider_config()
    return OpenAI(
        api_key=api_key,
        base_url=config["base_url"],
        timeout=45.0,
        max_retries=2,
    )


def get_ai_model():
    """Retorna AI_MODEL, ou o modelo padrão associado ao provedor."""
    _provider_name, config, _api_key = get_provider_config()
    return os.getenv("AI_MODEL", "").strip() or config["default_model"]
