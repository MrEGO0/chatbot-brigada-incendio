# Backend — Chatbot da Brigada de Incêndio

API Flask que consulta Groq ou Gemini por meio do SDK oficial `openai` e de endpoints compatíveis com OpenAI.

## Requisitos

- Python 3.10 ou superior
- `uv` instalado
- Uma chave de API da Groq ou do Gemini

## Executar localmente com uv

No terminal, entre na pasta `backend`:

```bash
cd backend
uv sync
```

Crie seu arquivo de ambiente:

**Windows PowerShell**
```powershell
Copy-Item .env.example .env
```

**Linux/macOS**
```bash
cp .env.example .env
```

Edite `.env` e configure `AI_PROVIDER` e a chave correspondente. O backend carrega esse arquivo automaticamente com `python-dotenv` durante a execução local. No Render, configure as variáveis diretamente no painel.

Exemplo no PowerShell:
```powershell
$env:AI_PROVIDER="groq"
$env:GROQ_API_KEY="SUA_CHAVE"
$env:CORS_ORIGINS="http://localhost:5500,http://127.0.0.1:5500"
uv run python app.py
```

Exemplo no Linux/macOS:
```bash
export AI_PROVIDER=groq
export GROQ_API_KEY="SUA_CHAVE"
export CORS_ORIGINS="http://localhost:5500,http://127.0.0.1:5500"
uv run python app.py
```

A API ficará em `http://localhost:5000`.

## Testar

Saúde:
```bash
curl http://localhost:5000/api/health
```

Conversa:
```bash
curl -X POST http://localhost:5000/api/chat \
  -H "Content-Type: application/json" \
  -d '{"message":"Qual é a função da brigada de incêndio?"}'
```

## Selecionar Gemini

Configure:
```bash
AI_PROVIDER=gemini
GEMINI_API_KEY=SUA_CHAVE
AI_MODEL=gemini-2.5-flash
```

## Variáveis de ambiente

| Variável | Obrigatória | Finalidade |
|---|---:|---|
| `AI_PROVIDER` | Sim | `groq` ou `gemini` |
| `GROQ_API_KEY` | Se Groq | Chave da Groq |
| `GEMINI_API_KEY` | Se Gemini | Chave do Google AI Studio |
| `AI_MODEL` | Não | Sobrescreve o modelo padrão |
| `AI_MAX_TOKENS` | Não | Limite de saída; padrão 1200 |
| `CORS_ORIGINS` | Produção | Origens permitidas separadas por vírgula |
| `PORT` | Não | Porta local; Render fornece automaticamente |
| `LOG_LEVEL` | Não | Nível de log; padrão INFO |

## Deploy no Render

1. Envie o repositório ao GitHub.
2. No Render, crie um **New Web Service** conectado ao repositório.
3. O arquivo `render.yaml` configura `rootDir: backend`, build e inicialização.
4. Cadastre no painel do Render as variáveis `GROQ_API_KEY` ou `GEMINI_API_KEY`, `AI_PROVIDER` e `CORS_ORIGINS`.
5. Em `CORS_ORIGINS`, informe a origem exata do GitHub Pages, por exemplo `https://seu-usuario.github.io`. Não inclua caminho de repositório.
6. Após o deploy, teste `https://SEU-SERVICO.onrender.com/api/health`.
7. Copie a URL do serviço para `API_URL` no `frontend/script.js`.

O Render injeta a variável `PORT`; o Gunicorn já faz bind em `0.0.0.0:$PORT`.

## Observações de segurança

- Nunca publique `.env`, chaves ou segredos no GitHub.
- Não coloque chaves de IA no frontend.
- Restrinja CORS à origem real do frontend.
- CORS não é autenticação. Para uso corporativo, considere autenticação, controle de acesso, limitação de requisições, monitoramento e política de retenção de dados.
- O prompt ajuda a delimitar o comportamento, mas nenhum prompt garante bloqueio perfeito contra prompt injection. Faça testes e mantenha revisão humana.
- Antes de usar operacionalmente, valide procedimentos com o responsável técnico e com o plano de emergência oficial da empresa.
