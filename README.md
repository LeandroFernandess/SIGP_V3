# SIGP: Sistema Inteligente de Gestão Pessoal

Backend em Django 6.1 + DRF, frontend em React 19 + TypeScript + Tailwind 4 e
PostgreSQL 18. A especificação completa, sprint a sprint, está em [`PRD.md`](PRD.md).

**Estado:** Sprint 9B (Exames médicos e controles). Há cadastro, login pelo código SIGP ou pelo
Google, logout, recuperação, definição e troca de senha, vínculo do Google, a política de
privacidade, a escolha das seções, a sidebar que acompanha a escolha, o perfil com foto e tema, o
Início com um cartão por seção, as guias internas, a infraestrutura de arquivos privados e nove
seções ([Lista de tarefas, Compras, Renda mensal, Exames médicos e controles, Documentos, Links
úteis, Lista de desejos, Lembretes e Finanças](#seções-disponíveis), esta só para o `SIGP01`). As
telas das outras seções ainda são provisórias.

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

Variáveis da autenticação:

| Variável | Padrão | Para quê |
|---|---|---|
| `GOOGLE_OAUTH_CLIENT_ID` | vazio | OAuth Client do Google ([Login com Google](#login-com-google)) |
| `GOOGLE_OAUTH_CLIENT_SECRET` | vazio | Secret do mesmo client |
| `GOOGLE_OAUTH_SIMULATED` | `False` | **Só testes e E2E:** Google de mentira. Recusado com `DEBUG=False` |
| `FRONTEND_BASE_URL` | `http://localhost:5173` | Base dos links para a SPA (e-mail de redefinição e retornos do allauth) |
| `PRIVACY_POLICY_VERSION` | `2026-12` | Versão da política gravada no aceite |
| `EMAIL_FILE_PATH` | `./.mail` | Pasta do backend de e-mail em arquivo (só com `DEBUG=True`) |
| `NUM_PROXIES` | `0` | Proxies confiáveis na frente do Django, para achar o IP real no limite de tentativas. Atrás do Traefik, **precisa** ser ajustado, senão todos dividem o mesmo contador |
| `BUILD_VERSION` | `dev` | Versão informada por `session/`; a imagem a recebe como `--build-arg` |
| `TEST_DATABASE_NAME` | `test_<banco>` | Nome do banco de testes (o E2E usa `test_sigp_e2e`) |

Variáveis das Finanças ([detalhes](#finanças)):

| Variável | Padrão | Para quê |
|---|---|---|
| `PLUGGY_CLIENT_ID` | vazio | Client ID do "Acesso via API" do Pluggy Passport |
| `PLUGGY_CLIENT_SECRET` | vazio | Client Secret do Passport: aparece uma única vez e expira em 180 dias |
| `PLUGGY_ITEM_ID` | vazio | `itemId` da conexão do banco, em "Conexões na API" do Passport |
| `FINANCES_OWNER_CODE` | `SIGP01` | Código do único superusuário que vê a seção |
| `PLUGGY_SIMULATED` | `False` | **Só testes e E2E:** Pluggy de mentira com dados fictícios. Recusado com `DEBUG=False` |

Variáveis da IA ([detalhes](#leitura-de-laudos-por-ia)):

| Variável | Padrão | Para quê |
|---|---|---|
| `AI_ENABLED` | `False` | Liga os recursos de IA |
| `HEALTH_AI_ENABLED` | `False` | Liga a leitura de laudos (exige `AI_ENABLED`) |
| `HEALTH_AI_DAILY_LIMIT` | `20` | Leituras de laudo por pessoa por dia |
| `HEALTH_AI_5H_LIMIT` | `5` | Leituras por pessoa na janela de 5 horas (D-44) |
| `HEALTH_AI_WEEKLY_LIMIT` | `40` | Leituras por pessoa na semana (segunda 00:00 UTC) |
| `AI_DAILY_MESSAGE_LIMIT` | `100` | Mensagens por pessoa por dia (chat, sprint futura) |
| `AI_5H_MESSAGE_LIMIT` | `20` | Mensagens por pessoa na janela de 5 horas (D-44) |
| `AI_WEEKLY_MESSAGE_LIMIT` | `300` | Mensagens por pessoa na semana (segunda 00:00 UTC) |
| `HERMES_SHARED_GO_ENABLED` | `false` | Compartilha o plano Go do autor com os demais; **desligado** pela ToS do OpenCode (D-44) |
| `AI_TIMEOUT_SECONDS` | `50` | Tempo limite de cada chamada; fique abaixo dos 60 s do gunicorn |
| `HERMES_API_KEY` | vazio | `API_SERVER_KEY` do container `hermes`; dela saem as chaves dos perfis |
| `HERMES_PROVISION_KEY` | vazio | Chave entre o SIGP e o provisionador de perfis |
| `HERMES_API_BASE_URL` | no Compose, `http://hermes:8642` | Hermes dos usuários |
| `HERMES_PROVISION_URL` | no Compose, `http://hermes-provisioner:8643` | Provisionador |
| `HERMES_DEFAULT_MODEL` | vazio | Modelo de um perfil quando o catálogo não tem padrão |
| `HERMES_OWNER_API_BASE_URL` | vazio | Hermes pessoal do autor, usado só pelo `SIGP01` |
| `HERMES_OWNER_API_KEY` | vazio | Chave do servidor de API dele |
| `HERMES_SIMULATED` | `False` | **Só testes e E2E:** Hermes de mentira, sem rede. Recusado com `DEBUG=False` |

Credenciais externas (Gmail, Hermes, GitHub) só são necessárias nas sprints que as usam. Sem as
do Google, tudo funciona menos o botão "Continuar com Google". Qualquer variável aceita a forma `NOME_FILE`, apontando para um arquivo (Docker secret),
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

O Compose exige `HERMES_API_KEY` e `HERMES_PROVISION_KEY` no `.env`, mesmo com a IA desligada
(gere cada uma com `python -c "import secrets; print(secrets.token_urlsafe(48))"`), e sobe
também os containers `hermes` e `hermes-provisioner`. Depois de atualizar o código, suba com
`--build`: uma dependência nova não entra sozinha na imagem, e as migrações rodam quando o `app`
reinicia.

O banco do Compose é publicado em `127.0.0.1:5433`, para não disputar a porta 5432 com um
PostgreSQL do sistema. Todas as portas ficam só em `127.0.0.1`.

### Modo B: Django e Vite no host

Banco: um PostgreSQL 18 já instalado (porta 5432) ou o do Compose (`docker compose up -d db`,
porta **5433**). Ajuste `DATABASE_URL` no `.env` conforme o caso. O usuário do banco precisa de
`CREATEDB`, porque os testes criam `test_<banco>`.

```bash
source .venv/bin/activate
python manage.py migrate_with_lock        # migrate + tabela do cache (createcachetable)
python manage.py createsuperuser          # PRIMEIRO usuário = SIGP01
python manage.py check_first_user
python manage.py runserver 127.0.0.1:8000 # terminal 1
npm run dev --prefix frontend             # terminal 2: http://localhost:5173
```

Se usar `migrate` sozinho num banco novo, rode também `python manage.py createcachetable`: sem a
tabela `sigp_cache`, login e recuperação de senha respondem 500.

## Cadastro, login e recuperação de senha

- **Cadastro** (`/cadastro`): nome, e-mail, senha e o aceite da política. A conta nasce com o
  próximo código (`SIGP02`, …), a sessão já abre e a tela mostra o código para anotar.
- **Login** (`/entrar`): o **código SIGP** (sem diferenciar maiúsculas) e a senha. O e-mail não
  serve para entrar. A sessão dura 14 dias sem uso e vale para todas as abas.
- **Bloqueio:** 5 senhas erradas em 15 minutos, para o mesmo código ou do mesmo endereço,
  bloqueiam por 15 minutos. A recuperação de senha aceita 5 pedidos no mesmo intervalo. Para
  liberar em desenvolvimento:
  `python manage.py shell -c "from django.core.cache import cache; cache.clear()"`.
- **Recuperação** (`/recuperar-senha`): código ou e-mail. A resposta é a mesma, exista a conta ou
  não. Conta sem senha definida não recebe link.
- **Google** ("Continuar com Google", em `/entrar` e `/cadastro`): no primeiro acesso a conta é
  criada sem senha; a pessoa aceita a política (`/aceite`), vê o código (`/seu-codigo`) e segue
  para o onboarding. Nos acessos seguintes entra direto. Se o e-mail do Google já for de uma conta
  local, **não entra nem vincula**: é preciso entrar com código e senha e vincular.
- **Definir senha** (Configurações → Segurança, só em conta sem senha): pede antes uma confirmação
  no Google, válida por 5 minutos. Depois disso a conta também entra com código e senha.
- **Trocar senha** (mesma tela, só em conta com senha): senha atual, nova e confirmação. A senha nova
  precisa ser diferente da atual; repetir a atual recebe erro no campo. A sessão em uso continua; as
  outras sessões da conta caem. Senha atual errada conta no limite do login, e a confirmação recente
  (vincular e desvincular) deixa de valer.
- **Vincular e desvincular** (mesma tela): uma conta Google por usuário. Só dá para desvincular
  com senha definida. As duas ações pedem a senha atual (a confirmação vale por 5 minutos), como
  no cofre: uma sessão esquecida aberta não basta para ligar outro Google à conta. O vínculo único
  é garantido também no banco (índice `socialaccount_one_google_per_user`): dois vínculos
  simultâneos na mesma sessão não se completam, e o segundo recebe o mesmo aviso.
- **Admin:** o login em `ADMIN_URL` usa o mesmo código e senha, mas **não tem o limite de
  tentativas** nem 2FA (Sprints 10B e 11F). Não o exponha antes disso.

### Onde aparece o e-mail de recuperação

| Modo | Onde |
|---|---|
| B (host), com o `.env` padrão | No terminal do `runserver` (backend de console) |
| A (Docker) e E2E | Um arquivo por e-mail em `./.mail/` (backend em arquivo) |

O e-mail sai em *quoted-printable*: o link pode vir quebrado em duas linhas. Junte a linha que
termina em `=` com a seguinte (sem o `=`) antes de abrir. O backend em arquivo grava links de
redefinição em disco, por isso o Django **se recusa a subir** com ele quando `DEBUG=False`. A
pasta `.mail/` não é versionada; apague os arquivos quando quiser.

## Login com Google

### Criar o OAuth Client

No [Google Cloud Console](https://console.cloud.google.com/):

1. Crie (ou escolha) um projeto e abra **Google Auth Platform**.
2. Em **Branding** e **Audience**, preencha o nome do app e o e-mail de contato e escolha o tipo
   **External**. Em desenvolvimento basta deixar o app em **Testing** e adicionar a sua conta
   Google em **Test users**.
3. Em **Clients**, crie um client do tipo **Web application** com:
   - **Authorized JavaScript origins:** `http://localhost:5173`
   - **Authorized redirect URIs:** `http://localhost:5173/accounts/google/login/callback/`
     (com a barra no fim)
4. Copie o client ID e o secret para o `.env`, em `GOOGLE_OAUTH_CLIENT_ID` e
   `GOOGLE_OAUTH_CLIENT_SECRET`, e reinicie o Django (no modo A:
   `docker compose up -d --force-recreate app`).

Em produção, acrescente ao client a origem e o callback do domínio
(`https://<DOMAIN>/accounts/google/login/callback/`).

Para testar, abra **`http://localhost:5173`** (não `127.0.0.1`: o Google compara o endereço
literalmente), clique em "Continuar com Google" e use a conta cadastrada como test user.

### Confirmação de identidade: o que o Google garante

Para definir a senha, o SIGP manda a pessoa de volta ao Google e só aceita **a mesma** conta. Ele
pede `prompt=login` e o horário da autenticação (`auth_time`), mas o Google
[não documenta](https://developers.google.com/identity/openid-connect/reference) o `prompt=login`
e [não oferece reautenticação forçada](https://developers.google.com/identity/siwg/security-bundle).
**Quem tiver o navegador com a sessão do Google aberta confirma sem digitar a senha.** O
`auth_time` só vem de app publicado e verificado com *Session age claims* ligado; quando vem com
mais de 5 minutos, ou mais de 60 segundos no futuro, a confirmação é recusada. Vincular o Google
não envia nenhum dos dois pedidos.

### Google simulado (somente testes e E2E)

Com `GOOGLE_OAUTH_SIMULATED=true`, o fluxo do allauth é o mesmo, mas a tela do Google é uma view
local e nada sai para a rede. **Qualquer pessoa entra como qualquer conta**: nunca ligue fora de
testes. O Django se recusa a subir com ele quando `DEBUG=False`.

A conta que o "Google" devolve vem do cookie `sigp_google_simulado`, em formato de query string:
`email`, `name`, `given_name`, `family_name`, `sub` (por padrão, derivado do e-mail),
`verified` (`false` simula e-mail não confirmado), `auth_time` (segundos Unix) e `error` (ex.:
`access_denied` simula o cancelamento). Sem cookie, entra `pessoa.simulada@example.com`. No
console do navegador:

```js
document.cookie = "sigp_google_simulado=email=ana@example.com&name=Ana; path=/";
```

## Seções, onboarding e Configurações

- **Escolha inicial** (`/boas-vindas/secoes`): cartões com as seções do catálogo. Dá para concluir
  sem marcar nenhuma. Enquanto não concluir, qualquer tela do app volta para ela, e os endpoints
  das seções respondem 403 `onboarding_required`. Depois de concluída, o endereço leva ao Início.
- **Sidebar:** Início, as seções ativas na ordem do catálogo e Configurações.
- **Seção desativada:** a rota dela leva a `/configuracoes/secoes?desativada=<chave>` com o aviso
  "A seção X está desativada. Ative-a para acessar."; a API responde 403 `section_inactive`.
- **Configurações → Seções:** desativar uma seção **apaga os dados dela** (registros e arquivos),
  sem como desfazer. Se houver dados, a tela mostra as contagens e exige digitar o nome da seção.
  Cópias em backup expiram conforme a retenção. O log técnico registra só
  `sections.purge user=<id> section=<chave> rows=<n> files=<n>`.
- **Configurações → Perfil:** nome, e-mail e a foto atual. Trocar o e-mail de uma conta com senha
  pede a senha atual (senhas erradas contam no limite do login). O código SIGP nunca muda.
- **Configurações → Foto e tema** (`/configuracoes/foto-e-tema`): escolher, trocar e remover a foto
  (JPEG, PNG ou WebP de até 2 MB, com prévia e aviso antes do envio) e o tema claro ou escuro. Sem
  foto, aparecem as iniciais em SVG.
- **Configurações → Segurança:** "Trocar senha" (ou "Definir senha") e o vínculo com o Google.
- **Início:** saudação, código e um cartão por seção ativa que já tenha resumo, com link para a
  tela dela; sem seção ativa, o convite para ativar.

### API

Todas exigem sessão (401 sem ela) e, para escrever, o cabeçalho `X-CSRFToken`.

| Rota | O que faz |
|---|---|
| `GET /api/v1/sections/` | `{"onboarding_completed": bool, "sections": [{key, label, description, icon, path, available, enabled}]}`: o catálogo inteiro, na ordem da sidebar |
| `PUT /api/v1/sections/` | Recebe `{"enabled": [...], "confirm_delete": [...]}` e responde como o `GET`. O primeiro envio conclui o onboarding |
| `GET /api/v1/sections/<key>/impact/` | `{key, label, has_data, records, files, size_bytes, details}`; `details` são linhas prontas (`"2 arquivos, 48 MB"`). Exige onboarding concluído |
| `GET /api/v1/me/` | `{code, full_name, email, theme, avatar_url}`; `avatar_url` é `null` sem foto |
| `PATCH /api/v1/me/` | `full_name`, `email`, `theme` (`light` ou `dark`) e, para trocar o e-mail de conta com senha, `current_password`. `code` é ignorado |
| `GET /api/v1/me/avatar/` | A própria foto (`image/webp`, `private, no-store`, `nosniff`); 404 sem foto |
| `POST /api/v1/me/avatar/` | `multipart/form-data`, campo `avatar`: envia ou troca. Responde como o `GET /api/v1/me/` |
| `DELETE /api/v1/me/avatar/` | Remove a foto (repetir não é erro). Responde como o `GET /api/v1/me/` |
| `POST /api/v1/auth/password/change/` | `current_password`, `new_password`, `new_password_confirm`; a nova precisa ser diferente da atual (400 no campo `new_password`); 204. Conta sem senha recebe 400 `password_not_set` |

`GET /api/v1/auth/session/` traz no `user` os mesmos `theme` e `avatar_url`.

No `PUT`, `enabled` é o **conjunto completo** de seções ativas. `confirm_delete` (lista, ou um texto
só) autoriza apagar os dados das seções que estão sendo desativadas; chaves que continuam ativas
são ignoradas. Erros (400): `validation_error`, para chave inexistente ou indisponível, no campo
`enabled` ou `confirm_delete`; e `confirm_delete_required`, quando há dados e falta a confirmação
(nada é alterado).

## Seções disponíveis

| Seção | Tela | Cartão no Início |
|---|---|---|
| Lista de tarefas | `/tarefas` | "N pendentes" (singular: "1 pendente") |
| Compras | `/compras` | "N itens a comprar" (singular: "1 item a comprar") |
| Renda mensal | `/renda` | "salário mensal R$ 4.250,50" (ou "Sem salário cadastrado") |
| Exames médicos e controles | `/exames` | "N resultados fora da faixa no último exame" (ou "Nenhum exame") |
| Documentos | `/documentos` | "N documentos" (singular: "1 documento") |
| Links úteis | `/links` | "N links" (singular: "1 link") |
| Lista de desejos | `/desejos` | "N itens" (singular: "1 item") |
| Lembretes | `/lembretes` | "N vencidos" e ", M próximos" quando houver |
| Finanças (só `SIGP01`) | `/financas` | não tem |

Em Tarefas, Compras, Renda, Exames, Documentos, Links, Desejos e Lembretes, o formulário abre na
própria tela (não em um modal), então dá para trocar de guia com o texto a salvo, e fechar a guia com ele alterado pede
confirmação. Excluir sempre pede confirmação. Marcar e desmarcar (Tarefas e Compras) valem na hora;
se a API recusar, a marca volta e aparece o erro. A lista mostra 20 registros por página.

### Lista de tarefas

- **Campos:** título (obrigatório, até 200), descrição (opcional, até 2.000), categoria (Pessoal,
  Trabalho, Estudos, Saúde, Finanças, Compras, Projetos ou Outros, que é a inicial) e prioridade
  (Alta, Média, que é a inicial, ou Baixa).
- **Ações:** criar, editar, excluir, concluir (grava a data) e reabrir.
- **Filtros:** status (Todas, Pendentes, Concluídas, cada um com o seu contador), categoria e
  prioridade, combináveis. Os contadores são de todas as tarefas, sem os filtros.
- **Ordem:** a mais nova primeiro.

### Compras

- **Campos:** item (obrigatório, até 100), quantidade (inteiro, mínimo 1, inicial 1) e categoria
  (Alimentos, Bebidas, Limpeza, Higiene, Farmácia, Vestuário, Eletrônicos, Animais ou Outros, que é
  a inicial).
- **Ações:** criar, editar, excluir, marcar e desmarcar como comprado, e **Limpar comprados**, que
  apaga de uma vez os itens marcados (a confirmação diz quantos).
- **Agrupamento:** por categoria, na ordem acima; dentro dela, por nome. Uma categoria pode
  continuar na página seguinte.
- **Contadores:** total, a comprar e comprados.

### Exames médicos e controles

A tela tem quatro visões: **Exames**, **Histórico**, **Comparar exames** e **Comparar períodos**.

- **Campos do exame:** data da coleta e nome (obrigatórios), especialidade, laboratório, médico
  solicitante (até 200 cada), observações (até 2.000) e o **laudo** (obrigatório ao registrar).
- **Laudo:** PDF ou imagem (JPEG, PNG, WebP, GIF, AVIF, HEIC/HEIF) até **10 MB**, privado e
  conferido pelo conteúdo. **Abrir laudo** mostra o arquivo em outra aba (`inline`, com
  `Content-Security-Policy: sandbox`); **Baixar** entrega o arquivo com o nome original. Na edição
  dá para substituir o arquivo (o anterior sai do disco).
- **Resultados:** digitados numa tabela dentro do formulário (até 200 por exame), com marcador,
  valor, unidade, referência mínima e máxima (opcionais) e observação. O marcador sugere os já
  usados; acento, maiúsculas e espaços a mais não criam outro. Valores aceitam `92,5` ou `92.5`,
  com até 4 casas. Um ponto seguido de três dígitos (`7.500`) é recusado, para não trocar sete mil
  por sete e meio.
- **Situação:** "Abaixo", "Dentro", "Acima" ou "Sem referência", calculada pela API (os limites
  contam como dentro) e mostrada com texto e ícone. Não é diagnóstico.
- **Lista:** o exame mais recente primeiro, 20 por página, com data, nome, especialidade,
  laboratório, quantos resultados e quantos fora da faixa; "Ver resultados" abre os valores.
  Filtros por período e especialidade; uma especialidade que deixa de existir sai do filtro.
- **Período:** por **ano** (só os que têm exame) ou por datas "De" e "Até", com as pontas
  incluídas. Escolher um ano preenche 1º de janeiro a 31 de dezembro; "Todos os anos" limpa as
  datas. Vale para a lista, o histórico e as duas comparações; na lista, no histórico e em
  "Comparar exames" há ainda os atalhos "Últimos 12 meses" e "Tudo".
- **Histórico:** escolhido o marcador, um gráfico de linha em SVG por unidade (a faixa de
  referência mais recente sombreada, pontos fora da faixa em losango) e a tabela com os mesmos
  dados; clicar num ponto, ou em "Abrir exame", abre o exame de origem. Unidades diferentes ficam em
  séries separadas, com aviso: **nada é convertido**.
- **Marcadores:** dá para **renomear** e **juntar** dois (os resultados passam para o escolhido e o
  outro é apagado, com confirmação). Um marcador sem resultado continua na lista.
- **Comparar exames:** dois exames lado a lado, marcador a marcador, com a diferença (B - A), a
  variação percentual e a situação de cada lado; "—" onde falta. Com unidades diferentes não há
  diferença. O filtro de período limita os exames oferecidos (pela data da coleta); um exame
  escolhido que sai do período deixa de valer.
- **Comparar períodos:** por marcador e unidade, quantas medições, média, mínimo e máximo em cada
  período (começa no ano passado contra o atual); dá para escolher os marcadores.
- **Exclusão:** pede confirmação e apaga o exame, os resultados e o laudo. **Desativar a seção**
  apaga exames, resultados, marcadores e arquivos; o aviso diz quantos são.
- **Leitura por IA:** opcional e desligada por padrão ([abaixo](#leitura-de-laudos-por-ia)).

### Documentos

- **Campos:** nome (obrigatório, até 200), categoria (Pessoal, Profissional, Governo, Imóvel,
  Veículo, Financeiro, Saúde, Educação ou Outros, que é a inicial), descrição (opcional, até 2.000)
  e arquivo (obrigatório ao enviar).
- **Arquivos aceitos:** PDF, imagens (JPEG, PNG, WebP, GIF, AVIF, HEIC/HEIF), DOCX, XLSX, XLS, ODS
  e CSV, até **10 MB**, conferidos pelo conteúdo ([Arquivos privados](#arquivos-privados)). A tela
  avisa sobre tipo e tamanho antes de enviar; quem decide é a API. Um arquivo recusado na tela não
  deixa salvar (para não parecer que ele foi trocado); "Descartar" libera.
- **Ações:** enviar, editar (nome, categoria e descrição), **substituir o arquivo** (o anterior sai
  do disco), excluir com confirmação (apaga o registro e o arquivo) e **Baixar**, um link comum
  para o endpoint protegido, com o nome original.
- **Ícone por tipo:** PDF, imagem, planilha (XLSX, XLS, ODS, CSV) e documento (DOCX), calculado
  pela API.
- **Filtro e busca:** por categoria e por nome (sem diferenciar maiúsculas; acentos contam). A
  busca vale com Enter ou "Buscar", e esvaziar o campo volta a tudo. Mudar o filtro ou a busca
  volta à primeira página.
- **Lista:** o mais novo primeiro, 20 por página, com nome, nome original, descrição, categoria e
  tamanho em KB ou MB.
- **Desativar a seção** apaga os registros e os arquivos; o aviso diz quantos são e quanto ocupam.

### Links úteis

- **Campos:** título (obrigatório, até 200), endereço (obrigatório, até 2.000, **só `http` ou
  `https`**: `javascript:`, `data:`, `ftp:`, `file:` e endereço sem `http://` são recusados no
  campo), categoria (Compras, Entretenimento, Estudos, Social, Trabalho, Utilitários, Vídeos ou
  Outros, que é a inicial) e descrição (opcional, até 2.000).
- **Ações:** criar, editar, excluir e abrir. O link abre em **nova aba**
  (`target="_blank" rel="noopener noreferrer"`), sem deixar o site de destino alcançar o SIGP.
- **Filtro:** por categoria.
- **Ordem:** o mais novo primeiro.

### Lista de desejos

- **Campos:** título (obrigatório, até 200), descrição (opcional, até 2.000), link (opcional, `http`
  ou `https`), preço estimado (opcional, zero ou mais, até duas casas) e prioridade (Alta, Média, que
  é a inicial, ou Baixa).
- **Preço na tela:** em pt-BR, como `1.234,56` (também aceita `1234,56`, `1234` e `R$ 1.234,56`). O
  ponto só vale como separador de milhar: `12.50` é recusado, em vez de ser adivinhado. Vazio é sem
  preço.
- **Ordem:** prioridade (a inicial, com desempate por título), menor preço ou maior preço. Sem preço
  vai para o fim nos dois sentidos.
- **Soma:** "Soma dos preços" é de **todos** os desejos, não só da página, calculada no servidor, e
  diz quantos itens têm preço.
- **Ações:** criar, editar, excluir e abrir o link (nova aba).

### Renda mensal

- **Campo:** salário mensal em reais, maior que zero, até 12 dígitos com duas casas. Um único valor
  por pessoa: salvar de novo substitui o anterior.
- **Tela:** o valor atual em pt-BR e a data da última alteração; sem valor cadastrado, o estado
  vazio em SVG e o campo para digitar. Na entrada, `4.250,50` vira `4250.50` na API (também aceita
  `4250,50`, `4250` e `R$ 4.250,50`; `12.50` é recusado, porque o ponto é só separador de milhar).
- **Recusas:** zero ou negativo aparece no campo (`Informe um valor maior que zero.`), vindos da
  API.
- **Ordem:** não tem lista; é um valor só.

### Lembretes

- **Campos:** título (obrigatório, até 200), categoria (Casa, Documentos, Pessoal, Saúde, Veículo
  ou Outros, que é a inicial), tipo — **repete** (o padrão) ou **único** —, intervalo (inteiro de
  1 a 1.000) e unidade (Dias, Semanas, Meses ou Anos) quando repete, data (obrigatória) e
  observações (opcional, até 2.000).
- **Lembrete único:** marque "Lembrete único" no formulário: o intervalo some e a data vira o dia
  de fazer (ex.: "Teste ergométrico"). Ele não se repete; depois de "Feito hoje" fica com a
  situação **Feito**, sai da contagem do Início e o botão some. Mudar a data de um único já feito
  o reabre; voltar a marcar como repetição pede o intervalo (1 mês ao desmarcar).
- **Vencimento (calculado no servidor):** próxima vez = última vez + intervalo; no único, é a
  própria data. Meses e anos respeitam o fim do mês: 31/01/2027 + 1 mês = 28/02/2027 (29/02 em ano
  bissexto). A situação é **Vencido** antes de hoje, **Próximo** até 7 dias e **Em dia** depois,
  com "hoje" em `America/Sao_Paulo`.
- **Feito hoje:** nos que repetem, grava a data de hoje em São Paulo como última vez e a situação
  é recalculada; no único, grava a data em que foi feito sem mudar o dia marcado.
- **Lista:** da última vez mais antiga para a mais recente, 20 por página, com os únicos já feitos
  no fim; mostra categoria, intervalo ("a cada 2 meses" ou "única vez"), última vez (— no único),
  próximo vencimento (— quando já feito), a data em que o único foi feito e a situação com selo,
  e permite editar e excluir. A edição envia só o que mudou.
- **No Início:** "N vencidos" e, havendo, ", M próximos" (singular "1 vencido", "1 próximo");
  lembretes únicos já feitos não contam.
- **Novo lembrete:** começa com 1 mês, categoria Outros, repetindo, e a data de hoje em São Paulo.

### API

Exigem sessão (401), onboarding concluído (403 `onboarding_required`) e a seção ativa (403
`section_inactive`). Registro de outra pessoa responde 404, e um `owner` enviado é ignorado.

| Rota | O que faz |
|---|---|
| `GET /api/v1/dashboard/` | `{"cards": [{key, label, icon, path, count, summary}]}` das seções ativas, na ordem do catálogo. Exige sessão e onboarding, não uma seção |
| `GET`, `POST /api/v1/todos/` | Lista paginada (`?status=all\|pending\|completed`, `category`, `priority`, `page`) e criação |
| `GET`, `PUT`, `PATCH`, `DELETE /api/v1/todos/<id>/` | Uma tarefa. `is_completed` e `completed_at` são só de leitura |
| `POST /api/v1/todos/<id>/complete/` e `.../reopen/` | Concluir e reabrir; repetir não muda a data |
| `GET /api/v1/todos/counters/` | `{total, pending, completed}` |
| `GET /api/v1/todos/options/` | `{statuses: [{value, label}], categories: [{value, label}], priorities: [...]}` |
| `GET`, `POST /api/v1/shopping/` | Lista paginada, já agrupada por categoria, e criação |
| `GET`, `PUT`, `PATCH`, `DELETE /api/v1/shopping/<id>/` | Um item. `is_purchased` é só de leitura |
| `POST /api/v1/shopping/<id>/purchase/` e `.../unpurchase/` | Marcar e desmarcar como comprado |
| `POST /api/v1/shopping/clear-purchased/` | Apaga os comprados do usuário; 200 `{"removed": n}` |
| `GET /api/v1/shopping/counters/` | `{total, pending, purchased}` |
| `GET /api/v1/shopping/options/` | `{categories: [{value, label}]}` |
| `GET`, `POST /api/v1/health/exams/` | Lista paginada (`?specialty`, `?from`, `?to`, `page`) e registro em `multipart/form-data` ou JSON; `results` é uma lista (ou texto JSON) de `{marker, value, unit, reference_min?, reference_max?, notes?}`; `report_file` obrigatório ao registrar. Erros em `results.<índice>.<campo>` |
| `GET`, `PUT`, `PATCH`, `DELETE /api/v1/health/exams/<id>/` | Um exame com os `results` (cada um com `status` calculado), `results_count` e `out_of_range_count`. `results` ausente mantém os gravados; uma lista substitui todos |
| `GET /api/v1/health/exams/<id>/report/` | O laudo, só para o dono: `attachment` (ou `inline` em sandbox com `?inline=1`), `nosniff` e `private, no-store` |
| `GET /api/v1/health/markers/` | Marcadores (`?search`, `page`): `{id, name, results_count}` |
| `PATCH /api/v1/health/markers/<id>/` | Renomeia (`{name}`; recusa nome já usado) |
| `POST /api/v1/health/markers/<id>/merge/` | Junta no marcador `{target}` e devolve o que ficou |
| `GET /api/v1/health/markers/<id>/history/` | `{marker, series: [{unit, reference_min, reference_max, points}], has_multiple_units, warning}` (`?from`, `?to`) |
| `GET /api/v1/health/compare/exams/?a=&b=` | `{a, b, rows}` com os dois lados, `difference`, `difference_percent` e `units_differ` |
| `GET /api/v1/health/compare/periods/` | `?from1&to1&from2&to2` e `markers` opcional: `{period1, period2, rows}` com `count`, `mean`, `min`, `max` |
| `GET /api/v1/health/options/` | `{specialties: [{value, label}], exams: [{id, name, collected_on}], years: [2026, 2025]}` (anos com coleta, do mais recente ao mais antigo) |
| `GET`, `POST /api/v1/documents/` | Lista paginada (`?category`, `?search` pelo nome, `page`) e envio em `multipart/form-data` (`name`, `category`, `description`, `file`) |
| `GET`, `PUT`, `PATCH`, `DELETE /api/v1/documents/<id>/` | Um documento: `{id, name, category, category_label, description, original_filename, content_type, size_bytes, file_kind, file_kind_label, created_at, updated_at}`. Um `file` no `PUT`/`PATCH` substitui o arquivo; o caminho no disco nunca sai |
| `GET /api/v1/documents/<id>/download/` | O arquivo, só para o dono: `attachment` com o nome original, `nosniff` e `private, no-store` (404 se o arquivo sumiu do disco) |
| `GET /api/v1/documents/options/` | `{categories: [{value, label}]}`, na ordem da tela |
| `GET`, `POST /api/v1/bookmarks/` | Lista paginada (`?category`, `page`) e criação |
| `GET`, `PUT`, `PATCH`, `DELETE /api/v1/bookmarks/<id>/` | Um link: `{id, title, url, category, category_label, description, created_at, updated_at}` |
| `GET /api/v1/bookmarks/options/` | `{categories: [{value, label}]}` |
| `GET`, `POST /api/v1/wishlist/` | Lista paginada (`?ordering=priority\|price\|-price`, `page`; sem o parâmetro, `priority`) e criação |
| `GET`, `PUT`, `PATCH`, `DELETE /api/v1/wishlist/<id>/` | Um desejo: `estimated_price` é texto decimal (`"1234.50"`) ou `null`; `priority` é `1` (alta), `2` ou `3`, com `priority_label` |
| `GET /api/v1/wishlist/summary/` | `{total, count, priced}`: soma em texto decimal (`"0.00"` sem preços), quantos desejos há e quantos têm preço |
| `GET /api/v1/wishlist/options/` | `{priorities: [{value, label}], orderings: [{value, label}]}` |
| `GET`, `PUT /api/v1/income/salary/` | `{amount, updated_at}`, com os dois nulos enquanto não houver salário; o `PUT` com `{"amount": "4250.50"}` grava ou substitui |
| `GET`, `POST /api/v1/reminders/` | Lista paginada (`?page`) e criação; cada lembrete traz `repeat`, `interval_label` (ou "única vez"), `next_due_on`, `done_on` e `status` (`overdue`, `upcoming`, `on_time`, `done`) com `status_label` calculados |
| `GET`, `PUT`, `PATCH`, `DELETE /api/v1/reminders/<id>/` | Um lembrete; com `repeat: false` os campos de intervalo ficam nulos |
| `POST /api/v1/reminders/<id>/done/` | Feito hoje: nos que repetem grava a data de hoje em São Paulo; no único grava `done_on`, e devolve o lembrete recalculado |
| `GET /api/v1/reminders/options/` | `{categories, units, statuses}`, cada uma `[{value, label}]` |

Cada cartão do Início tem a forma `{key, label, icon, path, count, summary}`; em Documentos, Links
e Desejos, `count` é o total de registros e `summary` é "N documentos", "N links" ou "N itens"; em Renda, `count` é nulo e o
resumo é o salário; em Exames, `count` é o número de resultados fora da faixa no último exame (pela
data da coleta); em Lembretes, `count` é o número de vencidos e o resumo cita os próximos quando
há.

O contrato completo está em [`schema.yml`](schema.yml).

### Finanças

Contas, cartões, extrato, faturas, parcelamentos, investimentos, empréstimos e patrimônio estimado
do Open Finance **do próprio autor**, lidos do [Pluggy Passport](https://www.pluggy.ai). Só leitura:
sem pagamento, Pix, escrita ou outros bancos.

**Quem vê.** Só o superusuário cujo código é `FINANCES_OWNER_CODE`. Para os demais a seção não
existe: fora do catálogo, do onboarding, das configurações e da sidebar; `/financas` mostra a página
404 e a API responde 404. O dono a ativa e desativa como qualquer outra, e desativar apaga o
espelho (contas, faturas, lançamentos, investimentos, empréstimos e a situação da sincronização).

**Configurar.**

1. No Pluggy Passport, conecte o banco, crie o acesso em "Acesso via API" (Client ID e Client
   Secret) e copie o `itemId` em "Conexões na API".
2. Preencha `PLUGGY_CLIENT_ID`, `PLUGGY_CLIENT_SECRET` e `PLUGGY_ITEM_ID` no `.env` do servidor
   (ou como Docker secret, com o sufixo `_FILE`). Nada disso vai para o frontend.
3. Aplique as migrações e reinicie o servidor. No modo A, `docker compose up -d` recria o `app`,
   que migra ao subir.
4. Ative a seção em Configurações → Seções e clique em **Atualizar**.

Sem as três credenciais, a tela explica o que falta e a API responde 503
`finances_not_configured`, sem chamar o provedor.

**Espelho local.** A tela lê só do banco do SIGP; abrir a tela não chama o provedor. **Atualizar**
busca tudo e grava de uma vez (se uma chamada falhar no meio, nada muda) e só pode ser repetido
depois de 5 minutos. O que sai da janela do provedor não é apagado. Para o cron diário:

```bash
python manage.py sync_finances
# Exemplo de crontab (ajuste o caminho):
# 15 6 * * *  cd /caminho/do/sigp && .venv/bin/python manage.py sync_finances
```

O comando sai com código diferente de zero em erro, inclusive com a seção desativada. Ele não usa a
espera de 5 minutos do botão.

Quem já usava as Finanças precisa aplicar a migração `finances.0002` e clicar em **Atualizar** para
trazer os investimentos e os empréstimos. No modo A, se o `app` já está no ar, use
`docker compose restart app`, que migra ao iniciar.

**As seis guias.**

- **Visão geral:** última atualização e erro, patrimônio líquido estimado, saldos das contas, limite
  usado e disponível, saldo devedor e fatura aberta estimada de cada cartão, resumo dos
  investimentos (com alocação por tipo e por indexador e vencimentos), resumo dos empréstimos e
  próximos vencimentos dos cartões.
- **Extrato:** filtros por conta, período, texto, situação e final do cartão; 20 por página, do mais
  novo para o mais antigo. Parcelas futuras já informadas pelo banco aparecem no topo, como
  "Pendente".
- **Cartões:** faturas fechadas de cada cartão e os lançamentos de cada uma.
- **Parcelamentos:** compras parceladas.
- **Investimentos:** posições ativas e, à parte, resgatadas e pendentes, com valores, rendimento,
  taxa contratada, vencimento e a data de referência do banco.
- **Empréstimos:** contratos com valor contratado, saldo devedor, parcelas, taxa, CET e datas.

**Como ler os números.**

- O total da fatura é o informado pelo banco, **não** a soma dos lançamentos.
- Não existe fatura aberta no provedor. A **fatura aberta (estimada)** é a soma dos lançamentos
  pendentes sem fatura, **inclusive parcelas futuras**, e por isso pode passar do que o app do banco
  mostra. O app do banco é a fonte oficial.
- No cartão, compra aparece como saída e pagamento ou estorno como entrada. O banco de dados guarda
  o valor e o tipo originais. Compra em moeda estrangeira aparece pelo valor convertido para reais.
- Cartão bloqueado, cancelado, ou sem lançamentos e com limite mínimo aparece como **Inativo**.
- Os parcelamentos são um **agrupamento provável** (descrição, cartão, número de parcelas, valor da
  parcela e data da compra): o banco não identifica a compra, e parcelas com valores diferentes
  podem aparecer separadas.
- Em um investimento, o **líquido** é o `balance` do banco (depois dos impostos) e o **bruto** é o
  `amount`. Rendimento bruto = bruto − aplicado; rendimento líquido = líquido − aplicado, a não ser
  que o banco informe o rendimento. Só as posições ativas entram nos totais.
- **Patrimônio líquido estimado** = saldo das contas + líquido dos investimentos − saldo devedor dos
  cartões − saldo devedor dos empréstimos.
- A taxa de um empréstimo chega como fração (1,51817 é 151,82% ao ano) e é mostrada em porcentagem.

**Limitações de investimentos, empréstimos e patrimônio.**

- Os números calculados pelo SIGP são **estimativas**; o app do banco é a fonte oficial.
- O Open Finance não devolve `amountProfit` nem rentabilidade medida: o rendimento é calculado.
- Não há histórico de aportes nem de resgates: o rendimento é sobre o valor aplicado informado hoje.
- O saldo devedor pode vir zerado. Contrato sem saldo informado aparece como "sem saldo devedor
  informado" e fica fora da soma.
- "Próxima parcela" e "total restante" não constam na documentação pública da Pluggy e podem ficar
  vazios.
- Uma posição ou contrato que o banco deixa de informar **continua no espelho com o último valor**
  (nada é apagado) e segue contando no patrimônio. Confira a data de referência.
- Se o cheque especial aparecer também como contrato com saldo devedor e a conta estiver negativa,
  a mesma dívida conta duas vezes.

**Privacidade.** O SIGP não guarda CPF, nome do titular, número completo de conta ou cartão, dados de
pagador ou recebedor, número de contrato, IPOC, CNPJ, código ou ISIN de investimentos. Nas descrições, o nome do titular e sequências longas de dígitos são
mascarados; nomes de outras pessoas (por exemplo, o destinatário de um Pix) podem permanecer, como no
extrato do banco. As tabelas não aparecem no Django Admin, e os logs levam só contagens.

**Limites.** Um CPF por Passport; cerca de 12 meses de extrato na primeira carga; o Passport
atualiza os dados a cada 24 h; o Client Secret expira em 180 dias (a tela avisa quando o acesso for
recusado); o provedor pode responder HTTP 423 (limite operacional), e aí é tentar mais tarde.

| Rota | O que faz |
|---|---|
| `GET /api/v1/finances/summary/` | Situação da sincronização, saldos, cartões, vencimentos, patrimônio e os resumos de investimentos e empréstimos |
| `GET /api/v1/finances/accounts/` | Contas e cartões, sem paginação |
| `GET /api/v1/finances/transactions/` | Extrato paginado (`account`, `from`, `to`, `search`, `status`, `card_last4`, `page`) |
| `GET /api/v1/finances/bills/` e `.../<id>/` | Faturas fechadas (`account`, `page`) e uma fatura com os lançamentos |
| `GET /api/v1/finances/installments/` | Agrupamentos prováveis, paginados |
| `GET /api/v1/finances/investments/` | Posições, ativas primeiro, paginadas |
| `GET /api/v1/finances/loans/` | Contratos de crédito, paginados |
| `GET /api/v1/finances/sync/` | Situação da última tentativa |
| `POST /api/v1/finances/sync/` | Sincroniza. 409 se outra está em andamento, 429 com `Retry-After` na espera, 502, 503 ou 504 em falha do provedor |

## Leitura de laudos por IA

Com a leitura ligada, o exame já salvo ganha o botão **"Ler valores com IA"**. As sugestões entram
na tabela de revisão; linhas com problema (valor não numérico, unidade vazia, faixa invertida)
aparecem marcadas com o motivo e não são salvas sem correção. **Nada é gravado** antes de a pessoa
clicar em Salvar. A digitação manual continua valendo.

Antes da primeira leitura, a tela pede dois consentimentos (usar a IA e, separado, dados de saúde),
revogáveis em **Configurações → Privacidade**.

**Como o laudo vai.** O servidor de API do Hermes **não aceita PDF**. O SIGP extrai o texto com
`pypdf` (até 30.000 caracteres); se o PDF for escaneado (menos de 80 caracteres úteis), converte as
páginas em imagem com `pypdfium2` (até 10 páginas, até 1.600 px no lado maior). Imagens são
reduzidas e reenviadas sem metadados. É uma chamada só, e antes dela o SIGP confere que o Hermes de
destino **não tem nenhuma ferramenta ligada** nem skill além da `hermes-agent`; se tiver, a leitura
responde 503 `ai_profile_unsafe` e o laudo não sai (um PDF pode trazer instruções escondidas).

### Como ativar

1. No `.env`: `AI_ENABLED=True`, `HEALTH_AI_ENABLED=True`, `HERMES_API_KEY` e
   `HERMES_PROVISION_KEY`.
2. `cp .env.hermes.example .env.hermes && chmod 600 .env.hermes` e preencha
   `OPENCODE_GO_API_KEY` com a chave do **plano Go do autor**. Essa chave fica **só** nesse
   arquivo, lido pelo `hermes` e pelo provisionador; o container do SIGP nunca a vê. A D-43
   previa todos os usuários nessa assinatura, restritos ao **DeepSeek V4.1 Flash**; depois da
   D-44, o **compartilhamento do plano Go está desligado por padrão**
   (`HERMES_SHARED_GO_ENABLED=false`): a ToS do OpenCode (2026-11-25) proíbe usar os Serviços
   em benefício de terceiros e torná-los disponíveis a terceiros sem aprovação escrita. Quem
   não é o `SIGP01` recebe 503 `ai_shared_go_disabled` e o perfil nem é criado. Não ligue a
   variável sem um provedor próprio (conta Go de cada pessoa, Go Teams ou API paga) ou
   aprovação escrita do OpenCode.
3. `docker compose up -d --build`.
4. Cadastre o modelo liberado para todos (não há admin ainda):

   ```bash
   docker compose exec app python manage.py ai_model add deepseek-v4.1-flash \
     --label "DeepSeek V4.1 Flash" --plan go --for-users --pdf --image \
     --zero-retention --default \
     --retention-note "ZDR por acordo mensal; vigente até 31/12/2026"
   docker compose exec app python manage.py ai_model list
   ```

   A leitura só usa modelo **ativo e de retenção zero**. Os usuários só recebem o modelo
   marcado com `--for-users`, que precisa ser do plano Go (só um ativo de cada vez; a interface
   e a API não oferecem escolha). O `SIGP01` continua podendo usar qualquer modelo do catálogo no
   Hermes pessoal dele. `--pdf` marca quem lê laudo em PDF com texto; `--image`, quem lê foto e
   PDF escaneado (que vai como imagens e não precisa de `--pdf`). Confirme a retenção na página do
   provedor: o DeepSeek V4.1 Flash tem ZDR por acordo renovado mês a mês (em 2026-12-26, válido
   até 31/12/2026) e exige a região **Global** nas configurações de privacidade do workspace do
   OpenCode.
5. Confira o destino de alguém: `docker compose exec app python manage.py ai_check SIGP02`. Mostra
   as ferramentas e skills do perfil e sai com erro se houver ferramenta habilitada ou skill além da
   `hermes-agent`.

**O perfil padrão do container.** O SIGP não conversa com ele, mas o provisionador o ajusta na
primeira vez que cria um perfil: sem ferramentas, `agent.max_turns` 6 e o plugin do app móvel
desligado. É nele também que ficam as `model_routes` do catálogo, porque as gravadas na
configuração de um perfil não valem em `/p/<perfil>/`. Cada `hermes config set` reinicia o
adaptador da API, então o provisionador guarda o que aplicou em
`/opt/data/.sigp-provisioner-state.json` e só repete quando o catálogo muda (apague o arquivo para
forçar). O limite de chamadas simultâneas segue o padrão do Hermes; para mudar (não testado):
`docker compose exec -u 10000 hermes hermes config set gateway.api_server.max_concurrent_runs 4`.

**Quem vai para onde.** Cada pessoa tem um perfil `sigp-u-<uuid>`, com chave própria derivada da
`HERMES_API_KEY`, criado na primeira leitura e apagado ao revogar o uso de IA (se a exclusão
falhar, é tentada de novo quando a pessoa revoga outra vez ou abre uma tela que consulta o estado
da IA). Só o `SIGP01` usa o Hermes pessoal (`HERMES_OWNER_API_*`), que precisa ser alcançável **de
dentro do container** (um Hermes que só escuta no `127.0.0.1` do host não é) e precisa ter as
ferramentas do servidor de API desligadas e nenhuma skill além da `hermes-agent`. O destino é
decidido no servidor, nunca pelo navegador.

### Limites e custo

- `HEALTH_AI_DAILY_LIMIT` leituras por pessoa por dia (fuso de São Paulo). Um limite próprio por
  pessoa é o `AILimit`, hoje criado pelo `manage.py shell`.
- **Janela de 5 horas e semana (D-44):** `HEALTH_AI_5H_LIMIT` (padrão 5) e
  `HEALTH_AI_WEEKLY_LIMIT` (padrão 40) para laudos; `AI_5H_MESSAGE_LIMIT` (padrão 20) e
  `AI_WEEKLY_MESSAGE_LIMIT` (padrão 300) para mensagens. A janela de 5 horas começa no primeiro
  uso e dura 5 horas; a semana começa segunda-feira às 00:00 UTC, como no plano Go. O
  `SIGP01` não tem esses dois limites (o diário continua valendo). Exceder responde 429
  `ai_five_hour_limit` ou `ai_weekly_limit`, com quando volta.
- **Potência (D-44):** média por padrão, alta sob escolha em Configurações → Privacidade
  (`PUT /api/v1/ai/preferences/`); o `SIGP01` usa a potência do Hermes pessoal. A escolha vai
  no `model_options.reasoning` de cada chamada e no `config.yaml` do perfil.
- A leitura é contada antes de o arquivo ser preparado: um laudo ilegível também conta, assim
  como a chamada que falhou ou estourou o tempo no modelo. Não conta o que o serviço não pôde
  atender (sem modelo ou configuração, Hermes fora do ar, pedido recusado sem chegar ao modelo)
  nem a leitura interrompida por revogação do consentimento. Uma chamada que não chegou ao
  modelo não inicia a janela de 5 horas.
- Cada chamada grava os tokens em `AIUsage`, sem conteúdo.
- **Medido** (antes desta sprint, no Hermes pessoal do autor, com um modelo Go): laudo em PNG, 15,4 s,
  38.007 tokens de entrada e 620 de saída; só texto, 3,4 s e 18.483 de entrada. Esses números
  incluem a persona e as ferramentas daquele Hermes.
- **Medido** (num perfil do SIGP sem ferramentas, com o DeepSeek V4.1 Flash do plano Go): só
  texto, 3,17 s, 1.188 tokens de entrada e 211 de saída (5 resultados); imagem, 3,56 s, 1.273 e
  351. Inclui a chamada ao modelo, sem as ferramentas do SIGP (Sprint 11B).
- **Compartilhado:** **desligado por padrão desde a D-44.** A ToS do OpenCode (2026-11-25)
  diz que a pessoa "will only use the Services for your own internal use, and not on behalf of
  or for the benefit of any third party" e proíbe "resells, sublicenses, or otherwise makes the
  Services, or any account, API key, credentials, or Credits, available to any third party,
  except as expressly approved by OpenCode in writing". Usar o Go pessoal do autor para os
  demais usuários do SIGP é infração e expõe a conta a suspensão. Alternativas: Go Teams
  (US$ 20/membro/mês, cada membro com cota e chave próprias), conta Go própria por pessoa
  (BYOK) ou API paga de um provedor cujos termos permitam o uso. Enquanto
  `HERMES_SHARED_GO_ENABLED=false`, só o `SIGP01` usa IA pelo Hermes pessoal.
- **Pendente:** custo, tempo e precisão com 5 a 10 laudos reais pelo DeepSeek V4.1 Flash.

### API

| Rota | O que faz |
|---|---|
| `GET /api/v1/ai/status/` | `{ai_enabled, health_ai_enabled, ai_consented, health_ai_consented, reasoning_effort, reasoning_efforts}`; para o `SIGP01`, potência nula e lista vazia |
| `PUT /api/v1/ai/preferences/` | `{reasoning_effort}`: `medium` (padrão) ou `high` |
| `PUT /api/v1/ai/consents/` | `{ai?, health_ai?}`; revogar `ai` revoga `health_ai` e apaga o perfil |
| `POST /api/v1/health/exams/<id>/ai-read/` | Sugestões `{collected_on, name, lab, results, model, pages}`. 404 desligado ou exame de outra pessoa; 403 `ai_consent_required`; 422 `ai_report_unreadable`; 429 `ai_daily_limit`, `ai_five_hour_limit` ou `ai_weekly_limit`; 502/504 falha do provedor; 503 `ai_model_unavailable`, `ai_not_configured`, `ai_shared_go_disabled` ou `ai_profile_unsafe` |

O log traz só `health.ai_read user=<id> exam=<id> pages=<n> tokens_in=<n> tokens_out=<n>
status=<ok/erro>`.

## Arquivos privados

Todo arquivo enviado pelo usuário é privado (PRD §15.4).

- **Onde ficam:** em `MEDIA_ROOT` (padrão `./media`; no Docker, o volume `media_data` em
  `/app/media`), no caminho `users/<user_uuid>/<seção>/<uuid4>.<ext>`. Do nome original só sobra a
  extensão.
- **Sem `/media/`:** não há `MEDIA_URL` nem rota que sirva a pasta, nem com `DEBUG=True`. Um arquivo
  só sai por um endpoint que confere a sessão e o dono. O Vite também repassa `/media/` ao Django,
  para o 404 ser o mesmo.
- **Foto de perfil:** é o único arquivo regravado. Vira WebP de até 512 px no lado maior, com a
  orientação do EXIF aplicada, a transparência preservada e **nenhum metadado** (EXIF, localização,
  perfil de cor). Só existe `/api/v1/me/avatar/`: não há rota por usuário nem por nome de arquivo.
  O `?v=` do endereço muda a cada foto.
- **Limites:** foto 2 MB; documentos e exames 10 MB; uma requisição inteira, 12 MB (acima disso,
  413 `request_too_large`, sem ler o corpo). Em produção o proxy precisa aplicar o mesmo teto. Em
  pixels, a foto vai até 16 megapixels (ela é decodificada em memória) e as imagens de documentos e
  exames até 50 (só passam pelo `verify`). São constantes em `base/files.py` e `core/settings.py`,
  não variáveis de ambiente.
- **Tipos aceitos**, conferidos pelo conteúdo (o `Content-Type` do navegador é ignorado):

  | Uso | Extensões |
  |---|---|
  | Foto | `jpg`, `jpeg`, `png`, `webp` |
  | Exames | `pdf` e imagens: `jpg`, `jpeg`, `png`, `webp`, `gif`, `avif`, `heic`, `heif` |
  | Documentos | os de exames mais `docx`, `xlsx`, `xls`, `ods`, `csv` |

  SVG, HTML, executáveis e arquivos com macro nunca entram. A checagem não é um antivírus: PDF e XLS
  são conferidos só pela assinatura.
- **CSV:** texto em UTF-8 ou Windows-1252 (que inclui o Latin-1), sem bytes nulos, sem caracteres
  de controle (exceto tab/CR/LF) e sem começar com `<` (marcação). O CSV do Excel em português sai
  em Windows-1252 (`€`, aspas curvas, travessão) e é aceito.
- **DOCX, XLSX e ODS:** só o índice do ZIP é lido. Os nomes são normalizados (`\` vira `/`, sem
  `./` nem `//`, sem diferenciar maiúsculas); caminho absoluto ou com `..` é recusado. É macro
  qualquer `vbaProject.bin` e, no ODS, tudo em `Basic/` e `Scripts/`, menos os índices
  `script-lc.xml` e `script-lb.xml`.
- **Imagem cortada:** `Image.verify()` não garante imagem íntegra: JPEG, GIF, AVIF e HEIC truncados
  podem passar. A foto de perfil é decodificada e é protegida.
- **HEIC (fotos de iPhone):** aceito em documentos e exames, com `pillow-heif`. Só foi testado com
  arquivos gerados pelo próprio `pillow-heif`, não com a foto de um iPhone. A foto de perfil não
  aceita HEIC (o Safari costuma converter para JPEG ao enviar).
- **Licença do `pillow-heif`:** o código é BSD-3-Clause, mas a wheel binária embute libheif e
  libde265 (LGPLv3) e x265 (GPLv2) e se declara GPLv2. Usar no próprio servidor não distribui a
  wheel; distribuir a imagem Docker acionaria obrigações GPL/LGPL.
- **Exclusão:** trocar, remover ou excluir a conta apaga o arquivo depois do commit; um rollback o
  preserva. Cópias em backup expiram conforme a retenção.

### Limite de corpo no proxy (produção, Sprint 13)

O Django já recusa uma requisição maior que 12 MB (`UPLOAD_MAX_REQUEST_BYTES`) com 413
`request_too_large`, sem ler o corpo. Em produção o Traefik precisa aplicar **o mesmo teto** antes,
com o middleware [`buffering`](https://doc.traefik.io/traefik/middlewares/http/buffering/): um envio
multipart de 10 MB com os campos do formulário cabe em 12 MB.

```yaml
# Labels do serviço do app no stack do Swarm (Sprint 13).
- "traefik.http.middlewares.sigp-body.buffering.maxRequestBodyBytes=12582912"  # 12 MB
- "traefik.http.routers.sigp.middlewares=sigp-body"
```

Acima disso quem responde é o Traefik (413 sem o corpo JSON da API); a tela já avisa sobre arquivos
de mais de 10 MB antes de enviar. O middleware ainda **não** está em nenhum arquivo de stack: a
Sprint 13 o leva para lá, e os livros da Sprint 9D, se passarem de 12 MB, precisam de rota própria
com outro teto (no Traefik e no Django).

### Como as próximas apps usam `base/files.py`

```python
from base.files import DOCUMENT, FileValidator, UploadTo, protected_file_response

# No model (um OwnedModel): caminho privado com o UUID do dono.
file = models.FileField(upload_to=UploadTo("documents"), max_length=150,
                        validators=[FileValidator("document")])
```

1. **Entrada:** `FileValidator` no campo, ou `validate_upload(arquivo, DOCUMENT)` (ou `EXAM`) no
   serializer. Os dois leem o conteúdo sem executar nem descompactar.
2. **Download:** numa view que já filtrou pelo dono (`OwnedViewSet`),
   `protected_file_response(obj.file, filename=...)`. O padrão é baixar; `inline=True, sandbox=True`
   abre um PDF sem deixar script dele rodar na origem do SIGP.
3. **Troca e exclusão:** guarde o nome antes e chame `delete_on_commit(storage, nome)` na mesma
   transação. Na desativação de uma seção, o serviço de purga já faz isso com os `StoredFile`
   devolvidos pela app ([Como adicionar uma seção](#como-adicionar-uma-seção-nova-ao-catálogo)).
4. **Testes:** `base.tests.utils.use_temporary_media` (nunca grave em `media/`) e os arquivos de
   exemplo de `base/tests/samples.py`.

No frontend, `components/ImageUpload.tsx` cuida da prévia de imagens e `components/FileUpload.tsx`,
dos demais arquivos (nome, tamanho e substituição); os dois avisam sobre tipo e tamanho com as
mesmas regras (`lib/files.ts`). A app `documents/` é o exemplo completo: envio, substituição,
download protegido e purga.

## Guias internas

A área de conteúdo tem uma barra de guias (abaixo de 768 px, uma lista suspensa). Cada guia guarda a
própria tela, rolagem, histórico e o que foi digitado, sem novo login.

| Gesto | O que faz |
|---|---|
| Clique na sidebar | Abre na guia ativa. Se o item já estiver aberto em outra guia, vai para ela |
| Ctrl/Cmd + clique ou clique do meio | Abre numa guia nova. Uma seção já aberta é focada; Início e Configurações ganham outra guia |
| "+" ou Alt+T | Guia nova no Início |
| × na guia, Delete na barra ou Alt+W | Fecha. Com formulário alterado, pede confirmação. A última volta ao Início |
| Alt+1 … Alt+8 | Vai para a guia da posição |
| Setas, Home e End (foco na barra) | Vai para a guia vizinha, a primeira ou a última; Enter ativa a focada |

- **Limite:** 8 guias. A nona é recusada com um aviso.
- **Atalhos:** funcionam também dentro dos campos e são ignorados com um modal ou a gaveta abertos.
  Ctrl/Cmd+T e Ctrl/Cmd+W são do navegador e não são capturados. Alt+número e Alt+letra podem
  colidir com atalhos do navegador ou do macOS: não foram verificados em navegadores reais.
- **Foco:** acompanha a guia ativada. Se estava na barra, na tela que se escondeu ou em lugar
  nenhum, vai para o botão da nova guia (abaixo de 768 px, para a lista suspensa).
- **Endereço e voltar:** a barra de endereço mostra a rota da guia ativa. Abrir uma tela cria uma
  entrada no histórico do navegador; trocar de guia só substitui o endereço. Voltar e avançar do
  navegador valem **só para a guia ativa**, um passo por vez, pelo histórico dela. Se ela não tem
  para onde ir, o navegador é devolvido à entrada onde estava e nada muda, nem para as outras guias.
  Por isso o voltar não atravessa as telas anteriores do SIGP nesta aba (o login, por exemplo): só
  sai do SIGP quando não há entrada da própria página atrás.
- **Recarregar:** a ordem, a rota de cada guia e a ativa ficam no `sessionStorage`
  (`sigp_tabs_v1`: `{version, owner, tabs: [{id, path}], activeId}`), só nesta aba do navegador.
  Nada do que foi digitado é guardado, e os históricos não sobrevivem. O endereço digitado vence: vai
  para a guia que já o mostra ou para a do mesmo item, senão para a ativa. Sem nada salvo, o endereço
  de outra tela abre como segunda guia, depois do Início; `/` com query ou âncora é o próprio Início,
  numa guia só. Uma rota salva que o navegador mudaria (`.`, `..`, barra invertida, ou ponto e barra
  em percent-encoding) é descartada.
- **Sessão:** um 401 em qualquer guia leva a `/entrar?next=<rota ativa>`; depois do login, as guias
  voltam (sem o texto não salvo). "Sair" apaga as guias salvas, e outra conta não as vê.
- **Seção desativada:** as guias dela são fechadas, com um aviso. Quem chega à rota dela depois (link,
  favorito) continua vendo "A seção X está desativada". A desativação feita em outra aba do navegador
  é percebida quando o catálogo é buscado de novo (por exemplo, ao voltar o foco à janela).
- **Endereços:** telas públicas digitadas no endereço ficam fora das guias; rota desconhecida mostra a
  página 404 inteira.

### Por dentro

`frontend/src/tabs/` tem o estado (`reducer.ts`, `useReducer` + contexto em `TabsProvider.tsx`), as
rotas e rótulos (`routes.tsx`, `paths.ts`), o armazenamento (`storage.ts`), os atalhos e o
`useDirtyForm`. Cada guia é um painel com o próprio `createMemoryRouter`, criado uma vez e guardado
fora do estado do React (`routerRegistry.ts`), e continua montado com `hidden`. Como o React Router
não aceita um roteador dentro de outro, o app não usa `BrowserRouter`: `app/AppRoot.tsx` mostra as
guias **ou** as rotas públicas, e `app/address.ts` lê e escreve a barra de endereço. Ele marca em
cada entrada do histórico a posição dela (`{sigp}`), para saber quanto o navegador andou e desfazer
o movimento; não use `window.history` fora dele. O cache do
TanStack Query é um só, então uma gravação numa guia atualiza as outras.

### Como uma tela nova se integra

1. **Rota:** uma tela de seção é coberta pela rota `<seção>/*` de `tabs/routes.tsx` (o `SectionRoute`
   a mostra, inclusive as subrotas). Outra tela privada entra em `TAB_ROUTES`; um prefixo novo, fora
   de `/`, `/configuracoes` e das seções, também em `isAppPath` (`tabs/paths.ts`) e em
   `app/AppRoutes.tsx`.
2. **Rótulo e ícone da guia:** os das seções vêm do catálogo da API. Telas de Configurações entram no
   mapa `SETTINGS_PAGES` de `tabs/paths.ts`; outros casos, em `describePath`.
3. **Formulário:** chame `useDirtyForm(alterado)`, comparando os campos com o valor carregado, e volte
   a `false` ao salvar. Se a tela recarrega dados com o formulário montado, atualize só os campos que
   a pessoa não mexeu (como em `ProfilePage`).
4. **Várias cópias montadas:** ids com `useId`, camadas modais com `Modal`/`ConfirmModal` (somem com a
   guia oculta), título com `useDocumentTitle`, e `useTabActive()` antes de redirecionar, ouvir
   eventos de `window` ou `document` ou rodar um temporizador.

O que **não** fazer: guardar estado da tela fora do componente (variável de módulo, store global), que
as guias passariam a compartilhar; `<a href>` interno ou `window.location`, que recarregam a página e
perdem o que foi digitado em todas as guias (use `Link` e `useNavigate`); ligar uma tela privada a uma
rota pública no mesmo quadro (dentro da guia ela não existe; use `target="_blank"`); e colocar dado de
formulário em `sessionStorage`.

## Como adicionar uma seção nova ao catálogo

Use uma chave em inglês (ex.: `recipes`), que também será o nome da app e da ilustração.

1. **Catálogo** (`sections/registry.py`): acrescente um `Section` na posição em que ele deve
   aparecer na sidebar, com chave, rótulo, descrição de uma linha, nome do ícone SVG e rota.
   `available=False` esconde a seção e faz a API recusar ativá-la.
2. **Migração:** as `choices` de `SectionPreference` vêm do catálogo:
   `python manage.py makemigrations sections`.
3. **App de domínio:** models com `OwnedModel` e viewsets com `OwnedViewSet` e
   `section_key = "recipes"`. Isso já traz o isolamento por dono e os 403 `onboarding_required` e
   `section_inactive`. Endpoint fora do `OwnedViewSet` (ex.: download de arquivo) precisa das
   mesmas permissões, `OnboardingCompleted` e `SectionEnabled`.
   **Registro da app:** entre em `INSTALLED_APPS`, ponha a rota em `core/urls.py` e o nome nas
   listas do `pyproject.toml` (`[tool.mypy] files`, os testes em `overrides` e
   `[tool.coverage.run] source`). Sem as listas, o mypy e a cobertura não olham para a app.
   **Gravação durante a desativação:** as permissões conferem a seção no começo da requisição, e
   isso não basta: ela pode ser desativada antes de a gravação terminar. Todo serviço que escreve
   (criar, editar, excluir e ações) roda dentro de `sections.services.section_write`, que abre a
   transação, trava a linha de `SectionPreference` do dono e recusa com 403 `section_inactive` se a
   seção não estiver ativa. Busque o registro de novo **dentro** do bloco, para não gravar por cima
   de uma exclusão ou de outra edição. A desativação atualiza essa linha antes de contar e apagar,
   então espera a gravação em andamento e nada sobra numa seção desativada.

   ```python
   def delete_recipe(user: User, pk: int) -> None:
       with section_write(user, "recipes"):
           get_object_or_404(Recipe.objects.for_user(user), pk=pk).delete()
   ```
4. **Exclusão dos dados** (obrigatória, D-09): a app diz o que há e como apagar, sempre só do
   usuário informado. Sem isso, desativar a seção não apaga nada.

   ```python
   # recipes/section_data.py
   from accounts.models import User
   from recipes.models import Recipe
   from sections.purge import Impact, PurgeResult, StoredFile


   class RecipeData:
       def impact(self, user: User) -> Impact:
           total = Recipe.objects.for_user(user).count()
           # ``details``: o que o modal mostra. Só contagens, nunca o conteúdo.
           return Impact(records=total, details=(f"{total} receitas",) if total else ())

       def purge(self, user: User) -> PurgeResult:
           recipes = Recipe.objects.for_user(user)
           # Guarde os arquivos antes de apagar os registros. Não os apague aqui:
           # o serviço faz isso depois do commit (``transaction.on_commit``).
           files = tuple(StoredFile(r.photo.storage, r.photo.name) for r in recipes if r.photo)
           rows, _ = recipes.delete()
           return PurgeResult(rows=rows, files=files)


   # recipes/apps.py
   class RecipesConfig(AppConfig):
       name = "recipes"

       def ready(self) -> None:
           from recipes.section_data import RecipeData
           from sections.purge import register_section_data

           register_section_data("recipes", RecipeData())
   ```

   Se a app tiver arquivos, preencha também `files` e `size_bytes` no `Impact`.
5. **Cartão no Início** (RF06): uma função `provider(user) -> CardContent(count, summary)` em
   `recipes/cards.py`, registrada no mesmo `ready()` com
   `dashboard.cards.register_card("recipes", recipe_card)`. Sem registro, a seção não tem cartão. Use
   um número fixo de consultas.
6. **Frontend:** acrescente a chave a `SectionKey` e a rota a `SECTION_PATHS`
   (`frontend/src/app/sections.ts`; o `path` é o mesmo do catálogo); o ícone a
   `src/icons/registry.ts`, se for novo; e a ilustração em `src/illustrations/svg/recipes.svg`,
   registrada em `Illustration.tsx`. Rótulo, ícone, ordem e quem está ativo vêm da API. Quando a
   seção ganhar tela própria, acrescente-a a `PAGES` em `features/sections/SectionRoute.tsx`, e o
   formulário dela usa o `useDirtyForm` ([Guias internas](#guias-internas)). As chaves do TanStack
   Query começam pela chave da seção (`["recipes", ...]`): ao desativar, o app descarta essas
   consultas. Grave com `useSectionWrite` (`features/sections/sectionData.ts`), que também atualiza o
   Início.
7. **Testes:** o catálogo de mentira do Vitest (`src/tests/fakeApi.tsx`), as listas e contagens dos
   testes de `sections/tests/` e do frontend e E2E que citam as 11 seções comuns (o catálogo do dono
   tem ainda Finanças, restrita com `owner_only=True`), e testes da app para o
   impacto e a purga (inclusive que os dados de outro usuário ficam intactos). O teste
   `sections/tests/test_registry.py` acusa rota, ícone ou ilustração faltando no frontend.
   Depois: `npm run design:build --prefix frontend` (ícone ou ilustração nova).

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

O E2E faz o build da SPA e sobe o Django e o Vite em `127.0.0.1:8000` e `:5173` (as portas
precisam estar livres; pare a stack do Compose). O Django sobe com `testserver`, num banco
descartável (`test_sigp_e2e`), com o Hermes simulado, a leitura por IA ligada e o modelo de
`frontend/e2e/ai-models.json`: as contas dos testes **não** entram no banco de desenvolvimento nem
consomem códigos dele. As fotos enviadas vão para uma pasta temporária, não para `media/`. Ele também liga o Google simulado, então o E2E não precisa de credenciais
nem de internet. As telas são testadas no Vite; `e2e/spa-shell.spec.ts` testa a página servida pelo
Django (tema e CSP).

A única conta pronta é a do dono das Finanças, da fixture `frontend/e2e/finances-owner.json`
(superusuário `SIGP9999`, senha de teste de `e2e/support.ts`, carregada pelo `testserver`). O código
é alto de propósito: a suíte cria mais de 99 contas, e um `SIGP99` colidiria com os códigos da
sequence. O E2E liga a Pluggy simulada e define `FINANCES_OWNER_CODE=SIGP9999`. As jornadas J17 e
J18 (`e2e/finances.spec.ts`) usam essa conta única, então rodam uma só vez, em série, no projeto
`financas-dono`, trocando entre 375, 768 e 1280 px; precisam de um banco novo. A J18 lê o que a J17
sincronizou e não roda sozinha.

Para testar uma stack já no ar, informe `E2E_BASE_URL=http://127.0.0.1:5173` (e, se o Django não
estiver em `:8000`, `E2E_DJANGO_URL`). Nesse caso, rode `npm run build --prefix frontend` **antes**
de `docker compose up`, para o Django servir a SPA.

**Atenção:** contra uma stack no ar, o E2E **cria contas no banco dela** e consome códigos. Use um
projeto Compose descartável (com a stack principal parada) e apague-o depois:

```bash
docker compose stop
GOOGLE_OAUTH_SIMULATED=true PLUGGY_SIMULATED=true FINANCES_OWNER_CODE=SIGP9999 \
  HERMES_SIMULATED=true AI_ENABLED=True HEALTH_AI_ENABLED=True \
  docker compose -p sigp_e2e up -d --build app frontend db
curl --retry 90 --retry-delay 2 --retry-all-errors -sf http://127.0.0.1:5173/health/   # espera migrar
docker compose -p sigp_e2e exec app python manage.py loaddata frontend/e2e/finances-owner.json \
  frontend/e2e/ai-models.json
E2E_BASE_URL=http://127.0.0.1:5173 npm run test:e2e --prefix frontend
docker compose -p sigp_e2e down -v
docker compose start
```

A stack precisa estar limpa: os pedidos de recuperação dos testes contam no limite de 5 por
endereço. O link é lido de `./.mail/` (ou de `E2E_MAIL_DIR`).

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
npm run design:check --prefix frontend                 # design-system.html atualizado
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

## Design system

A referência visual é [`design_system/design-system.html`](design_system/design-system.html):
tokens, ícones, ilustrações e componentes nos dois temas. Ela é gerada a partir do código; depois
de mudar token, componente ou SVG, rode `npm run design:build --prefix frontend` e versione o
arquivo.

### Tokens

`frontend/src/styles/tokens.css` é a **única** fonte de cores (PRD §12.2). Os blocos `light` e
`dark` definem `--color-*`, e o Tailwind gera os utilitários (`bg-bg`, `text-muted`,
`border-border-strong`, `bg-primary`…). A paleta, as sombras e os raios padrão do Tailwind foram
removidos. Raios, sombras, fontes, curvas e durações vêm do EngendrarSystem; use as durações como
`duration-(--duration-hover)`.

Cor literal fora de `tokens.css` falha no ESLint (TS/TSX) e no Vitest (CSS, TS/TSX e SVG).
Outros testes calculam o contraste dos pares e comparam os valores com as tabelas da PRD. O
ajuste de cor é feito na PRD e no `tokens.css`, juntos.

As cores de estado (`danger`, `success`, `warning`) vão sempre com ícone e texto, sobre `bg` ou
`surface`: o alerta não atinge 4,5:1 sobre `surface-soft`.

### Componentes

Ficam em `frontend/src/components/`, um por arquivo, com TSDoc: `Button`, `IconButton`, `Input`,
`Textarea`, `Select`, `Checkbox`, `Switch`, `Card`, `List` (tabela que vira cartões abaixo de
768 px), `Badge`, `Modal`, `ConfirmModal`, `Toast` (`ToastProvider` e `useToast`), `EmptyState`,
`Pagination`, `Sidebar`, `Topbar`, `TabBar`, `Avatar`, `ImageUpload`, `FileUpload`, `Spinner` e
`LoadError`. O layout interno é o
`app/AppShell.tsx`: sidebar fixa a partir de 1024 px e gaveta abaixo disso; a `TabBar` fica na topbar.

Camada modal nova usa o hook `hooks/useDialog.ts` (foco preso, Esc e devolução do foco). Cada tela
define o título com `hooks/useDocumentTitle.ts`.

### SVGs

- **Ícones:** `<Icon name="bell" />` (`src/icons/`), em 16, 20 ou 24 px, com `label` quando o ícone
  tiver significado. Para um ícone novo, importe-o do Lucide em `src/icons/registry.ts`; o ESLint
  barra `lucide-react` fora dessa pasta. Se o Lucide não tiver, desenhe-o ali (grade de 24 px, traço
  de 2 px, cantos arredondados). O ícone de cada seção vem do catálogo do backend
  (`sections/registry.py`); um nome desconhecido vira o ícone `info`.
- **Logo e ilustrações:** arquivos em `src/illustrations/svg/`, com `viewBox`, sem `width`/`height`
  e só com `currentColor` ou `var(--color-*)`. São importados com `?react` e otimizados pelo SVGO
  no build (`svgr.config.ts`). Use-os por `<Illustration name="todos" />` e `<Logo />`.

### Tema

O Django já entrega `<html data-theme="…">`: o do usuário logado (`User.theme`) ou, sem sessão, o do
cookie `sigp_theme`. O botão da topbar e "Tema escuro" (Configurações → Foto e tema) aplicam na hora
em todas as guias; com sessão, também gravam na conta. Se a gravação falhar, a tela volta ao tema
anterior e avisa. No login vale o tema da conta (mesmo que o navegador mostrasse outro); ao sair, o
navegador continua com o último.

## Comandos do projeto

| Comando | O que faz |
|---|---|
| `manage.py wait_for_db [--timeout 60]` | Espera o banco aceitar conexões |
| `manage.py migrate_with_lock` | `migrate` e `createcachetable` sob `pg_advisory_lock` (usado pelo `entrypoint.sh`) |
| `manage.py check_first_user` | Falha se o `SIGP01` não for superusuário |
| `manage.py sync_finances` | Sincroniza o Open Finance do dono ([Finanças](#finanças)); para o cron diário |
| `manage.py ai_model add\|list\|set-default\|remove` | Catálogo de modelos de IA |
| `manage.py ai_check <código>` | Confere o destino de IA de uma pessoa e que ele não tem ferramentas nem skills |

## Estrutura

```text
core/      projeto Django (settings único, rotas)
base/      models base, isolamento por dono, arquivos privados, erros da API, health, página da SPA
accounts/  usuário, código SIGP, login, Google (allauth e simulador), perfil e foto, /api/v1/auth/ e /me/
sections/  catálogo, escolha das seções, trava de escrita, exclusão de dados, /api/v1/sections/
dashboard/ cartões do Início e o contrato que cada seção registra, /api/v1/dashboard/
todos/     lista de tarefas, /api/v1/todos/
shopping/  lista de compras, /api/v1/shopping/
income/    renda mensal (salário), /api/v1/income/
health/    exames, laudos privados, resultados, histórico e comparações, /api/v1/health/
documents/ documentos privados (envio, download protegido), /api/v1/documents/
bookmarks/ links úteis, /api/v1/bookmarks/
wishlist/  lista de desejos, /api/v1/wishlist/
reminders/ lembretes (vencimento e situação), /api/v1/reminders/
finances/  Open Finance do dono: models, providers/ (Pluggy e simulador), sync, /api/v1/finances/
ai/        catálogo de modelos, consentimentos, limites e uso; providers/ (Hermes e simulador), /api/v1/ai/
frontend/  SPA (Vite)
  src/app/            rotas, endereço, layout interno e provedores
  src/tabs/           guias internas
  src/components/     componentes do design system
  src/icons/          Icon e registro de ícones
  src/illustrations/  logo e ilustrações em SVG
  src/features/       sessão, Google, catálogo e dados de seção, perfil, foto, tema,
                      cartões do Início, tarefas, compras, renda, exames, documentos, links,
                      desejos, lembretes, finanças e IA
  src/pages/          telas
  src/styles/         tokens.css e estilos base
  src/lib/            cliente da API, tema, contraste e format.ts (moeda e datas em pt-BR)
design_system/  referência visual gerada
scripts/        checagens do projeto
```

Toda app de domínio usa `OwnedModel` e `OwnedViewSet` (`base/`), que filtram por dono.
Regras de negócio ficam em `services.py`.
