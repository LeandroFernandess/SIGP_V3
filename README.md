# SIGP: Sistema Inteligente de Gestão Pessoal

Backend em Django 6.1 + DRF, frontend em React 19 + TypeScript + Tailwind 4 e
PostgreSQL 18. A especificação completa, sprint a sprint, está em [`PRD.md`](PRD.md).

**Estado:** Sprint 0 (fundação). Há o usuário com código SIGP, a infraestrutura
compartilhada e a tela `/entrar` provisória. O login chega na Sprint 2.

## Pré-requisitos

| Ferramenta | Versão | Verificação |
|---|---|---|
| Python | 3.15.x | `python3.15 --version` |
| Node.js e npm | Node 26, npm 11 ou 12 | `node --version && npm --version` |
| PostgreSQL | 18 (no Docker ou instalado) | `psql --version` |
| Docker com Compose | Engine ≥ 29, Compose v5 (modo A) | `docker compose version` |
| Git | recente | `git --version` |

## Preparação do ambiente

Se não houver Python 3.15 no sistema, o [`uv`](https://docs.astral.sh/uv/) instala só para o
seu usuário:

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
uv python install 3.15.3
uv venv --python 3.15.3 .venv
uv pip install --python .venv/bin/python -r requirements.txt -r requirements-dev.txt
```

Com um Python 3.15 já instalado:

```bash
python3.15 -m venv .venv
.venv/bin/pip install -r requirements.txt -r requirements-dev.txt
```

Depois, o frontend, o navegador dos testes e os hooks:

```bash
npm ci --prefix frontend
(cd frontend && npx playwright install chromium)
.venv/bin/pre-commit install
```

Dependências Python vão sempre para a `.venv`, e as JavaScript para `frontend/node_modules`.

## Variáveis de ambiente

```bash
cp .env.example .env && chmod 600 .env
```

Preencha os placeholders. Para gerar as chaves locais:

```bash
.venv/bin/python -c "import secrets; print(secrets.token_urlsafe(50))"                      # DJANGO_SECRET_KEY
.venv/bin/python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"  # VAULT_ENCRYPTION_KEYS
```

Credenciais externas (Google, Gmail, Hermes, GitHub) só são necessárias nas sprints que as
usam. Qualquer variável aceita a forma `NOME_FILE`, apontando para um arquivo (Docker secret),
que tem prioridade sobre `NOME`. O `.env` nunca é versionado.

## Como executar

Os dois modos usam PostgreSQL. Não há fallback para SQLite, porque o código SIGP vem de uma
sequence do PostgreSQL. No navegador, use sempre o Vite (`http://localhost:5173`), que repassa
`/api`, `/_allauth`, `/accounts`, o admin e `/health/` ao Django (mesma origem, como em produção).

### Modo A: tudo em Docker

```bash
docker compose up --build                                   # app :8000, db, frontend :5173
docker compose exec app python manage.py createsuperuser    # PRIMEIRO usuário = SIGP01
docker compose exec app python manage.py check_first_user
```

O banco do Compose é publicado em `127.0.0.1:5433`, para não disputar a porta 5432 com um
PostgreSQL do sistema. Todas as portas ficam só em `127.0.0.1`.

### Modo B: Django e Vite no host

Banco: um PostgreSQL 18 já instalado (porta 5432) ou o do Compose (`docker compose up -d db`,
porta **5433**). Ajuste `DATABASE_URL` no `.env` conforme o caso. O usuário do banco precisa de
`CREATEDB`, porque os testes criam `test_<banco>`.

```bash
source .venv/bin/activate
python manage.py migrate
python manage.py createsuperuser          # PRIMEIRO usuário = SIGP01
python manage.py check_first_user
python manage.py runserver 127.0.0.1:8000 # terminal 1
npm run dev --prefix frontend             # terminal 2: http://localhost:5173
```

## Superusuário `SIGP01`

O `createsuperuser` precisa ser a **primeira criação de usuário** em cada banco novo (dev e
produção), antes de qualquer cadastro. Ele pede e-mail, nome e senha; o código vem da sequence
e não é digitado. `check_first_user` confirma que o `SIGP01` existe e é superusuário.

Sem terminal interativo:

```bash
DJANGO_SUPERUSER_PASSWORD='...' python manage.py createsuperuser --noinput \
  --email voce@exemplo.com --full-name "Seu Nome"
```

Sem `DJANGO_SUPERUSER_PASSWORD`, a conta fica sem senha. Defina depois com
`python manage.py changepassword SIGP01`.

## Testes

```bash
python manage.py test                                  # backend
coverage run manage.py test && coverage report         # com cobertura (mínimo 80%)
npm run test --prefix frontend                         # Vitest
npm run test:coverage --prefix frontend
npm run test:e2e --prefix frontend                     # Playwright + axe em 375, 768 e 1280 px
```

O E2E sobe o Django e o Vite em `127.0.0.1:8000` e `:5173` (as portas precisam estar livres).
Para testar uma stack já no ar, informe `E2E_BASE_URL=http://127.0.0.1:5173`.
Rode os testes do backend com `DEBUG=True` (o padrão do `.env` local).

## Qualidade

```bash
ruff check . && ruff format --check .
mypy
python manage.py makemigrations --check --dry-run
pip-audit -r requirements.txt -r requirements-dev.txt --ignore-vuln CVE-2026-137940
npm run lint --prefix frontend
npm run format:check --prefix frontend
npm run typecheck --prefix frontend
npm run build --prefix frontend
python scripts/check_svg_only.py                       # só SVG na interface (RNF13)
pre-commit run --all-files
```

A exceção do `pip-audit` é uma falha em `ImageMath` do Pillow, que o projeto não usa, ainda sem
versão corrigida.

**Contrato da API:** depois de mudar a API, gere de novo o esquema e os tipos e versione os dois.

```bash
python manage.py spectacular --file schema.yml --validate --fail-on-warn
npm run api:types --prefix frontend
```

## Comandos do projeto

| Comando | O que faz |
|---|---|
| `manage.py wait_for_db [--timeout 60]` | Espera o banco aceitar conexões |
| `manage.py migrate_with_lock` | `migrate` sob `pg_advisory_lock` (usado pelo `entrypoint.sh`) |
| `manage.py check_first_user` | Falha se o `SIGP01` não for superusuário |

## Estrutura

```text
core/      projeto Django (settings único, rotas)
base/      models base, isolamento por dono, erros da API, health, página da SPA
accounts/  usuário, código SIGP, createsuperuser
frontend/  SPA (Vite), cliente da API em src/lib/api
scripts/   checagens do projeto
```

Toda app de domínio usa `OwnedModel` e `OwnedViewSet` (`base/`), que filtram por dono.
Regras de negócio ficam em `services.py`.
