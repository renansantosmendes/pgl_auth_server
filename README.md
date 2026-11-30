# pgl_auth_server

![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white) ![FastAPI](https://img.shields.io/badge/FastAPI-0.115.0-009688?logo=fastapi&logoColor=white) ![Pydantic](https://img.shields.io/badge/Pydantic-2.9.2-E92063?logo=pydantic&logoColor=white) ![PostgreSQL](https://img.shields.io/badge/PostgreSQL-psycopg2-4169E1?logo=postgresql&logoColor=white) ![Resend](https://img.shields.io/badge/Resend-2.56.2-000000) ![pytest](https://img.shields.io/badge/pytest-8.3.3-0A9EDC?logo=pytest&logoColor=white) ![Vercel](https://img.shields.io/badge/Vercel-deploy-000000?logo=vercel&logoColor=white)

API serverless (FastAPI) hospedada no Vercel. Autentica alunos por matrícula e senha,
emite um token JWT de 4 horas para o proxy dos modelos de IA, e oferece:

- cadastro com matrícula numérica, e-mail institucional e senha forte;
- troca de senha pelo aluno, autenticado com a senha atual;
- redefinição de senha por código enviado ao e-mail institucional;
- bloqueio temporário após tentativas incorretas;
- revogação de sessões (logout e troca de senha);
- painel de professor: listar alunos, bloquear/desbloquear contas e enviar convites.

O pacote que os alunos instalam (`pgl-auth`) fica no repositório `pgl_auth`.

## Rotas

As rotas protegidas usam `Authorization: Bearer <token>`. No Swagger em `/docs`, clique em **Authorize** e informe só o token, sem a palavra `Bearer`.

| Método e caminho | Quem usa | Descrição |
| --- | --- | --- |
| `POST /api/login` | aluno, professor | Valida matrícula e senha e devolve o token. |
| `POST /api/logout` | aluno | Revoga todos os tokens do aluno. |
| `POST /api/password/change` | aluno (token) | Troca a senha informando a senha atual. Devolve um token novo. |
| `POST /api/password/forgot` | aluno | Envia um código de 6 dígitos ao e-mail institucional. Sempre responde `202`. |
| `POST /api/password/reset` | aluno | Define a nova senha com o código recebido. |
| `POST /api/reset-password` | professor (token) | Define ou redefine a senha de um aluno. |
| `GET /api/professor/students` | professor (token) | Lista a turma com o estado de cada conta. |
| `POST /api/professor/students/{matricula}/status` | professor (token) | Bloqueia ou desbloqueia a conta de um aluno. |
| `POST /api/professor/invitations` | professor (token) | Envia código de criação de senha a alunos sem senha. |
| `GET /api/token/verify` | outros serviços (token) | Confirma um token e devolve `registration_number` e `role` (`student` ou `professor`). Usado pelo `a2a_server` para autorizar chamadas. |
| `POST /api/register` | aluno | Inicia o cadastro. Envia um link de confirmação válido por 10 minutos e responde 202. A conta só é criada depois de confirmar. |
| `POST /api/register/confirm` | aluno (link) | Cria a conta a partir do token do link. Cada link vale uma vez. |
| `GET /api/professor/students/{matricula}` | professor (token) | Todas as colunas do aluno, sem o hash da senha. |
| `DELETE /api/professor/students/{matricula}` | professor (token) | Remove a conta de acesso. O cadastro na disciplina é mantido. |

## Regras

- **Matrícula:** só dígitos, entre 5 e 20.
- **E-mail:** o cadastro só aceita o e-mail que está no roster da disciplina
  (`pgl_proxy.students.login_id`), sem diferenciar maiúsculas.
- **Senha nova:** no mínimo 10 caracteres, no máximo 72 bytes, com maiúscula, minúscula,
  número e símbolo. Não pode conter a matrícula nem estar numa lista de senhas comuns.
  Senhas criadas antes dessas regras continuam válidas no login.
- **Código de redefinição:** 6 dígitos, válido por 15 minutos, 5 tentativas erradas e
  então descartado. Novo envio só depois de 60 segundos. O código é guardado apenas como
  HMAC-SHA256 com o `JWT_SECRET_KEY`.
- **Bloqueio:** 5 falhas seguidas de login ou de troca de senha bloqueiam a conta por 15
  minutos (`429`).
- **Sessões:** cada token traz uma versão (`ver`). Logout, troca e redefinição de senha
  incrementam a versão, e tokens antigos passam a ser rejeitados.

## Fluxo de cadastro

O cadastro só cria a conta depois que o aluno abre o link recebido por e-mail. O link vale
10 minutos e só pode ser usado uma vez.

```mermaid
sequenceDiagram
    autonumber
    participant A as Aluno (pgl_auth)
    participant S as pgl_auth_server
    participant DB as Postgres (Neon)
    participant M as Resend
    participant F as Frontend (confirmar.html)
    A->>S: POST /api/register {matricula, email, senha, senha_confirmacao}
    S->>DB: confere matrícula ativa no roster e o login_id com o e-mail
    S->>DB: grava a pendência com o hash da senha e o hash do token (10 min)
    S->>M: envia o link <FRONTEND_BASE_URL>/confirmar?token=...
    S-->>A: 202 (a conta ainda não existe)
    A->>F: abre o link dentro do prazo
    F->>S: POST /api/register/confirm {token}
    S->>DB: confere o hash e a validade, e apaga a pendência
    S->>DB: cria a conta com o hash guardado
    S-->>F: 201 {registration_number}
```

## Fluxo de redefinição de senha

```mermaid
sequenceDiagram
    autonumber
    participant A as Aluno (pgl_auth)
    participant S as pgl_auth_server
    participant DB as Postgres (Neon)
    participant M as Resend
    A->>S: POST /api/password/forgot {matricula}
    S->>DB: confere matrícula ativa e login_id com e-mail
    S->>DB: grava HMAC do código (expira em 15 min)
    S->>M: envia código para o e-mail institucional
    S-->>A: 202 (mesma resposta existia ou não a matrícula)
    A->>S: POST /api/password/reset {matricula, codigo, nova_senha}
    S->>S: valida a força da senha
    S->>DB: confere HMAC, tentativas e validade
    S->>DB: troca o hash e incrementa token_version
    S-->>A: 200
```

## Estrutura

- `api/application.py` — entrypoint da Vercel (`[tool.vercel] entrypoint`).
- `core/app.py` — monta a `FastAPI` com os três routers e o CORS.
- `core/routers/auth.py` — login, cadastro, logout e troca de senha.
- `core/routers/password.py` — esqueci a senha e redefinição por código.
- `core/routers/professor.py` — redefinição pelo professor, turma e convites.
- `core/validation.py` — regras de matrícula, e-mail e senha.
- `core/security.py` — bcrypt, geração e verificação de códigos.
- `core/repository.py` — todas as consultas SQL.
- `core/auth_tokens.py` — emissão e verificação de tokens de aluno e professor.
- `core/reset_flow.py` — emissão de código com intervalo de reenvio.
- `core/mailer.py` e `core/messages.py` — envio e texto dos e-mails.
- `db/migrations/002_account_security.sql` — tabelas e colunas de segurança.
- `db/migrations/003_registration_confirmation.sql` — tabela `pending_registrations`, usada pelo cadastro com confirmação por e-mail.

## Logs

O servidor escreve logs com o módulo `logging` do Python, com um logger por área. No Vercel,
eles aparecem em **Runtime Logs** do projeto.

| Logger | O que registra |
| --- | --- |
| `pgl_auth_server.auth` | cadastro recebido, confirmação, login, logout e troca de senha |
| `pgl_auth_server.password` | pedidos e conclusões de redefinição de senha |
| `pgl_auth_server.professor` | ações do professor sobre as contas dos alunos |
| `pgl_auth_server.students` | consultas e remoções de alunos |
| `pgl_auth_server.mailer` | envio de e-mails, com erro quando o Resend recusa o envio ou a chave não existe |

A matrícula aparece só com os dois últimos dígitos, e o e-mail com a primeira letra. Senhas,
tokens e hashes nunca são registrados.

Além dos logs, os eventos de segurança são gravados na tabela `pgl_auth.audit_log`, no Neon:
`login_success`, `login_failed`, `login_denied`, `logout`, `password_changed`,
`password_change_failed`, `password_reset_requested`, `password_reset`,
`password_reset_failed` e `register_confirmed`. Essa tabela pode ser consultada com SQL.

`LOG_LEVEL` define o nível dos logs. O padrão é `INFO`.

## Variáveis de ambiente

| Variável | Obrigatória | Descrição |
| --- | --- | --- |
| `NEON_DATABASE_URL` | sim | Conexão com o Postgres. |
| `JWT_SECRET_KEY` | sim | Segredo para assinar tokens e códigos. |
| `RESEND_API_KEY` | sim para e-mails | Chave da API do Resend. |
| `RESEND_FROM` | não | Remetente. Padrão: `noreply@synapseaisolutions.com`. O domínio precisa estar verificado no Resend. |
| `ALLOWED_FRONTEND_ORIGINS` | não | Origens liberadas para CORS, separadas por vírgula. |
| `FRONTEND_BASE_URL` | sim para o cadastro | Endereço do frontend. O link de confirmação aponta para `<FRONTEND_BASE_URL>/confirmar?token=...`. |
| `LOG_LEVEL` | não | Nível de log. Padrão: `INFO`. |

## Rodando localmente

```bash
uv sync
cp .env.example .env   # preencha as variáveis acima
uv run fastapi dev api/application.py
```

Testes:

```bash
uv run pytest -q
```

Os testes não acessam o banco nem enviam e-mails: usam um fake de banco e um
substituto do envio.

## Migração do banco

Antes de publicar esta versão, rode uma vez no Neon:

```bash
psql "$NEON_DATABASE_URL" -f db/migrations/002_account_security.sql
```

O script é idempotente. Ele adiciona `token_version` em `pgl_auth.students` e cria
`pgl_auth.login_attempts`, `pgl_auth.password_reset_codes` e `pgl_auth.audit_log`.

## Deploy

1. Rode a migração acima.
2. Configure no projeto da Vercel as variáveis da tabela, incluindo `RESEND_API_KEY`.
3. Faça o deploy. Os endpoints ficam em `https://<projeto>.vercel.app/api/...`.
4. Só depois publique a nova versão do pacote `pgl-auth`, porque versões antigas do
   pacote enviam senhas que a nova validação rejeita.

## Architecture overview

```mermaid
flowchart LR
    client["pgl_auth (cliente)<br/>ou pgl-registry-front"] -->|HTTPS| api["FastAPI<br/>api/application.py"]
    api --> routers["routers<br/>auth, password, professor"]
    routers --> repo["repository.py"]
    repo --> neon[("Postgres (Neon)<br/>pgl_auth e pgl_proxy")]
    routers --> mailer["mailer.py"]
    mailer --> resend["Resend API"]
```
