"""
Aplicação HTTP do Chatbot da Brigada de Incêndio.

Responsabilidades:
- Expor endpoints de saúde e conversa.
- Validar e limitar o conteúdo recebido.
- Nunca aceitar instruções system/developer vindas do navegador.
- Aplicar CORS somente às origens configuradas.
- Encaminhar a conversa ao provedor configurado em ai_provider.py.
"""

import os
import logging
from flask import Flask, jsonify, request
from dotenv import load_dotenv

# Carrega variáveis do arquivo .env em desenvolvimento local.
# No Render, as variáveis são configuradas diretamente no painel.
load_dotenv()
from flask_cors import CORS
from openai import APIError, AuthenticationError, RateLimitError
from ai_provider import AIConfigurationError, AIProviderError, get_ai_client, get_ai_model
from system_prompt import SYSTEM_PROMPT

# Configuração básica de logs. Não registre chaves nem o conteúdo integral das conversas.
logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"))
logger = logging.getLogger(__name__)

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 64 * 1024  # Limite de 64 KB por requisição.

# Origens permitidas separadas por vírgula.
# Exemplo: https://usuario.github.io,http://localhost:5500
origins_env = os.getenv("CORS_ORIGINS", "http://localhost:5500,http://127.0.0.1:5500")
allowed_origins = [origin.strip() for origin in origins_env.split(",") if origin.strip()]

CORS(
    app,
    resources={r"/api/*": {"origins": allowed_origins}},
    methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type"],
    supports_credentials=False,
)


def error_response(message: str, status_code: int):
    """Padroniza as respostas de erro da API."""
    return jsonify({"error": message}), status_code


def validate_history(payload):
    """
    Valida o histórico recebido e aceita somente mensagens user/assistant.
    Mensagens system/developer/tool são descartadas para impedir que o cliente
    substitua as regras do servidor. O prompt oficial é sempre inserido aqui.
    """
    history = payload.get("history", [])
    if not isinstance(history, list):
        raise ValueError("'history' deve ser uma lista.")

    cleaned = []
    # Mantém apenas as últimas 20 mensagens para limitar custo e contexto.
    for item in history[-20:]:
        if not isinstance(item, dict):
            continue
        role = item.get("role")
        content = item.get("content")
        if role not in ("user", "assistant") or not isinstance(content, str):
            continue
        content = content.strip()
        if content:
            cleaned.append({"role": role, "content": content[:6000]})

    # A mensagem atual pode ser enviada separadamente ou já estar no histórico.
    message = payload.get("message", "")
    if message is not None and not isinstance(message, str):
        raise ValueError("'message' deve ser texto.")

    message = (message or "").strip()
    if message:
        # Evita duplicar a última mensagem se o frontend mandar ambos.
        if not cleaned or cleaned[-1] != {"role": "user", "content": message[:6000]}:
            cleaned.append({"role": "user", "content": message[:6000]})

    if not cleaned or cleaned[-1]["role"] != "user":
        raise ValueError("Envie uma mensagem de usuário não vazia.")

    return cleaned[-20:]


@app.get("/api/health")
def health():
    """Endpoint simples para verificar se o serviço está ativo."""
    return jsonify({
        "status": "ok",
        "service": "chatbot-brigada-incendio",
        "provider": os.getenv("AI_PROVIDER", "groq").lower(),
    })


@app.post("/api/chat")
def chat():
    """Recebe a conversa e retorna a resposta do assistente."""
    if not request.is_json:
        return error_response("O corpo da requisição deve ser JSON.", 415)

    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return error_response("JSON inválido.", 400)

    try:
        history = validate_history(payload)
        client = get_ai_client()
        model = get_ai_model()

        # A primeira mensagem é sempre o system prompt controlado pelo servidor.
        messages = [{"role": "system", "content": SYSTEM_PROMPT}, *history]

        completion = client.chat.completions.create(
            model=model,
            messages=messages,
            temperature=0.2,
            max_tokens=int(os.getenv("AI_MAX_TOKENS", "1200")),
        )

        answer = completion.choices[0].message.content
        if not answer:
            logger.warning("O provedor retornou uma resposta vazia.")
            return error_response("Não foi possível gerar uma resposta. Tente novamente.", 502)

        return jsonify({"reply": answer})

    except ValueError as exc:
        return error_response(str(exc), 400)
    except AIConfigurationError as exc:
        logger.error("Configuração de IA inválida: %s", exc)
        return error_response(str(exc), 503)
    except AuthenticationError:
        logger.exception("Falha de autenticação no provedor de IA.")
        return error_response("A chave de API do provedor é inválida ou foi recusada.", 502)
    except RateLimitError:
        logger.exception("Limite do provedor de IA atingido.")
        return error_response("O serviço de IA está temporariamente sobrecarregado. Tente novamente em instantes.", 429)
    except (AIProviderError, APIError):
        logger.exception("Erro ao consultar o provedor de IA.")
        return error_response("Não foi possível consultar o serviço de IA no momento.", 502)
    except Exception:
        logger.exception("Erro inesperado no endpoint /api/chat.")
        return error_response("Ocorreu um erro interno. Tente novamente mais tarde.", 500)


@app.errorhandler(413)
def request_too_large(_error):
    """Retorna JSON quando o limite de tamanho da requisição é excedido."""
    return error_response("A requisição excede o limite permitido de 64 KB.", 413)


if __name__ == "__main__":
    # Apenas para desenvolvimento local. Em produção, use Gunicorn.
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "5000")), debug=False)
