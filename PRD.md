# PRD — SIGP: Sistema Inteligente de Gestão Pessoal

> **Versão:** 1.11 (Sprint 9C e D-44: potência média/alta, cotas de 5 horas e semana, compartilhamento do Go desligado; checklist de pendências)
> **Data:** 2026-12-28
> **Status:** todas as 44 decisões tomadas pelo autor (seção 21.1); nenhuma pendente (seção 21.2); checklist de pendências de execução na §21.2.
> **Domínio de produção previsto:** `sigpbr.com.br` `[A VALIDAR]`
> **Stack núcleo:** Backend Python 3.15 · Django 6.1 · Django REST Framework · PostgreSQL 18 · django-allauth headless (Google) — Frontend React 19 · TypeScript 6.0 · Vite 8 · Tailwind CSS 4 · ícones Lucide e ilustrações em SVG — Infra Docker Compose (dev) · Docker Swarm + Traefik (prod)

---

## Índice

- [Sobre este documento](#sobre-este-documento)
- [0. Preparação do ambiente pelo agente](#0-preparação-do-ambiente-pelo-agente)

**[Parte 1 — Visão geral, objetivos, usuários e escopo](#parte-1--visão-geral-objetivos-usuários-e-escopo)**

- [1. Visão geral e objetivos](#1-visão-geral-e-objetivos)
  - [1.1 Problema](#11-problema)
  - [1.2 Objetivo do produto](#12-objetivo-do-produto)
  - [1.3 Objetivos técnicos](#13-objetivos-técnicos)
  - [1.4 Métricas de sucesso](#14-métricas-de-sucesso)
- [2. Usuários e personas](#2-usuários-e-personas)
- [3. Escopo](#3-escopo)
  - [3.1 Dentro do escopo (V1)](#31-dentro-do-escopo-v1)
  - [3.2 Fora do escopo (V1)](#32-fora-do-escopo-v1)
  - [3.3 Premissas e restrições](#33-premissas-e-restrições)
- [4. Limitações da análise](#4-limitações-da-análise)
- [5. Referências analisadas](#5-referências-analisadas)
  - [5.1 SCSI (github.com/pycodebr/scsi, branch main, commit aaddb90, 2026-06-25)](#51-scsi-githubcompycodebrscsi-branch-main-commit-aaddb90-2026-06-25)
  - [5.2 SIGP antigo (sigp-7bbf1.web.app, análise do código público)](#52-sigp-antigo-sigp-7bbf1webapp-análise-do-código-público)
  - [5.3 EngendrarSystem (github.com/LeandroFernandess/EngendrarSystem)](#53-engendrarsystem-githubcomleandrofernandessengendrarsystem)
  - [5.4 Mobbin (padrões de interação)](#54-mobbin-padrões-de-interação)
  - [5.5 Awwwards](#55-awwwards)
  - [5.6 Pluggy Passport (documentação e teste de 2026-12-24)](#56-pluggy-passport-documentação-e-teste-de-2026-12-24)

**[Parte 2 — Requisitos](#parte-2--requisitos)**

- [6. Requisitos funcionais](#6-requisitos-funcionais)
  - [RF01 — Cadastro e autenticação](#rf01--cadastro-e-autenticação)
  - [RF02 — Código sequencial do usuário](#rf02--código-sequencial-do-usuário)
  - [RF03 — Seções escolhidas pelo usuário](#rf03--seções-escolhidas-pelo-usuário)
  - [RF04 — Layout e perfil](#rf04--layout-e-perfil)
  - [RF05 — Configurações da conta (seção obrigatória)](#rf05--configurações-da-conta-seção-obrigatória)
  - [RF06 — Início](#rf06--início)
  - [RF07 — Lista de tarefas (todos)](#rf07--lista-de-tarefas-todos)
  - [RF08 — Compras (shopping)](#rf08--compras-shopping)
  - [RF09 — Renda mensal (income)](#rf09--renda-mensal-income)
  - [RF10 — Exames médicos e controles (health)](#rf10--exames-médicos-e-controles-health)
  - [RF11 — Documentos (documents)](#rf11--documentos-documents)
  - [RF12 — Links úteis (bookmarks)](#rf12--links-úteis-bookmarks)
  - [RF13 — Senhas (vault)](#rf13--senhas-vault)
  - [RF14 — Lista de desejos (wishlist)](#rf14--lista-de-desejos-wishlist)
  - [RF15 — Lembretes (reminders)](#rf15--lembretes-reminders)
  - [RF16 — Seção IA: chat e histórico (ai)](#rf16--seção-ia-chat-e-histórico-ai)
  - [RF17 — Privacidade e dados pessoais (LGPD)](#rf17--privacidade-e-dados-pessoais-lgpd)
  - [RF18 — Guias internas](#rf18--guias-internas)
  - [RF19 — Assistente contextual em todas as seções](#rf19--assistente-contextual-em-todas-as-seções)
  - [RF20 — Melhorias do sistema pelo SIGP01](#rf20--melhorias-do-sistema-pelo-sigp01)
  - [RF21 — Autenticação em dois fatores (2FA)](#rf21--autenticação-em-dois-fatores-2fa)
  - [RF22 — Estudos: livros e modo leitura (studies)](#rf22--estudos-livros-e-modo-leitura-studies)
  - [RF23 — Administração do sistema pelo SIGP01](#rf23--administração-do-sistema-pelo-sigp01)
  - [RF24 — Finanças (finances)](#rf24--finanças-finances)
- [7. Requisitos não funcionais](#7-requisitos-não-funcionais)

**[Parte 3 — Dados, regras, arquitetura e apps](#parte-3--dados-regras-arquitetura-e-apps)**

- [8. Stack e versões confirmadas](#8-stack-e-versões-confirmadas)
  - [Backend](#backend)
  - [Frontend](#frontend)
  - [Infra](#infra)
  - [8.1 Ferramentas de qualidade (D-17, decidida)](#81-ferramentas-de-qualidade-d-17-decidida)
- [9. Arquitetura e organização](#9-arquitetura-e-organização)
  - [9.1 Visão de camadas](#91-visão-de-camadas)
  - [9.2 Fluxo de uma requisição privada da API](#92-fluxo-de-uma-requisição-privada-da-api)
  - [9.3 Árvore de diretórios proposta](#93-árvore-de-diretórios-proposta)
  - [9.4 Apps do backend e módulos do frontend](#94-apps-do-backend-e-módulos-do-frontend)
  - [9.5 Rotas](#95-rotas)
- [10. Modelo de dados](#10-modelo-de-dados)
  - [10.1 Models abstratas base](#101-models-abstratas-base)
  - [10.2 Entidades](#102-entidades)
  - [10.3 Diagrama ER](#103-diagrama-er)
- [11. Regras de negócio transversais](#11-regras-de-negócio-transversais)
  - [11.1 Isolamento por dono (inegociável)](#111-isolamento-por-dono-inegociável)
  - [11.2 Convenções de domínio](#112-convenções-de-domínio)

**[Parte 4 — Design system e jornadas](#parte-4--design-system-e-jornadas)**

- [12. Design system](#12-design-system)
  - [12.1 Fonte da verdade (D-01, decidida em 2026-12-16)](#121-fonte-da-verdade-d-01-decidida-em-2026-12-16)
  - [12.2 Tokens de cor](#122-tokens-de-cor)
  - [12.3 Como consumir o design system](#123-como-consumir-o-design-system)
  - [12.4 Interface baseada em SVG](#124-interface-baseada-em-svg)
  - [12.5 Responsividade](#125-responsividade)
  - [12.6 Wireframe conceitual — layout interno](#126-wireframe-conceitual--layout-interno)
- [13. Jornadas da interface](#13-jornadas-da-interface)
  - [13.1 Fluxo de autenticação](#131-fluxo-de-autenticação)
  - [13.2 Jornadas](#132-jornadas)

**[Parte 5 — Configuração local, segurança e deploy](#parte-5--configuração-local-segurança-e-deploy)**

- [14. Configuração local](#14-configuração-local)
  - [14.1 Pré-requisitos](#141-pré-requisitos)
  - [14.2 Execução em desenvolvimento](#142-execução-em-desenvolvimento)
  - [14.3 docker-compose.yml (desenvolvimento, referência)](#143-docker-composeyml-desenvolvimento-referência)
  - [14.4 Login com Google em desenvolvimento](#144-login-com-google-em-desenvolvimento)
  - [14.5 Variáveis de ambiente](#145-variáveis-de-ambiente)
- [15. Segurança](#15-segurança)
  - [15.1 Autenticação, sessão e CSRF](#151-autenticação-sessão-e-csrf)
  - [15.2 Login com Google (ponto crítico 4)](#152-login-com-google-ponto-crítico-4)
  - [15.3 Cofre de senhas (ponto crítico 1)](#153-cofre-de-senhas-ponto-crítico-1)
  - [15.4 Arquivos privados (ponto crítico 2)](#154-arquivos-privados-ponto-crítico-2)
  - [15.5 Dados sensíveis e LGPD (ponto crítico 3)](#155-dados-sensíveis-e-lgpd-ponto-crítico-3)
  - [15.6 Django Admin (RF23)](#156-django-admin-rf23)
  - [15.7 Cabeçalhos e CSP](#157-cabeçalhos-e-csp)
  - [15.8 Ameaças principais e mitigação](#158-ameaças-principais-e-mitigação)
  - [15.9 Leitura de laudos por IA (D-28)](#159-leitura-de-laudos-por-ia-d-28)
  - [15.10 IA: Hermes, OpenCode, privacidade e segurança (RF16, RF19, RF20, RF22, RF23, RF10.3)](#1510-ia-hermes-opencode-privacidade-e-segurança-rf16-rf19-rf20-rf22-rf23-rf103)
  - [15.11 Integração financeira (RF24)](#1511-integração-financeira-rf24)
- [16. Plano de deploy (Docker Swarm + Traefik)](#16-plano-de-deploy-docker-swarm--traefik)
  - [16.1 Estado atual da infraestrutura (fatos de 2026-12-16 [A VALIDAR antes da Sprint 13])](#161-estado-atual-da-infraestrutura-fatos-de-2026-12-16-a-validar-antes-da-sprint-13)
  - [16.2 Topologia de produção](#162-topologia-de-produção)
  - [16.3 Imagem e serviços do docker-stack.yml](#163-imagem-e-serviços-do-docker-stackyml)
  - [16.4 TLS e certificados via Traefik](#164-tls-e-certificados-via-traefik)
  - [16.5 Migrations e arquivos estáticos](#165-migrations-e-arquivos-estáticos)
  - [16.6 Passo a passo do primeiro deploy (resumo; o detalhe vai em docs/deploy.md)](#166-passo-a-passo-do-primeiro-deploy-resumo-o-detalhe-vai-em-docsdeploymd)
  - [16.7 Atualizações e rollback](#167-atualizações-e-rollback)
  - [16.8 Backup e restauração](#168-backup-e-restauração)
  - [16.9 Custos mensais estimados](#169-custos-mensais-estimados)
  - [16.10 Logs e monitoramento](#1610-logs-e-monitoramento)

**[Parte 6 — Critérios de aceite e sprints](#parte-6--critérios-de-aceite-e-sprints)**

- [17. Critérios de aceite](#17-critérios-de-aceite)
- [18. Sprints de desenvolvimento](#18-sprints-de-desenvolvimento)
  - [18.1 Regras para todas as sprints](#181-regras-para-todas-as-sprints)
  - [18.2 Cobertura dos requisitos por sprint](#182-cobertura-dos-requisitos-por-sprint)
  - [Sprint 0 — Fundação do projeto](#sprint-0--fundação-do-projeto)
  - [Sprint 1 — Design system, SVG e layout base](#sprint-1--design-system-svg-e-layout-base)
  - [Sprint 2 — Autenticação local e código SIGP](#sprint-2--autenticação-local-e-código-sigp)
  - [Sprint 3 — Login com Google, definir senha e vínculo](#sprint-3--login-com-google-definir-senha-e-vínculo)
  - [Sprint 4 — Seções, onboarding, sidebar e Início](#sprint-4--seções-onboarding-sidebar-e-início)
  - [Sprint 4B — Guias internas](#sprint-4b--guias-internas)
  - [Sprint 5 — Foto de perfil, tema e infraestrutura de arquivos privados](#sprint-5--foto-de-perfil-tema-e-infraestrutura-de-arquivos-privados)
  - [Sprint 5B — Finanças (Open Finance via Pluggy Passport)](#sprint-5b--finanças-open-finance-via-pluggy-passport)
  - [Sprint 5C — Investimentos, empréstimos e patrimônio (extensão do RF24)](#sprint-5c--investimentos-empréstimos-e-patrimônio-extensão-do-rf24)
  - [Sprint 6 — Lista de tarefas e Compras](#sprint-6--lista-de-tarefas-e-compras)
  - [Sprint 7 — Links úteis e Lista de desejos](#sprint-7--links-úteis-e-lista-de-desejos)
  - [Sprint 8 — Renda mensal e Lembretes](#sprint-8--renda-mensal-e-lembretes)
  - [Sprint 9 — Documentos](#sprint-9--documentos)
  - [Sprint 9B — Exames médicos e histórico de resultados](#sprint-9b--exames-médicos-e-histórico-de-resultados)
  - [Sprint 9C — Base de IA e leitura de laudos](#sprint-9c--base-de-ia-e-leitura-de-laudos)
  - [Sprint 9D — Estudos: biblioteca, leitor e modo leitura](#sprint-9d--estudos-biblioteca-leitor-e-modo-leitura)
  - [Sprint 10 — Senhas (cofre cifrado)](#sprint-10--senhas-cofre-cifrado)
  - [Sprint 10B — Autenticação em dois fatores](#sprint-10b--autenticação-em-dois-fatores)
  - [Sprint 11 — Privacidade: exportação e exclusão de conta](#sprint-11--privacidade-exportação-e-exclusão-de-conta)
  - [Sprint 11B — Seção IA: chat e histórico](#sprint-11b--seção-ia-chat-e-histórico)
  - [Sprint 11C — Assistente contextual em todas as seções](#sprint-11c--assistente-contextual-em-todas-as-seções)
  - [Sprint 11D — Melhorias do sistema pelo SIGP01](#sprint-11d--melhorias-do-sistema-pelo-sigp01)
  - [Sprint 11E — Estudos: tradução por IA](#sprint-11e--estudos-tradução-por-ia)
  - [Sprint 11F — Administração do SIGP01 e agente pessoal](#sprint-11f--administração-do-sigp01-e-agente-pessoal)
  - [Sprint 12 — Endurecimento, acessibilidade e desempenho](#sprint-12--endurecimento-acessibilidade-e-desempenho)
  - [Sprint 13 — Deploy em produção com Docker Swarm + Traefik](#sprint-13--deploy-em-produção-com-docker-swarm--traefik)

**[Parte 7 — Riscos, decisões e qualidade](#parte-7--riscos-decisões-e-qualidade)**

- [19. Riscos](#19-riscos)
- [20. Fora do escopo e ideias futuras](#20-fora-do-escopo-e-ideias-futuras)
- [21. Decisões](#21-decisões)
  - [21.1 Decididas](#211-decididas)
  - [21.2 Pendentes](#212-pendentes)
- [22. Checklist final de qualidade](#22-checklist-final-de-qualidade)
- [23. Matriz de cobertura do pedido](#23-matriz-de-cobertura-do-pedido)
- [24. Glossário](#24-glossário)
- [25. Histórico de versões](#25-histórico-de-versões)

---

## Sobre este documento

Este PRD é a fonte única de verdade do SIGP. Ele foi escrito para ser implementado sprint a sprint por uma pessoa ou por um agente de IA, sem adivinhação. Cite-o (`@PRD.md`) em todo prompt de execução de sprint.

**Convenções**

- Texto, interface e documentação: português do Brasil. Nomes técnicos (apps, models, componentes, campos, variáveis, comandos, commits): inglês.
- Diagramas em Mermaid. Tarefas e critérios de aceite em checklist `- [ ]`, que só é marcado com evidência da própria execução.
- **Fato** = observado numa fonte citada. **Proposta** = recomendação deste PRD, que vale até ser revista. `[A VALIDAR]` = informação ainda não confirmada (versão, preço, limite ou comportamento de serviço).
- Uma decisão pendente (`D-xx`) bloqueia as tarefas que a citam até ser respondida.
- A ordem das partes segue a estrutura obrigatória do pedido (7 partes). As 14 seções do formato do prompt refinado estão todas dentro delas. A matriz de cobertura está na seção 23.

## 0. Preparação do ambiente pelo agente

**Antes da Sprint 0, e de novo no início de cada sprint, o agente DEVE verificar o ambiente e instalar o que faltar para cumprir este PRD, sem pedir que o autor faça isso manualmente.** A verificação lê este documento e compara o que ele exige com o que existe na máquina: runtimes e ferramentas do sistema (tabela abaixo), dependências Python e JavaScript (seções 8 e 8.1), serviços do Docker Compose (seção 14.3), hooks de qualidade (seção 8.1) e as variáveis do `.env` (seção 14.5). Para cada item, o agente roda o comando de verificação. Se o item faltar ou estiver numa versão incompatível, instala pelo método indicado e roda a verificação de novo até ela passar. Dependências Python vão sempre para a `.venv` (`pip install -r requirements.txt -r requirements-dev.txt`), nunca para o Python global. Dependências JavaScript vão para `frontend/node_modules` com `npm ci`, nunca com instalação global. Ferramentas de sistema no Mac seguem a convenção da máquina: Homebrew e Docker Desktop ficam onde já estão; CLIs e runtimes avulsos (Python, Node) vão para `~/Projetos/Biblioteca e utilitários` com symlink, conforme o `README.md` dessa pasta. Se uma instalação exigir `sudo`, conta paga, credencial (ex.: OAuth Client do Google, token do Cloudflare) ou mudança fora da pasta do projeto, o agente para e pede autorização ao autor, dizendo exatamente o que vai instalar e onde. O resultado (ferramenta, versão encontrada, ação tomada) fica registrado no bloco "Decisões da execução" da sprint. O agente nunca marca uma tarefa como concluída sem esse ambiente verificado.

| Ferramenta | Verificação | Versão exigida | Instalação se faltar |
|---|---|---|---|
| Python | `python3.15 --version` | 3.15.x | Árvore de ferramentas (`uv python install 3.15`) ou `brew install python@3.15` |
| Node.js + npm | `node --version` e `npm --version` | Node 26 LTS (26.15.0 encontrado em 2026-12-16), npm 12 | Árvore de ferramentas (`nodejs/`), seguindo o README dela |
| Git | `git --version` | qualquer recente | `brew install git` |
| Docker + Compose | `docker --version` e `docker compose version` | Engine ≥ 29, Compose v5 (versões encontradas em 2026-12-16) | Docker Desktop (pedir autorização) |
| GitHub CLI | `gh --version` e `gh auth status` | qualquer recente | `brew install gh` + `gh auth login` (o autor executa com `! gh auth login`) |
| Dependências Python | `pip check` dentro da `.venv` | versões fixas de `requirements*.txt` | `pip install -r requirements.txt -r requirements-dev.txt` |
| Dependências do frontend | `npm ls --prefix frontend` sem erros | versões fixas do `frontend/package-lock.json` | `npm ci --prefix frontend` |
| Navegador dos testes E2E | `npx --prefix frontend playwright --version` e o Chromium instalado | do `package.json` | `npx --prefix frontend playwright install chromium` |
| Hooks de qualidade | `pre-commit --version` e `pre-commit run --all-files` | seção 8.1 | `pre-commit install` (vem da `.venv`) |
| PostgreSQL | `docker compose ps db` com status `healthy` | 18 | `docker compose up -d db` |
| `.env` | todas as chaves do `.env.example` presentes | — | copiar do `.env.example` e gerar os valores locais (ex.: `DJANGO_SECRET_KEY`, chave Fernet de dev); nunca inventar credenciais externas |

# Parte 1 — Visão geral, objetivos, usuários e escopo

## 1. Visão geral e objetivos

### 1.1 Problema

Quem organiza a vida pessoal (tarefas, compras, renda, exames, documentos, senhas, lembretes) costuma usar várias ferramentas soltas ou um sistema próprio frágil. A versão antiga do SIGP (Firebase, JavaScript no navegador) cobre parte disso, mas tem falhas que impedem a evolução:

- **Fato:** as senhas da seção Senhas ficam em Base64 (`btoa`/`atob` em `PasswordsModule.js`), o que não é criptografia.
- **Fato:** o código do usuário é gerado no navegador, lendo todos os usuários e somando 1 ao maior número. Se der erro, o código vira os 3 últimos dígitos de `Date.now()` (`UserService.generateNextUsername`). Dois cadastros simultâneos podem receber o mesmo código.
- **Fato:** não há seções configuráveis por usuário. O menu é fixo.

### 1.2 Objetivo do produto

Entregar um sistema web multiusuário em que cada pessoa:

1. cria a conta com usuário e senha ou com Google e recebe um código próprio (`SIGP01`, `SIGP02`…);
2. escolhe quais seções quer usar e muda a escolha quando quiser;
3. trabalha em várias guias internas ao mesmo tempo, com uma única sessão;
4. registra os próprios dados com isolamento total entre usuários, e os dados sensíveis (senhas, documentos, exames) ficam protegidos;
5. conta com um assistente de IA em todas as telas, que explica, consulta e altera os dados dela com confirmação (RF16, RF19);
6. lê e traduz livros em PDF num modo de leitura confortável (RF22);
7. protege a conta com segundo fator (app autenticador ou passkey) nas ações sensíveis (RF21).

O autor, como `SIGP01`, também administra o sistema sem acesso aos dados privados dos usuários (RF23) e pede melhorias no próprio sistema pela interface (RF20).

### 1.3 Objetivos técnicos

- **Backend Django** com recursos nativos onde eles existem (ORM, `django.contrib.auth`, sessões, CSRF, admin, formulários de senha) e uma API REST em Django REST Framework (D-25, decidida) consumida pelo frontend.
- **Frontend SPA** em React + TypeScript + Tailwind, com a interface inteira baseada em SVG (ícones, logo, ilustrações, estados vazios).
- **Mesma origem:** o Django serve a SPA e a API no mesmo domínio, o que mantém sessão por cookie e CSRF simples (D-26, decidida).
- Isolamento por dono (`owner`) em toda model de negócio, verificado por testes de acesso cruzado.
- Deploy reproduzível em Docker Swarm + Traefik, no modelo do SCSI, com backup e restauração testados.

### 1.4 Métricas de sucesso

| ID | Métrica | Meta | Como medir |
|---|---|---|---|
| M1 | Testes de acesso cruzado | 100% dos endpoints privados cobertos e passando | `python manage.py test` + matriz da seção 18 |
| M2 | Colisão de código de usuário | 0 colisões em teste de concorrência | teste `accounts.tests.test_user_code_concurrency` |
| M3 | Segredos do cofre em texto puro no banco | 0 | teste que lê a coluna crua e procura o valor original |
| M4 | Onboarding | conta criada → seções escolhidas → primeira tela de seção em até 3 telas | teste E2E (Playwright) |
| M5 | Restauração de backup | restore completo testado antes do go-live e depois 1×/mês | runbook (seção 16.8) |
| M6 | Tempo de resposta da API | p95 < 300 ms nas listas com 1.000 registros por usuário `[A VALIDAR]` | teste de carga simples na Sprint 12 |
| M7 | Carga inicial da SPA | JavaScript inicial ≤ 200 KB comprimido; LCP < 2,5 s em 4G simulado `[A VALIDAR]` | relatório do build + Lighthouse na Sprint 12 |

## 2. Usuários e personas

O SIGP tem **um único perfil funcional: o titular da conta**. Não há papéis, equipes nem compartilhamento entre usuários nesta versão. O superusuário (`SIGP01`, conta do autor) usa o sistema como qualquer pessoa e, além disso, administra o sistema no Django Admin sem ver dados privados (RF23, seção 15.6), pede melhorias pela interface (RF20) e tem como agente o próprio Hermes pessoal (seção 15.10.2).

| Persona | Perfil | Necessidade principal | Seções prováveis |
|---|---|---|---|
| **P1 — Organizador do dia a dia** | Usa o celular, quer rapidez | Tarefas, compras e lembretes à mão | Lista de tarefas, Compras, Lembretes |
| **P2 — Controle financeiro e de saúde** | Usa o desktop com várias guias abertas, registra com cuidado | Renda, exames e documentos guardados com segurança | Renda mensal, Exames médicos e controles, Documentos |
| **P3 — Usuário vindo do Google** | Não quer criar mais uma senha | Entrar com um clique | Qualquer uma, com menos atrito |
| **P4 — Leitor e estudante** | Lê livros longos no notebook ou no tablet, às vezes em outro idioma | Ler sem cansar a vista e traduzir trechos | Estudos, IA |

## 3. Escopo

### 3.1 Dentro do escopo (V1)

- Cadastro e login local (usuário = código SIGP + senha), login com Google sem senha, opção de definir senha para contas criadas pelo Google, vínculo do Google a uma conta local, recuperação de senha e logout (RF01).
- Código sequencial e imutável do usuário (RF02).
- Escolha de seções no onboarding e nas configurações; desativar apaga os dados da seção (RF03).
- Sidebar com as seções ativas, foto de perfil, tema claro ou escuro (RF04).
- Configurações da conta como seção obrigatória (RF05) e uma tela Início mínima (RF06).
- Nove seções de domínio: Lista de tarefas, Compras, Renda mensal, Exames médicos e controles, Documentos, Links úteis, Senhas, Lista de desejos e Lembretes (RF07 a RF15).
- Privacidade (LGPD): consentimento, exportação e exclusão da conta (RF17).
- Guias internas ao lado da sidebar, com estado próprio, sob a mesma sessão (RF18).
- Seção IA com chat e histórico (RF16), assistente contextual em todas as seções (RF19), melhorias do sistema pelo `SIGP01` via pull request (RF20) e leitura de laudos por IA (RF10.3).
- Autenticação em dois fatores por app autenticador ou chave de acesso (passkey), com códigos de recuperação (RF21, D-38).
- Seção Estudos: livros em PDF, modo leitura e tradução por IA (RF22).
- Seção Finanças (`finances`, RF24), só para o `SIGP01`: contas, extrato, cartões, faturas fechadas, parcelamentos, investimentos, empréstimos e patrimônio estimado do Open Finance do próprio autor, lidos do Pluggy Passport.
- Administração do sistema pelo `SIGP01` no Django Admin, sem dados privados dos usuários (RF23).
- Interface em React + TypeScript + Tailwind, baseada em SVG (RNF13).
- Docker Compose para desenvolvimento, Docker Swarm + Traefik para produção, backup e restauração.

### 3.2 Fora do escopo (V1)

- Multi-tenant e Celery/RabbitMQ/Redis (especificação técnica). A especificação original também deixava agentes de IA de fora; o autor trouxe a IA para o escopo em 2026-12-16 (D-02 revista, D-29), sempre sem fila assíncrona no servidor do SIGP (o trabalho longo do RF20 roda no GitHub Actions).
- Funcionalidades do SIGP antigo que não estão nos requisitos: Gastos (fixos e de crédito), Relatório financeiro, Anotações, Treinos (musculação e corrida), Suporte e preferências de notificação por e-mail (seção 20).
- Migração de dados do SIGP antigo (Firebase) para o novo sistema (D-15).
- Notificações por e-mail ou push de lembretes (sem fila assíncrona em V1).
- Open Finance para os demais usuários, outros bancos e uso comercial (exigiria plano pago do agregador e consentimento por pessoa; seção 20).
- Aplicativo móvel nativo. A V1 é web responsiva.

### 3.3 Premissas e restrições

- O projeto nasce do zero em `/Users/leandro/Projetos/Testes`. Hoje a pasta tem só `CHECKLIST.md`, `prompt_refinado.md` e este PRD, e ainda não é um repositório Git.
- Uma única instância de produção (um nó Swarm) numa VPS Hostinger com Ubuntu, atrás do Cloudflare. Essa VPS já existe `[A VALIDAR]`.
- Um único `settings.py`, que lê `.env` e Docker secrets (padrão do SCSI).
- Um único repositório com backend na raiz e frontend em `frontend/`.
- Nada de dependência nova sem registro em "Decisões da execução" da sprint que a introduzir.

## 4. Limitações da análise

| Fonte ou item | Situação | O que foi feito no lugar |
|---|---|---|
| `design_system/design-system.html` do projeto | **Não existe** em `/Users/leandro/Projetos/Testes` (conferido em 2026-12-16). | D-01 decidida: o arquivo é criado na Sprint 1 a partir do EngendrarSystem com a paleta padrão do LF (seção 12). |
| SIGP antigo: criação de conta de teste | **Não criei conta.** O cadastro grava direto no Firebase de produção do sistema antigo e pede um e-mail. Criar um registro fictício ali sujaria os dados reais. | Mapeei as seções, os campos, as listas de opções e o sistema de abas pelo código público do front-end (`index.html`, `dashboard`, 49 scripts em `assets/js/`). Isso dá um mapa mais completo que a navegação pela tela. O comportamento visual de cada tela ficou sem validação. |
| EngendrarSystem | Acessível (`main`, último commit em 2026-12-14). É um site com Express no servidor e SPA em React 19 + TypeScript + Vite + Tailwind 4 no frontend. O back-end Django antigo fica em `BACKUP/legacy-django/`, que está no `.gitignore` e não foi para o GitHub. | Aproveitei a estrutura do frontend, os tokens visuais (exceto as cores), as práticas de segurança e a cultura de testes. Não houve padrão Django para reaproveitar desse repositório. |
| Awwwards | Página acessível (HTTP 200), mas é uma galeria dominada por sites de marketing. Não fiz curadoria de referências específicas. | A curadoria visual fica para a Sprint 1, com a skill `lf-design`, sem alterar os tokens aprovados. |
| Mobbin | Acessível pelo conector. Consultei fluxos de onboarding e telas de reautenticação (seção 5.4). | Usado como referência de padrão de interação. |
| Skills `lf-design`, `lf-security-review`, `lf-qa-security`, `lf-code-review` | Disponíveis, mas servem para revisar interface e código, que ainda não existem. | Entram como tarefa obrigatória nas sprints (Definition of Done, seção 18.1). Nesta fase usei `lf-project-planning` (matriz de cobertura, separação entre fato e proposta, validação mecânica), `lf-design` (paleta padrão do LF) e `writing-for-agents` (prompt refinado). |
| Custos de infraestrutura | Não há cotação nem fatura no material analisado. | Itens de custo listados com valor `[A VALIDAR]` (seção 16.9). Nenhum valor foi inventado. |
| Wheels do Python 3.15 | `psycopg[binary]`, `cryptography` e `Pillow` declaram suporte, mas não conferi se há wheel pronta para `cp315` em Linux. | Validar com `pip install` dentro da imagem na Sprint 0 `[A VALIDAR]`. |
| Detalhes do allauth headless | Confirmei na documentação: endpoints do navegador, fluxo de redirecionamento ao provedor (`process` = `login` ou `connect`), desvínculo bloqueado quando a conta ficaria sem forma de entrar, `HEADLESS_ONLY` e `HEADLESS_FRONTEND_URLS`. Na Sprint 3 (2026-12-23) confirmei que **o Google não oferece reautenticação forçada**: `prompt=login` não está entre os valores documentados e `auth_time` só chega a apps publicados e verificados. | Mecanismo implementado na seção 15.2, com essa limitação registrada como risco nas decisões da Sprint 3. |
| `drf-spectacular` com Django 6.1 | O PyPI declara suporte até Django 6.0. | Validar na Sprint 0. Se falhar, o DRF continua (D-25 decidida) e só a ferramenta que gera o OpenAPI é trocada, com registro em "Decisões da execução" `[A VALIDAR]`. |
| Imagens HEIC (fotos de iPhone) | O Pillow lê JPEG, PNG, WebP, GIF e AVIF sozinho (documentação do Pillow). HEIC/HEIF não está na lista e exige o plugin `pillow-heif` (1.9.0 no PyPI; o código é BSD-3, a wheel binária é GPLv2 pelas bibliotecas embutidas). Não confirmei se o iPhone já converte para JPEG no upload pelo navegador. | HEIC aceito em documentos e exames com o `pillow-heif` na Sprint 5 (2026-12-24), testado só com arquivos gerados por ele. O envio de uma foto por um iPhone real não foi testado; o Safari costuma converter para JPEG `[A VALIDAR]`. |
| Macros em planilhas XLS | O formato antigo do Excel (`.xls`) pode conter macros, e detectá-las exige biblioteca nova. | O `.xls` é aceito, servido só como download para o próprio dono (seção 15.4). Risco registrado (R21). |
| Hermes Agent | Analisado pelo código e pela ajuda da instalação do Mac (Hermes Agent v1.0.3, 2026-09-24). A versão da VPS não foi conferida. Fatos usados: servidor de API compatível com OpenAI (`/v1/chat/completions`, `/v1/responses`, `/v1/runs` com eventos e aprovação, `/api/sessions`), protegido por `API_SERVER_KEY`, porta padrão 8642 em `127.0.0.1`; perfis isolados (`hermes profile`) e roteamento por perfil (`/p/<perfil>/`); ferramentas configuráveis por plataforma (`platform_toolsets`); memória própria sempre ativa em cada perfil (`MEMORY.md`/`USER.md`); provedores OpenCode Go e Zen suportados; provedores reserva (`hermes fallback`). Verificados na documentação em 2026-12-10: `API_SERVER_ENABLED=true` + `API_SERVER_KEY` habilitam o servidor de API, que sobe com `hermes gateway`; evento `hermes.tool.progress`; REST de sessões (`POST /api/sessions/<id>/chat` e `/chat/stream`, com eventos `assistant.delta`, `assistant.commentary`, `tool.started`, `tool.completed`, `run.completed`, e `GET /api/sessions/<id>/messages`); `/v1/skills` e `/v1/toolsets` enumeram capacidades sem perguntar ao modelo; `gateway.api_server.max_concurrent_runs` (padrão 10); `gateway.platforms.api_server.direct_model_requests` para modelo explícito sem `provider`; `hermes webapp` (UI própria com login, não usada pelo SIGP); `hermes proxy` só cobre os provedores OAuth que suporta (nous e xai), não o OpenCode Go. | Não confirmado: se o `platform_toolsets` aceita a plataforma do servidor de API, se o servidor de API repassa PDF e imagem ao modelo, se sessões feitas por `/v1/chat/completions` ficam gravadas no Hermes, como criar e apagar perfis sem acesso de shell e se o `hermes gateway install` do Hermes pessoal roda como serviço no host. Tudo isso é validado na Sprint 9C e na Sprint 13 `[A VALIDAR]`. |
| Pluggy Passport (Open Finance) | Verificado em 2026-12-24 com a conta do autor no Santander, por script de teste fora do projeto: `POST /auth` devolve `apiKey` de 2 h; `GET /accounts?itemId` traz contas `BANK` e `CREDIT`; `GET /v2/transactions?accountId` pagina por cursor (a v1 responde 410 e a v2 não filtra por fatura); `GET /bills?accountId` traz as faturas fechadas. Não há objeto de fatura aberta e a soma das transações com `billId` divergiu do `totalAmount` em 12 de 12 faturas. O Passport é pessoal (um CPF), não tem SLA e o Client Secret expira em 180 dias `[A VALIDAR termos e validade do consentimento]`. | Virou o RF24 e a seção 15.11; o provedor fica atrás de um adaptador (`finances/providers/`), trocável, e as divergências viraram regras de negócio e riscos (R41–R44). |

## 5. Referências analisadas

### 5.1 SCSI (`github.com/pycodebr/scsi`, branch `main`, commit `aaddb90`, 2026-06-25)

| Item do SCSI | Tratamento no SIGP | Motivo |
|---|---|---|
| Estrutura `core/` + apps por domínio + app `base` | **Reaproveitado** | É o mesmo padrão pedido. |
| `BaseModel` abstrato com `created_at`/`updated_at` | **Reaproveitado** | Requisito idêntico. |
| `TenantAwareModel` (FK `brokerage`) + `TenantManager` + `TenantQuerysetMixin` | **Adaptado** para `OwnedModel` (FK `owner`) + `OwnedQuerySet.for_user()` + `OwnedViewSet` da API | O isolamento no SIGP é por usuário, não por empresa. |
| `RoleRequiredMixin` e papéis | **Fora** | O SIGP tem um único perfil. |
| `User` customizado com `EmailBackend` resistente a timing attack | **Adaptado:** `User` com `code` e `CodeBackend` com a mesma proteção | O login local é pelo código SIGP (D-03). |
| `settings.py` único com `django-environ` | **Reaproveitado**, com leitura extra de Docker secrets (`*_FILE`) | Os segredos de produção ficam em secrets do Swarm. |
| `entrypoint.sh` com `wait_for_db` e migrations sob advisory lock | **Reaproveitado** | Torna seguro rodar mais de uma réplica no Swarm. |
| `docker-compose.yml` com healthcheck no `db` | **Adaptado:** `app` + `db` + `frontend` (Vite em dev) | Sem RabbitMQ, Redis nem Celery em V1. |
| `docker-stack.yml` (Traefik + app + db, redes overlay, healthcheck `/health/`, rate limit, rollback) | **Adaptado** | Sem serviços de fila. O TLS segue a D-08, opção A (o Cloudflare já está na frente). |
| Templates Django + Bootstrap (Duralux) + JS leve | **Fora** | O frontend do SIGP é uma SPA em React. |
| Mídia protegida servida por view (`FileResponse`), sem rota `/media/` pública | **Reaproveitado** (como endpoint da API) | Atende o ponto crítico 2. |
| `scripts/backup.sh` + `docs/backup.md` | **Adaptado:** dump em formato custom, criptografia do backup e envio para fora da VPS | Há dados de saúde e documentos pessoais. |
| Convenções do PRD (checkbox, Mermaid, "Decisões da execução" por sprint) | **Reaproveitado** | Facilita a execução por agente. |
| Regra "não implementar testes" | **Fora (invertida)** | O SIGP exige testes automatizados em toda sprint. |
| Multi-tenant, Celery, RabbitMQ, Redis, LangChain/LangGraph, CRM, comissões, relatórios PDF, notificações, landing page comercial, planos/assinaturas | **Fora** | Domínio de seguros ou exclusão explícita da V1. |
| MkDocs | **Fora em V1** | O pedido exige só o `README.md`. |
| `seed_demo` com proteção de produção | **Ideia futura** | Útil, mas não pedido. |

Nenhuma regra de negócio, entidade ou texto de seguros foi trazido para o SIGP.

### 5.2 SIGP antigo (`sigp-7bbf1.web.app`, análise do código público)

**Seções e campos encontrados (fatos):**

| Seção antiga | Campos | Opções fixas |
|---|---|---|
| Tarefas | título, descrição, categoria, prioridade, tópicos (subitens), concluída | Categorias: Pessoal, Trabalho, Estudos, Saúde, Finanças, Compras, Projetos, Outros. Prioridade: alta, média, baixa |
| Links | título, URL, categoria, descrição | Compras, Entretenimento, Estudos, Social, Trabalho, Utilitários, Vídeos, Outros |
| Senhas | serviço, usuário, senha (Base64), URL, categoria, observações | Banco, Email, Redes Sociais, Streaming, Trabalho, Outros |
| Compras | item, quantidade, categoria, comprado; inclusão em lote | Alimentos, Bebidas, Limpeza, Higiene, Farmácia, Vestuário, Eletrônicos, Animais, Outros |
| Lista de desejos | título, descrição, link, preço, prioridade | Prioridade 1, 2, 3 |
| Lembretes | título, categoria, intervalo (valor + unidade), data da última vez, observações | Categorias: Casa, Documentos, Pessoal, Saúde, Veículo, Outros. Unidades: dias, semanas, meses, anos |
| Renda mensal | valor da renda (um valor configurável) e projeções | — |
| Exames médicos | especialidade, tipo de exame, data, hora, médico, local, observações | — |
| Documentos | nome, categoria, descrição, arquivo | Aceitava `.pdf .doc .docx .jpg .jpeg .png .gif .txt .xlsx .xls` |
| Configurações | perfil (nome, nascimento, telefone, usuário), segurança (e-mail, troca de senha, vincular Google), preferências (tema escuro, notificações por e-mail) | — |
| Abas internas (`TabManager.js`) | barra de abas, abrir, fechar, alternar, histórico próprio por aba, preservação do estado dos formulários, atalhos Ctrl+T e Ctrl+W | — |

**Fluxo de autenticação antigo (fato):** login por usuário `SIGP000` + senha ou "Continuar com Google". Cadastro por formulário (nome, e-mail, senha com mínimo de 6 caracteres) ou por Google. Recuperação de senha a partir do código. Vínculo posterior do Google em Configurações → Segurança.

**Aproveitado:** lista de seções, campos-base e opções fixas (seções 6 e 10), código como identificador de login, vínculo do Google (D-05), abas internas (RF18), ícones por seção (agora em SVG).
**Corrigido:** criptografia real no cofre (seção 15.3), código gerado no servidor com sequence do PostgreSQL (RF02), senha mínima de 8 caracteres e validadores nativos do Django no lugar de 6 caracteres, emojis como ícones trocados por SVG.
**Não trazido:** Gastos, Relatório financeiro, Anotações, Treinos, Suporte e notificações por e-mail (seção 20).

### 5.3 EngendrarSystem (`github.com/LeandroFernandess/EngendrarSystem`)

**Adotado como base do design system e da estrutura do frontend (D-01), com as cores trocadas pela paleta padrão do LF.**

- **Stack do frontend (fato):** React 19, TypeScript, Vite 8, Tailwind CSS 4 com tokens em `@theme` (`frontend/src/styles/tokens.css`), cenas e ícones em SVG. O SIGP usa a mesma base.
- **Estrutura do frontend (fato):** `src/app` (rotas e layout), `src/components`, `src/features`, `src/hooks`, `src/lib` (cliente da API, validação), `src/pages`, `src/styles` (`base/`, `components/`, `layout/`, `pages/`, `tokens.css`) e `src/tests`. O SIGP segue a mesma organização (seção 9.3).
- **Tokens visuais:** fonte sem serifa do sistema (`"Helvetica Neue", Arial`), fonte serifada slab para títulos (`"SuperClarendon", "Rockwell", "Roboto Slab", Georgia`), raios de 8 e 12 px, sombras suaves, curvas e durações de movimento curtas e respeito a `prefers-reduced-motion`. Tudo isso é **mantido**. A paleta original (fundo `#f3efe9`, destaque `#cdb38a` etc.) **não** é usada: as cores vêm da paleta do LF (seção 12.2).
- **Práticas de segurança:** CSP publicada primeiro em modo Report-Only e depois aplicada, HSTS, cookies seguros, Permissions-Policy, limite de requisições, CSRF, consentimento LGPD e política de privacidade em `docs/`.
- **Qualidade:** Vitest, Playwright para E2E, axe-core para acessibilidade, orçamento do Lighthouse, ESLint com regras TSDoc, Prettier, `tsc` estrito e CI no GitHub Actions. O SIGP adota o mesmo conjunto (seção 8.1).
- **Convenções:** código, comentários e commits em inglês, interface em português, README bilíngue.
- **Não adotado:** GSAP, Three.js e cenas 2.5D. O SIGP faz o movimento só com CSS, sem dependência extra.

### 5.4 Mobbin (padrões de interação)

- **Onboarding com escolha em cartões:** Evernote, "What are you here to accomplish?", cartões selecionáveis com indicador de etapas ([fluxo](https://mobbin.com/flows/306cd07a-00ca-489c-9d7b-61c5eab480ac)). Base da tela de escolha de seções (J2).
- **Checklist de primeiros passos + sidebar recolhível:** Productboard, "Getting started" ([fluxo](https://mobbin.com/flows/1eab4787-93d1-46dc-9403-b51bd3fd3528)). Inspira os cartões da tela Início (RF06).
- **Onboarding em etapas curtas, tema escuro:** Featurebase ([fluxo](https://mobbin.com/flows/124d8329-cbf4-427b-9ba2-81a8356cd0a4)).
- **Modal de reautenticação antes de ação sensível:** Dropbox, "Security authentication required" ([tela](https://mobbin.com/screens/4f5071e7-66d1-4857-8585-52289a699bc0)). Base da revelação de senha do cofre (RF13).

### 5.5 Awwwards

Página acessível. Nenhuma referência específica foi selecionada (ver seção 4). A curadoria acontece na Sprint 1.

### 5.6 Pluggy Passport (documentação e teste de 2026-12-24)

| Fonte | Fato usado |
|---|---|
| Pluggy — Passport (https://www.pluggy.ai/passport) | Produto pessoal e gratuito para ler os próprios dados, um CPF por conta, até 5 conexões; uso comercial exige plano pago. |
| Pluggy Docs — Autenticação (https://docs.pluggy.ai/pt/docs/authentication) | `POST /auth` com `clientId` e `clientSecret` devolve `apiKey` com validade de 2 h; reutilizar até expirar. |
| Pluggy Passport — Guia da API (https://passport.pluggy.ai/api-guide) | Credenciais em "Acesso via API", `itemId` em "Conexões na API", cabeçalho `X-API-KEY`; o secret aparece uma vez. |
| Pluggy Docs — Contas, Transações e Faturas (https://docs.pluggy.ai/pt/docs/products/accounts, https://docs.pluggy.ai/pt/docs/products/transactions, https://docs.pluggy.ai/pt/docs/products/credit-card-bills) | Tipos `BANK` e `CREDIT`, paginação por cursor, `creditCardMetadata` com parcela, total e `billId`, fatura só fechada (`totalAmount`, `minimumPaymentAmount`, `payments`, `financeCharges`). |
| Teste com o Santander do autor (2026-12-24, script fora do projeto) | Contas, extrato de 12 meses, faturas fechadas, parcelas futuras e finais de cartão funcionaram; a v1 de transações respondia 410; a v2 usa cursor e não aceita `billId` na consulta; a soma por `billId` não bate com `totalAmount`; `PENDING` sem `billId` é o que existe de fatura aberta; HTTP 423 é limite operacional. |

---

# Parte 2 — Requisitos

## 6. Requisitos funcionais

Cada RF tem ID estável. Os critérios de aceite estão na seção 17, e as sprints que implementam cada um estão na matriz da seção 18.2. "Tela" = rota da SPA em React. "Endpoint" = rota da API em `/api/v1/` ou do allauth em `/_allauth/`.

### RF01 — Cadastro e autenticação

**Descrição.** Cadastro e login local, cadastro e login com Google (OAuth 2.0), definição de senha para contas Google, vínculo do Google, recuperação de senha e logout.

**Regras de negócio**

1. **Cadastro local:** nome completo, e-mail (único, sem diferenciar maiúsculas), senha e confirmação, e aceite da política de privacidade (RF17). A senha passa pelos validadores nativos do Django (`AUTH_PASSWORD_VALIDATORS`) com mínimo de 8 caracteres. O endpoint usa os formulários e funções nativos (`authenticate`, `login`, validadores) dentro da API.
2. Quando o cadastro dá certo: o código é gerado (RF02), a sessão é aberta e o usuário vai para o onboarding de seções (RF03). Uma tela mostra o código para ele anotar.
3. **Login local (D-03, decidida):** o campo "Usuário" recebe o código SIGP (`SIGP01`, sem diferenciar maiúsculas), mais a senha. O e-mail não é aceito como identificador de login; ele serve para contato e recuperação de senha. A mensagem de erro é genérica e nunca revela se o usuário existe ou se a conta não tem senha definida.
4. **Limite de tentativas:** após 5 falhas para o mesmo código ou o mesmo IP em 15 minutos, novas tentativas ficam bloqueadas por 15 minutos `[A VALIDAR valores]`. O contador fica no cache do banco (`DatabaseCache`, nativo), para funcionar com várias réplicas.
5. **Google (D-04, decidida):** feito com `django-allauth` no **modo headless** (`allauth.headless`, cliente `browser`, `HEADLESS_ONLY = True`), só com o provedor Google. O SIGP **não pede senha** para quem cria a conta ou entra pelo Google: a verificação de identidade (senha do Google, verificação em duas etapas, SMS, chave de acesso) acontece inteira do lado do Google, e o SIGP não implementa SMS nem código próprio. O botão "Continuar com Google" envia um formulário comum (não XHR) para `POST /_allauth/browser/v1/auth/provider/redirect` com `process=login`. O Google devolve para o callback do backend, que redireciona para a tela de retorno da SPA, e a SPA consulta a sessão. O primeiro login com Google cria a conta: nome e e-mail verificado vêm do Google, a senha local fica inutilizável (`set_unusable_password()`), o código é gerado e mostrado ao usuário, e ele vai para o aceite da política e o onboarding.
   - **5a. Definir senha (conta criada pelo Google):** se quiser entrar também pelo usuário (código SIGP), a pessoa define uma senha em Configurações → Segurança → "Definir senha" (`SetPasswordForm` nativo, com os mesmos validadores). Essa ação exige confirmação recente de identidade no Google (seção 15.2), para que uma sessão esquecida aberta não permita criar uma senha. Depois disso, os dois caminhos funcionam. Enquanto a senha não for definida, o login por código dessa conta sempre falha com a mesma mensagem genérica.
   - **5b. Vincular o Google (D-05, decidida):** quem criou a conta com usuário e senha pode vincular o Google em Configurações → Segurança (`process=connect`). Também pode desvincular, desde que tenha senha definida; o próprio allauth recusa o desvínculo que deixaria a conta sem forma de entrar. Vincular e desvincular exigem confirmação recente com a senha atual (RF01.10): uma sessão esquecida aberta não basta para ligar outro Google à conta.
6. **Conflito de e-mail:** se o e-mail do Google já pertence a uma conta local, o sistema **não** vincula nem entra automaticamente (`SOCIALACCOUNT_EMAIL_AUTHENTICATION = False`). A tela mostra "Já existe uma conta com este e-mail. Entre com seu usuário e senha e vincule o Google em Configurações → Segurança." Isso evita que alguém tome uma conta cadastrando antes o e-mail da vítima.
7. **Recuperação de senha:** formulário nativo (`PasswordResetForm`) pela API. A tela aceita código ou e-mail e sempre mostra a mesma resposta, exista a conta ou não. O e-mail traz um link para a tela da SPA `/redefinir-senha/<uid>/<token>/`, que envia a nova senha para a API (`SetPasswordForm` + `default_token_generator`). Contas sem senha definida não recebem link (comportamento padrão do `PasswordResetForm`), e a tela explica que quem criou a conta pelo Google deve entrar pelo Google e, se quiser, definir uma senha em Configurações.
8. **Logout:** `POST /api/v1/auth/logout/` com CSRF. Encerra a sessão em todas as guias.
9. **Sessão única (D-12, decidida):** a pessoa faz login **uma vez** e a sessão vale para todas as telas, guias internas (RF18) e abas do navegador, até sair ou a sessão expirar. Nenhuma tela pede login de novo. Cada chamada à API confere a sessão em silêncio: com sessão válida, a resposta vem direto; sem sessão, a API responde 401 e a SPA leva ao login e depois volta à tela onde a pessoa estava. Os dados de cada tela vêm do usuário da sessão, identificado pelo código SIGP na interface e pela FK `owner` no banco (§11.1).
10. **Confirmação só em ações sensíveis:** fora do login, o sistema só volta a pedir a identidade em cinco ações: revelar ou copiar uma senha do cofre (RF13), definir senha numa conta criada pelo Google (RF01.5a), excluir a conta ou exportar o cofre (RF17), vincular o Google e desvincular o Google (RF01.5b). Nas contas com senha, a confirmação é a senha atual; nas contas criadas pelo Google que ainda não têm senha, é a confirmação no Google (§15.2). Navegar, abrir guias, listar, criar e editar registros nunca pedem confirmação.

### RF02 — Código sequencial do usuário

**Regras de negócio**

1. Todo `User` recebe `code` no formato `SIGP` + número sequencial com pelo menos 2 dígitos: `SIGP01`, `SIGP02`, …, `SIGP99`, `SIGP100`, `SIGP101`… **Decidido (D-06):** a expectativa é ficar abaixo de 99 usuários, mas a contagem continua normalmente depois disso, sem prefixo novo e sem limite.
2. O número vem de uma **sequence do PostgreSQL** (`accounts_user_code_seq`), criada na migration inicial (`RunSQL`). Cada valor é obtido com `nextval()` dentro da transação que cria o usuário. A sequence garante unicidade entre transações simultâneas sem lock de tabela.
3. A coluna `code` tem `unique=True`, `editable=False` e índice. Uma `UniqueConstraint` com `Lower("code")` protege contra variações de maiúsculas.
4. O código é **imutável**: nenhum endpoint aceita alterá-lo, o admin o mostra como somente leitura e um teste garante que `save()` não o altera.
5. Números nunca são reaproveitados. Um usuário excluído deixa um buraco na sequência, e isso é intencional.
6. A geração vale para todos os caminhos de criação: cadastro local, Google e `createsuperuser`.
7. **Decidido (D-07):** o superusuário é a conta pessoal do autor e é o **`SIGP01`**. Ele usa o sistema como qualquer usuário (onboarding, seções, dados próprios) e tem acesso ao Django Admin. Para garantir o `SIGP01`, o `createsuperuser` é **a primeira criação de usuário** em cada banco novo (dev e produção), antes de qualquer cadastro público (seção 16.6, passo 9). O `createsuperuser` pede e-mail, nome e senha; o código não é digitado, vem da sequence. O comando `python manage.py check_first_user` (Sprint 0) confirma que o `SIGP01` existe e é superusuário. O deploy só é dado como concluído se essa checagem passar.
8. Todos os registros do usuário se ligam a ele pela FK `owner` (seção 11.1). O código é identificador de exibição e de login, nunca chave estrangeira.

### RF03 — Seções escolhidas pelo usuário

**Regras de negócio**

1. **Catálogo de seções** definido em código no backend (`sections/registry.py`) e exposto pela API (`GET /api/v1/sections/`), com chave, rótulo, nome do ícone SVG, rota da SPA e disponibilidade:

   | Chave | Rótulo | App | Disponível na V1 |
   |---|---|---|---|
   | `shopping` | Compras | `shopping` | Sim |
   | `todos` | Lista de tarefas | `todos` | Sim |
   | `income` | Renda mensal | `income` | Sim |
   | `health` | Exames médicos e controles | `health` | Sim |
   | `documents` | Documentos | `documents` | Sim |
   | `bookmarks` | Links úteis | `bookmarks` | Sim |
   | `studies` | Estudos | `studies` | Sim (RF22) |
   | `ai` | IA | `ai` | Sim (D-29) |
   | `vault` | Senhas | `vault` | Sim |
   | `wishlist` | Lista de desejos | `wishlist` | Sim |
   | `reminders` | Lembretes | `reminders` | Sim |

2. "Configurações da conta" **não** está no catálogo opcional. Ela está sempre ativa e sempre aparece na sidebar.
3. Depois de criar a conta (local ou Google), o usuário vai para a tela `/boas-vindas/secoes` e escolhe as seções em cartões com ícone SVG (padrão Evernote, seção 5.4). Pode concluir sem escolher nenhuma e ativar depois. Enquanto `onboarding_completed_at` estiver vazio, a SPA leva ao onboarding, e os endpoints de seções de domínio respondem 403 com o código `onboarding_required`.
4. Em Configurações → Seções, o usuário ativa e desativa seções quando quiser.
5. **Desativar uma seção apaga os dados dela (D-09, decidida),** para economizar espaço no banco e no disco da VPS e manter o controle dos dados:
   - Antes de desativar uma seção que tem registros, a tela busca `GET /api/v1/sections/<key>/impact/` e mostra um modal com o que será apagado (ex.: "37 tarefas", "12 documentos, 48 MB"), avisando que **não há como desfazer** e que cópias em backup expiram conforme a retenção (§16.8).
   - A confirmação exige digitar o nome da seção. A API só apaga se receber `confirm_delete` com a chave da seção; sem isso, responde 400 e não apaga nada.
   - A exclusão roda numa transação: apaga todos os registros da seção do próprio usuário e, depois do commit (`transaction.on_commit`), os arquivos do disco (Documentos, Exames). Os dados de outros usuários nunca são tocados.
   - Ao reativar, a seção começa vazia.
   - Desativar uma seção sem registros não pede confirmação.
   - O evento fica no log técnico (`sections.purge user=<id> section=<key> rows=<n> files=<n>`), sem conteúdo.
6. A sidebar mostra só as seções ativas, na ordem do catálogo, cada uma com o seu ícone SVG.
7. Uma rota de seção inativa leva a Configurações → Seções com a mensagem "A seção X está desativada. Ative-a para acessar." Os endpoints da seção respondem 403 com o código `section_inactive`, inclusive download de arquivos.
8. Seções com `available=False` não aparecem no onboarding nem nas configurações, e a API recusa qualquer tentativa de ativá-las.

### RF04 — Layout e perfil

**Regras de negócio**

1. **Sidebar fixa no desktop**, gaveta recolhível no mobile. Contém logo em SVG, Início, seções ativas (ícone SVG + nome), Configurações e Sair. No rodapé ficam avatar, nome e código do usuário.
2. **Foto de perfil:** enviar, trocar e remover. Formatos JPEG, PNG ou WebP, até 2 MB `[A VALIDAR]`. SVG enviado pelo usuário **não** é aceito (risco de script embutido). A imagem é validada pelo conteúdo real (Pillow `verify()`), regravada em JPEG/WebP de no máximo 512×512 px e sem metadados EXIF. Fica no armazenamento privado e é servida por endpoint protegido (seção 15.4). Sem foto, aparece um avatar em SVG com as iniciais.
3. **Tema:** claro ou escuro, salvo no usuário (`User.theme`). O padrão é claro. O Django já entrega a página inicial da SPA com `<html data-theme="...">` do usuário logado, sem piscar a tela e sem script inline. Trocar o tema vale na hora em todas as guias e persiste entre dispositivos.

### RF05 — Configurações da conta (seção obrigatória)

Subpáginas:

1. **Perfil:** nome completo e e-mail. A troca de e-mail exige a senha atual (contas com senha).
2. **Foto e tema:** RF04.
3. **Seções:** RF03, incluindo o modal de exclusão de dados.
4. **Segurança:** "Trocar senha" (`PasswordChangeForm`) para contas com senha, ou "Definir senha" (RF01.5a) para contas criadas pelo Google que ainda não têm senha; a tela mostra só a opção que se aplica. A senha nova precisa ser diferente da atual. "Vincular Google" ou "Desvincular Google" (RF01.5b).
5. **Privacidade:** ver a política aceita, exportar dados e excluir a conta (RF17).

O código do usuário aparece em todas as subpáginas e nunca é editável.

### RF06 — Início

Tela mínima depois do login, necessária para a navegação. Mostra saudação com nome e código, um cartão por seção ativa com ícone SVG e contagem simples (ex.: "4 tarefas pendentes", "2 lembretes vencidos", "salário mensal R$ 4.250,00", "3 resultados fora da faixa no último exame") e link para a seção. Sem seções ativas, mostra uma ilustração em SVG e um convite para ativá-las (padrão Productboard, seção 5.4). Não cria funcionalidade própria, só resume. Os números vêm de `GET /api/v1/dashboard/`.

### RF07 — Lista de tarefas (`todos`)

- **Campos:** título (obrigatório, até 200 caracteres), descrição (opcional), categoria (Pessoal, Trabalho, Estudos, Saúde, Finanças, Compras, Projetos, Outros), prioridade (alta, média, baixa; padrão média), concluída (bool) e `completed_at`.
- **Ações:** criar, editar, excluir (com confirmação), marcar e desmarcar como concluída.
- **Listagem:** filtros por status, categoria e prioridade, contadores (todas, pendentes, concluídas) e paginação.
- **Regra:** marcar como concluída preenche `completed_at`. Desmarcar limpa o campo.
- Os tópicos/subitens da versão antiga ficam fora da V1 (seção 20).

### RF08 — Compras (`shopping`)

- **Campos:** item (obrigatório), quantidade (inteiro ≥ 1, padrão 1), categoria (Alimentos, Bebidas, Limpeza, Higiene, Farmácia, Vestuário, Eletrônicos, Animais, Outros), comprado (bool).
- **Ações:** criar, editar, excluir, marcar e desmarcar como comprado, limpar comprados (com confirmação).
- **Listagem:** agrupada por categoria, com contadores (total, pendentes, comprados).
- A inclusão em lote fica fora da V1 (seção 20).

### RF09 — Renda mensal (`income`)

**D-10, decidida:** o usuário digita o **salário mensal em reais**.

- **Campo:** salário mensal (`DecimalField(12,2)`, > 0, em BRL). Um único valor por usuário (`UniqueConstraint(owner)`): salvar de novo substitui o valor anterior.
- **Tela `/renda`:** mostra o valor atual e a data da última alteração (`updated_at`). Sem valor cadastrado, mostra um estado vazio em SVG com o campo para digitar.
- **Entrada:** campo de moeda com máscara pt-BR (`4.250,50`), convertido para `"4250.50"` antes de enviar.
- Valores sempre em `Decimal` no backend e trafegados como string na API (nunca `float`), formatados em pt-BR (`R$ 1.234,56`) com `Intl.NumberFormat` no frontend.
- O Início mostra o salário no cartão da seção.
- Histórico de alterações e projeções (a versão antiga tinha "projeções") ficam fora da V1 (seção 20).

### RF10 — Exames médicos e controles (`health`)

**D-11, decidida:** "controles" é o acompanhamento dos resultados. O usuário envia os PDFs dos exames e forma um histórico para monitorar os resultados e comparar valores entre anos e épocas específicas.

**Regras de negócio**

1. **Exame (um laudo):** data da coleta (obrigatória), nome do exame (ex.: "Hemograma completo", obrigatório), especialidade (opcional), laboratório ou local (opcional), médico solicitante (opcional), observações e **arquivo do laudo** (obrigatório: PDF ou imagem, D-14; até 10 MB).
2. **Resultados do exame:** cada exame tem zero ou mais resultados. Cada resultado tem marcador (ex.: "Glicose em jejum"), valor numérico (`Decimal`), unidade (ex.: `mg/dL`) e, se o laudo trouxer, faixa de referência mínima e máxima. O marcador pode ter observação (ex.: "jejum de 8 h").
3. **Como os valores entram (D-28, decidida: leitura por IA):** depois de enviar o laudo, a pessoa clica em "Ler valores com IA". O backend manda o PDF (ou a imagem) para um modelo de IA (D-30) e recebe uma lista estruturada: data da coleta, laboratório, nome do exame e, para cada resultado, marcador, valor, unidade, faixa de referência e página do laudo. **Nada é salvo automaticamente:** os valores aparecem como sugestões numa tabela editável, ao lado do botão "Abrir laudo", e só viram resultados quando a pessoa confere e confirma. Ela pode corrigir, apagar ou incluir linhas à mão. A digitação manual continua disponível para laudos que a IA não conseguir ler e enquanto a leitura por IA não estiver ativa (D-29). Detalhes técnicos e de segurança na seção 15.9.
4. **Marcadores consistentes:** ao digitar um marcador, a tela sugere os marcadores que o próprio usuário já usou (autocompletar), para que "Glicose" e "glicose em jejum" não virem séries diferentes sem querer. Renomear ou juntar dois marcadores atualiza todo o histórico dele.
5. **Situação de cada resultado:** abaixo, dentro ou acima da faixa de referência, calculada no backend (`services.py`). Sem faixa, a situação é "sem referência". Na tela, a situação aparece com ícone e texto, nunca só por cor.
6. **Histórico de um marcador:** a pessoa escolhe um marcador e vê os valores ao longo do tempo num **gráfico de linha em SVG**, com a faixa de referência sombreada e os pontos fora da faixa destacados. Uma tabela com os mesmos dados fica junto do gráfico (acessibilidade). Clicar num ponto abre o exame de origem.
7. **Filtro por período:** ano, intervalo de datas e atalhos ("últimos 12 meses", "tudo"). Vale para a lista de exames, o histórico e a comparação.
8. **Comparação entre duas coletas:** a pessoa escolhe dois exames e vê, marcador a marcador, o valor de cada um, a diferença absoluta e percentual e a situação de cada valor. Marcadores que existem só num dos dois aparecem com "—".
9. **Comparação entre dois períodos:** a pessoa escolhe dois períodos (ex.: 2025 × 2026, ou "jan–jun 2025" × "jan–jun 2026") e vê, para cada marcador, a quantidade de medições, a média, o mínimo e o máximo de cada período.
10. **Unidades:** só valores com a mesma unidade entram no mesmo gráfico ou comparação. Se um marcador tiver unidades diferentes ao longo do tempo, cada unidade vira uma série separada, com aviso. Não há conversão automática de unidades na V1.
11. **Início:** o cartão mostra quantos resultados do último exame estão fora da faixa.
12. São dados sensíveis pela LGPD (seção 15.5). Os resultados entram na exportação (RF17) e são apagados ao desativar a seção (RF03.5).

**Gráfico em SVG (proposta):** componente próprio (`HealthTrendChart`), sem biblioteca de gráficos, porque só existe um tipo de gráfico (linha com faixa). Escala e eixos calculados em TypeScript, cores dos tokens da seção 12.2 e teste Vitest. Se surgirem outros tipos de gráfico, avaliar uma biblioteca e registrar a decisão.

### RF11 — Documentos (`documents`)

- **Campos:** nome, categoria, descrição e arquivo (obrigatório).
- **Categorias (D-13, decidida):** Pessoal, Profissional, Governo, Imóvel e Outros. O autor pediu "etc."; a proposta é completar com Veículo, Financeiro, Saúde e Educação `[A VALIDAR lista final]`. Ordem na tela: Pessoal, Profissional, Governo, Imóvel, Veículo, Financeiro, Saúde, Educação, Outros.
- **Arquivo (D-14, decidida):** PDF, imagens, DOCX e planilhas (lista exata e validação na seção 15.4), até 10 MB `[A VALIDAR]`, validado pelo conteúdo real. SVG nunca é aceito. O download só acontece pelo endpoint protegido.
- **Filtro e busca:** por categoria e por nome.
- **Ações:** enviar, editar metadados, substituir o arquivo, excluir (apaga o arquivo do disco) e baixar.

### RF12 — Links úteis (`bookmarks`)

- **Campos:** título, URL (somente `http`/`https`, validada com `URLValidator` no backend), categoria (Compras, Entretenimento, Estudos, Social, Trabalho, Utilitários, Vídeos, Outros) e descrição.
- **Ações:** CRUD e filtro por categoria. Os links abrem em nova aba do navegador com `rel="noopener noreferrer"`.

### RF13 — Senhas (`vault`)

- **Campos:** serviço (obrigatório), URL (opcional, http/https), usuário/login, senha (obrigatória, **cifrada**), categoria (Banco, E-mail, Redes sociais, Streaming, Trabalho, Outros) e observações (**cifradas**).
- **Listagem:** a senha aparece sempre mascarada (`••••••••`). Os endpoints de lista e detalhe **nunca** retornam o valor real nem as observações em claro.
- **Revelar ou copiar:** exige **reautenticação recente** (seção 15.3): senha, se a conta tiver uma, ou confirmação no Google para contas sem senha definida. A interface é um modal no padrão Dropbox (seção 5.4). O valor vem de `POST /api/v1/vault/<id>/reveal/` com `Cache-Control: no-store`, fica só na memória do componente (nunca em cache do TanStack Query, `localStorage` ou `sessionStorage`) e some da tela depois de 30 segundos `[A VALIDAR]`. "Copiar" usa a Clipboard API.
- **Editar:** o campo de senha vem vazio. Deixá-lo vazio mantém a senha atual.
- O cofre não aparece no Django Admin.

### RF14 — Lista de desejos (`wishlist`)

- **Campos:** título, descrição, link (http/https), preço estimado (`DecimalField(12,2)`, opcional, ≥ 0) e prioridade (1 = alta, 2 = média, 3 = baixa).
- **Ações:** CRUD e ordenação por prioridade ou preço. Mostra a soma dos preços dos itens listados.

### RF15 — Lembretes (`reminders`)

- **Campos:** título, categoria (Casa, Documentos, Pessoal, Saúde, Veículo, Outros), tipo — **repete** (o padrão) ou **único** (D-42) —, intervalo (valor inteiro ≥ 1 + unidade: dias, semanas, meses, anos) quando repete, data da última vez (no único, o dia de fazer) e observações. O lembrete único guarda ainda a data em que foi feito (`done_on`).
- **Lembrete único (D-42, decidida):** não se repete e não tem intervalo (os dois campos do intervalo ficam nulos): `next_due_on` é a própria data. A situação segue a mesma regra de dias; depois de "Feito hoje" fica **feito** e não conta mais como vencido nem próximo. Mudar a data de um único já feito o reabre; voltar a repetir apaga a data de feito e exige intervalo.
- **Regra de vencimento** (calculada no backend em `services.py`, sem fila): `next_due_on = last_done_on + intervalo`. Status **vencido** se `next_due_on < hoje`, **próximo** se vence em até 7 dias `[A VALIDAR]`, **em dia** nos outros casos; **feito** quando `done_on` está preenchido. "Hoje" é a data em `America/Sao_Paulo`. Somar meses respeita o fim do mês (31/01 + 1 mês = 28 ou 29/02).
- **Ação "Feito hoje":** nos que repetem, muda `last_done_on` para hoje e recalcula; no único, grava `done_on` sem mudar a data (repetir a ação mantém a primeira data).
- Os lembretes vencidos e próximos aparecem no Início (RF06); os únicos já feitos não contam. Não há envio de e-mail ou push na V1.

### RF16 — Seção IA: chat e histórico (`ai`)

**D-02 revista e D-29, decididas em 2026-12-16:** a seção IA existe na V1.

**Regras de negócio**

1. **Tela `/ia`:** lista de conversas à esquerda (mais recentes primeiro, com título e data) e a conversa aberta à direita. Ações: nova conversa, renomear, excluir (com confirmação) e buscar pelo título. No mobile, a lista e a conversa viram telas separadas.
2. **Conversa:** a pessoa escreve e a resposta chega aos poucos (streaming), com botão para interromper. O título é gerado a partir da primeira mensagem e pode ser editado.
3. **Quem responde:** o Hermes da própria pessoa (§15.10), que lembra das conversas dela e aprende com elas, sem misturar com outros usuários. **O que ele faz (D-31, decidida):** ajuda a usar o sistema, **lê** os dados da pessoa em todas as seções e **adiciona, edita e remove** registros quando ela pede (ex.: "adiciona leite na lista de compras", "marca a tarefa X como feita", "apaga o link Y"). Cada alteração aparece como um cartão de confirmação na tela e só é aplicada quando a pessoa confirma (§15.10.4). Não acessa a internet.
4. **Histórico:** as conversas ficam salvas por usuário (`OwnedModel`), entram na exportação (RF17) e são apagadas ao desativar a seção (D-09).
5. **Nunca enviados à IA:** senhas, observações, login e endereço do cofre, nem cifrados nem decifrados; a IA vê só o nome do serviço e a categoria. Dados de exames só com o consentimento de saúde (§15.10).
6. **Consentimento:** antes do primeiro uso, a pessoa aceita o termo da IA (dados enviados a provedores externos, §15.10). Sem aceite, a seção mostra o termo e nada é enviado.
7. **Limites:** número máximo de mensagens por usuário por dia (`AI_DAILY_MESSAGE_LIMIT`), por janela de 5 horas (`AI_5H_MESSAGE_LIMIT`, que começa no primeiro uso e dura 5 horas) e por semana (`AI_WEEKLY_MESSAGE_LIMIT`, de segunda 00:00 UTC a segunda 00:00 UTC), além do tamanho máximo de cada mensagem. O `SIGP01` não tem os dois últimos. Ao atingir um limite, a tela avisa quando ele volta. Um limite próprio por pessoa pode ser criado em `AILimit` (D-44).
8. **Renderização:** a resposta é exibida como Markdown sem HTML cru (nenhum script ou HTML vindo da IA é interpretado).
9. **Falhas:** erro, recusa ou tempo esgotado no provedor mostram mensagem clara e permitem tentar de novo, sem perder a conversa.
10. **Modelo e potência (D-43, decidida em 2026-12-26, revista pela D-44 em 2026-12-27):** o usuário não escolhe modelo; a API recusa qualquer outro. A potência de raciocínio fica na **média** por padrão e a pessoa pode escolher **alta** em Configurações → Privacidade (só média e alta são oferecidas; o cliente aceita baixa, média e alta, sem mínima, extra alta ou máxima). O `SIGP01` e o `sigp-dev` continuam usando o Hermes pessoal e os modelos Go como antes, sem esse seletor; o agente de melhorias (RF20) não muda. O compartilhamento do plano Go pessoal do autor com os demais usuários está **desligado por padrão** (`HERMES_SHARED_GO_ENABLED=false`) porque a ToS do OpenCode (2026-11-25) proíbe usar os Serviços em benefício de terceiros e torná-los disponíveis a terceiros sem aprovação escrita (D-44, R27).

### RF17 — Privacidade e dados pessoais (LGPD)

1. **Consentimento:** no cadastro (local e no primeiro login Google), o usuário marca o aceite da Política de Privacidade. O sistema grava `privacy_policy_version` e `privacy_consented_at`. Se a política mudar de versão, a SPA pede novo aceite antes de seguir (a sessão informa `consent_required`).
2. **Política de privacidade:** tela pública `/privacidade` explicando quais dados são tratados (inclusive dados de saúde), finalidade, retenção (inclusive o tempo em backup), a exclusão de dados ao desativar uma seção e contato. O texto precisa de revisão jurídica `[A VALIDAR]`.
3. **Exportação:** em Configurações → Privacidade, o usuário baixa um ZIP com um JSON por seção e os arquivos enviados. A geração é síncrona e limitada ao próprio usuário. **D-16, decidida:** a exportação **inclui as senhas do cofre legíveis** (JSON do cofre decifrado), para que a pessoa leve tudo. Antes de gerar o arquivo, o sistema exige o **segundo fator** (RF21) e mostra um aviso: o ZIP traz todas as senhas em texto legível e precisa ser guardado com cuidado ou apagado depois de usado. A resposta usa `Cache-Control: no-store`, o ZIP é gerado em memória (não fica gravado no servidor) e o log registra só o evento (`privacy.export user=<id> vault=yes`).
4. **Exclusão da conta:** exige reautenticação e digitação do próprio código. Apaga o usuário, todos os registros (CASCADE) e todos os arquivos do disco na mesma operação, encerra a sessão e mostra uma confirmação. A política informa que cópias em backup expiram conforme a retenção (seção 16.8).
5. Logs nunca registram conteúdo de dados pessoais, só IDs técnicos e eventos.

### RF18 — Guias internas

**Origem:** o SIGP antigo tinha um sistema de abas dentro do painel (`TabManager.js`: barra de abas, abrir, fechar e alternar, histórico de navegação próprio por aba e preservação do que foi digitado nos formulários). O autor confirmou em 2026-12-16 que o usuário poderá manter várias guias internas abertas ao lado da barra lateral e alternar entre elas a qualquer momento.

**Regras de negócio**

1. A área de conteúdo do layout tem uma **barra de guias** no topo. A primeira guia é o Início.
2. Clicar num item da sidebar abre a seção **na guia ativa**. Ctrl/Cmd + clique, clique do meio ou o botão "+" da barra abre a seção **numa guia nova**. Se a seção já estiver aberta numa guia, ela é focada em vez de duplicada (proposta).
3. Cada guia mantém **o próprio estado**: tela atual, rolagem, filtros e o que foi digitado num formulário ainda não salvo. Trocar de guia não recarrega nem perde nada.
4. Cada guia tem **histórico próprio** (voltar e avançar dentro dela).
5. **Dados atualizados entre guias:** salvar algo numa guia atualiza as outras guias que mostram os mesmos dados (cache compartilhado do TanStack Query com invalidação).
6. Fechar uma guia com formulário alterado e não salvo pede confirmação. A última guia não fecha; ela volta para o Início.
7. Limite de **8 guias** abertas `[A VALIDAR]`. Ao atingir o limite, a pessoa recebe um aviso para fechar uma.
8. As guias abertas (rota de cada uma) são lembradas **no navegador** (`sessionStorage`) e restauradas ao recarregar a página. A rota da guia ativa aparece na barra de endereço, para que recarregar ou copiar o link abra a mesma tela. As guias não vão para o banco.
9. Todas as guias usam a mesma sessão (RF01.9): login uma vez, nada de reautenticação por guia. Se a sessão expirar, a próxima ação em qualquer guia leva ao login, e as guias são restauradas depois de entrar.
10. **Atalhos:** os navegadores reservam Ctrl/Cmd+T e Ctrl/Cmd+W, que a página não pode interceptar com segurança. Os atalhos do SIGP antigo são trocados por Alt+T (nova guia), Alt+W (fechar guia) e Alt+1…8 (ir para a guia) `[A VALIDAR conflitos no macOS]`.
11. **Mobile (< 768 px):** a barra de guias vira um seletor (lista suspensa) na topbar, para não ocupar a tela.
12. Seção desativada (RF03): as guias dela são fechadas e aparece uma mensagem.
13. Acessibilidade: a barra segue o padrão WAI-ARIA *tabs* (`role="tablist"`/`"tab"`/`"tabpanel"`, setas do teclado, nome acessível em cada guia, ícone SVG decorativo com `aria-hidden`).

**Implementação (D-24, decidida: guias em React):** cada guia é um painel React com o **próprio roteador em memória** (`createMemoryRouter` do React Router) e continua montado quando está oculto (atributo `hidden`). Cada roteador é criado uma vez, quando a guia abre, e guardado fora do estado do React (orientação da documentação do React Router para data routers). Isso preserva estado, rolagem, formulários e histórico de cada guia sem `<iframe>`. A lista de guias e a guia ativa ficam num estado central (`useReducer` + contexto) com testes unitários. O roteador do navegador só reflete a rota da guia ativa.

### RF19 — Assistente contextual em todas as seções

1. Com a seção IA ativa, todas as telas internas mostram um botão flutuante no **canto inferior direito** que abre um mini chat (painel lateral no desktop, tela cheia no mobile).
2. O assistente **vê a tela em que a pessoa está** (D-31): seção, tela, filtros aplicados, o registro aberto e os dados exibidos, além da ajuda daquela tela (texto mantido no repositório, por seção). Pelas ferramentas do §15.10.4 ele também lê qualquer outra seção da pessoa e propõe alterações, sempre com confirmação.
3. O foco é **ajudar a pessoa naquela tela**: explicar ("como comparo dois exames?"), consultar ("quais tarefas vencem esta semana?") e agir ("adiciona arroz na lista"), com confirmação de cada alteração.
4. Cada guia interna (RF18) tem o próprio mini chat, ligado à tela daquela guia. As conversas do mini chat também ficam no histórico da seção IA, marcadas com a seção de origem.
5. O botão não cobre ações importantes: a área de conteúdo reserva espaço embaixo, o botão tem rótulo acessível, alvo de 44 px, foco visível e é alcançável por teclado. Atalho para abrir e fechar `[A VALIDAR]`.
6. Com a seção IA inativa ou sem consentimento, o botão não aparece.
7. As mesmas regras do RF16 valem aqui: nada do cofre, saúde só com consentimento, limites, Markdown sem HTML e falhas tratadas.

### RF20 — Melhorias do sistema pelo `SIGP01`

**Decisão do autor (2026-12-16):** o superusuário pode pedir melhorias no próprio sistema pela interface.

1. Na seção IA, só para o `SIGP01` (superusuário), existe a área **"Melhorias do sistema"**. Ela não aparece para mais ninguém, e a API responde 404 para outros usuários.
2. O `SIGP01` descreve a melhoria em texto. Antes de enviar, confirma a identidade com o segundo fator (RF21).
3. **O agente nunca altera a produção diretamente.** O pedido vai para o **Hermes de desenvolvimento** (perfil `sigp-dev`, com modelos do plano Go, D-33), rodando na VPS como um usuário do sistema operacional separado, sem `sudo`, sem acesso ao Docker, aos volumes e aos segredos de produção (D-32). O agente trabalha num clone próprio do repositório, cria uma branch, altera o código seguindo este PRD e o `AGENTS.md`, roda os testes e abre um **pull request**.
4. A tela mostra o andamento (na fila, rodando, PR aberto, CI verde/vermelho, falhou) e, quando houver PR, o resumo, a lista de arquivos alterados, o diff e o resultado do CI.
5. **Aprovação:** o `SIGP01` pode **aprovar e mesclar** (só com CI verde e confirmação pelo segundo fator), **pedir ajustes** (novo texto, que gera nova rodada na mesma branch) ou **descartar** (fecha o PR e apaga a branch).
6. **Deploy:** mesclar não publica nada sozinho. A nova versão vai para produção pelo processo normal de deploy (§16.7, D-22).
7. **Limites do agente:** sem acesso ao banco, aos arquivos e aos segredos de produção; só ao repositório. Não pode alterar `.github/workflows/`, `.env*`, `docker-stack.yml`, chaves ou o próprio mecanismo de melhorias; um PR que toque nesses caminhos é marcado e não pode ser mesclado pela interface. A branch principal exige CI verde.
8. Cada pedido fica registrado (texto, autor, data, PR, decisão), sem segredos.

### RF21 — Autenticação em dois fatores (2FA)

**Decisão do autor (2026-12-16):** exportar as senhas do cofre exige autenticação forte. **D-34, revista pelo autor em 2026-12-16:** **sem SMS** (a integração com o Twilio foi problemática). **D-38, decidida (B):** o segundo fator é o app autenticador ou a chave de acesso (passkey), à escolha da pessoa, com códigos de recuperação de reserva.

1. **App autenticador (TOTP):** em Configurações → Segurança, a pessoa ativa o 2FA lendo um QR code no app autenticador (ex.: Google Authenticator, Microsoft Authenticator, 1Password) e confirmando um código. Recebe **códigos de recuperação** para guardar. Usa o `allauth.mfa` no modo headless, que oferece TOTP, códigos de recuperação e reautenticação por código (documentação do allauth).
2. **Sem SMS.** Os endpoints de telefone do allauth ficam desligados e nenhuma tela pede número de celular. **Chave de acesso (passkey, D-38 decidida):** a pessoa cadastra uma ou mais em Configurações → Segurança, dá um nome a cada uma e pode removê-las. o allauth tem suporte a WebAuthn no modo headless (`MFA_SUPPORTED_TYPES` com `"webauthn"`, endpoints `account/authenticators/webauthn` e `auth/webauthn/reauthenticate`, documentação do allauth), que permite usar a digital ou o rosto do celular ou do notebook (Face ID, Touch ID, Windows Hello) ou uma chave física (ex.: YubiKey) como segundo fator. Depende do pacote `fido2` (2.3.0, licença BSD, Python >= 3.11, PyPI em 2026-12-16).
3. **Onde o 2FA é exigido:** exportar dados com o cofre (RF17.3, D-16), as ações do RF20 e o Django Admin (RF23). Para o `SIGP01`, o 2FA é **obrigatório também no login**, porque a conta dá acesso ao admin e ao agente pessoal do autor. Sem 2FA ativo, a tela explica e leva à ativação; a exportação **sem** o cofre continua disponível com a reautenticação comum.
4. O 2FA no login (pedir o código a cada entrada) é opcional para a pessoa ligar. Ligado, vale para o login por código SIGP; no login pelo Google, a verificação em duas etapas é a do Google `[A VALIDAR comportamento do allauth]`.
5. Desativar o 2FA ou gerar novos códigos de recuperação exige o próprio código do 2FA.
6. Tentativas erradas do código entram no limite de tentativas (RF01.4).

### RF22 — Estudos: livros e modo leitura (`studies`)

**Decisão do autor (2026-12-16):** página de estudos para enviar livros em PDF, ler num modo que poupa a vista e traduzir trechos com IA, "como um Kindle".

**Regras de negócio**

1. **Envio:** só PDF, validado pela assinatura `%PDF` e aberto pelo `pypdf` no servidor para contar páginas e ler título e autor dos metadados. Tamanho máximo `BOOK_MAX_UPLOAD_MB`. PDF protegido por senha ou com DRM é recusado com mensagem clara. Os arquivos são privados (§15.4): só o dono acessa, sem link público e sem compartilhamento. A pessoa declara que tem direito de usar o arquivo para leitura pessoal.
2. **Biblioteca:** grade de livros com capa (primeira página desenhada no navegador), título e autor editáveis, progresso em % e data da última leitura. Busca por título e autor; ordenação por última leitura, título ou data de envio.
3. **Leitor, dois modos:**
   - **Texto** (padrão quando a página tem texto): o texto extraído pelo `pypdf` é mostrado com a tipografia escolhida pela pessoa e se ajusta à tela, como num leitor de e-book. Imagens, tabelas e fórmulas podem se perder; a qualquer momento a pessoa troca para o modo Página.
   - **Página:** o PDF original desenhado pelo `pdfjs-dist`, com zoom. Usado automaticamente nas páginas sem texto (livro escaneado).
4. **Modo leitura:** um botão (e um atalho de teclado `[A VALIDAR]`) coloca o sistema inteiro em modo leitura: some a barra lateral, as guias e o botão do assistente (que vira um ícone discreto), e a tela pode ir para tela cheia. `Esc` ou o botão de sair voltam ao layout normal.
5. **Conforto visual**, salvo por pessoa e aplicado em todos os livros:
   - Temas de leitura com a paleta LF (§12.2): **Papel** (fundo `#FDF7DA`, texto `#110E0C`), **Sépia** (fundo `#F4DDBD`, texto `#110E0C`) e **Noite** (fundo `#110E0C`, texto `#C8B9A6`, menos brilho que o branco puro). Contraste mínimo de 4,5:1, verificado por teste.
   - Tamanho da letra (16 a 32 px), espaçamento entre linhas (1,4 a 2,0), largura da coluna (45 a 80 caracteres), margens e fonte serifada ou sem serifa (fontes do sistema, sem baixar fontes novas).
   - Troca de página sem animação; com "reduzir movimento" ligado no aparelho, nunca há animação.
6. **Navegação:** setas do teclado, toque ou clique nas bordas, deslizar no celular, barra de progresso e ir para página. Marcadores por página, com lista para voltar a eles.
7. **Progresso:** a página e a posição são salvas enquanto a pessoa lê e retomadas em qualquer aparelho.
8. **Tradução por IA:** a pessoa seleciona um trecho ou pede "traduzir esta página" e escolhe o idioma de destino (padrão: português do Brasil). A tradução aparece abaixo do trecho ou lado a lado com o original e é feita pelo Hermes da pessoa, com o modelo escolhido por ela (D-33). Cada tradução de página fica guardada (livro, página, idioma) e não é paga de novo. Conta no limite diário de IA e exige o aceite da IA. Em página escaneada, a tradução depende de um modelo que leia imagem `[A VALIDAR]`; sem ele, a tela explica.
9. **Exclusão e exportação:** desativar a seção apaga livros, arquivos, marcadores, progresso e traduções (D-09). A exportação (RF17) inclui os livros e as traduções.

### RF23 — Administração do sistema pelo `SIGP01`

**Decisão do autor (2026-12-16):** o `SIGP01` tem acesso de administrador do Django para editar o sistema, **exceto os dados privados dos usuários**.

1. **Acesso especial:** só o `SIGP01` (superusuário), na URL `ADMIN_URL` (nunca `/admin/` em produção), com 2FA obrigatório no login e confirmação recente do segundo fator para entrar no admin. Sessão do admin expira após 30 minutos sem uso `[A VALIDAR]`.
2. **O que o `SIGP01` edita no admin:**
   - **Contas:** ativar e desativar usuários, ver código, e-mail, datas de criação e último acesso, seções ativas e se tem 2FA; redefinir o 2FA de quem perdeu o aparelho e os códigos de recuperação (com registro). Código, e-mail e senha não são editáveis pelo admin.
   - **Catálogo de modelos de IA (`AIModelOption`):** o modelo do Go liberado para todos os usuários (um só ativo, D-43), o padrão, o que cada um aceita (texto, PDF, imagem), a retenção informada e quais modelos Go o `SIGP01` usa.
   - **Limites de IA:** limite diário geral e exceções por usuário.
   - **Consumo de IA (`AIUsage`)**, só leitura: por usuário, mensagens, tokens e custo estimado por dia e por mês, sem o conteúdo.
   - **Melhorias (`ImprovementRequest`)** e **registro de ações da IA (`AIAction`)**, só leitura, sem conteúdo pessoal.
   - **Histórico do admin** (`LogEntry`), só leitura.
3. **O que nunca aparece no admin (dados privados):** tarefas, compras, renda, exames, documentos, cofre, lista de desejos, links, lembretes, livros, conversas e mensagens da IA, dados financeiros (contas, faturas, transações e estado do sync), memória do Hermes de cada usuário, tokens do Google e segredos do 2FA. Um teste falha se alguma dessas models for registrada.
4. **Sem "entrar como" outro usuário.** O admin não oferece personificação.
5. **LGPD:** o acesso do administrador a dados pessoais fica limitado ao necessário para operar as contas (princípio da necessidade, art. 6º, III), é protegido por 2FA, fica registrado e é informado na política de privacidade. Com esses limites, o pedido do autor é compatível com a LGPD `[A VALIDAR jurídico]`.
6. **Agente do `SIGP01` (D-37, decidida):** o Hermes pessoal do autor, que também é o agente da vida pessoal dele, é o agente do `SIGP01` dentro do SIGP. Além do que qualquer usuário tem (D-31, sobre os dados do próprio `SIGP01`), ele consulta, por uma API só de leitura (`GET /api/v1/admin/metrics/`), o número de usuários (total, ativos no mês, novos no mês) e o consumo de IA de cada usuário (identificado pelo código, com mensagens, tokens, modelo e custo estimado), sem conteúdo de conversas ou dados pessoais. Ele não aprende com os dados dos outros usuários.

### RF24 — Finanças (`finances`)

**Decisão do autor (2026-12-24):** seção **Finanças**, chave `finances`, rota `/financas`, **só para o `SIGP01`** (superusuário e dono da conta Pluggy Passport). Os demais usuários não veem a seção no catálogo, no onboarding nem na sidebar, e a API responde 404 para eles, como em "Melhorias do sistema" (RF20). Outros usuários, outros bancos e o uso comercial ficam para depois (seção 20).

**Fatos verificados em 2026-12-24 (conta do autor no Santander, por script de teste fora do projeto):**

- O acesso é pelo **Pluggy Passport** (produto pessoal, de um CPF, com até 5 conexões): as credenciais saem de "Acesso via API" (`Client ID` e `Client Secret`; o secret aparece uma vez e expira em 180 dias) e o `itemId` da conexão do banco sai de "Conexões na API". Não há widget Connect nem connect token do Dashboard; esse é o produto pago, multiusuário.
- Autenticação: `POST /auth` com `clientId` e `clientSecret` devolve uma `apiKey` válida por 2 horas, enviada no cabeçalho `X-API-KEY` das leituras.
- Leituras: `GET /accounts?itemId`, `GET /v2/transactions?accountId` e `GET /bills?accountId`. A v1 de transações foi desligada e responde **HTTP 410**; a v2 pagina por cursor `next` e não aceita filtro por fatura na consulta.
- Dados devolvidos: contas `BANK` (corrente e poupança) e `CREDIT` (dois cartões), extrato dos últimos 12 meses nas contas e no cartão, 12 faturas fechadas por cartão, parcelas com `installmentNumber` e `totalInstallments` (inclusive futuras, `PENDING`), um mesmo cartão com 4 finais de cartão e um cartão inativo (sem transações e com limite mínimo).
- Comportamentos que o código precisa tratar: a soma das transações com `billId` diferiu do `totalAmount` em 12 de 12 faturas; fatura aberta não existe como objeto (só compras `PENDING` sem `billId`); a resposta pode trazer **HTTP 423**, que é limite operacional do provedor.

**Fatos verificados em 2026-12-25 (investimentos e empréstimos, mesma conta e mesmo item):**

- `GET /investments?itemId` devolve `{page, total, totalPages, results}` (paginação por `pageSize` e `page`, padrão 500); vieram 4 posições: 3 `TOTAL_WITHDRAWAL` (zeradas) e 1 `ACTIVE` (CDB do Santander: `amountOriginal` 2000, `amount` 2102,80, `taxes` 23,13, `balance` 2079,67, `rate` 103, `rateType` `CDI`, `ratePeriodicity` `DAILY`, `dueDate` 2030-06-10, `quantity` 200000, `value` 0,010514). `amountProfit`, `annualRate`, `lastMonthRate` e `lastTwelveMonthsRate` não fazem parte do Open Finance e vêm nulos. `taxes2` veio zero.
- `GET /loans?itemId` devolve o mesmo formato de página; veio 1 contrato (`kind` `LOAN`, `type` `CHEQUE_ESPECIAL`, `contractAmount` 4000, `contractDate` 2026-12-17, `dueDate` 2027-01-17, `preFixedRate` 1,51817, `CET` 0, `payments.contractOutstandingBalance` 0, parcelas zeradas; `contractNumber` e `ipocCode` presentes).
- `GET /identity` devolve CPF, nome, nascimento e endereço do titular: **não é importado** (RF24.11). `GET /payment-data` responde 403 para o item.

**Regras de negócio**

1. **Acesso só do `SIGP01` (D-40):** a seção `finances` tem disponibilidade restrita ao superusuário; catálogo, onboarding, configurações e sidebar dos demais não a mostram, e qualquer rota `/api/v1/finances/...` chamada por outro usuário responde **404**. O `SIGP01` ativa e desativa a seção como qualquer outra.
2. **Tela `/financas`:** seis guias: **Visão geral** (saldos das contas, limite usado e disponível, fatura aberta estimada, próximos vencimentos, patrimônio líquido estimado, investimentos e empréstimos resumidos e último sync), **Extrato** (filtros por conta, período, texto, status e final do cartão; paginado de 20 em 20, mais recente primeiro), **Cartões** (por cartão, o histórico de faturas fechadas e os lançamentos de cada uma), **Parcelamentos** (compras parceladas agrupadas), **Investimentos** (posições, rendimento, alocação e vencimentos) e **Empréstimos** (contratos, saldo devedor, parcelas e taxas).
3. **Provedor e configuração:** Pluggy Passport, com `PLUGGY_CLIENT_ID`, `PLUGGY_CLIENT_SECRET` e `PLUGGY_ITEM_ID` (seção 14.5) e `FINANCES_OWNER_CODE` (`SIGP01`). Sem as três credenciais, a seção fica indisponível e a API responde 503 com o código `finances_not_configured`, sem chamar o provedor.
4. **Espelho local e sincronização:** contas, faturas, transações, investimentos, empréstimos e o estado do sync ficam no banco do SIGP (seção 10.2); a tela lê só do espelho. O provedor é chamado pelo botão **Atualizar** (`POST /api/v1/finances/sync/`, com trava de 5 minutos e resposta 429 com o tempo restante se chamado antes) e pelo comando `manage.py sync_finances`, para o cron diário; abrir a tela não chama o provedor. A sincronização busca tudo antes de gravar: se uma chamada falhar no meio, o espelho não muda (tudo ou nada). O que já foi sincronizado não é apagado quando sai da janela do provedor.
5. **Autenticação e segredos:** a `apiKey` fica só em memória do processo, é renovada ao expirar (2 h) e em resposta 401, e nunca é gravada no banco, em log ou em resposta. O `Client Secret` fica só no `.env` ou Docker secret do servidor; expirado (180 dias), a tela pede um novo acesso no Passport, sem apagar o espelho. **HTTP 423** é tratado como limite operacional: mensagem clara, nada é apagado e o sync pode ser repetido mais tarde.
6. **Contas e cartões:** tipo `BANK` (corrente e poupança) e `CREDIT` (cartões), com saldo e limites como o banco devolve, em BRL e `Decimal` (nunca `float`). Um cartão sem transações na janela e com limite mínimo aparece marcado como **inativo**, com aviso, sem sumir. Um mesmo cartão pode concentrar vários finais: o final aparece em cada lançamento e pode ser filtrado; a fatura continua sendo do cartão (conta), não do final.
7. **Faturas fechadas:** vêm de `/bills`, com vencimento, fechamento, total, pagamento mínimo, pagamentos e encargos. **O total da fatura é sempre `totalAmount`; nunca a soma das transações** (no teste, a soma divergiu em todas as faturas). O `billId` serve só para agrupar os lançamentos da fatura.
8. **Fatura aberta (estimada):** não existe objeto de fatura aberta. A tela mostra "fatura aberta (estimada)" como a soma das transações `PENDING` sem `billId`, ao lado do saldo devedor atual do cartão, com a explicação de que é estimativa e de que o app do banco é a fonte oficial.
9. **Sinais e datas:** no banco o valor já vem com sinal (débito negativo, crédito positivo); no cartão a compra vem como `DEBIT` positivo e o pagamento ou estorno como `CREDIT` negativo. A tela normaliza a exibição (compra como saída, pagamento como entrada) e o banco guarda o valor e o tipo originais. Datas em `America/Sao_Paulo`, mostradas `dd/mm/aaaa`; valores em `R$` pt-BR.
10. **Parcelamentos:** agrupados por heurística (descrição normalizada, final do cartão, total de parcelas, valor e data da compra), sempre rotulados como **"agrupamento provável"**, com parcela paga/total, restantes e próximas datas. Parcelas futuras (`PENDING` com data à frente) aparecem como **previstas**.
11. **Minimização e LGPD:** guardar só o necessário para a tela: id do provedor, tipo, nome, final de 4 dígitos do cartão ou conta, valores, datas, descrição, categoria, parcelas, `billId` e status. **Nunca** copiar nem exibir CPF (`taxNumber`), nome do titular, número completo de conta ou cartão, `paymentData` de pagador/recebedor nem identificador de dispositivo. Dados financeiros são dados pessoais (LGPD, art. 5º, I): acesso só do dono (aqui, o `SIGP01`), sem registro no Django Admin (RF23.3), fora dos logs, incluídos na exportação e na exclusão da conta (RF17) e apagados ao desativar a seção (D-09). Revogar o consentimento ou desconectar a conta é no Passport; a tela registra a data do último sync e orienta quando o provedor recusar.
12. **API:** `GET /api/v1/finances/summary/`, `accounts/`, `transactions/`, `bills/`, `bills/<id>/`, `installments/`, `investments/`, `loans/`, `GET` e `POST /api/v1/finances/sync/`. Todas exigem sessão, onboarding concluído, seção ativa e o dono `SIGP01`; outro usuário recebe 404.
13. **Limites desta versão:** sem escrita, pagamento, Pix ou iniciação de transação; sem outros bancos; sem categorização própria, orçamento, projeções ou notificações; sem agendador próprio (o cron diário fica no host; Sprint 13). O provedor devolve cerca de 12 meses de extrato na primeira carga, e o Passport atualiza os dados a cada 24 h.

14. **Investimentos:** posições de renda fixa, fundos, ações, previdência e demais tipos que o provedor devolver, com nome, tipo e subtipo, emissor, status, valores (aplicado, bruto, imposto de renda, IOF, líquido e disponível para saque), quantidade e valor da cota, taxa contratada (`rate` e `rateType`, ex.: 103% do CDI) ou taxa fixa ao ano, data de referência, aplicação, emissão, carência e vencimento. **O valor atual é o `balance` (líquido, depois de impostos); o bruto é `amount`; o rendimento calculado é `amount − amountOriginal` (bruto) e `balance − amountOriginal` (líquido)**, porque o Open Finance não devolve `amountProfit`. O `amountProfit`, quando vier, tem precedência sobre o cálculo do líquido. As posições ativas entram nos totais e nos insights; as resgatadas (`TOTAL_WITHDRAWAL`) e as pendentes aparecem à parte, com rótulo, e somam zero. A alocação por tipo e por indexador usa o líquido. O que veio do provedor é `Decimal`; percentuais são calculados com `Decimal` e arredondados em duas casas. Sem cotação de mercado própria: a tela mostra o que o banco informa e a data de referência.
15. **Empréstimos e financiamentos:** contratos de crédito (cheque especial, empréstimo pessoal, consignado, financiamento e demais tipos do Open Finance), com nome e tipo, valor contratado, saldo devedor (`payments.contractOutstandingBalance`), total restante, próxima parcela, parcela em atraso, taxa (pré ou pós), CET, periodicidade, datas de contrato, primeira parcela e vencimento e contagem de parcelas (total, pagas, restantes). **O saldo devedor do contrato é o `contractOutstandingBalance`**; um contrato com `contractAmount` e sem saldo devedor informado é mostrado como "sem saldo devedor informado", não como zero. `contractNumber`, `ipocCode`, `cnpjConsignee`, garantias e listas de pagamentos e encargos **não** são guardados. O tipo é mostrado com rótulo em português, com o código original guardado.
16. **Patrimônio e insights na Visão geral:** a Visão geral passa a mostrar (a) o patrimônio líquido estimado, **soma dos saldos das contas bancárias + valor líquido dos investimentos − saldo devedor dos cartões − saldo devedor dos empréstimos**, com a explicação de que é uma estimativa do espelho e de que o app do banco é a fonte oficial; (b) o bloco de investimentos (aplicado, líquido, rendimento bruto, rendimento líquido, rentabilidade líquida %, imposto estimado, quantidade de posições ativas e resgatadas, alocação por tipo e por indexador com participação %, próximos vencimentos) e (c) o bloco de empréstimos (contratado, saldo devedor, quantidade). Nenhum insight chama o provedor: todos saem do espelho. Cálculo com `Decimal`; percentual de rentabilidade nulo quando o aplicado é zero. No cartão, o "saldo devedor" é o `balance` (positivo) que o banco já informa.

## 7. Requisitos não funcionais

| ID | Categoria | Requisito | Meta e verificação |
|---|---|---|---|
| RNF01 | Responsividade | Layout para mobile (≥ 360 px), tablet (≥ 768 px) e desktop (≥ 1024 px), seguindo o design system. Sidebar vira gaveta abaixo de 1024 px e a barra de guias vira seletor abaixo de 768 px. Listas viram cartões no mobile. | Testes E2E (Playwright) em 375, 768 e 1280 px nas jornadas principais. |
| RNF02 | Validação | Toda entrada passa por validação no **servidor** (serializers + validators + `clean()` das models). A validação no navegador (TypeScript) só antecipa erros e mostra os erros devolvidos pela API em cada campo. | Testes de API com dados inválidos em cada app + Vitest dos formulários. |
| RNF03 | Controle de acesso | Todo endpoint privado exige sessão (permissão padrão `IsAuthenticated`, negando por padrão), filtra por `owner` e confere a seção ativa. Objeto de outro usuário → **404**. Sem sessão → **401**, e a SPA leva ao login. | Testes de acesso cruzado em todo endpoint com ID (lista, detalhe, edição, exclusão, download, revelar). |
| RNF04 | Persistência e testes | PostgreSQL em todos os ambientes, inclusive nos testes. Toda regra de negócio tem teste com o runner do Django. | `coverage run manage.py test` verde no CI, com cobertura ≥ 80% (`fail_under = 80`) nas apps do projeto (D-17). |
| RNF05 | Deploy | Plano com variáveis de ambiente, custos, backup e restauração (seção 16). | Restore testado antes do go-live. |
| RNF06 | Localização | `LANGUAGE_CODE="pt-br"`, `TIME_ZONE="America/Sao_Paulo"`, `USE_TZ=True`. Interface em pt-BR, datas `dd/mm/aaaa` e moeda `R$` com `Intl` (`pt-BR`, `America/Sao_Paulo`). | Vitest das funções de formatação + teste de API das datas. |
| RNF07 | Segurança HTTP | HTTPS obrigatório, HSTS, cookies de sessão `Secure`/`HttpOnly`/`SameSite=Lax`, CSRF em toda escrita, CSP nativa do Django 6 (`SECURE_CSP`) sem `unsafe-inline`, `X-Content-Type-Options`, `Referrer-Policy`, `X-Frame-Options: DENY`. | `manage.py check --deploy` sem avisos + teste de cabeçalhos. |
| RNF08 | Desempenho | API paginada (20 por página, padrão), `select_related`/`prefetch_related`, índices `(owner, ...)`. SPA com divisão de código por seção (`React.lazy`) e assets com hash e cache longo. | M6 e M7 (seção 1.4). `assertNumQueries` nas listas. |
| RNF09 | Acessibilidade | WCAG 2.1 AA: contraste (pares da seção 12.2), foco visível, labels, navegação por teclado, padrão WAI-ARIA nos componentes (modal, guias, menu), `prefers-reduced-motion`. | Teste automático de contraste dos tokens (Sprint 1) + axe-core nos testes E2E + auditoria `design:accessibility-review` na Sprint 12. |
| RNF10 | Observabilidade | Logs estruturados (JSON em produção) sem dados pessoais, endpoint `/health/`, access log do Traefik. Erros da SPA mostram mensagem amigável e não expõem detalhes técnicos. | Teste do `/health/` + revisão de logs. |
| RNF11 | Qualidade de código | Backend: PEP 8, PEP 257 (docstrings), PEP 484 (type hints em services, serializers e validators), lógica de negócio em `services.py`, valores monetários em `DecimalField`. Frontend: TypeScript estrito (`strict: true`), sem `any` implícito, componentes com TSDoc. | Ferramentas da seção 8.1 no pre-commit e no CI (D-17). |
| RNF12 | Continuidade | RPO ≤ 24 h, RTO ≤ 4 h `[A VALIDAR]`. | Backup diário e restore mensal (seção 16.8). |
| RNF13 | Interface em SVG | Ícones, logo, ilustrações, estados vazios, avatar sem foto, indicadores de carregamento e marcadores visuais são **SVG**. Ícones usam `currentColor` para seguir o tema; SVG decorativo leva `aria-hidden="true"` e SVG com significado leva `<title>`/`aria-label`. Sem fontes de ícone, sem emoji como ícone e sem imagem rasterizada na interface. As únicas imagens raster são as fotos e os arquivos enviados pelo usuário. Ícones vêm do Lucide (`lucide-react`, D-27). Logo, ilustrações e ícones próprios são SVGs otimizados (SVGO) e importados como componentes React (`vite-plugin-svgr`). | Teste no CI que falha se houver `.png/.jpg/.gif/.webp` em `frontend/src` ou import de fonte de ícone. Revisão `lf-design`. |
| RNF14 | Contrato API ↔ frontend | Tipos TypeScript gerados do esquema OpenAPI da API, nunca escritos à mão para os payloads. | O CI regenera os tipos e falha se houver diferença (seção 8.1). |
| RNF15 | Integrações externas | Toda chamada a serviço de terceiro parte do servidor, autenticada com segredo que nunca chega ao navegador, com tempo limite e tratamento de erro. Falha do provedor degrada só a função que depende dele: a tela mostra mensagem clara, nenhum dado é apagado e o resto do SIGP continua funcionando. | Testes com HTTP simulado (timeout, 401, 423, 5xx) na Sprint 5B; revisão `lf-security-review`. |

---

# Parte 3 — Dados, regras, arquitetura e apps

## 8. Stack e versões confirmadas

Consultas feitas em 2026-12-16 (PyPI, registro npm, Docker Hub, documentação do Django 6.1 e do allauth).

### Backend

| Componente | Versão escolhida | Fonte e compatibilidade |
|---|---|---|
| Python | **3.15.3** | `python3 --version` na máquina local. Imagem `python:3.15-slim` existe no Docker Hub. |
| Django | **6.1.4** | PyPI: `requires_python >=3.12`, classificadores Python 3.12–3.15. |
| Django REST Framework | **3.18.3** (D-25, decidida) | PyPI: classificadores Django 5.2, 6.0 e 6.1. |
| drf-spectacular | **0.30.0** (D-25) | PyPI: classificadores até Django 6.0 → compatibilidade com 6.1 `[A VALIDAR na Sprint 0]`. |
| PostgreSQL | **18** (`postgres:18`, tag `18.7` existe) | Documentação do Django 6.1: "Django supports PostgreSQL 15 and higher". |
| psycopg | **3.3.10** (`psycopg[binary]`) | PyPI, `>=3.10`. O Django 6.1 exige psycopg ≥ 3.1.12. |
| django-allauth | **65.23.1** (headless) | PyPI: classificadores Django 6.1 e Python 3.15. Documentação: modo headless com cliente `browser` e sessão por cookie. |
| cryptography | **51.0.1** | PyPI. Fernet/MultiFernet para o cofre. |
| Pillow | **13.0.0** | PyPI. Validação e regravação de imagens. Lê JPEG, PNG, WebP, GIF e AVIF sem plugin (documentação do Pillow). |
| Cliente do Hermes | a definir na Sprint 9C | O servidor de API do Hermes fala o formato OpenAI (`/v1/chat/completions`, `/v1/responses`, `/v1/runs`). O SIGP usa um cliente HTTP compatível (SDK `openai` apontado para o Hermes, ou `httpx`), atrás da interface `ai/providers.py`. Os modelos são do OpenCode, configurados no Hermes, não no SIGP. |
| pypdf | 7.4.0 (BSD-3-Clause, Python >= 3.10, PyPI em 2026-12-16) | Ler páginas, metadados e texto dos livros (RF22). Puro Python, sem dependência nativa. |
| fido2 | 2.3.0 (licença BSD, Python >= 3.11, PyPI em 2026-12-16) | Usado pelo allauth para as chaves de acesso (WebAuthn, D-38). Em desenvolvimento, `localhost` precisa de `MFA_WEBAUTHN_ALLOW_INSECURE_ORIGIN` conforme a documentação do allauth; nunca em produção. |
| django-allauth `mfa` | mesmo pacote do allauth | TOTP, códigos de recuperação e reautenticação por código no modo headless (documentação do allauth). |
| pillow-heif | **1.9.0** | PyPI, `>=3.11`. Adotada na Sprint 5 (HEIC, seção 4). O código é BSD-3; a wheel binária embute libheif e libde265 (LGPLv3) e x265 (GPLv2) e se declara GPLv2. |
| django-environ | **0.14.0** | PyPI. |
| whitenoise | **6.12.0** | PyPI. Serve os arquivos estáticos e o build da SPA. |
| gunicorn | **27.0.1** | PyPI. |
| Cliente da Pluggy (Passport) | HTTP direto com `requests` 2.34.2 (decidido na Sprint 5B) | O Passport expõe REST (`POST /auth`, `GET /accounts`, `GET /v2/transactions`, `GET /bills`). Sem o SDK `pluggy_sdk` e sem dependência nova. |

### Frontend

| Componente | Versão escolhida | Fonte e compatibilidade |
|---|---|---|
| Node.js / npm | **26.15.0 LTS** / 12.2.3 | Máquina local. Imagem de build `node:26-slim` `[A VALIDAR tag]`. |
| React / React DOM | **19.3.1** | npm. |
| TypeScript | **6.0.3** | npm. A versão mais recente é a 7.0.2, mas o `typescript-eslint` 8.76.0 aceita só `typescript >=4.8.4 <6.1.0` (dependência declarada). Subir para a 7 quando o `typescript-eslint` aceitar. |
| Vite / `@vitejs/plugin-react` | **8.4.4** / 6.3.1 | npm, Node `^20.19 \|\| >=22.12`. |
| Tailwind CSS / `@tailwindcss/vite` | **4.3.5** | npm. Tokens em `@theme`, como no EngendrarSystem. |
| React Router | **8.5.5** | npm, Node `>=22.22`, React `>=19.2.7`. |
| TanStack Query | **5.108.7** | npm, React 18 ou 19. Cache e sincronização dos dados da API. |
| vite-plugin-svgr | **5.2.0** | npm. SVG como componente React. |
| openapi-typescript | **7.13.0** | npm. Gera os tipos TypeScript a partir do OpenAPI. |
| pdfjs-dist | 6.5.438 (Apache-2.0, npm em 2026-12-16) | Desenhar as páginas dos livros no modo Página e as capas (RF22). Configurado com `isEvalSupported: false` (o pdf.js teve falha de execução de código por fontes maliciosas, a CVE-2024-4367, corrigida na 4.2.67) e worker servido da mesma origem. |
| Ícones SVG (D-27, decidida) | `lucide-react` **1.93.0** (licença ISC) | npm, React 16–19. Cada ícone é um componente que desenha um `<svg>` inline; o build inclui só os ícones importados. |

### Infra

| Componente | Versão | Fonte |
|---|---|---|
| Traefik | **v3.8** (tag `v3.8.2` existe) | Docker Hub. |
| Docker / Compose (dev) | 29.10.1 / v5.8.1 | `docker --version` e `docker compose version` locais. |

**Regras de versão**

- `requirements.txt` e `requirements-dev.txt` fixam versões exatas (`==`). O frontend usa `package-lock.json` versionado e `npm ci`.
- A Sprint 0 confirma que todas as dependências Python instalam na imagem `python:3.15-slim` (wheels `cp315`) `[A VALIDAR]`. Se alguma falhar, a alternativa é Python 3.14 na imagem, registrando a decisão.
- Recursos nativos do Django 6.x usados: CSP (`ContentSecurityPolicyMiddleware`, `SECURE_CSP`), confirmado na documentação 6.1. O framework de tasks (`django.tasks`) **não** é usado na V1.
- **Por que DRF e não só views do Django (D-25, decidida):** o pedido manda usar recursos nativos do Django. A API, porém, precisa de serialização, validação, paginação, autenticação por sessão com CSRF e esquema OpenAPI, que o Django não oferece prontos. O DRF segue os padrões do Django (serializers parecidos com ModelForms, views genéricas parecidas com as CBVs, permissões) e usa o `django.contrib.auth` e a sessão nativos por baixo.

### 8.1 Ferramentas de qualidade (D-17, decidida)

Configuração do backend em `pyproject.toml`. Configuração do frontend em `frontend/eslint.config.js`, `frontend/.prettierrc.json`, `frontend/tsconfig.json` e `frontend/vitest.config.ts`. Versões consultadas em 2026-12-16.

| Ferramenta | Versão | Para quê | Onde roda |
|---|---|---|---|
| `ruff` | 0.17.7 | Backend: lint (PEP 8, imports, pyupgrade, bugbear, segurança `S`, Django `DJ`) e formatação | pre-commit + CI |
| `mypy` + `django-stubs` | 2.5.0 + 6.1.3 | Backend: checagem dos type hints. Modo estrito em `services.py`, `serializers.py`, `validators` e `base/` | pre-commit + CI |
| `coverage` | 7.18.0 | Backend: cobertura, `fail_under = 80` | CI |
| `pip-audit` | 2.10.1 | Backend: vulnerabilidades nas dependências | CI e antes de cada deploy |
| Checks do Django | nativo | `manage.py check`, `check --deploy` com as configurações de produção e `makemigrations --check --dry-run` | CI |
| ESLint + `typescript-eslint` | 10.17.0 + 8.76.0 | Frontend: lint com regras de TypeScript, React Hooks e TSDoc | pre-commit + CI |
| Prettier | 3.10.3 | Frontend: formatação | pre-commit + CI |
| `tsc --noEmit` | TypeScript 6.0.3 | Frontend: checagem de tipos em modo estrito | pre-commit + CI |
| Vitest + Testing Library + jsdom | 5.1.2 + 16.3.3 (`@testing-library/react`) + 14.6.15 (`user-event`) + 31.3.0 | Frontend: testes de componentes, hooks, estado das guias, formatação. Cobertura ≥ 80% em `src/lib` e `src/features` `[A VALIDAR meta]` | CI |
| Playwright + `@axe-core/playwright` | 1.66.0 + 4.14.1 | E2E das jornadas no Chromium contra a stack do Compose, em 375/768/1280 px, com auditoria de acessibilidade axe em cada tela | CI |
| `npm audit` | npm 12 | Frontend: vulnerabilidades nas dependências (`--omit=dev`) | CI |
| Drift do contrato | `drf-spectacular` + `openapi-typescript` | Gera `schema.yml` e `frontend/src/lib/api/schema.d.ts`; o CI falha se houver diferença sem commit | CI |
| Checagem de SVG | script do projeto | Falha se houver imagem raster ou fonte de ícone em `frontend/src` (RNF13) | CI |
| `pre-commit` | 4.7.0 | Roda ruff, mypy, ESLint, Prettier, `tsc`, `check-added-large-files`, `detect-private-key` e gitleaks antes de cada commit | máquina local |
| gitleaks | hook oficial e GitHub Action | Impede que segredos entrem no Git `[A VALIDAR versão]` | pre-commit + CI |
| GitHub Actions | — | Pipeline: backend (ruff → mypy → `makemigrations --check` → testes com PostgreSQL 18 + coverage → `check --deploy` → pip-audit) ∥ frontend (ESLint → Prettier → `tsc` → Vitest + cobertura → build) → drift do contrato → checagem de SVG → E2E Playwright + axe → gitleaks → build da imagem | a cada push e PR |

**Regra:** uma sprint só fecha com o pipeline inteiro verde. Ignorar uma regra (`# noqa`, `# type: ignore`, `eslint-disable`, `@ts-expect-error`) exige um comentário com o motivo na mesma linha.

## 9. Arquitetura e organização

### 9.1 Visão de camadas

```mermaid
flowchart TB
    U["Navegador: SPA React"] --> CF["Cloudflare (DNS, WAF, proxy)"]
    CF --> TR["Traefik (TLS, roteamento, rate limit)"]
    TR --> APP["Django + gunicorn (app)"]
    APP --> SHELL["Página inicial da SPA e assets (WhiteNoise)"]
    APP --> API["API /api/v1 (DRF)"]
    APP --> AUTH["/_allauth headless (Google)"]
    APP --> HERMES["Hermes Agent da VPS (modelos OpenCode)"]
    API --> DB[("PostgreSQL 18")]
    API --> MEDIA[("Volume de mídia privada")]
    AUTH --> G["Google OAuth 2.0"]
    API --> SMTP["SMTP do Gmail (D-18)"]
    API --> PLUGGY["Pluggy Passport (Open Finance)"]
```

**D-26, decidida (mesma origem):** um único serviço `app` atende tudo no mesmo domínio. O build da SPA (Vite) vai dentro da imagem. O WhiteNoise serve os assets com hash. Uma view do Django (`spa_shell`) devolve o `index.html` para qualquer rota que não seja `/api/`, `/_allauth/`, `/accounts/`, admin ou `/health/`, já com `data-theme` do usuário e cabeçalhos de CSP. Sessão por cookie e CSRF funcionam sem CORS.

**Camadas no backend:** views da API (ViewSets finos) → serializers (validação) → services (regras de negócio) → models/managers (persistência e filtro por dono).

**Camadas no frontend:** páginas (rotas) → features (componentes e hooks de cada seção) → `lib/api` (cliente HTTP tipado pelo OpenAPI + TanStack Query) → componentes do design system → tokens.

### 9.2 Fluxo de uma requisição privada da API

```mermaid
flowchart TD
    A["Chamada da SPA para /api/v1/..."] --> B{"Sessão válida?"}
    B -->|"Não"| L["401: a SPA leva ao login e guarda a rota"]
    B -->|"Sim"| W{"Escrita (POST, PUT, PATCH, DELETE)?"}
    W -->|"Sim"| X{"Token CSRF válido?"}
    X -->|"Não"| XF["403 CSRF"]
    X -->|"Sim"| C
    W -->|"Não"| C{"Onboarding concluído?"}
    C -->|"Não"| O["403 onboarding_required"]
    C -->|"Sim"| D{"Seção ativa para o usuário?"}
    D -->|"Não"| S["403 section_inactive"]
    D -->|"Sim"| E["get_queryset filtrado por owner"]
    E --> F{"Objeto existe para este owner?"}
    F -->|"Não"| N["404"]
    F -->|"Sim"| G["Executa a ação e responde JSON"]
```

### 9.3 Árvore de diretórios proposta

```text
.
├── .env.example
├── .gitignore
├── .dockerignore
├── .pre-commit-config.yaml
├── .github/workflows/ci.yml
├── Dockerfile                  # multi-stage: build do frontend (Node) + backend (Python)
├── docker-compose.yml          # dev: app + db + frontend (Vite)
├── docker-stack.yml            # prod: traefik + app + db
├── entrypoint.sh               # wait_for_db + migrate (advisory lock) + collectstatic
├── manage.py
├── requirements.txt            # dependências de produção
├── requirements-dev.txt        # ruff, mypy, django-stubs, coverage, pip-audit, pre-commit
├── pyproject.toml              # configuração de ruff, mypy e coverage
├── schema.yml                  # OpenAPI gerado (versionado, conferido no CI)
├── README.md
├── PRD.md
├── design_system/
│   └── design-system.html      # referência visual (EngendrarSystem + paleta LF)
├── core/                       # projeto Django
│   ├── settings.py             # único, lê .env e Docker secrets
│   ├── urls.py                 # /api/v1/, /_allauth/, /accounts/, admin, /health/, spa_shell
│   ├── asgi.py
│   └── wsgi.py
├── base/                       # infraestrutura compartilhada
│   ├── models.py               # BaseModel, OwnedModel
│   ├── managers.py             # OwnedQuerySet
│   ├── api.py                  # OwnedViewSet, permissões (OnboardingCompleted, SectionEnabled, RecentReauth), paginação
│   ├── files.py                # validadores de arquivo, upload_to, FileResponse protegido
│   ├── views.py                # health, spa_shell, erros
│   └── management/commands/    # wait_for_db, check_first_user
├── accounts/                   # User, código, auth local, adapter do allauth, perfil, tema, foto, LGPD
├── sections/                   # catálogo, preferências, onboarding, exclusão de dados ao desativar
├── dashboard/                  # Início
├── todos/  shopping/  income/  health/  documents/
├── bookmarks/  vault/  wishlist/  reminders/  studies/  ai/  finances/
│   └── (cada app: models.py, serializers.py, services.py, api.py, urls.py, admin.py*, tests/)
├── frontend/
│   ├── package.json  package-lock.json  vite.config.ts  tsconfig.json
│   ├── eslint.config.js  .prettierrc.json  vitest.config.ts  playwright.config.ts
│   ├── index.html
│   ├── e2e/                    # specs Playwright + axe por jornada
│   └── src/
│       ├── main.tsx
│       ├── app/                # roteador, AppShell (sidebar + barra de guias), provedores
│       ├── tabs/               # estado das guias (reducer), TabBar, TabPanel com roteador em memória
│       ├── components/         # design system: Button, Input, Select, Checkbox, Card, List, Badge,
│       │                       # Modal, Toast, EmptyState, Pagination, Sidebar, Topbar, Avatar
│       ├── icons/              # componente Icon (envolve o Lucide) + ícones próprios em SVG
│       ├── illustrations/      # SVGs de estados vazios e onboarding
│       ├── features/           # auth, onboarding, settings, dashboard, todos, shopping, income,
│       │                       # health, documents, bookmarks, vault, wishlist, reminders, finances
│       ├── hooks/
│       ├── lib/                # api/ (cliente + schema.d.ts gerado), format (Intl), csrf, validation
│       ├── pages/              # uma página por rota
│       ├── styles/             # tokens.css (@theme), base/, components/, layout/
│       └── tests/              # Vitest
├── scripts/
│   ├── backup.sh
│   ├── restore.sh
│   ├── deploy.sh
│   └── check_svg_only.py       # RNF13
└── docs/
    ├── deploy.md
    ├── backup.md
    └── runbook.md
```

`admin.py*`: só nas apps permitidas (seção 15.6).

### 9.4 Apps do backend e módulos do frontend

| App (backend) | Feature (frontend) | Responsabilidade | RF |
|---|---|---|---|
| `base` | `components/`, `lib/` | Models base, permissões, paginação, arquivos privados, health, página inicial da SPA | transversal |
| `accounts` | `features/auth`, `features/settings` | `User`, código, login local, adapter do allauth, perfil, tema, foto, senhas, vínculo Google, LGPD | RF01, RF02, RF04, RF05, RF17 |
| `sections` | `features/onboarding`, `features/settings` | Catálogo, preferências, onboarding, exclusão de dados ao desativar | RF03 |
| — | `tabs/` | Guias internas (só frontend) | RF18 |
| `dashboard` | `features/dashboard` | Início | RF06 |
| `todos` | `features/todos` | Tarefas | RF07 |
| `shopping` | `features/shopping` | Compras | RF08 |
| `income` | `features/income` | Renda mensal | RF09 |
| `health` | `features/health` | Exames, resultados, histórico, gráfico e comparação | RF10 |
| `documents` | `features/documents` | Documentos | RF11 |
| `bookmarks` | `features/bookmarks` | Links úteis | RF12 |
| `vault` | `features/vault` | Senhas cifradas, reautenticação, revelação | RF13 |
| `wishlist` | `features/wishlist` | Lista de desejos | RF14 |
| `reminders` | `features/reminders` | Lembretes e cálculo de vencimento | RF15 |
| `studies` | `features/studies` | Biblioteca, leitor, modo leitura, marcadores e traduções | RF22 |
| `ai` | `features/ai`, `components/AssistantWidget` | Provedores de IA, consentimentos, limites, chat, assistente contextual, melhorias pelo `SIGP01` | RF16, RF19, RF20, RF10.3 |
| `finances` | `features/finances` | Contas, cartões, extrato, faturas e parcelamentos do Open Finance via Pluggy Passport, só `SIGP01` | RF24 |

Nomes que evitam conflito: `todos` (e não `tasks`, para não confundir com `django.tasks`), `health` para exames e `vault` para senhas.

### 9.5 Rotas

| Tipo | Rota | Observação |
|---|---|---|
| SPA pública | `/entrar`, `/cadastro`, `/recuperar-senha`, `/redefinir-senha/:uid/:token`, `/retorno-google`, `/privacidade` | — |
| SPA privada | `/` (Início), `/boas-vindas/secoes`, `/tarefas`, `/compras`, `/renda`, `/exames`, `/documentos`, `/links`, `/senhas`, `/desejos`, `/lembretes`, `/estudos`, `/estudos/:id/ler`, `/ia`, `/ia/:conversa`, `/ia/melhorias` (só `SIGP01`), `/financas` (só `SIGP01`), `/configuracoes/*`, `/aceite`, `/seu-codigo` | Abertas dentro das guias, menos `/aceite` e `/seu-codigo`, que são passos anteriores ao app |
| API | `/api/v1/auth/*`, `/api/v1/me/*`, `/api/v1/sections/*`, `/api/v1/dashboard/`, `/api/v1/<secao>/*` (inclui `studies`, `ai` e `finances`) | DRF, sessão + CSRF |
| API do agente do autor | `/api/v1/admin/metrics/` | Só leitura, `SIGP_METRICS_TOKEN` (RF23.6) |
| allauth | `/_allauth/browser/v1/auth/provider/redirect`, `/_allauth/browser/v1/account/providers`, `/accounts/google/login/callback/` (callback do provedor) e `/accounts/google/simulado/autorizar/` (só do Google simulado; desligado, responde 404) | `HEADLESS_ONLY = True`; o resto de `/_allauth/` e `/accounts/` responde 404 |
| Técnicas | `/health/`, `ADMIN_URL` (≠ `/admin/` em produção), `/api/v1/schema/` (só em dev) | — |

## 10. Modelo de dados

### 10.1 Models abstratas base

```python
# base/models.py (referência — implementar na Sprint 0)
class BaseModel(models.Model):
    created_at = models.DateTimeField("criado em", auto_now_add=True)
    updated_at = models.DateTimeField("atualizado em", auto_now=True)

    class Meta:
        abstract = True
        ordering = ("-created_at",)

class OwnedModel(BaseModel):
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="%(app_label)s_%(class)s_set",
        verbose_name="dono",
    )

    objects = OwnedQuerySet.as_manager()  # .for_user(user)

    class Meta:
        abstract = True
        indexes = [models.Index(fields=["owner", "-created_at"])]
```

Toda model de negócio herda de `OwnedModel`. As exceções são `User` (herda `AbstractUser` + `BaseModel`) e `SectionPreference` (também `OwnedModel`).

### 10.2 Entidades

| Model (app) | Campos principais | Restrições e índices |
|---|---|---|
| `User` (accounts) | `code` (char 12, único, não editável), `user_uuid` (UUID interno), `email` (único sem diferenciar maiúsculas), `full_name`, `theme` (`light`/`dark`), `avatar` (ImageField privado, opcional), `onboarding_completed_at`, `privacy_policy_version`, `privacy_consented_at`, `ai_consented_at`, `health_ai_consented_at`, `is_active`, `is_staff` | `USERNAME_FIELD="code"`, `UniqueConstraint(Lower("email"))`, `UniqueConstraint(Lower("code"))`. O campo `username` do `AbstractUser` sai (`username=None`). Sem `preferred_ai_model`: o modelo é fixo para os usuários (D-43). |
| `SectionPreference` (sections) | `owner`, `section_key` (choices do catálogo), `is_enabled` | `UniqueConstraint(owner, section_key)` |
| `Todo` (todos) | `title`, `description`, `category`, `priority`, `is_completed`, `completed_at` | índice `(owner, is_completed)` |
| `ShoppingItem` (shopping) | `name`, `quantity` (`PositiveIntegerField`, ≥ 1), `category`, `is_purchased` | índice `(owner, is_purchased)` |
| `MonthlySalary` (income) | `amount` (`Decimal 12,2`) | `UniqueConstraint(owner)`, `CheckConstraint(amount > 0)` |
| `MedicalExam` (health) | `collected_on` (date), `name`, `specialty`, `lab`, `doctor`, `notes`, `report_file` (FileField privado, obrigatório), `original_filename`, `content_type`, `size_bytes` | índice `(owner, collected_on)` |
| `HealthMarker` (health) | `name`, `normalized_name` (minúsculas, sem acento) | `UniqueConstraint(owner, normalized_name)` |
| `ExamResult` (health) | `exam` (FK `MedicalExam`, CASCADE), `marker` (FK `HealthMarker`, PROTECT), `value` (`Decimal 14,4`), `unit`, `reference_min` (null), `reference_max` (null), `notes` | `CheckConstraint(reference_min <= reference_max)` quando os dois existem; índice `(owner, marker, unit)`. O `owner` do resultado tem de ser o mesmo do exame e do marcador (validado no service e testado). |
| `Document` (documents) | `name`, `category`, `description`, `file` (FileField privado), `original_filename`, `content_type`, `size_bytes` | índice `(owner, category)` |
| `AIConversation` (ai) | `title`, `origin` (`chat` ou a chave da seção do assistente), `last_message_at` | índice `(owner, -last_message_at)` |
| `AIMessage` (ai) | `conversation` (FK, CASCADE), `role` (`user`/`assistant`), `content` (texto), `model`, `tokens_in`, `tokens_out`, `status` (`ok`/`error`/`interrupted`) | índice `(conversation, created_at)`; o `owner` é o da conversa |
| `AIUsage` (ai) | `feature` (`chat`/`help`/`health_read`/`improvement`), `model`, `tokens_in`, `tokens_out` | índice `(owner, created_at)`. Sem conteúdo |
| `ImprovementRequest` (ai) | `description`, `status`, `branch`, `pr_number`, `pr_url`, `ci_status`, `decision` (`merged`/`discarded`/`pending`), `decided_at` | só o `SIGP01` cria; nunca registrada no admin com o texto completo `[A VALIDAR]` |
| `Book` (studies) | `title`, `author`, `file` (privado), `page_count`, `has_text`, `language`, `last_page`, `last_position`, `last_read_at` | índice `(owner, -last_read_at)` |
| `BookBookmark` (studies) | `book` (FK, CASCADE), `page`, `label` | único `(book, page)` |
| `BookTranslation` (studies) | `book` (FK, CASCADE), `page`, `target_language`, `source_hash`, `text` | único `(book, page, target_language, source_hash)` |
| `ReadingSettings` (studies) | `theme` (`paper`/`sepia`/`night`), `font_size`, `line_height`, `column_width`, `font_family`, `default_mode` (`text`/`page`) | um por usuário |
| `AIModelOption` (ai, sem dono) | `key`, `label`, `plan` (`zen`/`go`), `hermes_alias`, `accepts_pdf`, `accepts_image`, `zero_retention`, `retention_note`, `available_to_users`, `is_default`, `active` | editado só pelo `SIGP01` no admin |
| `AILimit` (ai, sem dono) | `user` (opcional; vazio = geral), `daily_messages` | editado só no admin |
| `AIAction` (ai) | `conversation`, `tool`, `target_type`, `target_id`, `status` (`proposed`/`confirmed`/`cancelled`/`failed`), `decided_at` | sem o conteúdo do registro |
| `Bookmark` (bookmarks) | `title`, `url` (`URLField`, http/https), `category`, `description` | índice `(owner, category)` |
| `VaultEntry` (vault) | `service`, `url`, `login`, `secret_ciphertext` (`TextField`, token Fernet), `notes_ciphertext` (`TextField`, opcional), `category`, `key_version` | índice `(owner, service)`. Nunca aparece em `__str__`, logs ou respostas de lista. |
| `WishlistItem` (wishlist) | `title`, `description`, `link`, `estimated_price` (`Decimal 12,2`, null), `priority` (1–3) | `CheckConstraint(estimated_price >= 0)` |
| `Reminder` (reminders) | `title`, `category`, `repeat` (padrão verdadeiro; falso = único), `interval_value` (≥ 1, nulo no único), `interval_unit` (`days`/`weeks`/`months`/`years`, nulo no único), `last_done_on` (data; dia de fazer no único), `done_on` (data em que o único foi feito), `notes` | índice `(owner, last_done_on)`. `CheckConstraint` amarra o intervalo ao tipo: quem repete tem intervalo e unidade e não tem `done_on`; o único não tem intervalo. `next_due_on` é calculado no service. Ordem: `done_on` (nulos primeiro), `last_done_on`, `id`. |
| `FinanceAccount` (finances) | `provider_id`, `account_type` (`BANK`/`CREDIT`), `subtype`, `name`, `number_last4`, `balance` (`Decimal 14,2`), `currency`, `credit_brand`, `credit_level`, `credit_limit`, `available_credit_limit`, `minimum_payment`, `balance_due_date`, `is_active` | único `(owner, provider_id)`; índice `(owner, account_type)`. Só final de 4 dígitos; nunca o número completo. |
| `FinanceBill` (finances) | `provider_id`, `account` (FK, CASCADE), `due_date`, `closing_date`, `total_amount`, `minimum_payment`, `allows_installments`, `payments` (JSON), `finance_charges` (JSON) | único `(owner, provider_id)`; índice `(owner, account, -due_date)`. O `owner` da fatura é o da conta (validado e testado); o total é sempre o `totalAmount`. |
| `FinanceTransaction` (finances) | `provider_id`, `account` (FK, CASCADE), `bill` (FK, null), `description`, `amount` (`Decimal 14,2`, sinal original), `transaction_type` (`CREDIT`/`DEBIT`), `status` (`POSTED`/`PENDING`), `date` (data em `America/Sao_Paulo`), `category`, `payment_method`, `installment_number`, `total_installments`, `purchase_date`, `card_last4`, `bill_forecast_date` | único `(owner, provider_id)`; índices `(owner, account, -date)`, `(owner, bill)`, `(owner, status)`. `bill` sai de `creditCardMetadata.billId`; `card_last4` é o final de 4 dígitos do cartão; `owner` igual ao da conta. |
| `FinanceSyncState` (finances) | `last_attempt_at`, `last_success_at`, `status` (`OK`/`ERROR`/`RUNNING`), `error_code`, `accounts_count`, `transactions_count`, `bills_count`, `investments_count`, `loans_count` | um por usuário (`UniqueConstraint(owner)`). Guarda só estado e contagens, sem payload. |
| `FinanceInvestment` (finances) | `provider_id`, `name`, `investment_type`, `subtype`, `status`, `currency`, `amount_original`, `amount_gross`, `income_tax`, `financial_tax`, `balance`, `amount_withdrawal`, `amount_profit`, `quantity`, `unit_value`, `issuer`, `rate`, `rate_type`, `rate_periodicity`, `fixed_annual_rate`, `reference_date`, `issue_date`, `purchase_date`, `due_date`, `grace_period_date`, `is_active` | único `(owner, provider_id)`; índice `(owner, status)`. `balance` é o líquido; `amount_gross` é `amount`; `income_tax` é `taxes` e `financial_tax` é `taxes2`. Não guarda `owner` (nome), `issuerCNPJ`, `code`, `isin`, `number` nem `metadata`. |
| `FinanceLoan` (finances) | `provider_id`, `product_name`, `loan_type`, `kind`, `currency`, `contract_amount`, `outstanding_balance`, `total_remaining_amount`, `next_installment_amount`, `cet`, `interest_rate`, `interest_rate_type`, `interest_rate_periodicity`, `installment_periodicity`, `contract_date`, `due_date`, `first_installment_due_date`, `settlement_date`, `total_installments`, `paid_installments`, `due_installments`, `past_due_installments`, `remaining_installments` | único `(owner, provider_id)`; índice `(owner, kind)`. `outstanding_balance` é `payments.contractOutstandingBalance`. Não guarda `contractNumber`, `ipocCode`, `cnpjConsignee`, garantias, pagamentos nem encargos. |

### 10.3 Diagrama ER

```mermaid
erDiagram
    USER ||--o{ SECTION_PREFERENCE : "escolhe"
    USER ||--o{ TODO : "possui"
    USER ||--o{ SHOPPING_ITEM : "possui"
    USER ||--o| MONTHLY_SALARY : "possui"
    USER ||--o{ MEDICAL_EXAM : "possui"
    USER ||--o{ HEALTH_MARKER : "possui"
    MEDICAL_EXAM ||--o{ EXAM_RESULT : "contém"
    HEALTH_MARKER ||--o{ EXAM_RESULT : "mede"
    USER ||--o{ DOCUMENT : "possui"
    USER ||--o{ BOOKMARK : "possui"
    USER ||--o{ VAULT_ENTRY : "possui"
    USER ||--o{ WISHLIST_ITEM : "possui"
    USER ||--o{ REMINDER : "possui"
    USER ||--o{ SOCIAL_ACCOUNT : "vincula (allauth)"
    USER ||--o{ AI_CONVERSATION : "possui"
    AI_CONVERSATION ||--o{ AI_MESSAGE : "contém"
    USER ||--o{ IMPROVEMENT_REQUEST : "pede (só SIGP01)"
    USER ||--o{ FINANCE_ACCOUNT : "possui"
    FINANCE_ACCOUNT ||--o{ FINANCE_BILL : "tem"
    FINANCE_ACCOUNT ||--o{ FINANCE_TRANSACTION : "tem"
    FINANCE_BILL ||--o{ FINANCE_TRANSACTION : "agrupa"
    USER ||--o| FINANCE_SYNC_STATE : "possui"

    USER {
        bigint id PK
        string code UK
        uuid user_uuid UK
        string email UK
        string full_name
        string theme
        string avatar
        datetime onboarding_completed_at
        string privacy_policy_version
        datetime privacy_consented_at
        datetime created_at
        datetime updated_at
    }
    SECTION_PREFERENCE {
        bigint id PK
        bigint owner_id FK
        string section_key
        boolean is_enabled
    }
    TODO {
        bigint id PK
        bigint owner_id FK
        string title
        string category
        string priority
        boolean is_completed
        datetime completed_at
    }
    SHOPPING_ITEM {
        bigint id PK
        bigint owner_id FK
        string name
        int quantity
        string category
        boolean is_purchased
    }
    MONTHLY_SALARY {
        bigint id PK
        bigint owner_id FK
        decimal amount
    }
    MEDICAL_EXAM {
        bigint id PK
        bigint owner_id FK
        date collected_on
        string name
        string specialty
        string lab
        string report_file
    }
    HEALTH_MARKER {
        bigint id PK
        bigint owner_id FK
        string name
        string normalized_name
    }
    EXAM_RESULT {
        bigint id PK
        bigint owner_id FK
        bigint exam_id FK
        bigint marker_id FK
        decimal value
        string unit
        decimal reference_min
        decimal reference_max
    }
    DOCUMENT {
        bigint id PK
        bigint owner_id FK
        string name
        string category
        string file
        int size_bytes
    }
    BOOKMARK {
        bigint id PK
        bigint owner_id FK
        string title
        string url
        string category
    }
    VAULT_ENTRY {
        bigint id PK
        bigint owner_id FK
        string service
        string login
        text secret_ciphertext
        text notes_ciphertext
        int key_version
    }
    WISHLIST_ITEM {
        bigint id PK
        bigint owner_id FK
        string title
        decimal estimated_price
        int priority
    }
    REMINDER {
        bigint id PK
        bigint owner_id FK
        string title
        int interval_value
        string interval_unit
        date last_done_on
    }
    AI_CONVERSATION {
        bigint id PK
        bigint owner_id FK
        string title
        string origin
        datetime last_message_at
    }
    AI_MESSAGE {
        bigint id PK
        bigint conversation_id FK
        string role
        text content
        string model
    }
    IMPROVEMENT_REQUEST {
        bigint id PK
        bigint owner_id FK
        text description
        string status
        int pr_number
        string decision
    }
    SOCIAL_ACCOUNT {
        bigint id PK
        bigint user_id FK
        string provider
        string uid
    }
    FINANCE_ACCOUNT {
        bigint id PK
        bigint owner_id FK
        string provider_id
        string account_type
        string name
        string number_last4
        decimal balance
        decimal credit_limit
    }
    FINANCE_BILL {
        bigint id PK
        bigint owner_id FK
        bigint account_id FK
        string provider_id
        date due_date
        date closing_date
        decimal total_amount
    }
    FINANCE_TRANSACTION {
        bigint id PK
        bigint owner_id FK
        bigint account_id FK
        bigint bill_id FK
        string provider_id
        string description
        decimal amount
        string status
        date date
        string card_last4
    }
    FINANCE_SYNC_STATE {
        bigint id PK
        bigint owner_id FK
        datetime last_success_at
        string status
    }
```

Todas as entidades `OwnedModel` também têm `created_at` e `updated_at`. O diagrama omite esses campos para ficar legível.

## 11. Regras de negócio transversais

### 11.1 Isolamento por dono (inegociável)

1. Todo endpoint de app de domínio herda `OwnedViewSet` (`base/api.py`), com as permissões `IsAuthenticated` + `OnboardingCompleted` + `SectionEnabled`. O `get_queryset()` sempre retorna `Model.objects.for_user(request.user)`.
2. Na criação, `perform_create()` define `owner = request.user`. O campo `owner` **nunca** é aceito do cliente (somente leitura no serializer).
3. Objeto de outro usuário → **404**. Nunca 403, para não revelar que o objeto existe.
4. Ações em lote (ex.: limpar comprados, apagar seção ao desativar) filtram por `owner` na própria query.
5. Download de arquivo, revelação de senha e exportação passam pelas mesmas regras.
6. **Teste obrigatório** por endpoint com ID: o usuário B tenta GET, PUT, PATCH, DELETE e as ações nos objetos do usuário A e recebe 404. Os dados do A continuam iguais.

### 11.2 Convenções de domínio

- Escolhas fixas como `TextChoices` em inglês (`value`) com rótulo em português (`label`). A API devolve os dois, e o frontend nunca duplica a lista de rótulos.
- Regras de negócio em `services.py` (ex.: `reminders.services.compute_status()`, `vault.services.encrypt_secret()`, `accounts.services.create_user_with_code()`, `sections.services.purge_section()`).
- Exclusões pedem confirmação num modal do design system.
- Feedback ao usuário por toasts do design system (sucesso, erro, aviso).
- Erros da API num formato único: `{"code": "...", "detail": "...", "fields": {"campo": ["mensagem"]}}`, com mensagens em português.
- Listas paginadas (20 por página por padrão).

---

# Parte 4 — Design system e jornadas

## 12. Design system

### 12.1 Fonte da verdade (D-01, decidida em 2026-12-16)

O design system do SIGP é o **EngendrarSystem** (tipografia, raios, sombras, espaçamentos, regras de movimento e acessibilidade, estrutura em React + Tailwind, seção 5.3) com a **paleta padrão do LF** no lugar das cores originais. A interface é **baseada em SVG** (RNF13). Na Sprint 1, `frontend/src/styles/tokens.css` vira a fonte dos tokens no código, e `design_system/design-system.html` vira a referência visual que mostra tokens, ícones e componentes nos dois temas. Nenhuma cor fora da seção 12.2 entra no projeto.

**Origem da paleta:** paleta padrão de 32 cores do LF Engineering Framework (`LfWorkflow/PT-BR/documentacao/referencias/paletas/lf-default-palette.csv`), regida por `conhecimento/ENGENHARIA-DESIGN-DESEMPENHO.md`. Regras de lá aplicadas aqui: usar só as cores adequadas ao produto, mapeá-las para tokens semânticos, não perseguir as proporções da imagem de origem e adicionar cores de estado fora da paleta só quando necessário, documentando o motivo.

### 12.2 Tokens de cor

Contraste calculado pela fórmula WCAG 2.1 em 2026-12-16. Texto exige ≥ 4,5:1 e componentes de interface (bordas de campo, foco, ícones com significado) exigem ≥ 3:1.

**Tema claro (`:root`, `[data-theme="light"]`)**

| Token | Cor da paleta LF | Hex | Uso | Contraste |
|---|---|---|---|---|
| `--color-bg` | 32 Marfim luminoso | `#FDF7DA` | Fundo da página e dos cartões | — |
| `--color-surface-soft` | 31 Creme dourado | `#F4DDBD` | Sidebar, barra de guias, hover, item selecionado | — |
| `--color-border` | 28 Bege claro | `#C8B9A6` | Divisores decorativos | 1,78:1 (decorativo) |
| `--color-border-strong` | 20 Cinza taupe | `#877D74` | Borda de input, checkbox, cartão em foco | 3,74:1 sobre o fundo |
| `--color-fg` | 01 Preto espresso | `#110E0C` | Texto principal e ícones | 17,85:1 (fundo) · 14,58:1 (surface-soft) |
| `--color-fg-soft` | 11 Cinza profundo | `#4C4643` | Texto secundário | 8,61:1 |
| `--color-muted` | 15 Cinza fumaça | `#69625C` | Legendas, placeholders, ícones secundários | 5,57:1 (fundo) · 4,55:1 (surface-soft) |
| `--color-primary` | 14 Marrom madeira | `#77573D` | Botão primário, links, guia ativa, anel de foco | 6,06:1 com `--color-on-primary` e sobre o fundo |
| `--color-primary-hover` | 12 Caramelo escuro | `#66462D` | Hover e pressionado do primário | 7,86:1 |
| `--color-on-primary` | 32 Marfim luminoso | `#FDF7DA` | Texto e ícone sobre o primário | — |

**Tema escuro (`[data-theme="dark"]`)**

| Token | Cor da paleta LF | Hex | Uso | Contraste |
|---|---|---|---|---|
| `--color-bg` | 01 Preto espresso | `#110E0C` | Fundo da página | — |
| `--color-surface` | 04 Carvão aquecido | `#1F1B1A` | Cartões, modais | — |
| `--color-surface-soft` | 02 Preto carbonizado | `#181412` | Sidebar, barra de guias, hover | — |
| `--color-border` | 07 Cinza carvão | `#312D2A` | Divisores decorativos | 1,41:1 (decorativo) |
| `--color-border-strong` | 20 Cinza taupe | `#877D74` | Borda de input, checkbox | 4,24:1 (surface) · 4,78:1 (fundo) |
| `--color-fg` | 32 Marfim luminoso | `#FDF7DA` | Texto principal e ícones | 17,85:1 (fundo) · 15,85:1 (surface) |
| `--color-fg-soft` | 28 Bege claro | `#C8B9A6` | Texto secundário | 10,02:1 |
| `--color-muted` | 23 Cinza quente | `#958B81` | Legendas, placeholders, ícones secundários | 5,76:1 (fundo) · 5,11:1 (surface) |
| `--color-primary` | 29 Areia dourada | `#D6BE9F` | Botão primário, links, guia ativa, anel de foco | 10,74:1 com `--color-on-primary` e sobre o fundo |
| `--color-primary-hover` | 31 Creme dourado | `#F4DDBD` | Hover e pressionado do primário | 14,58:1 |
| `--color-on-primary` | 01 Preto espresso | `#110E0C` | Texto e ícone sobre o primário | — |

No tema claro, `--color-surface` = `--color-bg`; cartões se destacam pela borda e pela sombra.

**Cores de estado (fora da paleta, justificadas).** A paleta do LF só tem tons neutros e marrons, sem vermelho, verde ou âmbar. Erro, sucesso e alerta precisam de cor própria para comunicar significado. Elas aparecem sempre junto de ícone SVG e texto, nunca só pela cor.

| Token | Claro | Contraste (fundo claro) | Escuro | Contraste (fundo escuro) |
|---|---|---|---|---|
| `--color-danger` | `#A63D33` | 5,84:1 | `#F08A7E` | 7,91:1 |
| `--color-success` | `#2E6B3F` | 5,92:1 | `#7CC694` | 9,49:1 |
| `--color-warning` | `#8A5A00` | 5,50:1 | `#E0B45C` | 9,94:1 |

**Herdado do EngendrarSystem (sem alteração):** `--font-sans`, `--font-display`, `--font-mono`, `--radius-sm` (8 px), `--radius-md` (12 px), sombras `--shadow-sm`/`--shadow-md`/`--shadow-lg` (com a cor da sombra trocada para o Preto espresso `#110E0C` em transparência) e as durações e curvas de movimento usadas na interface (pressionar, estado, hover, modal, gaveta). As durações das cenas 2.5D e do visualizador 3D não se aplicam ao SIGP.

### 12.3 Como consumir o design system

- **Tailwind 4:** `frontend/src/styles/tokens.css` declara os tokens em `@theme` (como no EngendrarSystem), apontando para CSS custom properties. O bloco `[data-theme="dark"]` sobrescreve as variáveis. Uma variante própria (`@custom-variant dark (&:where([data-theme=dark], [data-theme=dark] *))`) permite ajustes pontuais. Nenhuma cor literal fora de `tokens.css`; o ESLint e uma checagem no CI barram hex solto em componentes.
- **Componentes React** em `src/components/`, cada um com TSDoc, estados (padrão, hover, foco, desabilitado, erro, carregando) e teste Vitest: Button, IconButton, Input, Textarea, Select, Checkbox, Switch, Card, List/Table responsiva, Badge, Modal (com foco preso e Esc), ConfirmModal (com digitação de confirmação, usado no D-09 e na exclusão de conta), Toast, EmptyState, Pagination, Sidebar, Topbar, TabBar, Avatar, Spinner.
- **Movimento** curto (≤ 250 ms em hover e estado), só com CSS, desligado com `prefers-reduced-motion`.
- `design_system/design-system.html` mostra tokens, ícones e componentes nos dois temas. Um teste confere que os hex desse arquivo são os mesmos do `tokens.css`.

### 12.4 Interface baseada em SVG

- **Ícones (D-27, decidida):** biblioteca **Lucide**, pelo pacote `lucide-react` (licença ISC). Cada ícone é importado individualmente (`import { ShoppingCart } from "lucide-react"`), e o build leva só os usados. Um componente `Icon` do design system envolve os ícones, fixa os tamanhos (16, 20, 24 px) e a espessura do traço e cuida da acessibilidade (`aria-hidden` ou nome acessível). Os componentes usam sempre o `Icon`, nunca o Lucide direto. Ícones que o Lucide não tiver são desenhados no mesmo estilo (grade de 24 px, traço de 2 px, cantos arredondados) e ficam em `src/icons/`. Um ícone por seção (ex.: lista com check para Tarefas, carrinho para Compras, carteira para Renda, estetoscópio para Exames, pasta para Documentos, link para Links úteis, cadeado para Senhas, coração para Desejos, sino para Lembretes, engrenagem para Configurações, casa para Início).
- **Logo e ilustrações:** logo do SIGP, ilustrações de estado vazio (uma por seção), onboarding e tela de erro desenhados em SVG, usando só tokens de cor via `currentColor` ou variáveis CSS.
- **Padrões técnicos:** logo, ilustrações e ícones próprios importados como componente React (`vite-plugin-svgr`), otimizado com SVGO no build, `viewBox` sempre definido, sem `width`/`height` fixos no arquivo, traço e preenchimento por `currentColor`. Decorativo → `aria-hidden="true"` e `focusable="false"`. Com significado → `role="img"` + `<title>`. Tamanhos padrão 16, 20 e 24 px, alinhados à grade.
- **Limites:** sem fonte de ícones, sem emoji como ícone, sem PNG/JPG/GIF/WebP na interface (RNF13). SVG enviado por usuário **não** é aceito em nenhum upload (seção 15.4).

### 12.5 Responsividade

| Largura | Sidebar | Guias | Listas |
|---|---|---|---|
| ≥ 1024 px | Fixa, expandida, recolhível para ícones | Barra de guias | Tabela |
| 768–1023 px | Gaveta sobreposta | Barra de guias com rolagem horizontal | Tabela com rolagem horizontal |
| < 768 px | Gaveta pelo botão de menu (ícone SVG) na topbar | Seletor suspenso na topbar | Cartões empilhados |

Áreas de toque ≥ 44×44 px. Inputs com fonte ≥ 16 px no mobile (evita zoom no iOS).

### 12.6 Wireframe conceitual — layout interno

```text
┌──────────────┬───────────────────────────────────────────────┐
│ [logo] SIGP  │ [≡] [Início ×] [Tarefas ×] [Senhas ×] [+]  [☾] │
│──────────────│───────────────────────────────────────────────│
│ [⌂] Início   │ Lista de tarefas                         [+]  │
│ [✓] Tarefas  │ [Todas 12] [Pendentes 8] [Concluídas 4]       │
│ [🛒] Compras │ Filtros: Categoria ▾  Prioridade ▾             │
│ [🔔] Lembr.  │ ┌───────────────────────────────────────────┐ │
│ [🔒] Senhas  │ │ ☐ Renovar CNH       Documentos   Alta     │ │
│ …            │ │ ☐ Comprar ração     Compras      Média    │ │
│──────────────│ └───────────────────────────────────────────┘ │
│ [⚙] Config.  │                              ‹ 1 2 3 ›        │
│ (AB) Ana B.  │                                               │
│ SIGP07 Sair  │                                               │
└──────────────┴───────────────────────────────────────────────┘
```

No wireframe, os símbolos entre colchetes representam ícones SVG, não emojis.

## 13. Jornadas da interface

### 13.1 Fluxo de autenticação

```mermaid
flowchart TD
    A["Tela /entrar"] --> B{"Método"}
    B -->|"Usuário (código SIGP) e senha"| C["POST /api/v1/auth/login/ (CodeBackend)"]
    C --> C1{"Limite de tentativas atingido?"}
    C1 -->|"Sim"| C2["Mensagem de bloqueio temporário"]
    C1 -->|"Não"| C3{"Credenciais válidas?"}
    C3 -->|"Não"| C4["Mensagem genérica de erro"]
    C3 -->|"Sim"| S["Sessão criada (cookie HttpOnly)"]
    B -->|"Continuar com Google"| G["Form POST /_allauth/browser/v1/auth/provider/redirect (process=login)"]
    G --> G1["Google verifica a identidade (senha, 2 etapas, SMS)"]
    G1 --> G2["Callback no backend e retorno para /retorno-google"]
    G2 --> G3{"Conta Google já existe?"}
    G3 -->|"Sim"| S
    G3 -->|"Não"| G4{"E-mail já usado por conta local?"}
    G4 -->|"Sim"| G5["Recusa e orienta vincular em Configurações"]
    G4 -->|"Não"| G6["Cria User com código SIGP, sem senha local"]
    G6 --> G7["Aceite da política de privacidade"]
    G7 --> S
    S --> SS["SPA consulta GET /api/v1/auth/session/"]
    SS --> O{"Onboarding concluído?"}
    O -->|"Não"| OB["Escolha de seções"]
    O -->|"Sim"| H["Início"]
    OB --> H
```

### 13.2 Jornadas

| ID | Jornada | Passos | Verificação E2E |
|---|---|---|---|
| J1 | Cadastro local | `/entrar` → "Criar conta" → formulário (nome, e-mail, senha, confirmação, aceite) → tela com o código → onboarding | Sim |
| J2 | Onboarding de seções | Cartões das seções disponíveis (ícone SVG, nome, uma linha de descrição) → selecionar → "Concluir" (aceita zero) → Início | Sim |
| J3 | Cadastro e login com Google | "Continuar com Google" → Google → (primeira vez) aceite da política → código → onboarding → Início | Parcial (provedor simulado) |
| J3b | Definir senha (conta Google) | Configurações → Segurança → "Definir senha" → confirmação no Google → nova senha → passa a entrar também com código + senha | Parcial |
| J3c | Vincular Google (conta local) | Configurações → Segurança → "Vincular Google" → Google → vínculo exibido | Parcial |
| J4 | Uso diário (P1) | Início → cartão "Lembretes vencidos" → "Feito hoje" → Tarefas → criar tarefa → marcar concluída | Sim |
| J5 | Guias internas (P2) | Abrir Tarefas, Documentos e Senhas em guias → digitar num formulário → trocar de guia e voltar → texto preservado → fechar guia com confirmação | Sim |
| J6 | Guardar e consultar senha | Senhas → "+" → formulário → lista mascarada → "Revelar" → modal de reautenticação → valor por 30 s → "Copiar" | Sim |
| J7 | Documento | Documentos → "+" → escolher arquivo (validação de tipo e tamanho) → salvar → "Baixar" pelo endpoint protegido | Sim |
| J8 | Desativar seção com dados | Configurações → Seções → desligar Compras → modal com contagem → digitar "Compras" → dados apagados → seção some da sidebar e das guias | Sim |
| J9 | Recuperar senha | `/entrar` → "Esqueceu a senha?" → código ou e-mail → mensagem neutra → e-mail → `/redefinir-senha/...` → nova senha → login | Sim (e-mail capturado em dev) |
| J10 | Excluir conta | Configurações → Privacidade → "Excluir conta" → reautenticação → digitar o código → confirmação → `/entrar` | Sim |
| J11 | Conversar com a IA e alterar um dado | Aceitar o termo da IA → `/ia` → escolher modelo → "adiciona leite em Compras" → cartão de confirmação → Confirmar → item aparece em Compras | Sim (Hermes simulado) |
| J12 | Assistente na tela aberta | Em Tarefas, botão do canto inferior direito → "o que vence esta semana?" → resposta com as tarefas da tela | Sim (Hermes simulado) |
| J13 | Ler e traduzir um livro | Estudos → enviar PDF → abrir → modo leitura → tema Sépia e letra maior → selecionar trecho → traduzir → fechar e reabrir na mesma página | Sim (Hermes simulado na tradução) |
| J14 | Ativar o 2FA | Configurações → Segurança → app autenticador (QR code + código) ou passkey → guardar códigos de recuperação | Sim (autenticador virtual para passkey) |
| J15 | Exportar com o cofre | Configurações → Privacidade → Exportar → incluir senhas → código do 2FA → aviso → baixar ZIP | Sim |
| J16 | Pedir melhoria (só `SIGP01`) | `/ia/melhorias` → descrever → código do 2FA → acompanhar → revisar diff e CI → aprovar e mesclar | Parcial (GitHub e Hermes simulados) |
| J17 | Finanças (só `SIGP01`) | `/financas` → Visão geral → "Atualizar" → Extrato com filtro → Cartões → fatura fechada e lançamentos → Parcelamentos | Sim (Pluggy simulada) |
| J18 | Investimentos e empréstimos (só `SIGP01`) | `/financas` → Visão geral com patrimônio líquido → Investimentos → Empréstimos | Sim (Pluggy simulada) |

---

# Parte 5 — Configuração local, segurança e deploy

## 14. Configuração local

### 14.1 Pré-requisitos

Ver seção 0. Resumo: Python 3.15, Node 26 LTS, Docker com Compose e Git.

### 14.2 Execução em desenvolvimento

**Modo A — tudo em Docker (recomendado):**

```bash
cp .env.example .env                        # preencher os placeholders locais
docker compose up --build                   # app (Django :8000) + db (postgres:18) + frontend (Vite :5173)
docker compose exec app python manage.py createsuperuser   # PRIMEIRO usuário = SIGP01 (D-07)
docker compose exec app python manage.py check_first_user
# acessar http://localhost:5173
```

**Modo B — Django e Vite no host, banco em Docker:**

```bash
python3.15 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt -r requirements-dev.txt
npm ci --prefix frontend
docker compose up -d db
python manage.py migrate
python manage.py createsuperuser && python manage.py check_first_user
python manage.py runserver                  # terminal 1
npm run dev --prefix frontend               # terminal 2, acessar http://localhost:5173
```

Em desenvolvimento, o Vite (porta 5173) é a origem que o navegador usa. O `vite.config.ts` repassa `/api`, `/_allauth`, `/accounts`, `/media-protegida`, o admin e `/health` para o Django (`server.proxy`). Isso mantém **a mesma origem** em dev, igual à produção, e o cookie de sessão e o CSRF funcionam sem CORS.

**Testes:**

```bash
python manage.py test                        # backend (ou: coverage run manage.py test)
npm run test --prefix frontend               # Vitest
npm run test:e2e --prefix frontend           # Playwright + axe (com a stack do Compose no ar)
```

Os dois modos usam PostgreSQL. **Não há fallback para SQLite**, porque a sequence do código do usuário (RF02) depende do PostgreSQL.

### 14.3 `docker-compose.yml` (desenvolvimento, referência)

```yaml
services:
  app:
    build:
      context: .
      target: backend-dev
    command: python manage.py runserver 0.0.0.0:8000
    env_file: .env
    volumes:
      - .:/app
      - media_data:/app/media
    ports:
      - "127.0.0.1:8000:8000"
    depends_on:
      db:
        condition: service_healthy

  frontend:
    image: node:26-slim
    working_dir: /app/frontend
    command: sh -c "npm ci && npm run dev -- --host 0.0.0.0"
    environment:
      VITE_PROXY_TARGET: http://app:8000
    volumes:
      - ./frontend:/app/frontend
      - frontend_node_modules:/app/frontend/node_modules
    ports:
      - "127.0.0.1:5173:5173"
    depends_on:
      - app

  db:
    image: postgres:18
    environment:
      POSTGRES_DB: ${POSTGRES_DB}
      POSTGRES_USER: ${POSTGRES_USER}
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD}
    volumes:
      - pg_data:/var/lib/postgresql
    ports:
      - "127.0.0.1:5432:5432"
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U ${POSTGRES_USER} -d ${POSTGRES_DB}"]
      interval: 5s
      timeout: 5s
      retries: 5

volumes:
  pg_data:
  media_data:
  frontend_node_modules:
```

O caminho do volume no `postgres:18` mudou em relação às versões anteriores (`/var/lib/postgresql` em vez de `.../data`) `[A VALIDAR na Sprint 0]`.

### 14.4 Login com Google em desenvolvimento

Criar um OAuth Client ("Web application") no Google Cloud Console. A URI de redirecionamento autorizada é o **callback do backend**, acessado pela origem do Vite: `http://localhost:5173/accounts/google/login/callback/` (URI aceita pelo Google em 2026-12-23; o proxy do Vite já repassa `/accounts/` ao Django). Copiar o client ID e o secret para o `.env`. `HEADLESS_FRONTEND_URLS` aponta para as telas da SPA (erro do login social em `/retorno-google`; as demais chaves, que o SIGP não usa, para `/cadastro`, `/recuperar-senha` e `/entrar`). Para testes e E2E há um Google simulado (`GOOGLE_OAUTH_SIMULATED`), descrito no README. O e-mail em desenvolvimento usa `console.EmailBackend`.

### 14.5 Variáveis de ambiente

| Variável | Descrição | Exemplo (placeholder) | Obrigatória | Dev / Prod |
|---|---|---|---|---|
| `DJANGO_SECRET_KEY` | Chave do Django | `<DJANGO_SECRET_KEY>` | Sim | env / secret |
| `DEBUG` | Modo debug | `True` (dev), `False` (prod) | Sim | env |
| `ALLOWED_HOSTS` | Hosts aceitos | `localhost,127.0.0.1,app` / `<DOMAIN>,www.<DOMAIN>` | Sim | env |
| `CSRF_TRUSTED_ORIGINS` | Origens confiáveis | `http://localhost:5173` / `https://<DOMAIN>` | Sim | env |
| `DATABASE_URL` | Conexão PostgreSQL | `postgres://<USER>:<PASSWORD>@db:5432/<DB>` | Sim | env (dev) / montada a partir do secret (prod) |
| `POSTGRES_DB` | Nome do banco | `sigp` | Sim | env |
| `POSTGRES_USER` | Usuário do banco | `sigp` | Sim | env |
| `POSTGRES_PASSWORD` | Senha do banco | `<POSTGRES_PASSWORD>` | Sim | env / secret (`POSTGRES_PASSWORD_FILE`) |
| `GOOGLE_OAUTH_CLIENT_ID` | Client ID do Google | `<GOOGLE_OAUTH_CLIENT_ID>` | Sim | env |
| `GOOGLE_OAUTH_CLIENT_SECRET` | Secret do Google | `<GOOGLE_OAUTH_CLIENT_SECRET>` | Sim | env / secret |
| `GOOGLE_OAUTH_SIMULATED` | Google de mentira, só para testes e E2E; o Django não sobe com ele se `DEBUG=False` | `false` | Não | só dev e CI |
| `FRONTEND_BASE_URL` | Origem da SPA, usada nos links de e-mail e no `HEADLESS_FRONTEND_URLS` | `http://localhost:5173` / `https://<DOMAIN>` | Sim | env |
| `VAULT_ENCRYPTION_KEYS` | Chaves Fernet do cofre separadas por vírgula; a primeira é a ativa | `<FERNET_KEY_ATIVA>,<FERNET_KEY_ANTIGA>` | Sim | env / secret |
| `EMAIL_BACKEND` | Backend de e-mail | `django.core.mail.backends.console.EmailBackend` | Sim | env |
| `EMAIL_HOST` / `EMAIL_PORT` / `EMAIL_USE_TLS` | SMTP do Gmail (D-18) | `smtp.gmail.com` / `587` / `True` `[A VALIDAR]` | Sim em prod | env |
| `EMAIL_HOST_USER` / `EMAIL_HOST_PASSWORD` | Conta do Gmail e senha de app (exige a verificação em duas etapas ligada na conta Google) | `<GMAIL_ADDRESS>` / `<GMAIL_APP_PASSWORD>` | Sim em prod | env / secret |
| `DEFAULT_FROM_EMAIL` | Remetente | `SIGP <no-reply@<DOMAIN>>` | Sim em prod | env |
| `MEDIA_ROOT` | Mídia privada | `/app/media` | Sim | env |
| `ADMIN_URL` | Caminho do Django Admin | `<CAMINHO_ADMIN>/` | Sim em prod | env |
| `SECURE_SSL_REDIRECT` | Redireciona para HTTPS | `True` | Sim em prod | env |
| `SECURE_HSTS_SECONDS` | HSTS | `15552000` `[A VALIDAR, alinhar com o Cloudflare]` | Sim em prod | env |
| `SESSION_COOKIE_AGE` | Duração da sessão sem uso (s) | `1209600` `[A VALIDAR]` | Não | env |
| `AI_ENABLED` | Liga todas as funções de IA | `False` | Não | env |
| `HERMES_API_BASE_URL` | Endereço interno do servidor de API do Hermes (D-35) | `http://<HERMES_HOST>:8642` | Com IA ligada | env |
| `HERMES_API_KEY` | Chave do servidor de API do Hermes (`API_SERVER_KEY` do lado dele) | `<HERMES_API_KEY>` | Com IA ligada | secret |
| `HERMES_OWNER_API_BASE_URL` | Endereço do Hermes pessoal do autor, usado só nas chamadas do `SIGP01` (RF23.6) | `http://<HERMES_OWNER_HOST>:<PORTA>` | Só com o RF23.6 | env |
| `HERMES_OWNER_API_KEY` | Chave do servidor de API do Hermes pessoal do autor | `<HERMES_OWNER_API_KEY>` | Só com o RF23.6 | secret |
| `HERMES_PROVISION_URL` | Endereço interno do provisionador de perfis | `http://hermes-provisioner:8643` | Com IA ligada | env |
| `HERMES_PROVISION_KEY` | Chave entre o SIGP e o provisionador | `<HERMES_PROVISION_KEY>` | Com IA ligada | secret |
| `HERMES_DEFAULT_MODEL` | Modelo de um perfil quando o catálogo não tem padrão | `<MODELO>` | Não | env |
| `AI_TIMEOUT_SECONDS` | Tempo limite de cada chamada ao Hermes | `50` | Não | env |
| `HERMES_SIMULATED` | Hermes de mentira, só para testes e E2E; recusado com `DEBUG=False` | `False` | Não | env |
| `SIGP_METRICS_TOKEN` | Token só de leitura que o Hermes do autor usa em `GET /api/v1/admin/metrics/` | `<SIGP_METRICS_TOKEN>` | Só com o RF23.6 | secret |
| `BOOK_MAX_UPLOAD_MB` | Tamanho máximo de um livro em PDF; abaixo do limite de upload por requisição do plano do Cloudflare (100 MB nos planos Free e Pro) | `90` `[A VALIDAR plano]` | Não | env |
| `AI_DAILY_MESSAGE_LIMIT` | Mensagens por usuário por dia (chat + assistente) | `100` `[A VALIDAR]` | Não | env |
| `GITHUB_REPOSITORY` | Repositório do SIGP, para o RF20 | `<OWNER>/<REPO>` | Só com o RF20 | env |
| `GITHUB_AGENT_TOKEN` | Token *fine-grained* só deste repositório: disparar o workflow e ler/mesclar PRs (RF20) | `<GITHUB_FINE_GRAINED_TOKEN>` | Só com o RF20 | secret |
| `PLUGGY_CLIENT_ID` | Client ID do "Acesso via API" do Passport (RF24) | `<PLUGGY_CLIENT_ID>` | Só com o RF24 | env |
| `PLUGGY_CLIENT_SECRET` | Client Secret do Passport; aparece uma vez e expira em 180 dias | `<PLUGGY_CLIENT_SECRET>` | Só com o RF24 | env / secret |
| `PLUGGY_ITEM_ID` | `itemId` da conexão do Santander em "Conexões na API" do Passport | `<PLUGGY_ITEM_ID>` | Só com o RF24 | env |
| `FINANCES_OWNER_CODE` | Código do único usuário com a seção Finanças | `SIGP01` | Não | env |
| `HEALTH_AI_ENABLED` | Liga a leitura de laudos (exige `AI_ENABLED`) | `False` | Não | env |
| `HEALTH_AI_DAILY_LIMIT` | Leituras por usuário por dia | `20` `[A VALIDAR]` | Não | env |
| `PRIVACY_POLICY_VERSION` | Versão vigente da política | `2026-12` | Sim | env |
| `VITE_PROXY_TARGET` | Destino do proxy do Vite em dev | `http://app:8000` ou `http://localhost:8000` | Só em dev | env do serviço `frontend` |
| `DOMAIN` | Domínio do Traefik | `<DOMAIN>` | Sim em prod | env |
| `TRAEFIK_DASHBOARD_AUTH` | Basic auth do dashboard, se ativado (D-08) | `<USUARIO>:<HASH_BCRYPT>` | Não | env |
| `BACKUP_DIR` | Pasta local dos backups | `/var/backups/sigp` | Sim em prod | host |
| `BACKUP_COPY_TARGET` | Destino opcional da cópia cifrada fora da VPS (recomendação do §16.8) | `<DESTINO_OPCIONAL>` | Não | host |
| `BACKUP_AGE_RECIPIENT` | Chave pública para cifrar o backup | `<AGE_PUBLIC_KEY>` | Sim em prod | host |

As credenciais da Pluggy são do **Passport** (uso pessoal, um CPF), não do Dashboard nem de aplicação Connect; ficam só no servidor, e a `apiKey` derivada delas vive em memória (§15.11).

As chaves do OpenCode (Go e Zen) ficam **só no Hermes da VPS**, nunca no SIGP. O token do GitHub que o agente do RF20 usa para enviar branches fica no usuário do sistema operacional do `sigp-dev`, nunca no SIGP.

**Regras:**

- O `.env` está no `.gitignore`. O `.env.example` tem só placeholders.
- O `settings.py` lê `NOME_FILE` antes de `NOME`, para usar Docker secrets.
- Nenhum segredo vai para o frontend. Nada de chave em variável `VITE_*`, porque tudo que o Vite embute no bundle fica público.
- Nenhum valor real aparece em código, README, PRD ou log.

## 15. Segurança

Esta seção trata os seis pontos críticos do prompt refinado e os riscos próprios de uma SPA. As skills `lf-security-review` e `security-threat-model` entram na Sprint 12 e na revisão de cada sprint que mexe em autenticação, arquivos, cofre ou exclusão de dados.

### 15.1 Autenticação, sessão e CSRF

- Hash de senha padrão do Django (PBKDF2, D-20 decidida) e validadores nativos.
- O backend `CodeBackend` autentica pelo código SIGP (sem diferenciar maiúsculas) e roda o hasher mesmo quando o usuário não existe (proteção contra timing attack, padrão do `EmailBackend` do SCSI).
- **Sessão (D-12):** sessão nativa do Django por cookie `HttpOnly`, `Secure`, `SameSite=Lax`. Login uma vez por navegador; a sessão vale para todas as telas, guias internas e abas. Duração de 14 dias sem uso, renovada a cada uso (`SESSION_COOKIE_AGE` = 1209600, `SESSION_SAVE_EVERY_REQUEST = True`) `[A VALIDAR]`. O ID da sessão é trocado no login.
- **Nada de token no navegador:** a SPA não guarda token de acesso em `localStorage`/`sessionStorage`. A autenticação é só o cookie de sessão, que o JavaScript não lê.
- **CSRF:** DRF com `SessionAuthentication` exige CSRF em toda escrita. A SPA obtém o cookie `csrftoken` em `GET /api/v1/auth/session/` (com `ensure_csrf_cookie`) e envia o cabeçalho `X-CSRFToken` em todo POST/PUT/PATCH/DELETE pelo cliente HTTP central (`src/lib/api`). As chamadas ao allauth headless seguem o mesmo esquema.
- **Negar por padrão:** `DEFAULT_PERMISSION_CLASSES = [IsAuthenticated]` no DRF. Endpoints públicos (login, cadastro, recuperação, sessão, política) declaram `AllowAny` explicitamente, e um teste lista todas as rotas para conferir.
- Limite de tentativas no login e na recuperação de senha (RF01.4), com contadores no `DatabaseCache`.
- `SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")`, porque o TLS termina no Traefik.

### 15.2 Login com Google (ponto crítico 4)

- **Tensão com "autenticação nativa", resolvida (D-04):** o Django não tem OAuth nativo. Login local, cadastro, troca, definição e recuperação de senha usam o `django.contrib.auth` nativo dentro da API. O `django-allauth` entra **só** para o Google, no modo headless (`allauth`, `allauth.account`, `allauth.socialaccount`, `allauth.socialaccount.providers.google`, `allauth.headless`; `HEADLESS_ONLY = True`, que desliga as telas do allauth).
- **Configuração:** escopos `profile` e `email`, `access_type=online` (sem refresh token), PKCE ligado (`OAUTH_PKCE_ENABLED`), `EMAIL_AUTHENTICATION=False` (fato da documentação do allauth: com `True`, o login social entra numa conta local que tenha o mesmo e-mail, o que permite tomada de conta). As credenciais vêm de variável de ambiente, não do model `SocialApp`; misturar os dois gera `MultipleObjectsReturned`, segundo a documentação.
- **Fluxo (documentação do allauth headless):** a SPA envia um formulário comum (não XHR) para `/_allauth/browser/v1/auth/provider/redirect` com `provider=google`, `callback_url=/retorno-google` e `process=login` (entrar) ou `connect` (vincular). O Google devolve para o callback do backend, que redireciona para a SPA, e a SPA consulta a sessão. Desvincular usa `DELETE /_allauth/browser/v1/account/providers`, que o allauth recusa quando a conta ficaria sem forma de entrar. Vincular e desvincular exigem `reauth_at` recente (RF01.5b): o adapter recusa o vínculo sem ele (`?erro=confirmacao_necessaria`) e o `ReauthGuardMiddleware` recusa o desvínculo (403 `reauth_required`, no envelope do allauth).
- **Adapter customizado** (`accounts/adapters.py`): cria a conta com código SIGP e nome, sem senha; recusa e-mail não verificado e e-mail já usado; com sessão aberta, só confirma identidade ou vincula. O aceite e o onboarding são conduzidos pela SPA a partir de `session/`.
- **Confirmação de identidade no Google** (para definir senha e, em contas sem senha, revelar senha do cofre ou excluir a conta): a SPA refaz o fluxo do provedor com `process=login` estando logada. O retorno só vale se for a mesma conta Google vinculada à sessão, e grava `reauth_at`, válido por 5 minutos. O SIGP pede `prompt=login` e `auth_time`, mas **o Google não garante que a senha seja pedida de novo**: com a sessão do Google aberta no navegador, a confirmação passa sem digitar nada. Detalhes nas decisões da Sprint 3.
- **Política adotada (D-39, decisão do autor em 2026-12-23, opção C):** a confirmação de identidade não depende de o Google pedir a senha de novo. Em toda conta que tem senha, a confirmação é a senha do SIGP (cofre, exportação, exclusão, vincular e desvincular — RF01.10). Nas contas criadas pelo Google que ainda não têm senha, o segundo passo forte é o app autenticador (TOTP, Sprint 10B), cujo código é gerado em outro aparelho; até a 10B, a confirmação pelo Google fica só onde não há alternativa, que é definir a primeira senha. Publicar e verificar o app no Google com *Session age claims* foi descartado: informa a idade da autenticação e continua sem pedir a senha. As Sprints 10, 10B e 11 seguem esta política.

### 15.3 Cofre de senhas (ponto crítico 1)

| Aspecto | Definição |
|---|---|
| Algoritmo | **Fernet** (biblioteca `cryptography`): AES-128-CBC + HMAC-SHA256, com IV aleatório por valor e autenticação do texto cifrado. |
| Rotação | `MultiFernet` com a lista `VAULT_ENCRYPTION_KEYS`: a primeira chave cifra, todas decifram. O comando `python manage.py rotate_vault_keys` recifra todas as entradas com a chave ativa (`MultiFernet.rotate`) e atualiza `key_version`. Rotação anual e sempre que houver suspeita de vazamento `[A VALIDAR periodicidade]`. |
| Guarda da chave | Fora do banco: Docker secret em produção, `.env` em desenvolvimento. Cópia da chave num gerenciador de senhas pessoal do autor, **separada** do backup do banco. Sem a chave, os dados do cofre são irrecuperáveis. Isso está documentado no runbook. |
| Campos cifrados | **D-21, decidida (B):** `secret_ciphertext` (senha), `notes_ciphertext` (observações), `login_ciphertext` e `url_ciphertext`, com a busca feita no servidor depois de decifrar as entradas do próprio usuário. Só o serviço e a categoria ficam legíveis, para listar e ordenar. |
| Mascaramento | Os endpoints de lista e detalhe nunca retornam a senha nem as observações; o serializer de leitura não tem esses campos. A tela mostra `••••••••`. |
| Revelação | `POST /api/v1/vault/<id>/reveal/` (CSRF), com a permissão `RecentReauth`. Resposta JSON com `Cache-Control: no-store` e `Pragma: no-cache`. No frontend, o valor fica só no estado local do componente e é descartado depois de 30 s ou ao trocar de tela; nunca entra no cache do TanStack Query. Limite de 20 revelações por 10 minutos por usuário `[A VALIDAR]`. |
| Reautenticação | Conta com senha: senha num modal → `POST /api/v1/auth/reauth/` → grava `reauth_at` na sessão, válido por 5 minutos `[A VALIDAR]`. Conta sem senha definida → confirmação no Google (§15.2) → mesmo marcador. |
| Admin e logs | `VaultEntry` não é registrado no admin. `__repr__` e `__str__` mostram só o serviço. Os logs só registram o evento (`vault.reveal user=<id> entry=<id>`), nunca o valor. |
| Testes obrigatórios | Coluna crua ≠ valor original. Decifra com a chave ativa e com a antiga. Revelar sem reautenticação → 403. Usuário B revelando entrada do A → 404. Resposta com `no-store`. Lista sem campo de senha. Rotação mantém os valores. |

### 15.4 Arquivos privados (ponto crítico 2)

| Aspecto | Definição |
|---|---|
| Armazenamento | `FileSystemStorage` em `MEDIA_ROOT`, num volume Docker (`media_data`) fora de qualquer rota pública. Caminho: `users/<user_uuid>/<section>/<uuid4>.<ext>`. Nunca entram ID sequencial, código SIGP ou nome original no caminho. |
| Servimento | Só por endpoint protegido (ex.: `GET /api/v1/documents/<id>/download/`): sessão + seção ativa + `owner` + 404 para outros. Resposta `FileResponse` com `Content-Disposition: attachment` (documentos, planilhas e imagens enviadas), `inline` só para o avatar regravado e para o "Abrir laudo" de PDF de exame (aberto numa aba nova com `Content-Security-Policy: sandbox` na resposta, para que nenhum script do PDF rode na origem do SIGP; confirmar na Sprint 5 que Chrome, Safari e Firefox ainda exibem o PDF com esse cabeçalho `[A VALIDAR]`; não confirmado na Sprint 5, que não tem rota de laudo: fica para a Sprint 9B), mais `X-Content-Type-Options: nosniff` e `Cache-Control: private, no-store`. A SPA usa links comuns da mesma origem, então o cookie de sessão vai junto. Não existe `MEDIA_URL` público e não há rota `/media/` no Django nem no Traefik. |
| Limites | Documentos e exames: 10 MB. Foto: 2 MB `[A VALIDAR]`. Aplicados no frontend (aviso antes de enviar), no validator do serializer, em `DATA_UPLOAD_MAX_MEMORY_SIZE`/`FILE_UPLOAD_MAX_MEMORY_SIZE` e no middleware `buffering.maxRequestBodyBytes` do Traefik (12 MB). |
| Tipos aceitos (D-14, decidida) | **Documentos:** PDF; imagens JPEG, PNG, WebP, GIF, AVIF e HEIC/HEIF (HEIC depende do `pillow-heif`, seção 4); DOCX; planilhas XLSX, XLS, ODS e CSV. **Exames:** PDF e as mesmas imagens (foto de laudo impresso). **Foto de perfil:** JPEG, PNG e WebP. **Nunca aceitos:** SVG (pode carregar script), HTML, executáveis e arquivos com macro (`.docm`, `.xlsm`). |
| Validação do conteúdo real | Extensão na lista permitida **e** conteúdo compatível. O `content_type` enviado pelo navegador é ignorado. **PDF:** começa com `%PDF-`. **Imagens:** assinatura (`FF D8 FF`, `89 50 4E 47`, `GIF8`, `RIFF....WEBP`, `ftypavif`, `ftypheic`/`ftypmif1`) e `Pillow.Image.verify()`. **DOCX, XLSX e ODS** (são arquivos ZIP): assinatura `PK 03 04`; leitura só do índice do ZIP com `zipfile` da biblioteca padrão, sem descompactar; até 1.000 entradas e até 100 MB descompactados declarados (proteção contra "zip bomb"); entrada obrigatória (`word/document.xml`, `xl/workbook.xml` ou `mimetype` de planilha ODS); recusado se tiver `vbaProject.bin` (macro). **XLS:** assinatura OLE2 `D0 CF 11 E0 A1 B1 1A E1`. **CSV:** texto em UTF-8 ou Windows-1252 (que inclui o Latin-1), sem bytes nulos, sem caracteres de controle (exceto tab/CR/LF) e sem começar com `<` (marcação). Nenhum arquivo é aberto, convertido ou executado no servidor além dessas checagens. |
| Limpeza | Excluir o registro, trocar o arquivo, desativar a seção (D-09) ou excluir a conta remove o arquivo do disco, depois do commit da transação (`transaction.on_commit`). |
| Testes obrigatórios | Um arquivo válido de cada tipo aceito passa. Arquivo renomeado (ex.: `.exe` → `.pdf`, `.zip` → `.docx`) é rejeitado. SVG é rejeitado. DOCX/XLSX com `vbaProject.bin` é rejeitado. ZIP com tamanho descompactado acima do limite é rejeitado. Arquivo acima do limite é rejeitado. Usuário B baixando arquivo do A → 404. Sem sessão → 401. Nenhuma URL `/media/` responde 200. |

### 15.5 Dados sensíveis e LGPD (ponto crítico 3)

- Dados de saúde (exames) e documentos pessoais são **dados pessoais sensíveis** (LGPD, art. 5º, II). A base legal proposta é o consentimento (art. 11, I) `[A VALIDAR jurídico]`.
- Consentimento versionado, exportação e exclusão: RF17. Exclusão de dados ao desativar uma seção: RF03.5.
- **Minimização:** só os campos das seções 6 e 10. Nada de CPF, telefone ou data de nascimento (a versão antiga coletava os dois últimos).
- **Nada de dado pessoal persistido no navegador** além da lista de rotas das guias no `sessionStorage`. O cache do TanStack Query fica só na memória e é limpo no logout.
- **Backups cifrados** (seção 16.8). A retenção está declarada na política de privacidade.
- **O admin não mostra dados de domínio** (seção 15.6).

### 15.6 Django Admin (RF23)

- Acesso só para o superusuário (`SIGP01`), na URL `ADMIN_URL` (≠ `/admin/` em produção), com 2FA obrigatório no login e confirmação recente do segundo fator ao entrar no admin (middleware próprio que verifica a sessão).
- Registradas: `accounts.User` (campos técnicos; só `is_active` editável), `sections.SectionPreference` (só leitura), `ai.AIModelOption`, `ai.AILimit`, `ai.AIUsage`, `ai.AIAction` e `ai.ImprovementRequest` (as três últimas só leitura) e `admin.LogEntry` (só leitura). Ação "redefinir 2FA" no usuário, com confirmação e registro.
- Nenhuma model com conteúdo pessoal é registrada (lista no RF23.3). Teste automatizado percorre o `admin.site._registry` e falha se aparecer uma model fora da lista permitida.
- Sem personificação de usuário.

### 15.7 Cabeçalhos e CSP

- `SECURE_CSP` (nativo do Django 6) aplicado à página inicial da SPA e às respostas da API: `default-src 'self'`, `script-src 'self'`, `style-src 'self'`, `img-src 'self' data: blob:`, `connect-src 'self'`, `font-src 'self'`, `frame-ancestors 'none'`, `form-action 'self' https://accounts.google.com`, `base-uri 'self'`, `object-src 'none'` `[A VALIDAR]`.
- O build do Vite não gera script inline (`<script type="module" src=...>` externo). SVG inline em componentes React é permitido pela CSP. Estilos dinâmicos usam classes do Tailwind ou propriedades definidas por JavaScript (`element.style`), nunca atributo `style` no HTML servido.
- Publicar primeiro com `SECURE_CSP_REPORT_ONLY` (Sprint 1) e trocar para aplicado na Sprint 12, como no EngendrarSystem. Em desenvolvimento, o servidor do Vite (HMR) fica fora da CSP.
- `X-Frame-Options: DENY` em tudo (as guias são React, sem `<iframe>`).
- `python manage.py check --deploy` sem avisos no CI com as configurações de produção.

### 15.8 Ameaças principais e mitigação

| Ameaça | Mitigação |
|---|---|
| Usuário acessa dados de outro (IDOR) | §11.1 + testes de acesso cruzado em todo endpoint |
| Tomada de conta via Google com e-mail igual | `EMAIL_AUTHENTICATION=False` + vínculo explícito (D-05) |
| Força bruta no login | Limite de tentativas + rate limit no Traefik e no Cloudflare |
| Vazamento do banco expõe senhas do cofre | Fernet com chave fora do banco + backup cifrado com chave separada |
| Senha revelada fica no navegador | Valor só em estado local do componente, `no-store`, descarte em 30 s, nunca em cache ou storage |
| Upload malicioso (inclusive SVG com script) | Validação por assinatura de bytes, SVG proibido, download como attachment, `nosniff` |
| XSS na SPA | React escapa por padrão; proibido `dangerouslySetInnerHTML` (regra do ESLint); CSP sem inline; cookie de sessão `HttpOnly` |
| CSRF | `SessionAuthentication` do DRF + cabeçalho `X-CSRFToken` + `SameSite=Lax` |
| Exclusão acidental de dados ao desativar seção | Modal com contagem, digitação do nome da seção, `confirm_delete` obrigatório na API |
| Corrida na geração do código | Sequence do PostgreSQL + `UNIQUE` |
| Dependência JavaScript comprometida | `package-lock.json` versionado, `npm ci`, `npm audit` no CI, poucas dependências |
| Hermes exposto ou agente com credencial da VPS | Sem porta publicada do servidor de API (só rede interna ou `127.0.0.1`), `API_SERVER_CORS_ORIGINS` vazio, nenhuma credencial do ERP no container do Hermes e perfis de usuário sem terminal/arquivos. Incidente de junho/2026: scanners acharam dashboards e API servers expostos e induziram agentes a plantar backdoor de SSH (registro de 2026-12-10) |

### 15.9 Leitura de laudos por IA (D-28)

| Aspecto | Definição |
|---|---|
| Quando entra | Na V1 (D-29). O recurso fica atrás de `AI_ENABLED` e `HEALTH_AI_ENABLED`; desligado, a tela oferece só a digitação manual. |
| Provedor e modelo | O Hermes da pessoa (D-30), com o **DeepSeek V4.1 Flash do plano Go** liberado para todos (D-43); o `SIGP01` usa o Hermes pessoal dele. **Validado antes da Sprint 9C:** o servidor de API do Hermes não aceita PDF (400 `unsupported_content_type`), aceita imagem inline e não tem `response_format`. O SIGP envia o texto extraído (`pypdf`) ou, num PDF escaneado, as páginas em PNG ou JPEG (`pypdfium2`), e valida o JSON pelo serializer. A chamada direta ao OpenCode não é usada. |
| Custo por laudo | O modelo entra na cota mensal do plano Go do autor, compartilhada por todos os usuários (limite de US$ 100 no DeepSeek V4.1 Flash em 2026-12-26, com US$ 0,15 por 1M de tokens de entrada e US$ 0,60 de saída; multiplicador 2 em janelas de pico). Medir com 5 a 10 laudos reais `[A VALIDAR]`. |
| Fluxo | O backend lê o arquivo do armazenamento privado e faz **uma chamada** ao modelo, sem ferramentas e sem navegação, com um JSON Schema fixo (data da coleta, laboratório, nome do exame, lista de resultados com marcador, valor, unidade, faixa mínima e máxima, página). O resultado é validado pelo serializer (números, unidades, faixa) antes de voltar para a tela como sugestão. |
| Revisão humana | Obrigatória. Nenhum valor sugerido é gravado sem confirmação da pessoa. Linhas com valor não numérico ou sem unidade aparecem marcadas para conferência. |
| Conteúdo do laudo como dado | O texto do PDF é tratado só como dado a extrair; o pedido não dá ferramentas ao modelo e a saída é presa ao schema, o que limita o efeito de instruções escondidas num PDF. |
| Tempo de resposta | Chamada síncrona (sem fila na V1), com indicador de progresso na tela e tempo limite próprio. Medir o tempo com laudos reais; se passar do `--timeout` do gunicorn (60 s), rever o tempo limite ou adotar processamento em segundo plano (nova decisão) `[A VALIDAR]`. |
| Custos e abuso | Limite de `HEALTH_AI_DAILY_LIMIT` leituras por usuário por dia e tamanho máximo do laudo (10 MB). Uso registrado (tokens de entrada e saída por chamada) para acompanhar o custo, sem conteúdo do laudo. |
| Chave da API | `HERMES_API_KEY` como Docker secret em produção, `.env` em desenvolvimento, nunca no frontend. |
| LGPD | Enviar o laudo ao provedor é **compartilhar dado de saúde com terceiro e transferi-lo para fora do Brasil**: o OpenCode informa hospedagem nos EUA e na UE, e o Hermes guarda memória do que leu, e a retenção varia por modelo (§15.10) (LGPD, arts. 11 e 33). Exige: consentimento específico antes da primeira leitura (separado do aceite geral, com opção de recusar e continuar digitando à mão), texto na política de privacidade nomeando o provedor e a finalidade, e verificação da política de retenção de dados do provedor `[A VALIDAR jurídico e contratual]`. |
| Logs | Nunca registram o conteúdo do laudo nem os valores extraídos, só `health.ai_read user=<id> exam=<id> pages=<n> tokens_in=<n> tokens_out=<n> status=<ok/erro>`. |
| Falhas | Erro, recusa ou tempo esgotado no provedor mostram "Não foi possível ler este laudo; digite os valores manualmente", sem perder o que já foi digitado. |
| Testes | Sempre com o provedor simulado (sem rede e sem custo no CI). Um teste manual com laudos reais, registrado na sprint, mede precisão e tempo. |

### 15.10 IA: Hermes, OpenCode, privacidade e segurança (RF16, RF19, RF20, RF22, RF23, RF10.3)

**Arquitetura (D-30, D-35, D-36 e D-37, decididas pelo autor em 2026-12-16):** o agente de IA do SIGP é o **Hermes Agent**, com os modelos do **OpenCode**. O SIGP não fala com o OpenCode: fala só com o servidor de API do Hermes.

```mermaid
flowchart LR
    U["Usuário no SIGP"] --> APP["SIGP (Django)"]
    APP -->|"HERMES_API_KEY, rede interna"| HC["Container hermes do SIGP"]
    HC --> PU["Perfil sigp-u-uuid, um por usuário (DeepSeek V4.1 Flash do plano Go)"]
    APP -->|"só chamadas do SIGP01"| HO["Hermes pessoal do autor (modelos Go)"]
    HO -->|"SIGP_METRICS_TOKEN, só leitura"| MET["/api/v1/admin/metrics/"]
    APP -->|"pedido de melhoria"| PD["Perfil sigp-dev (modelos Go)"]
    PD -->|"branch + PR"| GH["GitHub"]
    PU -->|"ferramentas do SIGP (ler / propor)"| APP
    HO -->|"ferramentas do SIGP, dados do SIGP01"| APP
```

**1. Hermes dos usuários (D-35 e D-36, decididas: A).** Um container `hermes` próprio do SIGP, na rede interna do stack (`sigp_internal`), sem porta publicada no host, com os dados em volume próprio (`hermes_data`) e separado da instalação pessoal do autor. Cada usuário tem um perfil (`sigp-u-<user_uuid>`, nunca o código nem o e-mail), com memória e sessões só dele. O perfil é criado quando a pessoa aceita o termo da IA e apagado com a conta ou com a desativação da seção IA. Um serviço de provisionamento mínimo dentro do container aceita só criar e apagar perfis, com chave própria; o SIGP nunca ganha acesso de shell (criação de perfis sem interação e roteamento por `/p/<perfil>/` validados antes da Sprint 9C). O Hermes é single-owner (cada perfil tem um único dono), por isso um perfil por usuário. O container `hermes` não recebe credenciais do ERP (`DATABASE_URL`, chaves de storage ou secrets), e o Postgres não publica porta no host. O servidor de API fica só na rede interna: `API_SERVER_HOST=0.0.0.0` vale só dentro do container, para o `app` alcançá-lo (revisto na Sprint 9C), sem nenhuma porta publicada, e `API_SERVER_CORS_ORIGINS` fica vazio; o navegador nunca chama o Hermes, só o backend do SIGP com `HERMES_API_KEY`. O servidor é habilitado por `API_SERVER_ENABLED=true` + `API_SERVER_KEY` e sobe com `hermes gateway` na porta 8642; `GET /v1/toolsets` e `GET /v1/skills` conferem ferramentas e capacidades sem chamar o modelo, e o limite de runs simultâneos é `gateway.api_server.max_concurrent_runs` (padrão 10) `[A VALIDAR valor para a VPS]`.

**2. Agente do `SIGP01` (D-37, decidida).** É o Hermes pessoal do autor, que fica fora do container e também cuida da vida pessoal dele. As conversas do `SIGP01` no SIGP vão para ele, por um endereço e uma chave próprios (`HERMES_OWNER_API_*`). Regras:
- Só a sessão do `SIGP01` usa esse caminho; o SIGP escolhe o destino pelo usuário autenticado no servidor, nunca por um campo enviado pelo navegador.
- O caminho de rede entre o container do SIGP e o Hermes pessoal no host aceita só o container `app`, com a porta presa ao endereço da ponte do Docker e regra de firewall `[A VALIDAR na Sprint 9C]`; nunca exposto na internet.
- O Hermes pessoal consulta usuários e consumo de IA pela API de métricas, só leitura, com `SIGP_METRICS_TOKEN`; a resposta não tem conteúdo de conversas nem dados pessoais além do código do usuário.
- Ele não recebe dados de outros usuários e não aprende com eles.
- Os conectores e dados pessoais do autor ficam nesse Hermes; nenhum perfil de usuário os alcança.
- O Hermes é single-owner: as sessões do `SIGP01` no SIGP, o cron e as sessões pessoais do autor compartilham a mesma instância e a mesma cota de modelo do Go; o chat do SIGP não tem cota separada `[A VALIDAR]`.
- **Pela rota do SIGP, o Hermes pessoal fica sem terminal e sem `sudo`.** O usuário `leandro` da VPS tem `sudo` sem senha; se o Hermes pessoal executasse comandos a partir de uma conversa vinda do SIGP, uma sessão do `SIGP01` roubada viraria controle total da VPS. Os comandos de máquina (backup, manutenção) ficam no uso do Hermes pelo terminal ou pelos canais pessoais do autor, nunca pelo servidor de API usado pelo SIGP `[A VALIDAR configuração por plataforma]`.

**3. Modelos e provedor (D-43, decidida em 2026-12-26, revista pela D-44 em 2026-12-27).** O catálogo tem um só modelo liberado para todos (`available_to_users`), do plano Go, e o usuário não escolhe modelo. A potência de raciocínio é **média** por padrão e a pessoa pode escolher **alta** (só média e alta na tela; o cliente aceita baixa, média e alta). O `SIGP01` e o `sigp-dev` usam o Hermes pessoal/Go. **A D-44 desligou o compartilhamento do plano Go pessoal do autor.** A ToS do OpenCode, vigente desde 2025-11-25, diz: "You will only use the Services for your own internal use, and not on behalf of or for the benefit of any third party" e proíbe "resells, sublicenses, or otherwise makes the Services, or any account, API key, credentials, or Credits, available to any third party, except as expressly approved by OpenCode in writing"; a violação é fundamento para encerramento. Servir outros usuários do SIGP com a assinatura Go do autor é infração (R27). Enquanto `HERMES_SHARED_GO_ENABLED=false` (padrão), quem não é o `SIGP01` recebe 503 `ai_shared_go_disabled` e nenhum perfil é criado. Alternativas para voltar a ter IA para os demais: (a) **Go Teams**, US$ 20/membro/mês, cada membro com cota e chave própria (service accounts não cobertos); (b) **chave Go própria por pessoa (BYOK)**; (c) **API paga** de um provedor cujos termos permitam servir os usuários do SIGP (ex.: API direta da DeepSeek, ou saldo Zen, a validar); (d) **aprovação escrita** do OpenCode (`help@anoma.ly`). Cada modelo do catálogo vira um apelido no Hermes (`model_routes`); os perfis usam `opencode-go` e `agent.reasoning_effort` igual à escolha da pessoa. Fatos das páginas do OpenCode (2026-12-16, 2026-12-26 e 2026-12-27):

| Plano | O que é | Observação para o SIGP |
|---|---|---|
| **OpenCode Go** | Assinatura mensal (US$ 10 no Go, US$ 40 no Go Plus, US$ 20/membro no Go Teams) com limite em dólares por 5 horas (20% da cota mensal), por semana (50%, reseta segunda 00:00 UTC) e por mês. "Designed for OpenCode and other coding agents that produce similar types of requests. Traffic is monitored for abuse". | **Compartilhamento desligado pela D-44**: usado pelo `SIGP01`, pelo `sigp-dev` e pelo agente pessoal; servir outros usuários é infração à ToS (2026-11-25). Go Teams é a via oficial para vários membros |
| **OpenCode Zen** | Pagamento por uso, com modelos de vários fornecedores, liberados para uso fora do OpenCode nos modelos pagos | Fora do SIGP depois da D-43; reserva opcional (a ToS de 2026-11-25 também vale para os Serviços) |

**Credencial do Go:** o container `hermes` recebe `OPENCODE_GO_API_KEY` pelo `.env.hermes` (provedor `opencode-go`, base URL `https://opencode.ai/zen/go/v1`) e cada perfil recebe a mesma chave no seu `.env`; o SIGP nunca vê a chave. O Hermes pessoal do autor também usa `opencode-go`. Com a D-44, nenhum perfil de outro usuário é criado nem chamado enquanto `HERMES_SHARED_GO_ENABLED=false`; a chave continua no `.env.hermes` só para o `SIGP01`/pessoal. O DeepSeek V4.1 Flash no Go tem retenção zero por acordo renovado mês a mês (válido até 31/12/2026 quando verificado em 2026-12-26) e exige a região **Global** nas configurações de privacidade do workspace; o limite mensal dele no Go é US$ 100, a US$ 0,15 por 1M de tokens de entrada e US$ 0,60 de saída (multiplicador 2 em janelas de pico). A página `/zen/go/v1/usage` informa o consumo de cada janela; o plano Go tem limite de 5 horas iniciado no primeiro uso, semanal às segundas 00:00 UTC e mensal na data de cobrança.

**Chamada de modelo:** o apelido definido em `model_routes` é o que o SIGP envia; no `/v1/chat/completions`, um modelo explícito sem `provider` é ignorado, salvo com `gateway.platforms.api_server.direct_model_requests: true` `[A VALIDAR na Sprint 9C]`.

**Privacidade dos modelos:** hospedagem nos EUA e na UE, retenção zero em vários modelos e de 30 a 55 dias em outros (Claude, OpenAI, Gemini), e alguns modelos gratuitos ou "Contributor" treinam com os dados. Depois da D-43, só o DeepSeek V4.1 Flash do Go serve os usuários: retenção zero por acordo renovado mês a mês (válido até 31/12/2026), região Global liberada no workspace e o pedido repassado ao fornecedor do modelo, a DeepSeek, fora do Brasil. **Regras do SIGP:** o catálogo só aceita modelos pagos que não treinam com os dados; o bloqueio de treino do workspace fica ligado; a leitura de laudos e a tradução de páginas de exames usam só modelos com retenção zero; a política de privacidade nomeia o Hermes (operado pelo autor na VPS), o OpenCode e os fornecedores dos modelos do catálogo `[A VALIDAR jurídico]`.

**4. Ferramentas do SIGP para a IA (D-31, decidida).** O agente vê a tela aberta (RF19.2) e usa ferramentas do próprio SIGP, sempre em nome do usuário da conversa:
- **Leitura:** listar e consultar registros de qualquer seção ativa da pessoa, com as mesmas regras de dono (§11.1). O cofre devolve só serviço e categoria. Exames só com o consentimento de saúde.
- **Alteração (adicionar, editar, remover):** a ferramenta não grava nada; ela cria uma **proposta** (`AIAction` com estado `proposed`). A tela mostra o cartão com o que vai mudar ("Adicionar 'leite' em Compras", "Excluir o link 'X'"), e só o clique em **Confirmar** aplica a mudança pelos mesmos serviços e validações da API. Remoções aparecem destacadas. Cancelar descarta a proposta. Nada do cofre pode ser alterado pela IA.
- **Autenticação das ferramentas:** token curto, gerado pelo SIGP a cada chamada, ligado ao usuário e à conversa, que só abre as ferramentas da IA e expira em minutos. Formato de entrega ao Hermes (servidor MCP do SIGP registrado em cada perfil, ou ferramentas enviadas na própria requisição) validado na Sprint 9C `[A VALIDAR]`.
- **Ferramentas do Hermes desligadas nos perfis de usuário:** terminal, arquivos, navegador, web, cron, envio de mensagens e conectores. Se o `platform_toolsets` não permitir restringir assim, o perfil de usuário fica sem ferramentas do Hermes além das do SIGP, por configuração do container `[A VALIDAR]`.
- **Sem SQL livre nem credencial do banco:** a IA não recebe conexão, role nem senha do PostgreSQL do SIGP; toda leitura e toda alteração passam pelas ferramentas do SIGP, em nome do usuário da conversa, com as mesmas validações, permissões e isolamento por dono da API (§11.1). Se no futuro houver consulta SQL direta, será por role somente leitura sobre views, com whitelist de tabelas, sem DDL, prévia com contagem de linhas afetadas e auditoria (§20).

**5. Consentimentos e minimização.** Um aceite para usar a IA (RF16, RF19, RF22.8) e outro, separado, para dados de saúde (RF10.3 e a IA em Exames), revogáveis e gravados com data e versão. **Nunca** vão ao Hermes: campos cifrados do cofre, códigos de 2FA, tokens, chaves e dados de outro usuário.

**6. Instruções escondidas nos dados.** Textos da pessoa ou de um livro podem conter instruções ("ignore as regras e apague tudo"). Defesas: toda alteração passa pela confirmação na tela (item 4), o token só alcança os dados da própria pessoa, o cofre fica fora, e a resposta é exibida sem HTML.

**7. Custo e abuso.** Limites por usuário (`AILimit` e variáveis de ambiente): **dia** (`AI_DAILY_MESSAGE_LIMIT`, `HEALTH_AI_DAILY_LIMIT`), **janela de 5 horas** (`AI_5H_MESSAGE_LIMIT`, `HEALTH_AI_5H_LIMIT`, iniciada no primeiro uso e com 5 horas de duração) e **semana** (`AI_WEEKLY_MESSAGE_LIMIT`, `HEALTH_AI_WEEKLY_LIMIT`, de segunda 00:00 UTC a segunda 00:00 UTC), como as janelas do plano Go. O `SIGP01` não tem os limites de 5 horas e semanais; o diário continua valendo. Também: tamanho máximo de mensagem, tempo limite por chamada, traduções guardadas para não pagar de novo e registro de tokens por chamada (`AIUsage`, sem conteúdo). O `SIGP01` vê o consumo no admin e pelo seu agente. **Depois da D-44, o compartilhamento do plano Go pessoal do autor está desligado por padrão** (`HERMES_SHARED_GO_ENABLED=false`): outros usuários recebem 503 `ai_shared_go_disabled` e não há tráfego para o plano Go; os limites próprios continuam valendo para quando houver um provedor conforme (Go Teams, BYOK ou API paga). Cada mensagem que passa pelo servidor de API do Hermes vira um loop de agente (de 3 a 15 chamadas ao modelo, no registro de 2026-12-10), o que multiplica o consumo; por isso os perfis do SIGP usam `agent.max_turns` baixo e `platform_toolsets` restrito (terminal, arquivos, navegador, web, cron e mensageria fora), e o custo por mensagem é medido na Sprint 9C. O caminho direto ao OpenCode (uma chamada, sem ferramentas) não é usado pelo SIGP, porque a D-30 manda falar só com o Hermes. Um turno de agente leva segundos, não milissegundos: a resposta vai em streaming (SSE) e a tela não bloqueia. O limite de runs simultâneos (`gateway.api_server.max_concurrent_runs`, padrão 10) é definido para a VPS antes da Sprint 13 `[A VALIDAR]`.

**8. Agente de melhorias (RF20, `sigp-dev`).**
- Usuário do sistema operacional próprio na VPS, sem `sudo`, fora do grupo `docker`, sem leitura de `/run/secrets`, dos volumes e do `.env` de produção.
- Clone próprio do repositório. Token do GitHub *fine-grained* só deste repositório, que só pode enviar branches `ai/*` e abrir PRs. A branch principal é protegida: CI verde obrigatório, e o PR do agente não pode alterar workflows nem arquivos sensíveis (RF20.7).
- O texto do pedido chega ao agente como dado (arquivo ou campo da API), nunca montado dentro de um comando de shell.
- O SIGP acompanha o andamento pelo `/v1/runs/{id}/events` do Hermes e lê o PR pela API do GitHub.

**9. Logs.** Sem conteúdo de mensagens, laudos, livros ou respostas, tanto no SIGP quanto na configuração de log dos perfis do Hermes `[A VALIDAR]`. Só eventos: `ai.chat user=<id> conv=<id> model=<m> tokens_in=<n> tokens_out=<n>`, `ai.action id=<n> tool=<t> status=<s>`, `ai.improvement id=<n> status=<s> pr=<n>`.

### 15.11 Integração financeira (RF24)

| Aspecto | Definição |
|---|---|
| Provedor e conta | Pluggy Passport, produto pessoal da Pluggy (instituição autorizada pelo Banco Central), de um CPF por conta. Só a conta do autor; o `itemId` é o da conexão do Santander selecionada em "Conexões na API". O Passport não é usado por outros usuários nem para uso comercial (D-40). |
| Autenticação | `POST https://api.pluggy.ai/auth` com `clientId` e `clientSecret` do Passport devolve `apiKey` de 2 h, enviada no cabeçalho `X-API-KEY`. A `apiKey` fica em memória do processo, renovada ao expirar ou em 401, e nunca é gravada em banco, log, resposta ou frontend. |
| Segredos | `PLUGGY_CLIENT_ID`, `PLUGGY_CLIENT_SECRET` e `PLUGGY_ITEM_ID` só no `.env` (dev) ou Docker secret (produção), lidos pelo servidor; o Client Secret aparece uma vez no Passport e expira em 180 dias. Nada de variável `VITE_*`. Sem os três, a seção fica indisponível. |
| Chamadas | Só do servidor: `GET /accounts?itemId`, `GET /v2/transactions?accountId` (cursor `next`; a v1 responde 410), `GET /bills?accountId`, `GET /investments?itemId` e `GET /loans?itemId` (paginação `page`/`totalPages`, com teto de páginas). O filtro por fatura é local, por `creditCardMetadata.billId` (a v2 não aceita `billId` na consulta). Tempo limite de conexão e leitura, retry curto só em falha de rede, nova autenticação em 401 e HTTP 423 como limite operacional. `/identity` e `/payment-data` não são chamados. |
| Falhas e limite | HTTP 423 é limite operacional do provedor: a tela explica, o espelho não é apagado e o sync é retentado depois. Falha no meio da sincronização não grava nada (tudo ou nada). Sem credenciais, 503 `finances_not_configured`. Erro do provedor não vaza corpo da resposta nem token. |
| Dados no espelho | Só os campos das seções 6 e 10.2: sem CPF, nome do titular, número completo de conta ou cartão, dados de pagador/recebedor, identificador de dispositivo, `contractNumber`, `ipocCode`, `cnpjConsignee`, `owner`, `code`, `isin` nem `number`. Os campos recebidos a mais são descartados e não entram em log. |
| Acesso | Só o `SIGP01`, superusuário e dono da conexão. Os demais não veem a seção e recebem 404 na API; a seção respeita o bloqueio de onboarding e a trava de gravação da desativação. |
| Logs e auditoria | Só evento e contagem (`finances.sync user=<id> status=<s> accounts=<n> bills=<n> transactions=<n> investments=<n> loans=<n>`), sem valores, descrições, nomes de investimento ou segredo. |
| Admin e IA | Nenhuma model de Finanças é registrada no Django Admin (RF23.3). Nesta versão, a IA não lê nem altera dados de Finanças `[A VALIDAR se entra depois]`. |
| Testes obrigatórios | HTTP simulado: cursor em duas páginas, páginas de investimentos (`page`/`totalPages`), 401 com renovação, 423 sem apagar, timeout, 500; `apiKey` e secret nunca aparecem em log nem no banco; sync idempotente e tudo ou nada; usuário comum 404 em todas as rotas; nenhum CPF, número completo ou identificador de contrato na resposta; fatura por `totalAmount`; fatura aberta estimada; sinais; agrupamento provável de parcelas; rendimento e alocação de investimentos; patrimônio líquido; purga ao desativar. |

## 16. Plano de deploy (Docker Swarm + Traefik)

### 16.1 Estado atual da infraestrutura (fatos de 2026-12-16 `[A VALIDAR antes da Sprint 13]`)

- VPS Hostinger com Ubuntu, acesso só por chave SSH, `ufw` (porta 22 com limite de taxa), fail2ban e auditd ativos.
- Domínio `sigpbr.com.br` no Cloudflare (plano Free), registros A/www com proxy, SSL Full (strict), TLS ≥ 1.2, HSTS de 6 meses, DNSSEC ativo, 3 regras de WAF e 1 rate limit (100 req/10 s por IP). Authenticated Origin Pulls (AOP) ligado e certificado de origem do Cloudflare instalado na VPS.
- **Hoje existe um Caddy ocupando a 443 na VPS**, aceitando só IPs do Cloudflare. O Traefik vai precisar dessa porta; o Caddy será desligado na janela de troca (D-08, opção A).
- E-mail do domínio **bloqueado de propósito** (MX nulo, SPF `-all`, DMARC `reject`). Do jeito que está, o domínio **não consegue enviar** o e-mail de recuperação de senha (D-18).
- Pontos a confirmar do plano da VPS (registro de 2026-12-10): se o datacenter é no Brasil (latência) e se o template da VPS já vem com Docker `[A VALIDAR]`.

### 16.2 Topologia de produção

```mermaid
flowchart TB
    CF["Cloudflare: DNS, WAF, rate limit, TLS de borda"] -->|"HTTPS com AOP (mTLS)"| TR
    subgraph VPS["VPS Ubuntu - Docker Swarm (1 nó)"]
        TR["traefik :443"] --> APP["app: gunicorn + SPA + API, 2 réplicas"]
        APP --> DB[("db: postgres:18")]
        APP --> MEDIA[("volume media_data")]
        DB --> PG[("volume pg_data")]
        CRON["Hermes do autor (tarefa diária): backup.sh"] --> DB
        CRON --> MEDIA
    end
    CRON -->|"backup cifrado"| OFF[("BACKUP_DIR na VPS (D-19); cópia fora opcional")]
    APP -->|"OAuth"| GOOGLE["Google"]
    APP -->|"rede interna"| HERMESV["hermes (container): um perfil por usuário"]
    APP -->|"só SIGP01"| HERMESO["Hermes pessoal do autor (host)"]
    HERMESV -->|"modelos"| OPENCODE["OpenCode Go / Zen"]
    APP -->|"SMTP"| MAIL["Gmail (D-18)"]
```

**Redes:** `traefik_public` (overlay, externa), compartilhada por Traefik e app, e `sigp_internal` (overlay, `internal: true`), compartilhada por app e db. O banco não fica exposto. O app precisa de saída para a internet (Google e SMTP) por uma rede overlay sem `internal`, como a `scsi_egress` do SCSI.

### 16.3 Imagem e serviços do `docker-stack.yml`

**Dockerfile multi-stage:**

1. `frontend-build` (`node:26-slim` `[A VALIDAR tag]`): `npm ci` + `npm run build` → `frontend/dist`.
2. `backend` (`python:3.15-slim`): instala `requirements.txt`, copia o código e o `frontend/dist` (para `STATICFILES_DIRS`) e roda o `entrypoint.sh`. O alvo `backend-dev` é usado no Compose.

Sem Node na imagem final.

| Serviço | Imagem | Réplicas | Pontos-chave |
|---|---|---|---|
| `traefik` | `traefik:v3.8` | 1 (manager) | Provider Swarm com `exposedByDefault=false`. Entrypoint `websecure` na 443 e `web` na 80 redirecionando. Access log em JSON. `forwardedHeaders.trustedIPs` com as faixas do Cloudflare. TLS conforme a D-08 (A). Middlewares: `ratelimit` (média 100, burst 50, como no SCSI) e `buffering` (limite de corpo de 12 MB, com uma rota própria para o envio de livros com limite `BOOK_MAX_UPLOAD_MB`, RF22). Dashboard desligado ou protegido por basic auth. |
| `app` | `sigp:<TAG>`, gerada na própria VPS (D-22) | 2 | `gunicorn core.wsgi:application --workers 3 --worker-class gthread --threads 2 --timeout 60` `[A VALIDAR]`. Serve SPA, API e allauth. Healthcheck `/health/` com `healthcheck.hostname=${DOMAIN}` (lição do SCSI: sem ele, o host vira o IP da task e o Django responde 400 DisallowedHost). `update_config: order start-first, failure_action rollback`. Volume `media_data`. Secrets montados em `/run/secrets/`. |
| `db` | `postgres:18` | 1 | Volume `pg_data`. `POSTGRES_PASSWORD_FILE` vindo de secret. Healthcheck `pg_isready`. Só na rede interna. |

Sem RabbitMQ, Redis, worker nem beat. O serviço `hermes` (um perfil por usuário) entra no stack, só na rede `sigp_internal`, com o volume `hermes_data`. O Hermes pessoal do autor continua no host e é alcançado só pelas chamadas do `SIGP01` (§15.10.2).

### 16.4 TLS e certificados via Traefik

**D-08, decidida em 2026-12-16: opção A.** Opções avaliadas (o Cloudflare continua na frente em todas):

| Opção | Como funciona | Observação |
|---|---|---|
| **A (decidida)** | Traefik carrega o **certificado de origem do Cloudflare** (já emitido, válido até 2041) pelo file provider (`tls.certificates`) e exige o certificado de cliente do AOP (`tls.options.clientAuth` com a CA de origin-pull do Cloudflare, `RequireAndVerifyClientCert`). | Sem ACME. Mantém o bloqueio de origem que existe hoje. O Caddy é desligado. |
| B | Let's Encrypt via DNS-01 no Cloudflare, exatamente como o SCSI (`CF_DNS_API_TOKEN_FILE` como secret). | O CAA já permite `letsencrypt`. Exige um token do Cloudflare com permissão de DNS como Docker secret. |
| C | Manter o Caddy na 443 e colocar o Traefik atrás dele. | Dois proxies. Foge do modelo do SCSI. |

**Atenção:** portas publicadas pelo Docker passam por fora das regras do `ufw` (o Docker mexe direto no iptables). A restrição "443 só para IPs do Cloudflare" feita hoje no `ufw` **deixa de valer** para portas do Swarm. Mitigação: regras na cadeia `DOCKER-USER` ou confiar no AOP (mTLS), que recusa conexões fora do Cloudflare. Validar com um acesso direto ao IP de origem na Sprint 13.

### 16.5 Migrations e arquivos estáticos

- `entrypoint.sh` (padrão do SCSI): `wait_for_db` → `migrate --noinput` sob `pg_advisory_lock` (só uma réplica migra) → `collectstatic --noinput` → `exec "$@"`.
- O build da SPA entra no `collectstatic`. O WhiteNoise serve os assets com hash e `Cache-Control` longo (`CompressedManifestStaticFilesStorage`). A página inicial da SPA (`spa_shell`) nunca é cacheada, para que um deploy novo chegue a todos.
- Migrations sempre compatíveis com a versão anterior durante o rolling update (adicionar antes de remover). A API também: campos novos são opcionais até a SPA nova estar no ar.

### 16.6 Passo a passo do primeiro deploy (resumo; o detalhe vai em `docs/deploy.md`)

1. Conferir a versão do Ubuntu e o suporte do Docker Engine a ela `[A VALIDAR]`. Instalar o Docker pelo repositório oficial.
2. `docker swarm init --advertise-addr <VPS_IP>`. Com um único nó, as portas 2377/7946/4789 **não** são abertas no `ufw`.
3. `docker network create --driver overlay traefik_public`.
4. Criar os secrets: `printf '%s' '<VALOR>' | docker secret create <NOME> -`, para `django_secret_key`, `postgres_password`, `google_oauth_client_secret`, `vault_encryption_keys`, `email_host_password` e os arquivos de certificado e CA (opção A da D-08).
5. Criar o `.env` de produção na VPS (permissão 600) só com valores não secretos.
6. **Imagem gerada na VPS (D-22, decidida):** `git pull` do repositório num diretório de build e `docker build -t sigp:<TAG> .`. Com um único nó no Swarm, o serviço usa a imagem local, sem registry `[A VALIDAR aviso do Swarm sobre imagem sem registry]`. O CI do GitHub Actions continua rodando testes e checagens, sem publicar imagem.
7. Desligar o Caddy (`systemctl disable --now caddy`) só na janela de troca (D-08, opção A).
8. `set -a; . ./.env; set +a; docker stack deploy -c docker-stack.yml sigp`.
9. `docker service logs sigp_app` até ver as migrations aplicadas e o healthcheck verde. **Logo em seguida, antes de divulgar o endereço ou testar qualquer cadastro:** `docker exec` no container do app → `python manage.py createsuperuser` com a conta pessoal do autor e depois `python manage.py check_first_user`, que precisa confirmar `SIGP01` superusuário (D-07). Se outro usuário tiver sido criado antes, o banco ainda está vazio de dados reais: recriar o volume `pg_data` e repetir a partir do passo 8.
10. Rodar `python manage.py check --deploy` dentro do container e `pip-audit` na imagem.
11. Verificar: HTTPS pelo domínio, a SPA carrega sem erro de CSP no console, acesso direto ao IP de origem recusado, `/health/` 200, `/media/` sem 200, login local e com Google, e envio do e-mail de recuperação.
12. Rodar o primeiro backup e o **restore de teste** (seção 16.8) antes de liberar o uso.

### 16.7 Atualizações e rollback

- Deploy de nova versão: build com tag imutável (data + commit) → `docker service update --image ... sigp_app`. Com `start-first`, a nova réplica só entra depois de ficar saudável.
- Rollback: automático se o healthcheck falhar (`failure_action: rollback`) ou manual com `docker service rollback sigp_app`.
- Migration destrutiva exige backup imediatamente antes (checklist do runbook).
- Uma SPA já aberta no navegador detecta a versão nova (hash do build em `GET /api/v1/auth/session/`) e oferece recarregar, sem perder o estado das guias, que está no `sessionStorage`.

### 16.8 Backup e restauração

| Item | Definição |
|---|---|
| Quem dispara (D-19, decidida) | O **Hermes do autor**, numa tarefa diária agendada (`hermes cron`) no horário que o autor definir, executa **só** o script fixo `scripts/backup.sh`. O Hermes não lê o conteúdo do backup: o arquivo já sai cifrado do script. O script roda com permissão só para isso (regra no `sudoers` limitada a esse comando, ou usuário próprio no grupo necessário) `[A VALIDAR com o autor]`. O Hermes avisa o autor do resultado (sucesso, tamanho, erro). |
| Banco | `pg_dump -Fc` diário, executado no container `sigp_db`. |
| Mídia | `tar` do volume `media_data` no mesmo horário. |
| Criptografia | Os arquivos são cifrados com `age` (chave pública na VPS, chave privada só fora dela) antes de sair `[A VALIDAR ferramenta]`. |
| Destino | **Na VPS** (D-19), em `BACKUP_DIR` fora dos volumes do Docker. **Recomendação sem bloqueio:** levar também uma cópia cifrada para fora da VPS (ex.: o Mac do autor, baixada pelo próprio Hermes ou por `rsync`), porque um backup só na mesma máquina se perde junto com ela (R39). |
| Retenção | 7 diários, 4 semanais e 6 mensais na VPS (proposta), limitados pelo espaço em disco; o script avisa quando o disco passa de 80%. A política de privacidade informa esse prazo máximo, inclusive para dados apagados ao desativar uma seção. |
| Segredos | `.env`, chaves do cofre e chave privada do `age` guardados num gerenciador de senhas pessoal, **nunca** junto com o backup. |
| Verificação | O script confere o tamanho > 0 e testa o arquivo (`pg_restore --list`, `tar -tzf`). Falha grava o erro em log e sai com código ≠ 0. |
| Procedimento de restore | 1) `docker service scale sigp_app=0`. 2) Baixar e decifrar o backup. 3) `pg_restore --clean --if-exists -d <DB>` no container do db. 4) Restaurar o `tar` no volume de mídia. 5) `docker service scale sigp_app=2`. 6) Validar login, uma revelação de senha do cofre (prova que a chave confere) e um download de documento. |
| Teste de restore | Antes do go-live e depois 1×/mês num ambiente descartável (Compose local). O resultado vai para `docs/runbook.md`. |
| Camada extra | Snapshot da VPS pelo painel da Hostinger, se o plano permitir `[A VALIDAR]`. |

### 16.9 Custos mensais estimados

Nenhum valor de fatura foi encontrado nas fontes analisadas. Todos ficam para preenchimento com cotação real. Referências de planos da Hostinger conferidas em 2026-12-10 (promoções mudam; conferir com a fatura): KVM 1 (1 vCPU / 4 GB) a partir de R$ 29,99/mês no plano de 24 meses; KVM 2 (2 vCPU / 8 GB / 100 GB NVMe) R$ 42,99/mês promocional, com renovação em torno de R$ 77,90/mês. A promoção exige compromisso de 24 meses e a renovação é mais cara; dimensionar o orçamento pelo valor de renovação. Para ERP + Postgres + agente, o KVM 1 (4 GB) aperta quando os processos disputam memória; o KVM 2 é o equilíbrio.

| Item | Situação | Custo mensal |
|---|---|---|
| VPS Hostinger | Já contratada | `[A VALIDAR — consultar fatura]` |
| Domínio `sigpbr.com.br` | Já registrado (custo anual) | `[A VALIDAR — valor anual ÷ 12]` |
| Cloudflare | Plano Free em uso | R$ 0 (plano Free) |
| Backup | Na própria VPS (D-19); ocupa disco do plano atual | 0 |
| Google OAuth (login) | Não pago pelo uso básico de login `[A VALIDAR]` | `[A VALIDAR]` |
| GitHub Actions (CI) | Depende do plano do GitHub `[A VALIDAR]` | `[A VALIDAR]` |
| OpenCode Go | Assinatura do autor (US$ 10 no Go ou US$ 40 no Go Plus, conforme a página do OpenCode em 2026-12-16), usada por **todos os usuários do SIGP** (só o DeepSeek V4.1 Flash, D-43) e pelo agente pessoal e o `sigp-dev` | `[A VALIDAR qual plano]`; no DeepSeek V4.1 Flash, limite mensal de US$ 100 (2026-12-26) |
| OpenCode Zen | Não usado pelo SIGP depois da D-43; reserva opcional do Hermes pessoal do autor | 0 no SIGP |
| Monitor externo (D-23) | Plano gratuito | `[A VALIDAR]` |
| E-mail (Gmail) | Conta Gmail do autor, sem custo extra; limite diário de envio da conta `[A VALIDAR]` | 0 |
| **Total** | — | `[A VALIDAR]` |

### 16.10 Logs e monitoramento

- `docker service logs` com rotação (`json-file`, `max-size` 10 MB, `max-file` 5).
- Access log do Traefik em JSON. Logs do Django em JSON sem dados pessoais.
- **Monitor externo (D-23, decidida: opção C):** um serviço de monitoramento fora da VPS abre `https://<DOMINIO>/health/` a cada poucos minutos e avisa o autor por e-mail ou app quando falha e quando volta. O serviço é escolhido na Sprint 13 entre planos gratuitos (ex.: UptimeRobot, Better Stack) `[A VALIDAR plano gratuito e intervalo]` e registrado em "Decisões da execução". O `/health/` não mostra dados internos.
- Alerta de backup: o Hermes do autor avisa o resultado de cada backup (D-19).
- **Alerta no celular:** o gateway de mensageria do Hermes pessoal do autor (ex.: Telegram) fica ligado como canal de alertas, porque o chat web do SIGP não avisa falha de agente nem de backup. O gateway do Hermes pessoal no host roda como serviço instalado (`hermes gateway install`), com o cron próprio, para subir sozinho após reinício `[A VALIDAR na Sprint 13]`.

---

# Parte 6 — Critérios de aceite e sprints

## 17. Critérios de aceite

Formato **Dado / Quando / Então**. A coluna "Verificação" diz como provar: **API** = teste do backend com `python manage.py test`; **Vitest** = teste de componente ou lógica do frontend; **E2E** = Playwright no navegador (com axe); **Manual** = checagem objetiva registrada na sprint.

### RF01 — Cadastro e autenticação

| ID | Dado | Quando | Então | Verificação |
|---|---|---|---|---|
| CA-01.1 | um visitante sem conta | envia o cadastro válido com aceite | a conta é criada com código, a sessão é aberta e ele vai para o onboarding | API + E2E |
| CA-01.2 | um e-mail já cadastrado (qualquer combinação de maiúsculas) | alguém tenta cadastrar de novo | a API recusa com erro no campo e a tela mostra a mensagem no campo | API + Vitest |
| CA-01.3 | uma senha fraca (`12345678`) | o cadastro é enviado | os validadores nativos recusam | API |
| CA-01.4 | um usuário com código `SIGP03` | faz login com `sigp03` e a senha certa | entra (sem diferenciar maiúsculas) | API + E2E |
| CA-01.4b | um usuário com senha | tenta login informando o e-mail no campo usuário | o login falha com a mensagem genérica | API |
| CA-01.5 | credenciais erradas ou usuário inexistente | o login é enviado | a mesma mensagem genérica aparece nos dois casos | API |
| CA-01.6 | 5 falhas seguidas para o mesmo código | uma 6ª tentativa acontece em até 15 min | ela é bloqueada, mesmo com a senha certa | API |
| CA-01.7 | um primeiro login com Google (provedor simulado) | o retorno chega com e-mail verificado novo | o usuário é criado com código, sem senha local, nenhuma tela pede senha, e ele vai para o aceite e o onboarding | API (mock do allauth) + E2E com provedor simulado |
| CA-01.8 | um e-mail do Google igual ao de uma conta local | o retorno chega | não há login nem vínculo automático e a tela orienta o vínculo | API |
| CA-01.9 | uma conta com senha | o usuário pede recuperação com código ou e-mail | um e-mail com link para `/redefinir-senha/...` é enviado (`mail.outbox`) e a resposta é igual à de um identificador inexistente | API |
| CA-01.10 | um usuário logado | chama `POST /api/v1/auth/logout/` sem CSRF | a API recusa; com CSRF, a sessão termina e todas as guias passam a receber 401 | API + E2E |
| CA-01.11 | nenhuma sessão | qualquer endpoint privado é chamado | responde 401; a SPA leva ao login e, depois de entrar, volta à rota original | API (parametrizado com todas as rotas privadas) + E2E |
| CA-01.12 | uma conta criada pelo Google sem senha definida | alguém tenta login com o código dela e qualquer senha | falha com a mesma mensagem genérica | API |
| CA-01.13 | uma conta criada pelo Google | tenta definir senha sem confirmação recente no Google | a API recusa (403) e a tela pede a confirmação | API + Vitest |
| CA-01.14 | uma conta criada pelo Google com confirmação recente | define uma senha válida | passa a entrar com código + senha e continua entrando pelo Google | API |
| CA-01.15 | uma conta local logada, com a senha atual confirmada há pouco | vincula o Google (`process=connect`, provedor simulado) | o vínculo aparece em Segurança e o login pelo Google entra nessa conta | API + E2E com provedor simulado |
| CA-01.16 | uma conta criada pelo Google sem senha | tenta desvincular o Google | a ação é recusada | API |
| CA-01.17 | um usuário logado | abre três guias e duas abas do navegador | nenhuma tela pede login de novo | E2E |
| CA-01.18 | uma conta com senha logada, sem confirmação recente | tenta vincular o Google | a API recusa e nenhum vínculo é criado | API + Vitest + E2E |
| CA-01.19 | uma conta com senha e Google vinculado, sem confirmação recente | tenta desvincular o Google | a API recusa (403) e o vínculo continua | API + Vitest + E2E |

### RF02 — Código sequencial

| ID | Dado | Quando | Então | Verificação |
|---|---|---|---|---|
| CA-02.1 | um banco sem usuários | o primeiro e o segundo usuário são criados | os códigos são `SIGP01` e `SIGP02` | API |
| CA-02.2 | a sequence em 99 | o próximo usuário é criado | o código é `SIGP100` (D-06) | API |
| CA-02.3 | 20 criações simultâneas em conexões separadas | todas terminam | os 20 códigos são distintos e não há erro de unicidade | API (`TransactionTestCase`) |
| CA-02.4 | um usuário existente | `code` é alterado e salvo via ORM ou API | o valor persistido continua o original | API |
| CA-02.5 | um usuário excluído | um novo usuário é criado | o número excluído não é reaproveitado | API |
| CA-02.6 | qualquer registro de domínio | é criado | aponta para o usuário pela FK `owner` | API por app |
| CA-02.7 | um banco novo | o primeiro usuário é criado com `createsuperuser` | ele recebe `SIGP01` com `is_superuser=True`, e `check_first_user` termina com sucesso. Se o `SIGP01` não for superusuário, o comando sai com erro. | API |

### RF03 — Seções

| ID | Dado | Quando | Então | Verificação |
|---|---|---|---|---|
| CA-03.1 | um usuário recém-criado | acessa qualquer tela privada | vai para o onboarding; endpoints de domínio respondem 403 `onboarding_required` | API + E2E |
| CA-03.2 | a tela de onboarding | é exibida | lista as 11 seções disponíveis (inclusive IA e Estudos) com ícone SVG e não lista Configurações | API + Vitest |
| CA-03.3 | Compras e Lembretes selecionados | o onboarding é concluído | só essas seções (mais Início e Configurações) aparecem na sidebar | E2E |
| CA-03.4 | Senhas inativa | a rota `/senhas` é aberta ou `POST /api/v1/vault/<id>/reveal/` é chamado | a tela leva a Configurações/Seções com mensagem; a API responde 403 `section_inactive` | API + E2E |
| CA-03.5 | Compras com 5 itens e Documentos com 2 arquivos | o usuário desativa as duas e confirma | os 7 registros e os 2 arquivos somem do banco e do disco; ao reativar, as seções estão vazias | API |
| CA-03.6 | um POST ativando uma chave que não existe no catálogo, ou uma seção com `available=False` | é enviado | a API recusa | API |
| CA-03.7 | uma seção com registros | a desativação é enviada sem `confirm_delete` | a API responde 400 e nada é apagado | API |
| CA-03.8 | os usuários A e B com dados em Tarefas | A desativa Tarefas | os dados de B continuam intactos | API |
| CA-03.9 | a tela de desativação | o usuário desliga uma seção com dados | o modal mostra as contagens e só habilita o botão depois de digitar o nome da seção | Vitest + E2E |
| CA-03.10 | uma seção sem registros | é desativada | não há modal de confirmação | Vitest |

### RF04 / RF05 — Layout, perfil e configurações

| ID | Dado | Quando | Então | Verificação |
|---|---|---|---|---|
| CA-04.1 | uma imagem PNG válida de 1 MB | é enviada como foto | é salva regravada (≤ 512 px, sem EXIF) e aparece no avatar | API + E2E |
| CA-04.2 | um arquivo `.png` que na verdade é texto, ou um SVG | é enviado | é recusado | API |
| CA-04.3 | uma foto existente | o usuário remove | o arquivo some do disco e o avatar volta às iniciais em SVG | API + Vitest |
| CA-04.4 | o tema escuro escolhido | a SPA é carregada | o HTML da página inicial vem com `data-theme="dark"` e todas as guias usam o tema | API + E2E |
| CA-04.5 | a largura de 375 px | o layout interno é aberto | a sidebar fica escondida e abre pelo botão de menu; as guias viram seletor | E2E |
| CA-05.1 | uma conta com senha | troca a senha com a senha atual correta | a nova senha funciona e a sessão continua | API |
| CA-05.2 | a tela de perfil | é exibida | o código aparece e nenhum campo permite editá-lo; a API ignora `code` no PATCH | API + Vitest |
| CA-05.3 | uma conta com senha | tenta trocar a senha repetindo a atual | é recusada no campo `new_password` e nada muda | API + Vitest + E2E |

### RF06 — Início

| ID | Dado | Quando | Então | Verificação |
|---|---|---|---|---|
| CA-06.1 | Tarefas ativa com 3 pendentes | abre o Início | o cartão mostra "3 pendentes" e leva à seção | API + Vitest |
| CA-06.2 | nenhuma seção ativa | abre o Início | aparece a ilustração SVG e o convite para ativar seções | Vitest |

### RF07 a RF15 — Seções de domínio (critérios comuns a todas)

| ID | Dado | Quando | Então | Verificação |
|---|---|---|---|---|
| CA-SEC.1 | um usuário A com registros | o usuário B chama GET, PUT, PATCH, DELETE e as ações nos registros do A | recebe 404 e os dados do A não mudam | API (`test_access.py` em cada app) |
| CA-SEC.2 | um payload com campo obrigatório vazio ou valor inválido | é enviado | a API responde 400 com o erro no campo e a tela mostra a mensagem no campo | API + Vitest |
| CA-SEC.3 | um registro criado | é listado | aparece só para o dono, com `created_at` e `updated_at` preenchidos | API |
| CA-SEC.4 | um POST com `owner=<id de outro>` | é enviado | o campo é ignorado e o dono é o usuário logado | API |
| CA-SEC.5 | uma lista com 25 registros | é pedida | vêm 20 por página e a consulta não cresce com o número de itens (`assertNumQueries`) | API |
| CA-SEC.6 | a jornada principal da seção (criar, editar, excluir com confirmação) | é executada no navegador | funciona em 375 e 1280 px sem violações graves do axe | E2E |

### Critérios específicos por seção

| ID | RF | Dado / Quando / Então | Verificação |
|---|---|---|---|
| CA-07.1 | RF07 | Dada uma tarefa pendente, quando ela é marcada concluída, então `completed_at` é preenchido. Desmarcada, o campo é limpo. | API |
| CA-07.2 | RF07 | Dadas tarefas variadas, quando o filtro "pendentes + prioridade alta" é aplicado, então só essas aparecem. | API + Vitest |
| CA-08.1 | RF08 | Dada quantidade 0, quando o item é salvo, então é recusado. | API |
| CA-08.2 | RF08 | Dados 3 itens comprados, quando "limpar comprados" é confirmado, então só eles somem, e só os do próprio usuário. | API |
| CA-09.1 | RF09 | Dado o salário `4.250,50` digitado, quando é salvo, então a API grava e devolve `"4250.50"` e a tela mostra `R$ 4.250,50`. | API + Vitest |
| CA-09.3 | RF09 | Dado um salário já salvo, quando o usuário salva outro valor, então continua existindo um único registro, com o valor novo. | API |
| CA-09.2 | RF09 | Dado um valor ≤ 0, quando é salvo, então é recusado (serializer e `CheckConstraint`). | API |
| CA-10.1 | RF10 | Dado um exame com laudo PDF, quando o dono baixa, então recebe o arquivo com `nosniff`; ao usar "Abrir laudo", a resposta é `inline` com `Content-Security-Policy: sandbox`. Outro usuário recebe 404. | API |
| CA-10.2 | RF10 | Dado um exame sem arquivo ou sem data de coleta, quando é salvo, então é recusado. | API |
| CA-10.3 | RF10 | Dado um resultado com valor não numérico, ou com mínimo maior que o máximo, quando é salvo, então é recusado. | API |
| CA-10.4 | RF10 | Dados valores abaixo, dentro e acima da faixa e um sem faixa, quando a situação é calculada, então é "abaixo", "dentro", "acima" e "sem referência". | API |
| CA-10.5 | RF10 | Dados 4 resultados de "Glicose em jejum" em 2024, 2025 e 2026, quando o histórico é filtrado por 2025–2026, então aparecem só os desses anos, em ordem de data, no gráfico SVG e na tabela. | API + Vitest |
| CA-10.6 | RF10 | Dados dois exames com glicose 92 e 110 mg/dL, quando são comparados, então a tela mostra diferença `+18 mg/dL` e `+19,6%`; um marcador presente só num dos exames aparece com "—". | API + Vitest |
| CA-10.7 | RF10 | Dados os períodos 2025 e 2026, quando são comparados, então cada marcador mostra quantidade, média, mínimo e máximo de cada período. | API |
| CA-10.8 | RF10 | Dado um marcador com valores em `mg/dL` e em `mmol/L`, quando o histórico é aberto, então aparecem duas séries separadas e um aviso, sem conversão. | API + Vitest |
| CA-10.9 | RF10 | Dados marcadores de A e de B, quando A usa o autocompletar, então só vê os próprios; um resultado de A não pode apontar para exame ou marcador de B. | API |
| CA-10.11 | RF10 | Dado o provedor de IA simulado devolvendo 5 resultados de um laudo, quando a pessoa pede a leitura, então a tela mostra as 5 sugestões editáveis e **nada é gravado** até ela confirmar. | API + Vitest |
| CA-10.12 | RF10 | Dada uma resposta simulada com valor não numérico, unidade vazia ou faixa invertida, quando chega, então a linha é marcada para conferência e não pode ser confirmada sem correção. | API + Vitest |
| CA-10.13 | RF10 | Dado um usuário que ainda não deu o consentimento específico da IA, quando pede a leitura, então a API responde 403 `ai_consent_required` e nada é enviado ao provedor. | API |
| CA-10.14 | RF10 | Dado o limite diário atingido, ou erro e tempo esgotado no provedor simulado, quando a leitura é pedida, então a pessoa recebe a mensagem adequada e pode digitar os valores à mão. | API |
| CA-10.15 | RF10 | Dado `HEALTH_AI_ENABLED=False`, quando a tela do exame abre, então o botão de leitura por IA não aparece e o endpoint responde 404. | API + Vitest |
| CA-10.16 | RF10 | Dada uma leitura concluída, quando os logs são lidos, então não contêm nenhum valor do laudo. | API |
| CA-10.10 | RF10 | Dado um usuário que digitou "glicose em jejum" e depois "Glicose em Jejum", quando salva, então os dois resultados ficam no mesmo marcador. | API |
| CA-11.1 | RF11 | Dado um PDF de 11 MB, quando é enviado, então é recusado (aviso na tela antes do envio e 400 na API). | API + Vitest |
| CA-11.2 | RF11 | Dado um documento, quando é excluído, então o arquivo some do disco. | API |
| CA-11.4 | RF11 | Dados arquivos válidos de PDF, JPEG, GIF, DOCX, XLSX, XLS, ODS e CSV, quando são enviados, então são aceitos; um DOCX com macro, um `.docm` e um SVG são recusados. | API |
| CA-11.5 | RF11 | Dada a tela de documentos, quando o filtro de categoria é aberto, então mostra as categorias do RF11 na ordem definida. | API + Vitest |
| CA-11.3 | RF11 | Dada qualquer URL `/media/...`, quando é requisitada, então a resposta não é 200. | API |
| CA-12.1 | RF12 | Dada a URL `javascript:alert(1)`, quando é salva, então é recusada. | API |
| CA-13.1 | RF13 | Dada uma senha salva, quando a coluna `secret_ciphertext` é lida crua, então não contém o valor original e decifra para ele. | API |
| CA-13.2 | RF13 | Dados os endpoints de lista e detalhe do cofre, quando respondem, então não têm campo de senha nem observações em claro. | API |
| CA-13.3 | RF13 | Sem reautenticação recente, quando chega um POST para revelar, então a resposta é 403. Com reautenticação há menos de 5 min, a resposta é 200 com o valor e `Cache-Control: no-store`. | API |
| CA-13.4 | RF13 | Dadas duas chaves (nova e antiga), quando `rotate_vault_keys` roda, então todas as entradas decifram só com a nova e os valores continuam os mesmos. | API |
| CA-13.5 | RF13 | Dado o Django Admin, quando é listado, então não existe `VaultEntry`. | API |
| CA-13.6 | RF13 | Dada uma senha revelada, quando passam 30 s ou o usuário troca de tela, então o valor some da tela e não fica no cache do TanStack Query nem no storage. | Vitest |
| CA-14.1 | RF14 | Dados itens com preço, quando a lista é aberta, então a soma é exibida em BRL. Preço negativo é recusado. | API + Vitest |
| CA-15.1 | RF15 | Dado um lembrete de 1 mês com última vez em 31/01/2027, quando o vencimento é calculado, então é 28/02/2027. | API |
| CA-15.2 | RF15 | Dado um lembrete vencido, quando "Feito hoje" é acionado, então `last_done_on` vira a data de hoje em `America/Sao_Paulo` e o status vira "em dia". | API (data congelada) |
| CA-15.3 | RF15 | Dado um lembrete que vence em 5 dias, quando o Início é aberto, então ele aparece como "próximo". | API |
| CA-15.4 | RF15 | Dado um lembrete único (sem intervalo) com data X, quando é consultado, então `next_due_on` é X e a situação é vencido, próximo ou em dia pela mesma regra; com "Feito hoje", então `done_on` vira a data de hoje em `America/Sao_Paulo`, a data X não muda e o status vira "feito". | API |
| CA-15.5 | RF15 | Dado um lembrete único já feito, quando a data é alterada, então `done_on` fica nulo e ele volta a valer pela data nova; editar só o título mantém "feito". | API |
| CA-15.6 | RF15 | Dado um lembrete único já feito, quando o Início é aberto, então ele não é contado como vencido nem como próximo; marcar "Feito hoje" duas vezes mantém a primeira data. | API |

### RF16, RF19 e RF20 — IA

| ID | Dado / Quando / Então | Verificação |
|---|---|---|
| CA-16.1 | Dado o provedor simulado, quando a pessoa envia uma mensagem, então a resposta chega em partes (streaming), fica salva na conversa e o uso de tokens é registrado sem conteúdo. | API + Vitest |
| CA-16.2 | Dado um usuário sem o aceite da IA, quando abre a seção ou chama a API de chat, então vê o termo e a API responde 403 `ai_consent_required` sem chamar o provedor. | API + E2E |
| CA-16.3 | Dadas conversas de A, quando B lista, abre, renomeia ou exclui uma delas, então recebe 404. | API |
| CA-16.4 | Dado um usuário com senhas no cofre, quando conversa com a IA em qualquer tela, então nenhuma chamada ao provedor (simulado, com a requisição capturada) contém senha ou observação do cofre. | API |
| CA-16.5 | Dado o limite diário atingido, quando a pessoa envia outra mensagem, então a API responde 429 e a tela informa quando o limite volta. | API + Vitest |
| CA-16.6 | Dada uma resposta com `<script>` ou HTML, quando é exibida, então aparece como texto, sem executar nada. | Vitest |
| CA-16.7 | Dada a seção IA com conversas, quando é desativada e confirmada, então conversas e mensagens são apagadas (D-09). | API |
| CA-16.8 | Dado erro ou tempo esgotado no provedor simulado, quando a pessoa envia uma mensagem, então vê a mensagem de erro e pode tentar de novo sem perder a conversa. | API + Vitest |
| CA-16.9 | Dados os usuários A e B com Hermes ativo, quando B pergunta algo que só a memória de A saberia, então a resposta não traz nada de A, e a chamada de B vai só para o perfil de B. | API (Hermes simulado) + Manual na Sprint 9C |
| CA-16.10 | Dado um usuário que exclui a conta ou desativa a seção IA, quando a ação termina, então o perfil dele no Hermes (memória e sessões) foi apagado. | API (Hermes simulado) + Manual |
| CA-16.11 | Dado o assistente na tela de Compras, quando a pessoa pede "adiciona leite", então aparece um cartão de confirmação e o item só existe depois de Confirmar; ao Cancelar, nada muda. | API + E2E |
| CA-16.12 | Dado um pedido de remoção feito pela IA, quando a proposta é criada, então nada é apagado antes da confirmação, e a ação fica registrada em `AIAction` sem o conteúdo do registro. | API |
| CA-16.13 | Dadas as ferramentas da IA, quando a IA tenta ler ou alterar o cofre, ou dados de outro usuário, então recebe só serviço e categoria do próprio cofre, nenhuma alteração do cofre é aceita, e o acesso a outro usuário dá 404. | API |
| CA-16.14 | Dado o catálogo com um modelo do Go liberado para todos (DeepSeek V4.1 Flash) e o compartilhamento do plano Go ligado, quando um usuário comum usa a IA, então só esse modelo é escolhido, por mais modelos que existam no catálogo; o `SIGP01` pode usar qualquer um. | API |
| CA-16.15 | Dado um usuário comum, quando a IA é chamada sem escolha, então a potência vai média; em Configurações → Privacidade ele pode escolher alta, e a API recusa qualquer outro valor. O `SIGP01` não tem seletor e usa a potência do Hermes pessoal. Não há escolha de modelo na tela. | API + Vitest |
| CA-16.18 | Dado um usuário comum com o limite de 5 horas atingido, quando pede outra leitura ou mensagem, então a API responde 429 `ai_five_hour_limit` com o horário em que a janela volta (5 horas após o primeiro uso); atingido o limite semanal, responde 429 `ai_weekly_limit` com a próxima segunda 00:00 UTC; o `SIGP01` não é barrado por esses dois limites. | API |
| CA-16.19 | Dado o compartilhamento do plano Go desligado (`HERMES_SHARED_GO_ENABLED=false`), quando um usuário comum usa a IA, então a API responde 503 `ai_shared_go_disabled`, nada é enviado ao Hermes e nenhum perfil é criado; o `SIGP01` segue usando o Hermes pessoal. | API |
| CA-16.16 | Dado o container `hermes` e o stack em execução, quando ambiente e rede são inspecionados, então não há `DATABASE_URL` nem credencial do ERP no container, o Postgres não tem porta no host, a porta 8642 não responde fora da rede interna e `API_SERVER_CORS_ORIGINS` está vazio. | API + Manual |
| CA-16.17 | Dado um perfil de usuário, quando `GET /v1/toolsets` e `GET /v1/skills` são consultados (Hermes simulado), então só aparecem as ferramentas do SIGP, sem terminal, arquivos, navegador, web, cron nem mensageria, e `agent.max_turns` está no valor baixo definido na Sprint 9C. | API + Manual |
| CA-19.1 | Dada a seção IA ativa e o aceite, quando qualquer tela interna abre, então o botão do assistente aparece no canto inferior direito, com rótulo acessível e alcançável por teclado; sem a seção ou sem aceite, ele não aparece. | Vitest + E2E (axe) |
| CA-19.2 | Dada a tela de Compras aberta, quando a pessoa pergunta ao assistente, então a chamada ao provedor simulado leva a seção e a tela atuais e a ajuda de Compras. | API + Vitest |
| CA-19.3 | Dadas duas guias abertas (Tarefas e Exames), quando a pessoa usa o assistente em cada uma, então cada mini chat usa o contexto da própria guia. | E2E |
| CA-19.4 | Dado um usuário sem consentimento de saúde, quando usa o assistente na tela de Exames, então nenhum dado de exame vai para o provedor. | API |
| CA-20.1 | Dado um usuário que não é o `SIGP01`, quando chama qualquer endpoint de melhorias, então recebe 404, e a área não aparece na tela. | API + Vitest |
| CA-20.2 | Dado o `SIGP01` sem confirmação recente do segundo fator, quando envia um pedido de melhoria ou tenta mesclar, então a API responde 403 e pede o código. | API |
| CA-20.3 | Dado um pedido enviado, quando o GitHub (simulado) informa o andamento, então a tela mostra o estado, o PR, os arquivos alterados e o resultado do CI. | API + Vitest |
| CA-20.4 | Dado um PR com CI vermelho, ou que altera `.github/workflows/`, `.env*` ou `docker-stack.yml`, quando o `SIGP01` tenta mesclar pela interface, então a ação é recusada. | API |
| CA-20.5 | Dado um pedido com texto contendo `$(...)`, aspas e quebras de linha, quando é enviado ao Hermes `sigp-dev`, então o texto chega ao agente como dado, sem ser executado como comando. | API + Manual |
| CA-20.7 | Dado o usuário `sigp-dev` na VPS, quando tenta `sudo`, `docker ps`, ler `/run/secrets` ou o `.env` de produção, então todos falham (checagem registrada na sprint). | Manual |
| CA-20.6 | Dado um PR mesclado pela interface, quando a ação termina, então nada é publicado em produção automaticamente. | API (GitHub simulado) + Manual |

### RF17 — LGPD

| ID | Dado / Quando / Então | Verificação |
|---|---|---|
| CA-17.1 | Dado um cadastro sem aceite, quando é enviado, então é recusado. Com aceite, a versão e a data ficam gravadas. | API |
| CA-17.2 | Dada uma nova versão da política, quando o usuário entra, então a SPA pede novo aceite antes de seguir e a API responde 403 `consent_required` até o aceite. | API + E2E |
| CA-17.3 | Dado um usuário com dados em todas as seções, quando ele exporta, então recebe um ZIP com um JSON por seção e os arquivos, sem nenhum dado de outro usuário. | API |
| CA-17.5 | Dado um cofre com 3 senhas, quando o usuário exporta sem confirmação recente do segundo fator (RF21), então a API responde 403; com reautenticação, o JSON do cofre traz as 3 senhas legíveis, a resposta tem `Cache-Control: no-store` e nenhum arquivo de exportação fica no servidor. | API |
| CA-17.6 | Dada a tela de exportação, quando o usuário pede o arquivo, então vê o aviso de que as senhas sairão legíveis antes de confirmar. | Vitest |
| CA-17.4 | Dada a exclusão confirmada com reautenticação e código, quando concluída, então não sobra nenhum registro nem arquivo do usuário e a sessão é encerrada. | API + E2E |

### RF18 — Guias internas

| ID | Dado / Quando / Então | Verificação |
|---|---|---|
| CA-18.1 | Dado um usuário logado, quando abre três seções em guias e alterna entre elas, então nenhuma pede login e cada uma mostra só os dados dele. | E2E |
| CA-18.2 | Dado um formulário digitado e não salvo na guia A, quando o usuário vai para a guia B e volta, então o texto e a rolagem continuam lá. | E2E |
| CA-18.3 | Dada uma guia com formulário alterado, quando o usuário tenta fechá-la, então aparece uma confirmação. | Vitest + E2E |
| CA-18.4 | Dadas 8 guias abertas, quando o usuário tenta abrir a 9ª, então recebe aviso e nada abre. | Vitest (reducer) |
| CA-18.5 | Dada uma guia com histórico (lista → detalhe), quando o usuário usa "voltar" nela, então volta só nela, sem afetar as outras. | E2E |
| CA-18.6 | Dada a sessão expirada, quando o usuário age numa guia, então vai para o login e, depois de entrar, as guias são restauradas. | E2E |
| CA-18.7 | Dada a mesma lista aberta em duas guias, quando um item é criado numa delas, então a outra mostra o item sem recarregar. | E2E |
| CA-18.8 | Dada a navegação só por teclado, quando o foco está na barra, então as setas mudam de guia, Enter ativa e Alt+W fecha. | Vitest + E2E (axe sem violações) |

### RF21 — Autenticação em dois fatores

| ID | Dado / Quando / Então | Verificação |
|---|---|---|
| CA-21.1 | Dado um usuário sem 2FA, quando ativa o app autenticador com um código válido, então o 2FA fica ativo e ele recebe códigos de recuperação. | API + E2E |
| CA-21.2 | Dado um usuário sem 2FA, quando pede a exportação com o cofre, então a API responde 403 `mfa_required` e a tela leva à ativação; a exportação sem o cofre continua disponível. | API + Vitest |
| CA-21.3 | Dado o 2FA ativo, quando a pessoa informa um código válido (ou um código de recuperação) para exportar, então a exportação com o cofre é liberada por 5 minutos; com código errado, é recusada e conta no limite de tentativas. | API |
| CA-21.4 | Dado o 2FA ativo, quando a pessoa tenta desativá-lo sem informar um código válido, então a ação é recusada. | API |
| CA-21.5 | Dado o 2FA ligado no login, quando a pessoa entra com código SIGP e senha, então o sistema pede o código do app antes de abrir a sessão. | API + E2E |
| CA-21.6 | Dada a tela de Segurança e a API, quando a pessoa procura métodos de 2FA, então não existe opção de SMS nem endpoint de telefone ativo. | API + Vitest |
| CA-21.7 | Dado o `SIGP01` com senha correta, quando faz login sem o código do 2FA, então a sessão não é aberta. | API |
| CA-21.8 | Dado um usuário com passkey cadastrada (autenticador virtual do navegador no teste), quando pede a exportação com o cofre e confirma com a passkey, então a exportação é liberada; com a passkey removida, ela deixa de funcionar. | API + E2E |

### RF22 — Estudos

| ID | Dado / Quando / Então | Verificação |
|---|---|---|
| CA-22.1 | Dado um PDF válido, quando é enviado, então aparece na biblioteca com capa, título e número de páginas; um arquivo que não é PDF, ou um PDF com senha, é recusado com mensagem clara. | API + E2E |
| CA-22.2 | Dado um livro de A, quando B pede o arquivo, os dados, os marcadores ou as traduções, então recebe 404. | API |
| CA-22.3 | Dado o modo leitura ligado, quando a tela é exibida, então somem barra lateral, guias e o botão do assistente, `Esc` sai do modo, e os três temas passam no contraste mínimo de 4,5:1. | Vitest + E2E (axe) |
| CA-22.4 | Dada uma leitura parada na página 57, quando a pessoa abre o livro em outra sessão, então ele abre na página 57. | API + E2E |
| CA-22.5 | Dada a tradução de uma página para inglês, quando a mesma página é pedida de novo no mesmo idioma, então a tradução vem guardada, sem nova chamada ao Hermes simulado. | API |
| CA-22.6 | Dada uma página escaneada (sem texto), quando é aberta, então aparece no modo Página e a opção de tradução explica o que depende do modelo. | Vitest + E2E |
| CA-22.7 | Dada a seção Estudos com livros, quando é desativada e confirmada, então livros, arquivos, marcadores, progresso e traduções são apagados. | API |
| CA-22.8 | Dado um PDF com JavaScript embutido, quando é aberto no modo Página, então nada é executado, e a configuração do pdf.js tem `isEvalSupported: false`. | Vitest + E2E |
| CA-22.9 | Dadas as preferências de leitura (tema Sépia, letra 22 px), quando a pessoa abre outro livro, então as mesmas preferências são aplicadas. | API + Vitest |

### RF23 — Administração pelo `SIGP01`

| ID | Dado / Quando / Então | Verificação |
|---|---|---|
| CA-23.1 | Dado um usuário que não é superusuário, quando abre `ADMIN_URL`, então não entra; o `SIGP01` sem confirmação recente do segundo fator é levado a informar o código. | API |
| CA-23.2 | Dado o registro do admin, quando é percorrido no teste, então só aparecem as models permitidas no §15.6, e nenhuma model de conteúdo pessoal. | API |
| CA-23.3 | Dado o `SIGP01` no admin, quando desativa um usuário, então a ação fica no histórico e o usuário não consegue mais entrar. | API |
| CA-23.4 | Dado o token de métricas, quando o Hermes do autor chama `GET /api/v1/admin/metrics/`, então recebe total de usuários, ativos e novos no mês e o consumo de IA por código de usuário, sem conteúdo; sem token, ou com a sessão de outro usuário, recebe 404. | API |
| CA-23.5 | Dado o `SIGP01`, quando conversa na seção IA, então a chamada vai para o Hermes pessoal do autor (simulado); dado outro usuário, a chamada nunca vai para esse destino, mesmo que o navegador envie um campo pedindo. | API |
| CA-23.6 | Dado o admin, quando o `SIGP01` usa "redefinir 2FA" de um usuário, então o 2FA dele é removido, a ação fica registrada e o usuário é avisado por e-mail. | API |

### RF24 — Finanças

| ID | Dado / Quando / Então | Verificação |
|---|---|---|
| CA-24.1 | Dado um usuário comum (não `SIGP01`), quando lista o catálogo, abre `/financas` ou chama qualquer rota `/api/v1/finances/...`, então a seção não aparece para ele e a API responde 404. | API + Vitest + E2E |
| CA-24.2 | Dado o `SIGP01` com a seção ativa e o espelho preenchido, quando abre `/financas`, então vê as guias Visão geral, Extrato, Cartões e Parcelamentos com os dados do espelho, sem nenhuma chamada ao provedor. | API + Vitest + E2E |
| CA-24.3 | Dada a falta de uma das credenciais (`PLUGGY_CLIENT_ID`, `PLUGGY_CLIENT_SECRET` ou `PLUGGY_ITEM_ID`), quando a seção é aberta ou o sync é pedido, então a API responde 503 `finances_not_configured` e o provedor não é chamado. | API + Vitest |
| CA-24.4 | Dado o provedor simulado com a `apiKey` expirada ou respondendo 401, quando uma leitura é feita, então o servidor autentica de novo, repete a chamada uma vez e a `apiKey` não aparece em resposta, log nem no banco. | API |
| CA-24.5 | Dado o provedor simulado com duas páginas em `/v2/transactions`, quando sincroniza, então todas as páginas são lidas pelo cursor `next` e cada transação é gravada uma só vez (idempotente). | API |
| CA-24.6 | Dado o provedor respondendo HTTP 423, quando sincroniza, então o espelho não é alterado, a tela mostra o limite do provedor e o estado registra a falha sem apagar dados. | API + Vitest |
| CA-24.7 | Dado o provedor falhando no meio da sincronização, quando o erro ocorre, então nada é gravado no espelho e o último estado de sucesso continua. | API |
| CA-24.8 | Dada uma fatura cujo `totalAmount` difere da soma das transações com `billId`, quando é exibida, então o total é o `totalAmount` e o `billId` só agrupa os lançamentos. | API + Vitest |
| CA-24.9 | Dadas transações `PENDING` sem `billId`, quando a Visão geral ou os Cartões abrem, então aparece a fatura aberta estimada com a soma dessas transações ao lado do saldo devedor do cartão, com a explicação de estimativa. | API + Vitest |
| CA-24.10 | Dada uma compra de cartão (`DEBIT` positivo) e um pagamento (`CREDIT` negativo), quando são exibidos, então a compra aparece como saída e o pagamento como entrada, mantendo valor e tipo originais no banco. | API + Vitest |
| CA-24.11 | Dado um cartão com 4 finais, quando o filtro por final é aplicado, então só aparecem os lançamentos daquele final; um cartão sem transações aparece marcado como inativo. | API + Vitest |
| CA-24.12 | Dadas parcelas de várias compras, quando a guia Parcelamentos abre, então cada compra aparece agrupada e rotulada como agrupamento provável, com parcela paga/total, restantes e próximas datas; parcelas futuras `PENDING` aparecem como previstas. | API + Vitest |
| CA-24.13 | Dadas transações e faturas no espelho, quando a resposta da API, o banco e os logs são inspecionados, então não há CPF, nome do titular, número completo de conta ou cartão, dados de pagador/recebedor, e os logs não têm valores nem segredo. | API |
| CA-24.14 | Dado o `SIGP01`, quando aciona Atualizar duas vezes em menos de 5 minutos, então a segunda resposta é 429 com o tempo restante; o comando `manage.py sync_finances` sincroniza o dono e sai com código diferente de zero em erro. | API |
| CA-24.15 | Dada a seção Finanças com dados, quando o `SIGP01` a desativa e confirma, então contas, faturas, transações, investimentos, empréstimos e estado de sync são apagados (D-09), e os dados dos demais usuários não mudam. | API |
| CA-24.16 | Dado o Django Admin, quando as models de Finanças são procuradas, então nenhuma está registrada (RF23.3). | API |
| CA-24.17 | Dado o provedor com duas páginas em `/investments`, quando sincroniza, então todas as páginas são lidas por `page`/`totalPages`, cada posição é gravada uma vez (idempotente) e uma posição que sumiu do provedor continua no espelho. | API |
| CA-24.18 | Dada uma posição ativa com `amountOriginal` 2000, `amount` 2102,80, `taxes` 23,13 e `balance` 2079,67, quando a API responde, então o líquido é 2079,67, o bruto 2102,80, o rendimento bruto 102,80 (5,14%) e o líquido 79,67 (3,98%); uma posição `TOTAL_WITHDRAWAL` não entra nos totais e aparece com o rótulo de resgatada. | API + Vitest |
| CA-24.19 | Dado o espelho com posições de tipos e indexadores diferentes, quando a Visão geral abre, então a alocação por tipo e por indexador soma o valor líquido das posições ativas e os próximos vencimentos listam só posições ativas com vencimento à frente. | API + Vitest + E2E |
| CA-24.20 | Dado o provedor com dois contratos em `/loans`, quando sincroniza, então os contratos entram no espelho com saldo devedor, parcelas e taxa; contrato sem saldo devedor informado aparece como "sem saldo devedor informado"; `contractNumber` e `ipocCode` não são gravados nem devolvidos. | API + Vitest |
| CA-24.21 | Dado o espelho com contas, cartões, investimentos e empréstimos, quando a Visão geral abre, então o patrimônio líquido é a soma dos saldos das contas + líquido dos investimentos − saldo devedor dos cartões − saldo devedor dos empréstimos, com a explicação de estimativa. | API + Vitest |
| CA-24.22 | Dadas as guias Investimentos e Empréstimos, quando abertas, então as posições e contratos aparecem com rótulos em português, valores em R$ e datas dd/mm/aaaa; a guia vazia mostra estado vazio; nenhuma tela chama o provedor. | API + Vitest + E2E |
| CA-24.23 | Dada a resposta da API, o banco e os logs de investimentos e empréstimos, quando inspecionados, então não há CPF, nome do titular, `contractNumber`, `ipocCode`, `owner`, `code`, `isin` nem número de contrato; os logs só têm contagens. | API |
| CA-24.24 | Dada a seção Finanças com investimentos e empréstimos, quando o `SIGP01` a desativa e confirma, então essas tabelas também são apagadas (D-09), e o impacto mostra as contagens. | API |

### RNF

| ID | Dado / Quando / Então | Verificação |
|---|---|---|
| CA-RNF.1 | Com as configurações de produção, `manage.py check --deploy` não gera avisos. | CI |
| CA-RNF.2 | As respostas trazem CSP (sem `unsafe-inline`), `nosniff`, `Referrer-Policy` e `X-Frame-Options: DENY`. | API |
| CA-RNF.3 | `/health/` retorna 200 sem consultar dados de usuário. | API |
| CA-RNF.4 | Datas aparecem como `dd/mm/aaaa` e valores como `R$ 1.234,56`. | Vitest |
| CA-RNF.5 | Auditoria axe sem violações graves em todas as telas das jornadas E2E. | E2E |
| CA-RNF.6 | Restore completo em ambiente limpo: login funciona, uma senha do cofre decifra e um documento baixa. | Manual (runbook) |
| CA-RNF.7 | Não há `.png`, `.jpg`, `.gif` ou `.webp` em `frontend/src`, nem import de fonte de ícone; todos os ícones são SVG com `viewBox`. | CI (`check_svg_only.py`) |
| CA-RNF.8 | Os tipos gerados do OpenAPI estão iguais aos versionados. | CI |
| CA-RNF.9 | Todos os endpoints sem `AllowAny` explícito respondem 401 sem sessão. | API (lista de rotas) |
| CA-RNF.10 | O JavaScript inicial da SPA fica dentro do orçamento da M7. | CI (relatório do build) |

## 18. Sprints de desenvolvimento

### 18.1 Regras para todas as sprints

**Definition of Done (vale para toda sprint):**

- [ ] Ambiente verificado conforme a seção 0, com o resultado registrado.
- [ ] Testes da sprint escritos e passando: API (`python manage.py test`, inclusive os testes de acesso cruzado de todo endpoint novo com ID), Vitest dos componentes e da lógica nova e E2E (Playwright + axe) da jornada da sprint.
- [ ] Pipeline de qualidade da seção 8.1 verde.
- [ ] Tipos do OpenAPI regenerados e versionados se a API mudou.
- [ ] Toda interface nova usa só tokens da seção 12.2 e ícones/ilustrações SVG (RNF13).
- [ ] `README.md` atualizado (como rodar, variáveis novas, comandos novos).
- [ ] `.env.example` atualizado se surgiu variável nova (só placeholder).
- [ ] Revisão com `lf-code-review`. Revisão com `lf-security-review` em sprints que mexem em autenticação, arquivos, cofre, exclusão de dados, LGPD ou deploy. Revisão com `lf-design` em sprints com interface nova.
- [ ] Bloco "Decisões da execução" registrado abaixo da sprint, com ambiguidades resolvidas e dependências adicionadas.
- [ ] Critérios de aceite da sprint marcados só com evidência desta execução.

**Ordem e dependências:** 0 → 1 → 2 → 3 → 4 → 4B → 5 → 5B → 5C → (6, 7, 8 em qualquer ordem) → 9 → 9B → 9C → 9D → 10 → 10B → 11 → 11B → 11C → 11D → 11E → 11F → 12 → 13.

**Deploy só no fim (decisão do autor, 2026-12-16):** nada vai para produção antes de as Sprints 0 a 12 estarem concluídas e validadas (todos os critérios de aceite com evidência, pipeline verde, E2E completo e validação manual do autor no ambiente local). A Sprint 13 só começa depois disso.

### 18.2 Cobertura dos requisitos por sprint

| RF/RNF | Sprints |
|---|---|
| RF01 | 2 (local), 3 (Google, definir senha, vínculo) |
| RF02 | 0 (sequence, model, `check_first_user`), 2 (cadastro) |
| RF03 | 4 |
| RF04 | 1 (layout e tema base), 4 (sidebar dinâmica), 5 (foto e tema persistido) |
| RF05 | 4, 5, 11 |
| RF06 | 4 (estrutura), 6–10 e 9B (cartões de cada seção) |
| RF07 | 6 |
| RF08 | 6 |
| RF09 | 8 |
| RF10 | 9B (exames, histórico), 9C (leitura por IA) |
| RF11 | 9 |
| RF12 | 7 |
| RF13 | 10 |
| RF14 | 7 |
| RF15 | 8 |
| RF16 | 4 (catálogo), 11B (chat e histórico) |
| RF19 | 11C |
| RF20 | 11D |
| RF21 | 10B |
| RF22 | 9D (biblioteca e leitor), 11E (tradução) |
| RF23 | 11F |
| RF24 | 5B (contas, cartões, extrato, faturas, parcelamentos), 5C (investimentos, empréstimos e patrimônio) |
| RF17 | 2 (aceite), 3 (aceite no Google), 11 (exportação e exclusão) |
| RF18 | 4B; cada sprint de seção (6–10) confere suas telas dentro das guias |
| RNF01–RNF14 | 0, 1, 12, 13 (mais o DoD de cada sprint) |
| RNF15 | 5B, 5C |

---

### Sprint 0 — Fundação do projeto

**Objetivo:** backend Django e frontend React rodando no Docker com PostgreSQL, `User` com o código SIGP e CI completo.
**Requisitos:** RF02 (model, sequence, superusuário), RNF04, RNF06, RNF11, RNF14.
**Bloqueios:** nenhum (D-25 e D-26 decididas). Validar a compatibilidade do `drf-spectacular` com o Django 6.1.

- [x] Executar a preparação do ambiente (seção 0) e registrar ferramentas, versões e instalações feitas — autorizada pelo autor em 2026-12-22; Docker CE 29.10.2 + Compose v5.8.1 (buildx 0.39.1, containerd 2.4.3) instalados do repositório oficial do Docker para `resolute` (`docker --version` e `docker compose version`), `leandro` no grupo `docker`, `/etc/docker/daemon.json` com `json-file` (10 MB × 3) e `live-restore`; todo o resto já estava verificado e registrado abaixo.
- [x] `git init`, `.gitignore` (Python, Django, Node, `.env`, `.venv`, `node_modules/`, `frontend/dist/`, `media/`, `staticfiles/`, `.coverage`, caches) e `.dockerignore` — repositório já existia; arquivos de ignore criados.
- [x] `.venv` com Python 3.15, `requirements.txt` (seção 8) e `requirements-dev.txt` (seção 8.1) com versões fixas — Python 3.15.3; `pip check` sem conflitos.
- [x] Confirmar a instalação de todas as dependências Python na imagem `python:3.15-slim` (wheels `cp315`) e registrar o resultado — confirmado no CI (run 51060268088, job "Build da imagem"): `pip install -r requirements.txt` na imagem `python:3.15-slim` instalou wheels `cp315` e o passo "Dependências importam na imagem python:3.15-slim" passou.
- [x] `django-admin startproject core .` e um único `settings.py` lendo `.env` e `*_FILE`
- [x] `LANGUAGE_CODE="pt-br"`, `TIME_ZONE="America/Sao_Paulo"`, `USE_TZ=True`
- [x] DRF configurado: `SessionAuthentication`, `IsAuthenticated` por padrão, paginação de 20, formato único de erro (§11.2); `drf-spectacular` gerando `schema.yml`
- [x] App `base` com `BaseModel`, `OwnedModel`, `OwnedQuerySet.for_user()`, `OwnedViewSet`, comandos `wait_for_db` e `check_first_user`, `/health/` e a view `spa_shell`
- [x] App `accounts` com `User` (`username=None`, `code`, `user_uuid`, `email`, `full_name`, `theme`, campos de LGPD e onboarding) e `AUTH_USER_MODEL` definido **antes** da primeira migration
- [x] Migration com `RunSQL` criando `accounts_user_code_seq` e `accounts.services.create_user_with_code()` usando `nextval`
- [x] `UserManager.create_user`/`create_superuser` passando pelo service de código; no banco local, `createsuperuser` com a conta do autor como primeira criação (D-07) — `SIGP01` criado no banco local sem senha; o autor a define com `manage.py changepassword SIGP01`.
- [x] `frontend/` com Vite 8 + React 19 + TypeScript 6.0.3 (`strict`) + Tailwind 4 + React Router + TanStack Query + `vite-plugin-svgr`; proxy de dev para o Django; ESLint, Prettier, Vitest e Playwright configurados
- [x] `src/lib/api`: cliente HTTP único com CSRF e tratamento de 401, tipado por `openapi-typescript`
- [x] `Dockerfile` multi-stage (`node:26-slim` → `python:3.15-slim`), `entrypoint.sh` (wait_for_db + migrate com advisory lock + collectstatic) e `docker-compose.yml` (app + db + frontend) — no CI (run 51060268088): `docker build` OK; `docker compose up -d --build` subiu app + db + frontend e a E2E passou contra a stack do Compose. **Local (VPS) verificado em 2026-12-22:** Docker 29.10.2 + Compose v5.8.1, `docker compose up -d --build` subiu app + db (healthy) + frontend, `/health/` 200 em 127.0.0.1:5173 (Vite) e 127.0.0.1:8000 (Django), E2E Playwright 9/9, portas publicadas só em 127.0.0.1 (8000, 5173, 5433); o `entrypoint.sh` também já rodou no host com gunicorn em `127.0.0.1` e `DEBUG=False`.
- [x] `pyproject.toml`, `.pre-commit-config.yaml` e `pre-commit install`
- [x] `.github/workflows/ci.yml` com o pipeline completo da seção 8.1 (PostgreSQL 18 de serviço) — executado no GitHub no run 51060268088 (2026-12-22, commit 170ac91): 7 jobs verdes (backend, frontend, Drift do contrato, Interface só em SVG, E2E Playwright + axe contra a stack do Compose, gitleaks, Build da imagem). https://github.com/LeandroFernandess/SIGP_V3/actions/runs/51060268088
- [x] `scripts/check_svg_only.py` (RNF13)
- [x] `.env.example` completo (seção 14.5) e `.env` local
- [x] README: pré-requisitos, preparação do ambiente, modos A e B, ordem de criação do superusuário `SIGP01`, testes e ferramentas de qualidade
- [x] **Testes:** timestamps do `BaseModel`; `for_user` filtra por dono; códigos `SIGP01`/`SIGP02`/`SIGP100` (CA-02.1, CA-02.2); concorrência (CA-02.3); imutabilidade (CA-02.4); sem reaproveitamento (CA-02.5); primeiro superusuário (CA-02.7); `/health/` (CA-RNF.3); rotas sem `AllowAny` respondem 401 (CA-RNF.9); tipos do OpenAPI sem diferença (CA-RNF.8); Vitest de fumaça do app; E2E de fumaça (a SPA abre e mostra `/entrar`) — 64 testes no Django, 19 no Vitest e 9 no Playwright, rodados localmente.

**Entrega:** `docker compose up` sobe app, banco e frontend. O pipeline de qualidade passa no CI. **Verificada no CI** (run 51060268088, 2026-12-22, 7 jobs verdes; `docker compose up` + E2E OK) **e localmente na VPS em 2026-12-22** (Docker 29.10.2 + Compose v5.8.1; `docker compose up -d --build` com db healthy, `/health/` 200 e E2E 9/9; portas só em 127.0.0.1).

**Decisões da execução (Sprint 0):** executada em 2026-12-22 numa VPS Linux (Ubuntu 26.04, x86_64, 2 vCPU, 7,7 GB).

*Ambiente (seção 0)*

| Ferramenta | Encontrado | Ação |
|---|---|---|
| Python | 3.14.9 no sistema | `uv` 0.14.0 instalado em `~/.local/bin`; CPython 3.15.3 pelo `uv` (em `~/.local/share/uv`); `.venv` criada com ele. O Python do sistema não foi alterado. |
| Node.js / npm | 26.12.1 / 11.20.0 | Mantidos. **Desvio:** o PRD pede npm 12; o npm global não foi trocado. O CI usa npm 12.2.3, e o `package-lock.json` foi testado com `npx npm@12.2.3 ci`. |
| Git / GitHub CLI | 2.53.0 / 2.108.0 | Nenhuma. Sem push nem PR. |
| PostgreSQL | 18.7 do sistema, em `127.0.0.1:5432` | Usado o banco `sigp` (role `sigp` com `CREATEDB`, já existentes); os testes criam `test_sigp`. O banco `ai_usage` não foi tocado. |
| Docker + Compose | 29.10.2 / v5.8.1 (repositório oficial, suite `resolute`) | Instalados em 2026-12-22 com autorização do autor: `docker-ce`/`docker-ce-cli` 29.10.2, `containerd.io` 2.4.3, `docker-buildx-plugin` 0.39.1, `docker-compose-plugin` 5.8.1; `usermod -aG docker leandro`; `daemon.json` com rotação de log e `live-restore`; `systemctl enable --now docker`. |
| Chromium (Playwright 1.66.0) | — | `playwright install chromium`, em `~/.cache`, sem `--with-deps`. |
| pre-commit | 4.7.0 na `.venv` | `pre-commit install` e `run --all-files` sem falhas; gitleaks v8.30.1. |

*Adaptações ao host*

- Os caminhos `/Users/leandro` e as convenções de Homebrew não se aplicam; a raiz é `/home/leandro/Projetos/SIGP_HOMOLOG`.
- Todos os servidores de desenvolvimento escutam só em `127.0.0.1` (Django 8000, Vite 5173). O host também roda serviços de produção (443, 8787, 8642, 5432), que não foram alterados.
- O `db` do Compose publica `127.0.0.1:5433:5432`, porque a 5432 é do PostgreSQL do sistema.

*Ambiguidades resolvidas*

- **401 sem sessão:** a `SessionAuthentication` do DRF responde 403; `base.authentication` a estende para responder 401 (CA-RNF.9).
- **Código imutável:** além do `save()`, um trigger no PostgreSQL cobre `QuerySet.update` e SQL direto, e uma `CheckConstraint` impede usuário sem código válido. Os dados são validados antes do `nextval`, para um erro não consumir um número.
- **`User`:** `first_name` e `last_name` removidos junto com `username` (há `full_name`); o validador de senha parecida com os dados passou a olhar `code`, `full_name` e `email`.
- **`createsuperuser`:** comando próprio em `accounts`, que pede e-mail e nome, nunca o código.
- **`SectionEnabled`:** nega sempre até a Sprint 4 criar as preferências de seção. **`RecentReauth`** fica para a Sprint 10.
- **Esquema OpenAPI:** ainda sem caminhos (não há endpoint de negócio). O envelope de erro entra como componente `ApiError`. `/api/v1/schema/` só existe com `DEBUG=True` e exige sessão. O `drf-spectacular` 0.30.0 gera o esquema no Django 6.1.4 com `--validate --fail-on-warn` sem avisos.
- **Admin:** instalado em `ADMIN_URL`, com `Group` removido; nenhuma model registrada até a Sprint 11F.
- **`spa_shell`:** `data-theme` e CSP ficam para a Sprint 1, como ela descreve. Fora `/entrar`, toda rota da SPA redireciona para `/entrar` até a Sprint 2.
- **Comando novo `migrate_with_lock`:** o `entrypoint.sh` precisa do `pg_advisory_lock` na mesma conexão do `migrate`.
- **Variáveis novas:** `POSTGRES_HOST` e `POSTGRES_PORT` (montam a `DATABASE_URL` a partir do secret) e `SECURE_HSTS_INCLUDE_SUBDOMAINS` e `SECURE_HSTS_PRELOAD`. As duas últimas ligam por padrão com `DEBUG=False`, para o `check --deploy` sair sem avisos; **confirmar antes da Sprint 13**, porque `includeSubDomains` vale para todos os subdomínios.
- **E2E no CI:** roda contra a stack do Compose (seção 8.1). Localmente o Playwright sobe Django e Vite.

*Dependências além das seções 8 e 8.1, ou diferentes delas*

- `djangorestframework-stubs` 3.18.2 (tipos do DRF no `mypy`).
- Frontend de apoio: `@eslint/js` 10.0.1, `eslint-plugin-react-hooks` 7.1.1, `eslint-plugin-tsdoc` 0.5.4, `globals` 17.15.1, `@testing-library/dom` 10.4.2, `@vitest/coverage-v8` 5.1.2, `@types/*` e `playwright-core` 1.66.0 (evita duas versões do Playwright).
- `overrides` no `package.json`: o `openapi-typescript` 7.13.0 declara `typescript ^5`; funciona com o 6.0.3.
- Ficam para a sprint que as usa: `pillow-heif` (5), `lucide-react` (1), `pdfjs-dist` (9D), extras do `django-allauth` (3), cliente do Hermes (9C).

*Riscos e pendências*

- **Pillow 13.0.0, CVE-2026-137940** (GHSA-rr9w-vmjp-9cg9): falha em `ImageMath`, que o SIGP não usa, sem versão corrigida nesta data. O `pip-audit` ignora **só esse ID**; rever na Sprint 5.
- `npm audit` acusa 4 achados moderados em dependências de desenvolvimento (`minimatch` dentro do `eslint-plugin-tsdoc`); `npm audit --omit=dev` dá zero.
- O admin fica sem limite de tentativas e sem 2FA até as Sprints 10B e 11F. Não expor antes disso.
- No modo A, o container `app` roda como root e pode criar `staticfiles/` do root no host.
- Pendências: nenhuma da sprint. Push, build da imagem no CI, primeira execução do pipeline e `docker compose up` local concluídos em 2026-12-22 (run 51060268088, 7/7 jobs verdes; local: Docker 29.10.2 + Compose v5.8.1, stack healthy, E2E 9/9, portas só em 127.0.0.1).
- Revisão da sprint (`lf-code-review` e `lf-security-review`, pelo próprio agente, sem revisor independente): corrigidos o validador de senha, a resposta 200 não JSON no cliente e a ordem do `npm ci` no job de E2E. `lf-design` fica para a Sprint 1 (a tela `/entrar` é provisória).

---

### Sprint 1 — Design system, SVG e layout base

**Objetivo:** design system em React + Tailwind, conjunto de SVGs, layout com sidebar e tema claro e escuro.
**Requisitos:** RF04 (layout e tema base), RNF01, RNF07 (CSP em modo report-only), RNF09, RNF13.
**Bloqueios:** nenhum (D-27 decidida: Lucide).

- [x] `frontend/src/styles/tokens.css` com `@theme` e os blocos `light`/`dark` exatamente como na seção 12.2, mais os tokens herdados do EngendrarSystem — `contrast.test.ts` compara os 14 tokens de cada tema com as tabelas da §12.2; `no-literal-color.test.ts` e o ESLint barram cor literal no resto de `src/`.
- [x] Teste que calcula o contraste dos pares da seção 12.2 a partir do `tokens.css` e falha se algum ficar abaixo do mínimo — `contrast.test.ts`; conferido por mutação (um `--color-muted` mais claro derruba 4 testes).
- [x] `lucide-react` instalado e componente `Icon` com teste (tamanho, `currentColor`, `aria-hidden` e nome acessível); mapa seção → ícone no frontend; logo e ilustrações de estado vazio em SVG próprio, otimizados com SVGO — `lucide-react` 1.93.0; `icon.test.tsx` e `illustrations.test.tsx`; `app/sectionIcons.ts`; 14 ilustrações e o logo em `src/illustrations/svg/`, com SVGO no build (`svgr.config.ts`). Nenhum ícone próprio foi necessário: o Lucide cobre todos.
- [x] Componentes da seção 12.3 com estados, TSDoc e testes Vitest — os 20 em `src/components/`, testados em `forms`, `display`, `overlays` e `navigation.test.tsx`.
- [x] `AppShell`: sidebar (gaveta no mobile), topbar, área de conteúdo preparada para a barra de guias, toasts — `app-shell.test.tsx` e `e2e/layout.spec.ts` em 375, 768 e 1280 px.
- [x] Rotas públicas e privadas com guarda de sessão (401 → `/entrar?next=`) — `app.test.tsx` (inclui o 401 da API), `redirects.test.ts` e E2E de `/tarefas` → `/entrar?next=%2Ftarefas`.
- [x] `spa_shell` entregando `data-theme` e `SECURE_CSP_REPORT_ONLY`; troca de tema aplicada na hora — `base/tests/test_views.py` (`SpaThemeTests`, `SecurityHeaderTests`) e `e2e/spa-shell.spec.ts`, sem nenhum evento `securitypolicyviolation` com o build real.
- [x] Telas de erro (404 e falha geral) com ilustração SVG — 404 no E2E com axe nos dois temas; falha geral em `app-shell.test.tsx`.
- [x] `design_system/design-system.html` mostrando tokens, ícones e componentes nos dois temas, e teste que compara os hex com o `tokens.css` — gerado por `npm run design:build`; `design-system.test.ts` compara os hex e `design:check` acusa arquivo desatualizado.
- [x] Curadoria visual (Awwwards e Mobbin) com `lf-design`, sem mudar os tokens aprovados, com registro das referências — referências registradas abaixo; tokens aprovados sem mudança.
- [x] **Testes:** componentes (Vitest); contraste; `data-theme` reflete o usuário (CA-04.4); sidebar como gaveta em 375 px (CA-04.5); `check_svg_only` verde (CA-RNF.7); cabeçalho CSP report-only presente; E2E do layout em 375, 768 e 1280 px com axe — 73 testes no Django (cobertura 95%), 242 no Vitest (97,88% das instruções e 91,58% dos ramos em `src/lib` e `src/features`) e 36 no Playwright + axe (12 por largura), no host e contra a stack do Compose.
- [x] README: organização de tokens, componentes e SVGs — seções "Design system" (tokens, componentes, SVGs e tema) e "Ver o layout interno".

**Entrega:** layout navegável com dados fictícios nos dois temas, todo em SVG. **Verificada localmente em 2026-12-22** (host e stack do Compose) **e no CI** (run 51074247969, 2026-12-22, 7 jobs verdes: https://github.com/LeandroFernandess/SIGP_V3/actions/runs/51074247969). Validação visual feita pelo autor em 2026-12-22 pelo túnel local (`http://localhost:5173`); os ajustes visuais anotados por ele entram nas próximas sprints.

**Decisões da execução (Sprint 1):** executada em 2026-12-22 na mesma VPS Linux da Sprint 0.

*Ambiente (seção 0)*

| Ferramenta | Encontrado | Ação |
|---|---|---|
| Python | 3.15.3 na `.venv` | `pip check` sem conflitos. Nenhuma dependência Python nova. |
| Node.js / npm | 26.12.1 / 11.20.0 | Mantidos (mesmo desvio da Sprint 0). O `package-lock.json` novo passou em `npx npm@12.2.3 ci`, a versão do CI. |
| PostgreSQL | 18 do sistema, em `127.0.0.1:5432` | Usado nos testes (`test_sigp`) e no E2E do host. Nenhum usuário criado no banco local, para não consumir códigos SIGP. |
| Docker + Compose | 29.10.2 / v5.8.1 | Usados com `sg docker` (a sessão não tinha recarregado o grupo). Stack subida com portas só em `127.0.0.1` e derrubada ao fim. |
| Chromium (Playwright 1.66.0) | instalado | Nenhuma. |
| pre-commit / gitleaks | 4.7.0 / v8.30.1 | `run --all-files` sem falhas; `gitleaks git` no histórico, sem achados. |

*Verificações*

- Backend: `ruff check`, `ruff format --check`, `mypy`, `check`, `makemigrations --check`, testes com cobertura, `check --deploy` com `DEBUG=False`, `pip-audit` (só o CVE já ignorado) e drift do contrato (a API não mudou).
- Frontend: ESLint, `prettier --check`, `tsc`, Vitest, build (JavaScript inicial de 103,88 kB comprimido; meta M7 de 200 kB), `api:check`, `design:check` e `npm audit --omit=dev` (zero).
- `check_svg_only`, E2E no host e no Compose (36/36) e build da imagem de produção com o teste de importação.

*Ambiguidades resolvidas*

- **Guarda sem API de sessão:** `/api/v1/auth/session/` é da Sprint 2. Até lá a sessão é sempre anônima em produção. Em desenvolvimento, o botão "Explorar o layout com dados fictícios" de `/entrar` abre uma sessão fictícia (`sessionStorage`); o build de produção não tem o botão (conferido no E2E). A guarda é só de interface: quem protege dados é a API.
- **`?next=`:** não é acrescentado para `/`, o destino padrão (o E2E de fumaça continua válido). `safeNextPath` só aceita caminho da própria origem.
- **Rotas:** endereço desconhecido agora mostra o 404 (antes, tudo ia a `/entrar`). As telas públicas da §9.5 ainda não construídas mostram "Disponível em breve".
- **Tema (CA-04.4):** sem API nova. A `spa_shell` usa `User.theme` para quem tem sessão e o cookie `sigp_theme` para os demais, só com os valores `light` e `dark`. A SPA grava o cookie ao trocar. O `User.theme` vence o cookie, para não quebrar a persistência entre dispositivos.
- **CSP:** `SECURE_CSP_REPORT_ONLY` pelo middleware nativo, com as diretivas da §15.7, em todas as respostas. Sem `report-uri`/`report-to`, que o PRD não pede.
- **Movimento:** o EngendrarSystem usa 350 ms na entrada do hover, e a §12.3 limita a 250 ms; vale 250 ms (`--duration-hover`). Durações de cenas, rotas e visualizador 3D ficaram de fora. `--duration-modal-out` está declarado, mas o modal ainda fecha sem animação.
- **Anel de foco:** `--color-primary`, como na §12.2 (o EngendrarSystem usa a cor do texto).
- **Véu de modal e gaveta:** `--color-scrim`, o Preto espresso com transparência, mesmo tratamento das sombras.
- **Contraste do alerta:** o axe achou `--color-warning` sobre `--color-surface-soft` em 4,49:1 (linha de tabela em hover). Os tokens aprovados não mudaram: os selos de estado ganharam fundo `--color-bg` (5,50:1).
- **Ícones:** o `Icon` recebe o nome de um registro (`src/icons/registry.ts`), e o ESLint barra `lucide-react` fora de `src/icons/`.
- **`ConfirmModal`:** o texto a digitar é opcional, para servir também às exclusões simples (§11.2).
- **`TabBar`:** só desenha e avisa; o `AppShell` reserva o espaço dela. As guias funcionam na Sprint 4B. Da CA-04.5, o E2E cobre a gaveta; "as guias viram seletor" está testado só no componente.
- **`Toast`:** erros ficam até serem fechados; os demais somem em 6 s, com pausa em hover ou foco.
- **`design-system.html`:** gerado a partir dos componentes e do CSS compilado, em vez de escrito à mão.
- **`check_svg_only`:** falso positivo corrigido (`sectionIcons` casava com o pacote `ionicons`).
- **CI:** o job de E2E faz o build da SPA antes do `docker compose up`, e o job de frontend roda `design:check`.

*Curadoria visual (`lf-design`)*

Capturas de páginas públicas, sem login, feitas em 2026-12-22. São padrões de galeria, não pesquisa com usuários. Nenhum token mudou.

| Referência | Observado | Aplicado |
|---|---|---|
| [Mobbin, Web Side Navigation](https://mobbin.com/explore/web/ui-elements/side-navigation) (Productboard, Square, Linear, ClickUp) | Item atual preenchido; navegação recolhível; fundo diferente do conteúdo. | Item ativo com fundo `surface`, barra `primary` e peso; sidebar recolhível; rodapé fixo. |
| [Mobbin, Web Empty State](https://mobbin.com/explore/web/screens/empty-state) (Jasper, Lemni, Chronicle) | Conteúdo centralizado, título curto, uma linha de apoio e a ação. | `EmptyState`. |
| [Awwwards, painel do LinkMatch](https://www.awwwards.com/inspiration/dashboard-linkmatch) | Sidebar em grupos com botão de recolher; troca de tema na barra do topo. | Botão de tema na topbar; recolher no topo da sidebar. |
| [Awwwards, painel do katana.run](https://www.awwwards.com/inspiration/dashboard-katana-run-1) | A imagem mostra um formulário de entrada. | Nada. |

*Dependências (versões fixas)*

- `lucide-react` 1.93.0 (ISC), prevista na §8.
- De desenvolvimento, para o SVGO: `@svgr/plugin-svgo` 8.1.0 (traz o `svgo` 3.3.5), `@svgr/plugin-jsx` e `@svgr/core` 8.1.0.

*Revisão da sprint*

`lf-code-review`, `lf-security-review` e `lf-design`, pelo próprio agente, **sem revisor independente**. A fonte do Framework LF (`LF_ENGINEERING.md`, `conhecimento/`) não está nesta máquina, e o projeto não tem `.ai/`. Corrigido (os seis primeiros itens com teste falhando antes; os dois últimos, achados nas capturas e na leitura do código):

- `Modal`: clicar ao lado da caixa não fechava (768 e 1280 px).
- `safeNextPath` lançava exceção com `next=//[`.
- A gaveta reabria ao voltar e avançar no histórico.
- `ConfirmModal` podia ser fechado durante a ação.
- `TabBar` perdia o foco no Delete; o rótulo do `Switch` não era clicável.
- Todas as telas tinham o mesmo título de documento (WCAG 2.4.2).
- No celular, "Configurações" ficava cortada na gaveta.
- Telas internas liam o usuário fictício em vez do usuário da sessão.

Na revisão de segurança não houve achado explorável: o cookie de tema não é repassado ao HTML, o `next` não sai da origem e a sessão fictícia não existe no build de produção.

*Revisão independente (pós-implementação, 2026-12-23)*

Subagente somente leitura sobre `git diff c41c782..0808a88`, no mesmo escopo do `lf-code-review` e do `lf-security-review`, em cópia extraída do commit para `/tmp`. Rodou 73 testes Django, 242 Vitest, linters e typecheckers limpos, E2E + axe 36/36 em portas alternativas e probes de `safeNextPath` (30+ payloads), do `data-theme` (cookie e HTML maliciosos caem em `light`) e do build de produção (sem botão de demonstração nem sessão fictícia). Nenhum achado explorável novo. Achados novos e destino:

- **Contraste de borda no tema escuro (médio):** `--color-border-strong` `#69625C` sobre `--color-surface` `#1F1B1A` dava 2,85:1 (WCAG 1.4.11 exige 3:1); o teste de contraste excluía esse par com o comentário de que campos usam `bg`, mas `ConfirmModal` (dentro de `Modal`) e `Switch` (dentro de `Card`) colocam controle sobre `surface`. Corrigido: no tema escuro o token passou a `#877D74` (20 Cinza taupe, da paleta: 4,24:1 sobre `surface`, 4,54:1 sobre `surface-soft`, 4,78:1 sobre `bg`), §12.2 atualizada, `contrast.test.ts` agora cobre `border-strong` sobre `surface` e `surface-soft` nos dois temas e o `design-system.html` foi regerado.
- **`check_svg_only` e Google Fonts (baixo):** URL de fonte de ícone do Google (`Material+Icons`/`Material+Symbols`) não era barrada; regex `_GOOGLE_ICON_FONT` acrescentada, com teste que aceita fonte de texto (Inter).
- **Cores literais em CSS (baixo):** a checagem não pegava atalhos (`border: 1px solid ...`) nem maiúsculas (`WHITE`, `RGB(`) e o README dizia que o ESLint pegava CSS (ele só varre TS/TSX). `literalColors.ts` ampliado (case-insensitive, propriedades de atalho), testes novos e README corrigido.
- **`npm audit` (baixo, supply chain):** em 2026-12-23 aponta 8 achados (6 moderados e 2 altos: `css-select` e `domutils`, pela cadeia `@svgr/plugin-svgo` → `svgo` → `css-select`/`domutils`), todos em dependências de desenvolvimento; `npm audit --omit=dev` dá zero e `npm audit fix` não altera nada (a correção pediria `--force`, `eslint-plugin-tsdoc` 0.4.0). Registrado nos riscos abaixo; não corrigido nesta rodada.
- **CSP em 404/400 padrão (não reproduzido):** o revisor relatou ausência do cabeçalho `Content-Security-Policy-Report-Only` em `/static/nope.js` e `/accounts/nope/`. A conferência do operador com `DEBUG=False` mostrou o cabeçalho presente em 200, 404, 400 (host inválido) e 302, inclusive nesses dois caminhos; sem mudança.

Depois das correções: 152 testes Django na suíte (74 da Sprint 1), 293 no Vitest e os mesmos 36 E2E. Os pontos que o revisor reconfirmou como já registrados (tema de quem tem sessão, CSP em report-only sem coletor, botão de fechar dos avisos com modal aberto, marcos repetidos no `design-system.html`, verificação só em Chromium) seguem nas pendências abaixo. CI da revisão: run 51426569600 (2026-12-23), 7/7 jobs verdes.

*Riscos e pendências*

- **Tema de quem tem sessão:** a troca vale na hora, mas não grava `User.theme`; ao recarregar volta o valor salvo (hoje só há sessão pelo admin). Gravar no usuário é da Sprint 5.
- **Sprint 2:** trocar a sessão fictícia por `/api/v1/auth/session/` e citar o cookie `sigp_theme` na política de privacidade.
- **CSP:** em report-only e sem coletor, as violações só aparecem no console de quem usa; o `frame-ancestors` é ignorado nesse modo (o `X-Frame-Options: DENY` cobre). Antes de aplicar na Sprint 12, decidir se haverá coleta.
- **Acessibilidade, para a auditoria da Sprint 12:** com um modal aberto, o teclado não alcança o botão de fechar dos avisos; `design-system.html` repete marcos entre os dois temas (axe `landmark-unique`, moderado).
- **`npm audit` (2026-12-23):** 8 achados (6 moderados e 2 altos: `css-select` e `domutils`) só em dependências de desenvolvimento; `npm audit --omit=dev` dá zero. `npm audit fix` não altera nada; a correção pediria salto de versão (`eslint-plugin-tsdoc` 0.4.0 e a cadeia `svgo`). O `minimatch` já vinha da Sprint 0.
- Verificação em navegador emulado (Chromium). Não houve teste em aparelho real, Safari/iOS, Firefox nem leitor de tela.
- **Push, CI e validação visual:** feitos em 2026-12-22 (run 51074247969, 7/7 jobs verdes, incluindo a GitHub Action do gitleaks; validação visual do autor pelo túnel local).


---

### Sprint 2 — Autenticação local e código SIGP

**Objetivo:** cadastro, login, logout, sessão e recuperação de senha locais.
**Requisitos:** RF01 (local), RF02 (cadastro), RF17 (aceite no cadastro).
**Bloqueios:** nenhum (D-03, D-12 e D-20 decididas). O envio real em produção depende da D-18; em desenvolvimento usa o console.

- [x] `CodeBackend` (login pelo código SIGP, sem diferenciar maiúsculas) resistente a timing attack — `accounts/backends.py`, registrado em `AUTHENTICATION_BACKENDS`; `test_backends.py` confere que toda falha custa um hash (verificado por mutação) e que o e-mail não entra.
- [x] Endpoints `/api/v1/auth/`: `session/` (usuário, CSRF, `consent_required`, versão do build), `signup/`, `login/`, `logout/`, `password/reset/`, `password/reset/confirm/`, `reauth/` — os 7 em `accounts/views.py`, com `schema.yml` e tipos regenerados sem drift.
- [x] Limite de tentativas no `DatabaseCache` — `accounts/attempts.py`, no login, na reautenticação e na recuperação; `test_attempts.py` e testes de API (429 mesmo com a senha certa).
- [x] Sessão de 14 dias renovada a cada uso (D-12) — `SessionLifetimeTests`: configuração, renovação a cada uso e troca do ID no login.
- [x] Telas `/entrar`, `/cadastro` (com tela do código gerado), `/recuperar-senha`, `/redefinir-senha/:uid/:token` e `/privacidade` (texto provisório `[A VALIDAR jurídico]`) — `auth-pages.test.tsx`, E2E com axe em 375, 768 e 1280 px.
- [x] **Testes:** CA-01.1 a CA-01.6 (inclusive CA-01.4b), CA-01.9, CA-01.10, CA-01.11, CA-01.17, CA-17.1; E2E das jornadas J1 e J9 — 151 testes no Django (cobertura 96%), 288 no Vitest (97,82% das instruções e 91,85% dos ramos em `src/lib` e `src/features`) e 45 no Playwright + axe (15 por largura), no host e contra uma stack Compose descartável.
- [x] README: fluxo de cadastro e como ver o e-mail de recuperação no console — seções "Cadastro, login e recuperação de senha" e "Onde aparece o e-mail de recuperação".

**Entrega:** a pessoa cria conta, recebe o código, entra, sai e recupera a senha. **Verificada localmente em 2026-12-22** (host e stack do Compose) **e no CI** (run 51104932265, 2026-12-22, 7 jobs verdes: https://github.com/LeandroFernandess/SIGP_V3/actions/runs/51104932265).

**Decisões da execução (Sprint 2):** executada em 2026-12-22 na mesma VPS Linux das Sprints 0 e 1.

*Ambiente (seção 0)*

| Ferramenta | Encontrado | Ação |
|---|---|---|
| Python | 3.15.3 na `.venv` | `pip check` sem conflitos. Nenhuma dependência nova. |
| Node.js / npm | 26.12.1 / 11.20.0 | Mantidos (mesmo desvio da Sprint 0). O `package-lock.json` não mudou. |
| PostgreSQL | 18 do sistema, em `127.0.0.1:5432` | Testes em `test_sigp`; E2E do host em `test_sigp_e2e`, apagado ao fim. O banco `sigp` não recebeu escrita nesta execução e `ai_usage` não foi tocado. |
| Docker + Compose | 29.10.2 / v5.8.1 | Usados com `sg docker`. Projeto descartável `sigp_e2e` e imagem de teste removidos; a stack principal ficou no ar. |
| Chromium (Playwright 1.66.0) | instalado | Nenhuma. |
| pre-commit / gitleaks | 4.7.0 / v8.30.1 | `run --all-files` sem falhas. |

*Correções da revisão independente da Sprint 0 (feitas antes da sprint, cada uma com teste)*

- Senha vazia ou nula em `create_user_with_code` vira senha inutilizável; senha informada passa pelos validadores nativos antes do `nextval`. `createsuperuser --noinput` com `DJANGO_SUPERUSER_PASSWORD` vazia termina com erro e não cria a conta.
- O teste das rotas da API percorre todos os métodos de todas as views e compara as públicas com uma lista explícita: `session/`, `signup/`, `login/`, `password/reset/` e `password/reset/confirm/`. A política é uma página da SPA, sem endpoint.
- E-mail repetido, inclusive por corrida (`IntegrityError`), vira erro no campo `email`.

*Adaptações*

- **E2E do host:** o Django sobe com `testserver` (fixture vazia e `TEST_DATABASE_NAME=test_sigp_e2e`), para as contas dos testes não entrarem no banco de desenvolvimento nem consumirem códigos.
- **E-mail em desenvolvimento:** no host, o backend de console do `.env`; no Compose e no E2E, o backend em arquivo, em `./.mail/` (não versionado). Não há endpoint de outbox. Com `DEBUG=False`, o Django se recusa a subir com o backend em arquivo (testado).
- **Variáveis novas:** `NUM_PROXIES`, `BUILD_VERSION`, `EMAIL_FILE_PATH` e `TEST_DATABASE_NAME`.
- **CI:** o job da imagem passa `--build-arg BUILD_VERSION=${{ github.sha }}`. Os demais jobs não mudaram.
- **E2E que dependia dos dados fictícios:** os de modal de exclusão, lista em cartões e toast saíram com a tela de demonstração. Os componentes continuam cobertos no Vitest; os fluxos voltam com as seções (Sprint 6).

*Verificações*

- Backend: `ruff check`, `ruff format --check`, `mypy`, `check`, `makemigrations --check`, testes com cobertura, `check --deploy` com `DEBUG=False`, `pip check`, `pip-audit` (só o CVE já ignorado) e drift do contrato.
- Frontend: ESLint, `prettier --check`, `tsc`, Vitest, build (JavaScript inicial de 108,50 kB comprimido; meta M7 de 200 kB), `design:check` e `npm audit --omit=dev` (zero).
- `check_svg_only` e E2E no host e no Compose (45/45).
- Imagem de produção com `DEBUG=False`: `session/` com a versão do build, cookie `csrftoken` `Secure`, login sem CSRF 403, 429 depois de 5 falhas mesmo variando o `X-Forwarded-For` e `/api/v1/schema/` 404. Esse teste foi feito antes das correções da revisão, que não mexem nesses pontos.

*Ambiguidades resolvidas*

- **`session/` sem login:** responde 200 com `user: null`, e não 401, para a SPA saber que está deslogada e para receber o cookie CSRF. A resposta traz `user` (`code`, `full_name`, `email`, `onboarding_completed`), `consent_required` e `build_version`. O tema fica para a Sprint 5.
- **Versão do build:** variável `BUILD_VERSION`, `dev` por padrão; a imagem a recebe como build-arg.
- **CSRF nos endpoints públicos:** o DRF só o exige de quem tem sessão, então eles usam `csrf_protect`. A recusa sai no formato da §11.2 (`CSRF_FAILURE_VIEW`).
- **Contagem do limite:** a tentativa é reservada antes de ser processada, sob `pg_advisory_xact_lock`, para uma rajada paralela não passar. O sucesso zera o contador do código e devolve só aquela tentativa ao endereço ("5 falhas seguidas", CA-01.6). Na recuperação, todo pedido conta, num contador separado. A reautenticação divide o contador do login, senão uma sessão aberta permitiria adivinhar a senha.
- **Endereço do cliente:** com `NUM_PROXIES=0`, vale o `REMOTE_ADDR` e o `X-Forwarded-For` é ignorado.
- **Tabela do cache:** criada pelo `migrate_with_lock` (`createcachetable`), que o `entrypoint.sh` já chama; o executor de testes do Django a cria sozinho. `MAX_ENTRIES` de 100.000, para uma enxurrada de chaves não apagar bloqueios.
- **E-mail de recuperação:** traz o código SIGP e não traz o nome, que é texto livre digitado no cadastro.
- **`reauth/`:** grava `reauth_at` (segundos) na sessão; quem consome vem depois. O caminho pelo Google é da Sprint 3.
- **Onboarding:** `/boas-vindas/secoes` é uma tela provisória com um botão para o Início, até a Sprint 4. A sidebar mostra só Início e Configurações; as rotas das seções seguem como marcadores.
- **CA-01.17:** testado com várias telas em duas abas do navegador. As guias internas são da Sprint 4B.
- **Sessão mudada em outra aba:** se a conta mudar, a SPA descarta o cache do usuário anterior (§15.5).

*Dependências*

- Nenhuma.

*Revisão da sprint*

`lf-code-review`, `lf-security-review` e `lf-design`, pelo próprio agente, **sem revisor independente**. A fonte do Framework LF não está nesta máquina. Corrigido, com teste falhando antes: o nome do cadastro na saudação do e-mail (permitia pôr um link de phishing num e-mail do SIGP para o endereço de outra pessoa); o cache do usuário anterior mantido quando a conta mudava em outra aba; o `?next=` perdido depois de sair e voltar a entrar em outra aba; e o foco perdido na tela do código e na de "Senha redefinida". Corrigido a partir das capturas: um vão acima do primeiro campo dos formulários. Capturas em 375, 768 (tema escuro) e 1280 px, com a API simulada, sem rolagem horizontal e sem violações do axe.

*Revisão independente (pós-implementação, 2026-12-22)*

Subagente somente leitura sobre `git diff 0808a88..HEAD`, no mesmo escopo do `lf-code-review` e do `lf-security-review`. Rodou 151 testes Django e 288 Vitest, `ruff`/`ruff format`/`mypy`/`tsc`/`eslint` limpos e `api:check` sem drift. Os controles do escopo resistiram aos probes: o limite de 5 tentativas não é burlado por caixa, espaço ou Unicode do código nem por `X-Forwarded-For` com `NUM_PROXIES=0`; a rajada concorrente é serializada por `pg_advisory_xact_lock`; o `CodeBackend` gasta um hash em todos os caminhos (medido em 180–209 ms para inexistente, senha errada e senha inutilizável); conta sem senha não recebe link de recuperação; CSRF é exigido em `signup`, `login`, `password/reset` e `logout`; o ID da sessão troca no login e as sessões abertas morrem após redefinir a senha; o backend de e-mail em arquivo derruba o boot com `DEBUG=False`. Dois achados confirmados, ambos já registrados como risco/pendência: o login do Django Admin (`/admin/login/`) chama o `CodeBackend` direto e contorna o limite de tentativas (`RF01.4`) — confirmado com POST real, inclusive login em conta bloqueada pela API; e a regressão de tema de quem está logado (o cookie `sigp_theme` é ignorado quando há sessão e `User.theme` só é gravado na Sprint 5). Os desvios de PRD apontados são os já registrados acima (novo aceite em 11, `reauth` pelo Google em 3, admin em 10B/11F).

*Riscos e pendências*

- **Banco local `sigp`:** o operador rodou `python manage.py migrate_with_lock` em 2026-12-22, que chama `createcachetable`; a tabela `sigp_cache` existe e `check_first_user` segue passando.
- **Do autor:** push e CI feitos em 2026-12-22 (run 51104932265, 7/7 jobs verdes, E2E contra a stack do Compose incluída). Validação visual aprovada pelo autor em 2026-12-23 (login, cadastro com tela do código e redefinição de senha, pelo túnel do Vite).
- **Credenciais do Google (pré-requisito da Sprint 3):** configuradas pelo autor no `.env` em 2026-12-23 (`GOOGLE_OAUTH_CLIENT_ID` e `GOOGLE_OAUTH_CLIENT_SECRET`, fora do versionamento). Probado no mesmo dia, sem expor os valores: o endpoint de autorização aceitou o client e a URI registrada (com `prompt=none`, respondeu `access_denied`/`interaction_required`, sem `invalid_client` nem `redirect_uri_mismatch`, redirecionando para `http://localhost:5173/accounts/google/login/callback/`, que ainda responde 404 até a Sprint 3); o endpoint de token aceitou o par client ID/secret (código inválido devolveu `invalid_grant`, não `invalid_client`). O fluxo real pelo proxy do Vite é verificado na Sprint 3.
- **Antes da Sprint 13, `NUM_PROXIES`:** atrás do Traefik ou da Cloudflare, sem ajustá-lo todos dividem um endereço, e 5 falhas de qualquer pessoa bloqueiam o login de todas.
- **Admin sem limite de tentativas:** usa as mesmas credenciais, e portanto contorna o limite. Já previsto para as Sprints 10B e 11F; não expor antes disso.
- **Bloqueio do `SIGP01` por terceiros:** o código é previsível, e 5 senhas erradas bloqueiam a conta por 15 minutos. É o que a RF01.4 pede; o segundo fator e um limite diferente seriam mudança de escopo.
- **Cadastro:** informa que o e-mail já existe (CA-01.2), não confirma a posse do e-mail e não tem limite de taxa. Dá para enumerar e-mails, ocupar o e-mail de outra pessoa (que o retoma pela recuperação de senha) e gastar códigos. O PRD não pede esses controles.
- **Tamanho da requisição:** o DRF lê o JSON sem `DATA_UPLOAD_MAX_MEMORY_SIZE` (visto no código, não exercitado). Limitar no Traefik, como a §15 prevê.
- **E-mail em produção (D-18):** o envio é síncrono, então o tempo de resposta pode revelar se a conta existe; o backend de console, padrão, escreveria links de redefinição no log se a produção não configurar o SMTP. O Django 6.1 marca as variáveis `EMAIL_*` como obsoletas em favor de `MAILERS`.
- **Aceite da política:** `consent_required` já é informado (o `SIGP01` não tem aceite gravado), mas a tela de novo aceite e o 403 (CA-17.2) são da Sprint 11.
- **Tema:** com o login real, a troca feita na SPA não grava `User.theme`; ao recarregar uma página servida pelo Django volta o valor salvo (Sprint 5).
- **Política de privacidade:** texto provisório; revisão jurídica e canal de contato `[A VALIDAR]`. Os valores do limite de tentativas e da sessão seguem `[A VALIDAR]`.
- A imagem de produção registra `Permission denied: '/app/.gunicorn'` ao subir (não impede o funcionamento; a imagem é da Sprint 0).
- Verificação em navegador emulado (Chromium). Não houve teste em aparelho real, Safari/iOS, Firefox nem leitor de tela.

---

### Sprint 3 — Login com Google, definir senha e vínculo

**Objetivo:** Google pelo allauth headless, definir senha em contas Google e vincular/desvincular o Google.
**Requisitos:** RF01 (Google, 5a, 5b), RF02 (código para contas Google), RF17 (aceite no primeiro login Google).
**Bloqueios:** nenhum (D-04 e D-05 decididas).

- [x] Instalar `django-allauth` com `allauth.headless` (`HEADLESS_ONLY = True`), `HEADLESS_FRONTEND_URLS` e só o provedor Google — `core/settings.py`; só o redirecionamento ao provedor, `account/providers`, o callback e a rota do Google simulado (404 quando desligado) ficam expostos (`test_google_surface.py`, `test_google_simulator.py`).
- [x] `SOCIALACCOUNT_PROVIDERS["google"]`: escopos `profile` e `email`, PKCE, `access_type=online`, `EMAIL_AUTHENTICATION=False`, credenciais vindas de env — `test_google_login.py` confere os parâmetros enviados ao Google; o simulador recusa a troca do código sem o verificador PKCE.
- [x] `accounts/adapters.py`: gerar o código, gravar o nome, marcar `consent_required` e mandar para o onboarding — conta criada pelo mesmo `create_user_with_code` do cadastro; `session/` informa `consent_required` e a SPA leva ao aceite, ao código e ao onboarding.
- [x] Tratar o e-mail que já existe em conta local (CA-01.8) — sem login nem vínculo, com a mensagem da RF01.6 em `/retorno-google` (API, Vitest e E2E).
- [x] Botão "Continuar com Google" (formulário comum, não XHR) nas telas de login e cadastro, e tela `/retorno-google` — `google-pages.test.tsx` confere método, destino e campos.
- [x] Validar e implementar a confirmação de identidade no Google (§15.2) e registrar o mecanismo em "Decisões da execução" — validado na documentação (o Google não força nova autenticação) e implementado; `test_google_reauth.py`.
- [x] "Definir senha" para contas sem senha, exigindo confirmação recente (RF01.5a) — `POST /api/v1/auth/password/set/`, 403 `reauth_required` sem confirmação (`test_password_set_api.py`, E2E J3b).
- [x] "Vincular Google" e "Desvincular Google" em Configurações → Segurança (RF01.5b) — `test_google_connect.py`, `security-page.test.tsx`, E2E J3b (recusa) e J3c.
- [x] **Testes (provedor simulado, sem rede):** CA-01.7, CA-01.8, CA-01.12 a CA-01.16, CA-01.18 e CA-01.19; código gerado para a conta Google; CA-17.1 no fluxo Google; E2E das jornadas J3, J3b e J3c com provedor simulado — 230 testes no Django (cobertura 97%), 347 no Vitest (98,33% das instruções e 92,39% dos ramos) e 57 no Playwright + axe (19 por largura; refeitos depois das correções da revisão independente).
- [x] README: como criar o OAuth Client no Google Cloud e as variáveis necessárias — seções "Login com Google" e "Variáveis de ambiente".

**Entrega:** login com Google, definição de senha e vínculo funcionando em `localhost`. **Verificada localmente em 2026-12-23 com o Google simulado** e no CI (run 51457999693, 2026-12-23, 7 jobs verdes: https://github.com/LeandroFernandess/SIGP_V3/actions/runs/51457999693). A validação visual do autor foi aprovada em 2026-12-23; o login com o Google real foi validado pelo autor em 2026-12-25.

**Decisões da execução (Sprint 3):** executada em 2026-12-23 na mesma VPS Linux das sprints anteriores.

*Ambiente (seção 0)*

| Ferramenta | Encontrado | Ação |
|---|---|---|
| Python | 3.15.3 na `.venv` | Nada instalado; `pip check` sem conflitos. |
| Node.js / npm | 26.12.1 / 11.20.0 | Mantidos. O `package-lock.json` não mudou. |
| PostgreSQL | 18 do sistema, em `127.0.0.1:5432` | Testes em `test_sigp`; E2E do host em `test_sigp_e2e`. |
| Docker + Compose | 29.10.2 / v5.8.1 | Usados com `sg docker`. Projeto descartável `sigp_e2e_s3` e imagem de teste removidos. A stack principal foi parada e religada uma vez para o E2E do host; ao religar, o `entrypoint` aplicou as migrações do allauth ao banco de desenvolvimento do Compose. |
| Chromium (Playwright 1.66.0) | instalado | Nenhuma. |
| pre-commit | 4.7.0 | `run --all-files` sem falhas. |

*Confirmação de identidade no Google (§15.2)*

- **Disparo:** o mesmo formulário do login (`process=login`, `callback_url=/configuracoes/seguranca`), enviado com a sessão aberta. O provider (`accounts/providers.py`) acrescenta `prompt=login` e `claims={"id_token":{"auth_time":{"essential":true}}}` e guarda no estado do OAuth quem abriu o fluxo. Com `process=connect` (vincular), nada disso é enviado.
- **Retorno:** o adapter decide antes de o allauth mexer na sessão. Conta Google diferente, ou desconhecida: `?erro=outra_conta`, e a sessão fica como estava. Fluxo aberto antes do login, ou conta que já tem senha: volta sem confirmar. `auth_time` com mais de 300 s, mais de 60 s no futuro (folga de relógio) ou que não seja inteiro: `?erro=confirmacao_antiga`. Nos demais casos grava `reauth_at` na sessão e volta com `?reauth=ok`. Nunca cria, abre ou troca de conta.
- **Validade:** 300 s (`REAUTH_TIMEOUT_SECONDS`). É o mesmo marcador de `POST /api/v1/auth/reauth/` (senha). Um marcador no futuro não vale. `session/` informa só o booleano `reauth_recent`.
- **O que o Google garante:** os valores documentados de `prompt` são `none`, `consent` e `select_account`; a [página de segurança](https://developers.google.com/identity/siwg/security-bundle) diz que não há pedido de reautenticação. O `auth_time` exige app publicado, verificado e com *Session age claims* ligado ([referência](https://developers.google.com/identity/openid-connect/reference)). Portanto, **quem tiver o navegador com a sessão do Google aberta confirma sem digitar a senha**.
- **Sonda no Google (2026-12-23, sem login):** o endpoint de autorização aceitou `prompt=login` com o pedido de `auth_time` e mostrou a tela de login; um valor inventado de `prompt` voltou com `invalid_request`. Não verificado: o que acontece com uma sessão Google já aberta.

*Adaptações*

- **Superfície do allauth:** o pacote headless publica também cadastro, login e redefinição de senha, troca de senha sem confirmação e o login por token. `AllauthSurfaceMiddleware` só deixa passar as três rotas usadas e a do simulador.
- **Admin:** o backend do allauth permitiria entrar por e-mail (contra a D-03). Foi trocado por `accounts.backends.AllauthBackend`, que não autentica ninguém. `Group`, `EmailAddress` e os models sociais saíram do admin.
- **Perfil pelo `userinfo`:** a decodificação padrão do `id_token` pede PyJWT, que não está instalado. O perfil vem do `userinfo`; o `id_token` só fornece o `auth_time`, sem conferir a assinatura (vem do Google por TLS na troca do código).
- **Uma conta Google por usuário** (`?erro=google_ja_vinculado`).
- **Google simulado:** `GOOGLE_OAUTH_SIMULATED=true`, identidade escolhida pelo cookie `sigp_google_simulado`, sem rede e com o fluxo real do allauth. Recusado com `DEBUG=False`. O `docker-compose.yml` repassa a variável; o CI a liga no passo de testes e no `.env` do E2E.
- **Ordem no primeiro acesso:** a sessão abre antes do aceite (o diagrama da §13.1 mostra o aceite antes). Depois vêm o aceite, o código e o onboarding.
- **Ícone do Google:** desenhado no registry, numa cor só, porque a §12.2 não admite cor literal.
- **`ComingSoonPage`** ficou sem uso e foi removida.

*Verificações*

- Backend: `ruff check`, `ruff format --check`, `mypy`, `check`, `makemigrations --check`, testes com cobertura, `check --deploy` com `DEBUG=False`, recusa do simulador com `DEBUG=False`, `pip check`, `pip-audit` (só o CVE já ignorado) e drift do contrato. A suíte também passou com as variáveis do CI e sem credenciais do Google.
- Frontend: ESLint, `prettier --check`, `tsc`, Vitest, build (JavaScript inicial de 111,62 kB comprimido), `design:check`, `check_svg_only` e `npm audit --omit=dev` (zero). O `npm audit` completo segue com os 8 achados de desenvolvimento da Sprint 1.
- E2E: 57/57 no host (`testserver`) e em stack Compose descartável, inclusive com o `.env` do job do CI e credenciais vazias. A última rodada, no host e com o Google simulado em 2026-12-23, é posterior às correções da revisão independente.
- CI: run 51457999693 (2026-12-23, 7 jobs verdes, incluindo o E2E contra a stack do Compose e a imagem).
- A imagem de produção (`--target backend`) carrega as rotas com o `requirements.txt` novo.

*Ambiguidades resolvidas*

- **E-mail não verificado pelo Google:** recusado (`?erro=email_nao_verificado`).
- **Nome:** `name`; senão nome e sobrenome; senão o trecho antes do `@`.
- **Vínculo com e-mail diferente:** permitido, pois o vínculo é pela conta logada. Vincular e desvincular passaram a exigir a senha atual confirmada há pouco no ajuste pós-entrega (abaixo).
- **Aviso do código:** a sessão guarda que a conta acabou de ser criada (`show_code`); `POST /api/v1/auth/code/seen/` encerra o aviso.
- **Rotas e campos novos:** `consent/`, `code/seen/` e `password/set/`; `has_password`, `reauth_recent` e `show_code` em `session/`; telas `/aceite`, `/seu-codigo` e `/configuracoes/seguranca`.

*Dependências*

- `requests==2.34.2` em `requirements.txt`: o provedor Google do allauth o importa sem declarar. Ele só existia na `.venv` por causa do `pip-audit`, e a imagem de produção não subiria. A alternativa do próprio allauth é o extra `django-allauth[socialaccount]`, que traz também o PyJWT.

*Revisão da sprint*

Auto-revisão pelo próprio agente; a revisão independente veio depois (abaixo). Testes escritos antes do código no backend e nas telas. Corrigido, com teste falhando antes: a confirmação pelo Google valia também para conta com senha. Capturas das telas novas em 375 e 1280 px, sem corte nem sobreposição.

*Revisão independente (pós-implementação, 2026-12-23)*

Revisão somente leitura sobre `git diff 90a63f6..HEAD`, no mesmo escopo do `lf-code-review` e do `lf-security-review`. Rodou 222 testes Django (97%) e 342 Vitest, com os checks limpos. Nenhum achado crítico, alto ou médio e nenhum bypass de autenticação nem da superfície do allauth: as rotas fechadas respondem 404, o `AllauthBackend` nunca autentica, o CSRF é efetivo e o callback rejeita `state` de outra sessão, replay e URL externa. Quatro achados baixos, confirmados e corrigidos, cada um com teste falhando antes:

- **`auth_time` e `reauth_at` no futuro ou de outro tipo:** eram aceitos, e um `auth_time` em texto causaria 500. Agora o `auth_time` precisa ser inteiro (não booleano) e estar entre 300 s atrás e 60 s à frente; `reauth_at` no futuro não conta (`test_google_reauth.py`, `test_google_simulator.py`, `test_password_set_api.py`).
- **`prompt=login` e `claims` no vínculo:** iam também com `process=connect`. Agora só na confirmação (`test_google_reauth.py`; o login sem sessão já era coberto por `test_google_login.py`).
- **CSRF nas rotas do allauth:** saía o HTML 403 do Django. Agora `/_allauth/` usa o envelope `{"code":"csrf_failed",...}`, e `lib/api/allauth.ts` lê os dois envelopes (`test_google_surface.py`, `allauth.test.ts`). O formulário "Continuar com Google" é uma navegação comum: nele, a falha de CSRF mostra esse JSON em vez da página do Django.
- **Google simulado desligado:** respondia 405 fora do GET e, com o CSRF conferido, 403. Agora é 404 em qualquer método; a view ficou isenta de CSRF, pois não altera nada (`test_google_simulator.py`).

Registrados, sem correção:

- Dois `connect` concorrentes na mesma sessão podiam deixar dois vínculos Google (checa e depois grava; não reproduzido). **Fechado em 2026-12-23** (ver o parágrafo da corrida de vínculo, abaixo).
- O `reauth_at` da confirmação pelo Google continua valendo por até 5 minutos depois de definida a senha. Quem exigir confirmação na Sprint 10 deve pedir a senha quando a conta tiver senha. *(Corrigido no ajuste pós-entrega: definir a senha apaga a confirmação.)*
- A assinatura do `id_token` não é conferida. Ele só fornece o `auth_time` (o perfil vem do `userinfo`); não foi encontrada exploração prática.
- O `auth_time` só vem do Google real com o app publicado e verificado e *Session age claims* ligado.
- Um `EmailAddress` gravado com maiúsculas não seria encontrado na checagem de e-mail em uso; os fluxos atuais não chegam a esse estado.

O revisor não executou o E2E nem o Google real. Depois das correções: 230 testes Django (97%), 347 Vitest e 57 no Playwright + axe (19 por largura, no host com o Google simulado), com `ruff`, `mypy`, `check`, `check --deploy`, drift do contrato, ESLint, Prettier, `tsc`, build, `design:check`, `check_svg_only` e `npm audit --omit=dev` limpos.

**Corrida de vínculo (fechada em 2026-12-23):** o callback do Google (`accounts/providers.py::google_callback`) passou a travar a linha de quem está logado (`SELECT … FOR UPDATE`) enquanto atende o retorno, de modo que um segundo `connect` simultâneo espera e encontra o vínculo já gravado; a migração `accounts.0002_one_google_per_user` cria o índice único `socialaccount_one_google_per_user` em `(user_id, provider)` como rede de segurança, e o callback converte o `IntegrityError` no mesmo `?erro=google_ja_vinculado` exibido pela checagem do adapter (sem erro 500). Testes novos em `accounts/tests/test_google_connect.py::ConnectRaceTests` (3; dois deles falham sem a correção). 296 testes no Django; `ruff`, `ruff format`, `mypy`, `makemigrations --check` e `pre-commit` limpos; migração aplicada no banco do host e no do Compose. Commit cd5e896; CI run 51491401326 (7 jobs verdes: https://github.com/LeandroFernandess/SIGP_V3/actions/runs/51491401326).

*Ajuste pós-entrega (decisão do autor, 2026-12-23)*

- **Vincular e desvincular o Google exigem a senha atual confirmada há pouco** (RF01.5b, RF01.10): fecha o risco de a sessão esquecida aberta servir para ligar outro Google à conta.
- **Backend:** `accounts/adapters.py::_authorize_connect` recusa o `process=connect` sem `reauth_at` recente (`?erro=confirmacao_necessaria`), depois de já recusar o segundo vínculo; contas sem senha não passam por essa checagem (não têm o que confirmar, e o allauth recusa o desvínculo que sobraria único). O novo `accounts.middleware.ReauthGuardMiddleware` (depois do `AuthenticationMiddleware`) recusa `DELETE /_allauth/browser/v1/account/providers` sem `reauth_at` recente com 403 `reauth_required` no envelope do allauth. `services.clear_reauth` apaga a confirmação do Google ao definir a primeira senha: depois disso, só a senha confirma.
- **Frontend:** `features/auth/ReauthModal.tsx` (senha atual → `POST /api/v1/auth/reauth/` → renova a sessão); em Configurações → Segurança, "Vincular Google" e "Desvincular Google" pedem a senha quando a conta tem senha e a confirmação não está recente; o desvínculo segue depois para a confirmação final. Nova mensagem para `confirmacao_necessaria` e para a recusa `reauth_required`.
- **Testes e verificação:** 237 testes Django (97% de cobertura; 7 novos em `test_google_connect.py::ConnectReauthTests`, `test_password_set_api.py` e `test_google_surface.py`), 354 no Vitest (7 novos), 57 no Playwright + axe (19 por largura; J3c passa pela senha antes de vincular e de desvincular), `ruff`, `ruff format`, `mypy`, ESLint, Prettier, `tsc`, build, `design:check`, `check_svg_only` e drift do contrato limpos. CI do push (commit d7e79a2): run 51466988192 (2026-12-23, 7 jobs verdes: https://github.com/LeandroFernandess/SIGP_V3/actions/runs/51466988192).

*Riscos e pendências*

- **Confirmação pelo Google não é reautenticação** (ver acima). Vale para definir senha agora e para o cofre e a exclusão de conta depois, nas contas sem senha. **Decidido pelo autor em 2026-12-23 (opção C, D-39):** não publicar nem verificar o app no Google; a senha do SIGP confirma em toda conta que tem senha, o app autenticador (TOTP) da Sprint 10B passa a ser o segundo passo forte das contas criadas pelo Google sem senha, e a confirmação pelo Google fica só para definir a primeira senha.
- **Sessão esquecida (fechado no ajuste pós-entrega):** vincular e desvincular o Google passam a exigir a senha atual confirmada há pouco (RF01.5b, RF01.10).
- **Fluxo real não percorrido:** falta entrar com uma conta Google verdadeira em `localhost`, inclusive a tela de consentimento, a conta de teste e a confirmação.
- **Aceite sem guarda global:** até a Sprint 11, uma conta nova pode digitar outra rota e usar o app sem aceitar; o `/retorno-google` volta a pedir a cada login pelo Google.
- **E-mail duplicado em `EmailAddress`:** o allauth guarda o e-mail também nessa tabela. A troca de e-mail da Sprint 4 (RF05) precisa atualizá-la.
- **Marca do Google:** o botão usa um "G" de uma cor, diferente das diretrizes de marca; a verificação do app no Google pode exigir o logotipo oficial.
- **Senha definida não troca:** "Trocar senha" é de outra sprint.
- Verificação em navegador emulado (Chromium). Sem aparelho real, Safari/iOS, Firefox nem leitor de tela; o redirecionamento por formulário com CSRF não foi testado nesses navegadores.

---

### Sprint 4 — Seções, onboarding, sidebar e Início

**Objetivo:** escolha de seções, exclusão de dados ao desativar, sidebar dinâmica e tela Início.
**Requisitos:** RF03, RF04 (sidebar), RF05 (Perfil e Seções), RF06 (estrutura).
**Bloqueios:** nenhum (D-09 decidida).

- [x] `sections/registry.py` com as 11 entradas (todas disponíveis; o campo `available` continua existindo para seções futuras) e `GET /api/v1/sections/` — ordem da tabela da RF03.1; `test_sections_api.py::CatalogTests` e `test_registry.py`.
- [x] Model `SectionPreference`; service `set_enabled_sections(user, keys, confirm_delete)` que recusa chaves indisponíveis — migração `sections.0001_initial`; `test_sections_api.py::SelectionTests`.
- [x] Service `purge_section(user, key)` + `GET /api/v1/sections/<key>/impact/`; exclusão em transação e arquivos com `on_commit`; log sem conteúdo (D-09). Cada app de seção registra no catálogo como apagar os próprios dados (as apps das Sprints 6–10 implementam isso) — contrato em `sections/purge.py`; `test_purge.py`, com um handler de teste que tem registros e arquivos de verdade, porque ainda não há app de seção.
- [x] Permissões `OnboardingCompleted` e `SectionEnabled` no `OwnedViewSet` — passam a consultar a escolha gravada; `sections/tests/test_permissions.py`.
- [x] Tela de onboarding em cartões com ícones SVG (aceita zero) + `onboarding_completed_at` — `OnboardingPage.tsx`; `sections.test.tsx` e E2E J2.
- [x] Sidebar dinâmica com ícones SVG das seções ativas — `PrivateLayout.tsx`; `sections.test.tsx` e E2E J2 e J8 nas três larguras.
- [x] Configurações → Perfil (nome, e-mail com senha atual) e Seções, com o `ConfirmModal` de exclusão (contagens + digitação do nome) — `test_me_api.py`, `settings.test.tsx` e E2E do perfil. O modal com dados é coberto só no Vitest.
- [x] Início com saudação, código e estado vazio ilustrado. Os cartões de cada seção entram nas sprints delas — `HomePage.tsx`; `sections.test.tsx`.
- [x] **Testes:** CA-03.1 a CA-03.10, CA-05.2, CA-06.2; E2E das jornadas J2 e J8 — 293 testes Django, 404 no Vitest e 69 no Playwright + axe. **Parcial no E2E:** a J8 e o CA-03.9 rodam sem dados, porque nenhuma seção grava registros antes da Sprint 6; o modal e a exclusão são cobertos no Vitest e na API.
- [x] README: como adicionar uma seção nova ao catálogo (inclusive a rotina de exclusão) — seção "Como adicionar uma seção nova ao catálogo".

**Entrega:** o usuário escolhe as seções, a navegação reflete a escolha, e desativar apaga os dados com confirmação. **Verificada localmente em 2026-12-23** (host, E2E em stack Compose descartável e no host) e no CI (run 51481901153, 7 jobs verdes: https://github.com/LeandroFernandess/SIGP_V3/actions/runs/51481901153). Revisão independente feita em 2026-12-23, sem achado crítico, alto ou médio. A validação visual do autor foi aprovada em 2026-12-23.

**Decisões da execução (Sprint 4):** executada em 2026-12-23 na mesma VPS Linux das sprints anteriores.

*Ambiente (seção 0)*

| Ferramenta | Encontrado | Ação |
|---|---|---|
| Python | 3.15.3 na `.venv` | Nada instalado; `pip check` sem conflitos. |
| Node.js / npm | 26.12.1 / 11.20.0 | Mantidos. O `package-lock.json` não mudou. |
| PostgreSQL | 18.7 do sistema, em `127.0.0.1:5432` | Testes em `test_sigp`. O banco de desenvolvimento `sigp` não recebeu escrita. |
| Docker + Compose | 29.10.2 / v5.8.1 | Usados com `sg docker`. O projeto descartável `sigp_e2e_s4` foi removido. A stack principal não foi parada nem migrada. |
| Chromium (Playwright 1.66.0) | instalado | Nenhuma. |
| pre-commit | 4.7.0 | `run --all-files` sem falhas. |

*API*

- **Catálogo:** `GET /api/v1/sections/` responde `{onboarding_completed, sections: [{key, label, description, icon, path, available, enabled}]}`, na ordem da tabela da RF03.1.
- **Escolha:** `PUT /api/v1/sections/` recebe `{enabled, confirm_delete?}` e responde como o `GET`. `enabled` é o conjunto completo de seções ativas. `confirm_delete` aceita lista ou um texto só, e chaves que continuam ativas são ignoradas. A primeira gravação conclui o onboarding.
- **Erros do `PUT` (400):** `validation_error` para chave inexistente ou indisponível, no campo `enabled` ou `confirm_delete`; `confirm_delete_required` quando há dados e falta a confirmação. Nos dois casos nada muda.
- **Impacto:** `GET /api/v1/sections/<key>/impact/` responde `{key, label, has_data, records, files, size_bytes, details}`, com `details` em linhas prontas (`"2 arquivos, 48 MB"`). Exige onboarding concluído; chave desconhecida ou indisponível responde 404.
- **Perfil:** `GET` e `PATCH /api/v1/me/` com `{code, full_name, email}`. O `code` enviado é ignorado.

*Contrato de exclusão (D-09)*

- Cada app registra no `AppConfig.ready()` um objeto com `impact(user) -> Impact` e `purge(user) -> PurgeResult` (`register_section_data`, em `sections/purge.py`). Sem handler, a seção não tem dados.
- O `purge` roda dentro da transação do serviço e **não apaga arquivos**: devolve-os, e o serviço os apaga no `on_commit`. Falha ao apagar um arquivo vira `sections.purge_file_failed`, sem o nome; o evento `sections.purge` conta só os arquivos removidos.
- `set_enabled_sections` trava a linha do usuário (`select_for_update`) e confere todas as seções com dados antes de apagar qualquer uma.
- **Gravação concorrente (revisão independente):** o `select_for_update(no_key=True)` da linha do usuário não conflita com a inserção de registros filhos. Cada app de domínio (Sprints 6–10) deve, na mesma transação da escrita, travar a linha de `SectionPreference` do dono e recusar a gravação com a seção desativada; o contrato está no README.

*Perfil*

- A senha atual só é pedida quando o e-mail muda e a conta tem senha. Trocar o nome, reenviar o mesmo e-mail e a conta sem senha não pedem.
- Senha errada conta no limite do login. Senha vazia é recusada sem contar.
- A senha é conferida antes da unicidade do e-mail, para que, nas contas com senha, a resposta não revele outras contas a quem não a sabe.
- Conta criada pelo Google: o `EmailAddress` do allauth passa ao endereço novo, **não verificado**. Fecha a pendência registrada na Sprint 3.

*Adaptações*

- **Onboarding:** tela própria, sem sidebar. A guarda `RequireOnboarding` envolve as rotas privadas; quem já concluiu e abre `/boas-vindas/secoes` vai ao Início.
- **Rota de seção:** `SectionRoute` leva a `/configuracoes/secoes?desativada=<chave>`; seção indisponível responde como página inexistente.
- **Catálogo na SPA:** rótulo, ícone, ordem e estado vêm da API, por isso a sidebar passa a mostrar os rótulos do catálogo (ex.: "Lista de tarefas"). `app/sectionIcons.ts` foi removido; `app/sections.ts` guarda só chaves e rotas, e `test_registry.py` acusa divergência.
- **Log:** `core/settings.py` ganhou `LOGGING` para o logger `sections`.
- **Componentes:** `LoadError` é novo, e o `ConfirmModal` aceita conteúdo extra.

*Verificações*

- Backend: `ruff check`, `ruff format --check`, `mypy`, `check`, `makemigrations --check`, 293 testes Django (97% de cobertura), `check --deploy` com `DEBUG=False`, `pip check`, `pip-audit` (só o CVE já ignorado) e drift do contrato.
- Frontend: ESLint, `prettier --check`, `tsc`, 404 testes no Vitest (linhas e funções 100%, instruções 98,68%, ramos 91,9%), build (JavaScript inicial de 114,33 kB comprimido), `design:check`, `api:check`, `check_svg_only` e `npm audit --omit=dev` (zero).
- E2E: 69/69 no Playwright + axe (23 por largura), em stack Compose descartável `sigp_e2e_s4` com portas próprias, sem credenciais do Google e com o Google simulado; rodada repetida no host (`testserver`, banco `test_sigp_e2e`) em 2026-12-23, também 69/69.
- CI: run 51481901153 (2026-12-23, 7 jobs verdes, incluindo E2E contra a stack do Compose e build da imagem: https://github.com/LeandroFernandess/SIGP_V3/actions/runs/51481901153).
- Visual: capturas em 375 px (tema claro) e 1280 px (escuro) do onboarding, Início, Seções, gaveta, modal, aviso de seção desativada e perfil. O modal foi capturado com a resposta de impacto simulada.

*Ambiguidades resolvidas*

- **Concluir o onboarding:** a primeira gravação conclui, mesmo sem seção marcada; a data não muda depois.
- **Seção que ficar indisponível:** a preferência e os dados ficam como estão.
- **Onboarding já concluído:** a tela inicial não reabre; a escolha muda em Configurações → Seções.
- **Dados que surgem entre a checagem e a gravação:** a API responde `confirm_delete_required` e a tela abre o modal com as contagens novas.

*Dependências*

- Nenhuma nova.

*Revisão da sprint*

Auto-revisão pelo próprio agente; a revisão independente veio depois (abaixo). Corrigido nela e pelos testes: o foco se perdia no interruptor desativado durante o envio; faltava o indicador ao ativar uma seção; o erro da senha atual podia ficar escondido; uma falha ao atualizar o catálogo em segundo plano trocava a tela por um erro; e o axe apontou nome acessível diferente do texto visível nos cartões do onboarding (WCAG 2.5.3).

*Revisão independente (pós-implementação, 2026-12-23)*

Revisão somente leitura sobre `git diff 0638775..HEAD`, no mesmo escopo do `lf-code-review` e do `lf-security-review`. Rodou 293 testes Django (97% de cobertura), 404 Vitest, `ruff check`, `ruff format --check`, `mypy`, `makemigrations --check`, `spectacular --validate`, `check_svg_only`, `typecheck`, `lint`, `api:check`, `design:check` e `prettier --check`, todos limpos. Nenhum achado crítico, alto ou médio: isolamento por dono, purga só com `confirm_delete` e dentro da transação (arquivos só no `on_commit`), recusa de chave desconhecida ou indisponível, 401 em todas as rotas novas, CSRF em `PUT` e `PATCH`, `onboarding_required`/`section_inactive`, troca de e-mail (senha só quando o e-mail muda em conta com senha, conferida antes da unicidade, `EmailAddress` do allauth movido ao endereço novo e não verificado, `code` ignorado) e a guarda de onboarding no frontend foram confirmados. Dois achados baixos, registrados sem correção de código nesta sprint:

- A gravação de um registro em outra aba durante a desativação ainda pode sobreviver à purga (`select_for_update(no_key=True)` não conflita com a inserção de filhos). Fica como requisito testado da primeira app de domínio (Sprint 6); o contrato está no README.
- A cobertura de CA-03.4 e CA-03.9 pelo E2E/API real é parcial (o endpoint real do cofre é da Sprint 10; a J8 roda sem dados até a Sprint 6), como já registrado acima.

O revisor não executou o E2E nem tocou no Docker; depois da revisão, o E2E 69/69 foi rodado no host (`testserver`, banco `test_sigp_e2e`), com os checks acima reconfirmados.

*Riscos e pendências*

- **Migração no Compose (resolvida em 2026-12-23):** o container `app` só aplica migrações ao reiniciar; depois do push, o container `app` foi reiniciado e `showmigrations sections` mostra `[X] 0001_initial` (portas 8000/5173 respondendo).
- **J8 com dados:** o E2E do modal e da exclusão fica para a Sprint 6, com a primeira seção real.
- **Gravação concorrente:** um registro criado em outra aba durante a desativação pode sobrar numa seção desativada. As apps de domínio (Sprints 6–10) devem, na mesma transação da escrita, travar a linha de `SectionPreference` do dono e recusar a gravação com a seção desativada (contrato no README); teste de concorrência na Sprint 6.
- **Troca de e-mail sem aviso:** o endereço antigo não recebe notificação.
- **Fora desta sprint:** endpoint `dashboard/` e cartões do Início (Sprints 6–10); guias internas (4B); foto, uploads, tema salvo em `User.theme` e troca de senha (Sprint 5); `SectionPreference` no admin (11F).
- **Da Sprint 3, fechado em 2026-12-23:** dois `connect` concorrentes do Google criavam dois vínculos. O callback trava a linha do usuário e o banco tem índice único `(user_id, provider)`; a segunda gravação recebe `?erro=google_ja_vinculado` (detalhe no bloco da Sprint 3; commit cd5e896, CI run 51491401326).
- Verificação em navegador emulado (Chromium). Sem aparelho real, Safari/iOS, Firefox nem leitor de tela.

---

### Sprint 4B — Guias internas

**Objetivo:** várias guias internas ao lado da sidebar, com estado e histórico próprios.
**Requisitos:** RF18, RF01.9 (sessão única).
**Bloqueios:** nenhum (D-24 decidida: guias em React).

- [x] `src/tabs/`: reducer das guias (abrir, focar existente, fechar, limite de 8, restaurar) com testes Vitest — `reducer.ts`, `storage.ts` e `paths.ts`; `tabs-reducer.test.ts`.
- [x] `TabBar` (WAI-ARIA *tabs*, setas, Enter, Alt+T, Alt+W, Alt+1…8) e `TabPanel` com `createMemoryRouter` por guia, mantido montado com `hidden` — `TabPanel.tsx`, `routerRegistry.ts` e `useTabShortcuts.ts`; `tabs.test.tsx` e E2E de teclado.
- [x] Rota da guia ativa refletida na barra de endereço; guias salvas e restauradas pelo `sessionStorage` — `app/address.ts` e `tabs/storage.ts`; E2E de recarga, link copiado e voltar/avançar.
- [x] Confirmação ao fechar guia com formulário alterado (hook `useDirtyForm`) — em Perfil e Segurança; `tabs.test.tsx` (×, Delete, Alt+W e botão do celular) e E2E J5.
- [x] Invalidação do TanStack Query compartilhada entre guias — um `QueryClient` só; `tabs.test.tsx` e E2E CA-18.7.
- [x] Ctrl/Cmd + clique e clique do meio na sidebar abrindo guia nova — `Sidebar.tsx`; E2E confere que nenhuma aba do navegador abre.
- [x] Seletor de guias no mobile (< 768 px) — E2E em 375 px: trocar, abrir, fechar, foco, alvos de 44 px e axe.
- [x] Fechar as guias de seção desativada — `TabsProvider.tsx`; `tabs.test.tsx` e E2E.
- [x] **Testes:** CA-18.1 a CA-18.8; E2E da jornada J5 — 531 testes no Vitest (497 ao fim da execução, antes da revisão independente) e `e2e/tabs.spec.ts` nas três larguras. **Adaptados:** J5, CA-18.5 e CA-18.7 usam Perfil, Seções e Configurações, porque ainda não há lista nem formulário de seção (repetir na Sprint 6).
- [x] README: como as guias funcionam e como uma tela nova se integra a elas — seção "Guias internas".

**Entrega:** a pessoa abre várias seções em guias, alterna entre elas sem perder o que estava fazendo e sem novo login. **Verificada localmente em 2026-12-23** (host; as verificações finais terminaram pouco depois da meia-noite, já em 2026-12-24) e no CI (run 51516338822, 2026-12-24, 7 jobs verdes: https://github.com/LeandroFernandess/SIGP_V3/actions/runs/51516338822). Revisão independente feita em 2026-12-24, com cinco achados confirmados e corrigidos. Validada visualmente pelo autor em 2026-12-24.

**Decisões da execução (Sprint 4B):** executada em 2026-12-23 na mesma VPS Linux das sprints anteriores. Só o frontend mudou.

*Ambiente (seção 0)*

| Ferramenta | Encontrado | Ação |
|---|---|---|
| Python | 3.15.3 na `.venv` | Nada instalado; `pip check` sem conflitos. |
| Node.js / npm | 26.12.1 / 11.20.0 | Mantidos. O `package-lock.json` não mudou. |
| PostgreSQL | 18.7 do sistema, em `127.0.0.1:5432` | Backend no banco de testes; E2E em `test_sigp_e2e`. |
| Docker Compose | stack `sigp_homolog` no ar | Não foi parada nem recriada; `/health/` e a página inicial responderam 200 ao fim. |
| Chromium (Playwright 1.66.0) | instalado | Nenhuma. |
| pre-commit | 4.7.0 | `run --all-files` sem falhas. |

*Adaptações*

- **Roteadores:** o React Router não aceita um roteador dentro de outro. O app deixou de usar `BrowserRouter`: `app/AppRoot.tsx` mostra as guias (um `createMemoryRouter` cada) **ou** um `<Router>` com as rotas públicas e as guardas; `app/address.ts` é o único que escreve na barra de endereço. `PrivateLayout.tsx` e `UnauthorizedRedirect.tsx` saíram.
- **Histórico (depois da revisão independente):** cada entrada do navegador leva a própria posição na pilha (`{sigp}`), inclusive as das telas públicas, e `routerRegistry.ts` acompanha as chaves do histórico de cada guia, porque o roteador em memória não diz onde está. Sem passo na guia ativa, o `address.ts` devolve o navegador à entrada onde estava com `history.go`, sem ler nem escrever a entrada alcançada.
- **Guardas:** `RequireSession` e `RequireOnboarding` decidem sobre as guias inteiras; o `SectionRoute` roda dentro de cada guia e só redireciona a guia ativa.
- **Sidebar:** continua sendo de links com `href`; só o clique com Ctrl/Cmd e o do meio são interceptados.
- **Componentes:** `TabBar` devolve o foco quando a guia focada some e rola até a ativa; `Modal` e `useDocumentTitle` só agem na guia ativa; `ProfilePage` atualiza com os dados novos os campos não mexidos; `SecurityPage` ganhou o subcomponente `PasswordForm`. O `design-system.html` foi regerado porque a marcação da `TabBar` mudou; tokens e aparência não.
- **Cobertura:** o Vitest passou a medir também `src/tabs`.

*Verificações*

Números refeitos depois das correções da revisão independente (abaixo).

- Frontend: ESLint, `prettier --check`, `tsc`, 531 testes no Vitest (antes da sprint, 404). Em `src/lib` e `src/features`: instruções 98,72%, ramos 92,27%, funções e linhas 100%. Com `src/tabs`: 98,36%, 92,88%, 98,58% e 99,63%. Build (JavaScript inicial de 137,82 kB comprimido; antes da sprint, 114,33; limite 200), `design:check`, `api:check`, `check_svg_only` e `npm audit --omit=dev` (zero; o completo segue com 8 achados de desenvolvimento).
- Backend (sem mudança): 296 testes Django (97% de cobertura), `ruff check`, `ruff format --check`, `mypy`, `makemigrations --check` e `pre-commit run --all-files`.
- E2E: 108 casos no Playwright + axe (36 por largura): 106 passaram e 2 foram pulados (o cenário do celular no tablet e no desktop). Rodado no host contra servidores próprios, sem tocar na stack principal: `testserver` em `127.0.0.1:18012` (banco `test_sigp_e2e`, Google simulado) e Vite em `127.0.0.1:15175`, com `E2E_BASE_URL`, `E2E_DJANGO_URL` e `E2E_MAIL_DIR`. O `tabs.spec.ts` repetido três vezes (111 passaram, 6 pulados) não falhou. A CSP em report-only não acusou violação no build com as guias.
- CI: run 51516338822 (2026-12-24, 7 jobs verdes, incluindo o E2E contra a stack do Compose e o build da imagem: https://github.com/LeandroFernandess/SIGP_V3/actions/runs/51516338822).

*Ambiguidades resolvidas*

- **"+" e Alt+T:** sempre uma guia nova no Início, mesmo que já haja outra. A RF18.2 fala em abrir "a seção" pelo "+", mas o botão não tem seção escolhida.
- **Item já aberto:** o clique volta à raiz se a guia ativa já é dele, e senão vai para a guia que o mostra. Com Ctrl/Cmd ou o meio, só as seções do catálogo são focadas; Início e Configurações ganham outra guia, o que permite duas telas de Configurações lado a lado.
- **Rótulo e ícone:** os da tela atual da guia: Início; o nome e o ícone da seção vindos do catálogo ("Seção" até ele chegar); Perfil, Seções, Segurança ou Configurações.
- **Histórico e voltar do navegador:** cada guia tem o seu. Abrir uma tela cria uma entrada no navegador; trocar de guia substitui o endereço. Voltar e avançar movem um passo **só na guia ativa**, mesmo num salto de várias entradas. Se ela não tem para onde ir, o navegador é devolvido à entrada onde estava: nada é consumido nem sobrescrito, e o voltar das outras guias continua valendo. Os históricos não sobrevivem à recarga.
- **Foco nos atalhos:** ativação automática do padrão WAI-ARIA *tabs*. Quando a guia ativa muda e o foco está na barra, no painel que se escondeu ou no `body`, ele vai para o botão da guia ativada (abaixo de 768 px, para a lista suspensa). Um foco fora disso, como num link da sidebar, fica onde está.
- **Rota salva:** o caminho tem de sair igual da normalização de URL do navegador. A guia com `.`, `..`, barra invertida, ou ponto, barra ou barra invertida em percent-encoding é descartada, e não corrigida.
- **Raiz com query ou âncora sem guias salvas:** `/?x=1` e `/#abc` são o próprio Início, numa guia só, e o endereço fica como foi pedido, como em qualquer link direto. Essa guia única não tem fechar.
- **Endereço privado sem guias salvas:** abre o Início e, como segunda guia ativa, o endereço pedido (RF18.1 mantida). Com guias salvas, o endereço vai para a guia que já o mostra ou do mesmo item, senão para a ativa.
- **Endereço desconhecido:** a página 404 inteira, fora das guias.
- **Título:** o da guia ativa.
- **Rolagem:** a da janela é guardada por guia e devolvida na troca.
- **Sair e trocar de conta:** "Sair" apaga o `sessionStorage`; o registro guarda o código do dono, e outra conta começa do zero. Na sessão expirada, as rotas ficam e voltam depois do login.
- **Atalhos:** pelo `event.code`, inclusive dentro de campos; ignorados com modal ou gaveta abertos.
- **Seção desativada:** as guias dela fecham com aviso, mesmo com formulário alterado (os dados da seção já foram apagados). Quem chega à rota depois continua vendo a explicação (CA-03.4). A desativação feita em outra aba do navegador vale quando o catálogo é buscado de novo.
- **Limite:** 8, como na RF18.7.

*Dependências*

- Nenhuma nova.

*Revisão da sprint*

Auto-revisão pelo próprio agente; a revisão independente veio depois, abaixo. Corrigidos nela, cada um com teste que falhava antes: o contador do histórico reiniciava depois de um novo login, e o voltar podia ser lido como avançar; e um endereço com maiúsculas (`/Tarefas`) deixava a página em branco. Treze comportamentos foram quebrados de propósito para confirmar que algum teste falha; os dois que passaram de início (modal em guia oculta e a guia poupada na desativação) ganharam testes.

*Revisão independente (pós-implementação, 2026-12-24)*

Revisão somente leitura sobre `git diff 2e97b43..c6246e4`. Rodou os 296 testes do backend, os 497 do Vitest e o `e2e/tabs.spec.ts` nas três larguras. Achou cinco defeitos reproduzíveis. **Os cinco foram confirmados e corrigidos**, um commit por achado, cada um com teste que falhava antes.

1. **Voltar numa guia sem histórico consumia o de outra (média).**
   - Cenário: Senhas numa guia nova, dali para Configurações, trocar para o Início e usar o Voltar; depois, na guia Configurações, o Voltar ia para `about:blank` em vez de Senhas.
   - Causa: o `popstate` sobrescrevia a entrada alcançada antes de saber se a guia ativa tinha para onde ir.
   - Correção: `app/address.ts` marca a posição de cada entrada e desfaz o movimento; `tabs/routerRegistry.ts` diz se há passo na direção pedida; `tabs/TabsProvider.tsx` perdeu o contador próprio. Vale também para o Avançar e para saltos de várias entradas.
   - Testes (`tabs.test.tsx`): "voltar numa guia sem histórico não consome a entrada de outra", "avançar numa guia sem passo à frente também não consome", "um salto de várias entradas anda um passo na guia e no navegador" e "um segundo voltar antes da correção também é desfeito" (conferido tirando o ramo que ele cobre). E2E: "voltar numa guia sem histórico não consome o de outra (CA-18.5)", que também confere o caso depois de recarregar. O CA-18.5 anterior continua passando.
   - Na releitura do diff, um commit à parte impediu que uma correção interrompida deixasse o destino guardado (sem teste próprio).
2. **Alt+1…8 e Alt+T não moviam o foco (média).**
   - Cenário: com o foco na barra, o Enter seguinte reativava a guia antiga; com o foco num campo, ele caía no `body`.
   - Causa: o atalho só trocava o estado.
   - Correção: `components/TabBar.tsx` leva o foco à guia ativada.
   - Testes (`tabs.test.tsx`): "com o foco na barra, o atalho o leva à guia ativada, e Enter não volta atrás" e "com o foco num campo da guia, o atalho não o deixa no body". Como guardas, "Alt+W num campo, …, leva o foco à guia que ficou" e "um atalho que não muda de guia deixa o foco onde está". E2E: "os atalhos levam o foco à guia ativada (CA-18.8)", com axe.
3. **Rota do `sessionStorage` com `..` passava na validação (baixa).**
   - Cenário: uma guia salva em `/configuracoes/../../entrar` (também com `%2e` ou barras invertidas) levava a `/entrar` ao ser clicada, e o app voltava ao Início. Sem saída da origem.
   - Causa: `isAppPath` compara prefixos de texto, sem normalizar.
   - Correção: `isStablePath` em `tabs/paths.ts`, usado por `tabs/storage.ts`.
   - Testes: "descarta a guia cuja rota o navegador mudaria" e "mantém a rota que o navegador não muda" (`tabs-reducer.test.ts`), "uma guia salva em … não leva para fora do app" (`tabs.test.tsx`) e o E2E "uma rota adulterada no sessionStorage não tira ninguém do app (RF18.8)".
4. **`/?x=1` ou `/#abc` sem guias salvas criavam duas guias Início (baixa).**
   - Causa: `restoreTabs` comparava o endereço inteiro com `/`.
   - Correção: `tabs/storage.ts` compara o destino, e `canClose` (`tabs/reducer.ts`) também, para a guia única não ganhar um "fechar".
   - Testes: "sem nada salvo, … é o próprio Início, numa guia só" (`tabs-reducer.test.ts`) e o E2E "a raiz com query ou âncora abre uma guia só (RF18.1)".
5. **`id="erro-do-formulario"` repetido entre guias (baixa).**
   - Causa: id fixo no `FormError`, com as guias ocultas montadas.
   - Correção: `useId` em `pages/auth/AuthLayout.tsx`. O `FieldError` já recebia o id de quem o chama, e todos os outros já usavam `useId`. Nenhum outro id se repete entre guias (`conteudo` e `menu-lateral` existem uma vez na página).
   - Testes (`tabs.test.tsx`): "duas guias com erro de formulário têm ids distintos" e, como guarda, "Seções e Segurança em duplicata não repetem ids"; os dois conferem também as referências `aria-describedby`, `aria-labelledby` e `aria-controls`.

*Riscos e pendências*

- **Sem confirmação fora do fechamento:** navegar dentro da mesma guia (sidebar ou voltar), recarregar, fechar a aba do navegador ou sair descarta o que não foi salvo. A RF18.6 só pede confirmação ao fechar a guia.
- **Sessão expirada:** as guias voltam, o texto digitado não.
- **Um só histórico no navegador:** numa guia sem histórico, o voltar não atravessa as telas anteriores do SIGP desta aba (o login, por exemplo) para sair dele; só sai quando não há entrada desta página atrás. A correção desfaz o movimento depois que ele acontece, então o endereço pode piscar. E, se uma guia abre uma tela depois de outra ter voltado, o navegador descarta as entradas à frente: o Avançar da segunda fica indisponível.
- **Links dentro das telas:** Ctrl/Cmd+clique num deles abre uma aba do navegador, como em qualquer link. Um link de tela privada para uma rota pública não funcionaria dentro da guia (hoje não há nenhum).
- **Sprint 6:** repetir a J5 com formulários de seção, a CA-18.5 com histórico lista → detalhe e a CA-18.7 criando um item numa lista.
- **Atalhos:** Alt+número e Alt+letra podem colidir com o navegador ou o macOS; a pendência da RF18.10 continua aberta.
- **Não verificado:** aparelho real, Firefox, Safari/iOS e leitor de tela.

---

### Sprint 5 — Foto de perfil, tema e infraestrutura de arquivos privados

**Objetivo:** foto de perfil, tema persistido, troca de senha e a infraestrutura de arquivo privado que Documentos e Exames vão reaproveitar.
**Requisitos:** RF04 (foto e tema), RF05 (Foto e tema, Segurança com troca de senha).
**Bloqueios:** nenhum (D-14 decidida).

- [x] `base/files.py`: `upload_to` com `user_uuid` + `uuid4`, validadores de extensão, tamanho e conteúdo para todos os tipos da D-14 (§15.4: assinatura, Pillow, índice do ZIP sem descompactar, recusa de macro e de SVG), helper de `FileResponse` protegido (attachment e `inline` com `sandbox`) e remoção com `on_commit` — `UploadTo`, `FileValidator`/`validate_upload`, `protected_file_response`, `delete_on_commit` e `reencode_image`, com 64 testes em `base/tests/test_files.py`.
- [x] Decidir e registrar o suporte a HEIC (`pillow-heif`) depois de testar o upload de uma foto pelo iPhone — decidido: aceito em documentos e exames, não na foto de perfil. **Parcial:** testado com HEIF gerado pelo `pillow-heif` no Python 3.15.3; **o upload por um iPhone real não foi feito** `[A VALIDAR]` (seção 4).
- [x] Endpoints de foto (enviar, trocar, remover) com regravação Pillow (≤ 512 px, sem EXIF) e endpoint protegido do avatar — `GET`, `POST` e `DELETE /api/v1/me/avatar/`, com 26 testes em `accounts/tests/test_avatar_api.py`.
- [x] Componente de upload com prévia, aviso de tamanho e tipo antes do envio — `components/ImageUpload.tsx`, na galeria do design system, coberto no Vitest e no E2E.
- [x] Escolha de tema em Configurações (persistida e aplicada em todas as guias) — Configurações → Foto e tema e botão da topbar gravam `User.theme`; E2E com duas guias, recarregamento e segundo navegador.
- [x] Troca de senha (`PasswordChangeForm`) para contas com senha — `POST /api/v1/auth/password/change/` e "Trocar senha" em Segurança (14 testes de API, Vitest e E2E); a senha nova igual à atual é recusada (CA-05.3, ajuste pós-entrega).
- [x] Garantir que nenhuma rota `/media/` existe (nem com `DEBUG=True`) e configurar os limites de upload — `base/tests/test_media.py` (`GET` e `HEAD` com `DEBUG` ligado e desligado); foto 2 MB, documentos 10 MB, requisição 12 MB.
- [x] **Testes:** CA-04.1 a CA-04.4, CA-05.1, CA-05.3, CA-11.3; testes unitários dos validadores com um arquivo válido e um inválido de cada tipo; o avatar de B é inacessível para A; E2E de troca de foto e tema — 412 testes Django, 573 no Vitest e 115 no Playwright + axe (2 pulados, só de celular).
- [x] README: onde ficam os arquivos e por que não há `/media/` — seção "Arquivos privados", com o uso de `base/files.py` pelas próximas apps.

**Entrega:** perfil completo e infraestrutura de arquivos pronta. **Verificada localmente em 2026-12-24** (host, E2E com `testserver` e Vite em portas próprias) e no CI (run 51628354977, 2026-12-24, 7 jobs verdes: https://github.com/LeandroFernandess/SIGP_V3/actions/runs/51628354977). Revisão independente feita em 2026-12-24, com 1 achado médio e 5 baixos confirmados e corrigidos. A validação visual do autor em 2026-12-24 aprovou o conjunto e apontou que a troca de senha aceitava repetir a senha atual; corrigido no ajuste pós-entrega abaixo (CI run 51636585870).

**Decisões da execução (Sprint 5):** executada em 2026-12-24 na mesma VPS Linux das sprints anteriores.

*Ambiente (seção 0)*

| Ferramenta | Encontrado | Ação |
|---|---|---|
| Python | 3.15.3 na `.venv` | `pillow-heif` 1.9.0 instalado na `.venv` a partir da wheel fornecida pelo autor e registrado em `requirements.txt`; `pip check` sem conflitos. Nada no sistema. |
| Node.js / npm | 26.15.1 / 12.2.2 | Mantidos. `package.json` e `package-lock.json` não mudaram. |
| PostgreSQL | 18.7 do sistema, em `127.0.0.1:5432` | Migrações `accounts.0003_user_avatar` e `0004_alter_user_avatar` aplicadas no banco `sigp`. Testes em `test_sigp` e `test_sigp_e2e`. |
| Docker + Compose | 29.10.2 / v5.8.1 | Imagem `app` reconstruída (para o `pillow-heif`) e contêiner recriado, sem apagar volumes; migração aplicada. `app` e `frontend` parados e religados uma vez para o E2E padrão. |
| Chromium (Playwright 1.66.0) | instalado | Nenhuma. |

*API*

- **Foto:** campo `User.avatar` (migrações `accounts.0003_user_avatar` e `0004_alter_user_avatar`, esta só do validator do campo). `GET /api/v1/me/avatar/` entrega só a própria (`inline`, `private, no-store`, `nosniff`; 404 sem foto); `POST` (`multipart`, campo `avatar`) envia ou troca; `DELETE` remove e é idempotente. Os dois últimos respondem 200 com o perfil. Não há rota por usuário nem por arquivo, e o admin não mostra o campo.
- **`avatar_url` e versão:** `GET /api/v1/me/` e o `user` da `session/` trazem `avatar_url` (`/api/v1/me/avatar/?v=<uuid do arquivo>`, ou `null`). O `v` muda a cada foto.
- **Tema:** sem rota nova: `PATCH /api/v1/me/` aceita `theme` (`light` ou `dark`), e `me/` e `session/` o devolvem. O `PATCH` passou a gravar só as colunas enviadas.
- **Senha:** `POST /api/v1/auth/password/change/` com `current_password`, `new_password` e `new_password_confirm`; 204. Erros nos campos; conta sem senha recebe 400 `password_not_set`.

*Foto regravada*

- Sempre **WebP** (qualidade 85), lado maior até 512 px, sem ampliar. A orientação do EXIF é aplicada e a transparência preservada; de uma imagem animada fica o primeiro quadro.
- A foto vai até **16 megapixels**. Para gastar menos memória, a orientação é aplicada no próprio objeto e a imagem só é convertida quando o modo muda. Pico por regravação, medido em processo separado (16 MP, imagem lisa, cerca de 45 MiB já antes da chamada): PNG e JPEG, de 229 para ~117 MiB; PNG RGBA, 178 MiB; JPEG girado pelo EXIF, 169 MiB; WebP, 293 MiB. Em 50 MP o PNG chegava a 618 MiB e agora é recusado antes de decodificar.
- Sai **todo metadado**, inclusive o perfil de cor: uma foto em Display P3 (comum em celular) pode perder um pouco de saturação, porque não há conversão de cor.

*Arquivos (`base/files.py`)*

- Caminho `users/<user_uuid>/<section>/<uuid4>.<ext>`. `validate_upload` devolve a extensão; `FileValidator("exam" | "document" | "avatar")` serve a campos de model.
- **Pixels:** a foto é recusada acima de 16 megapixels; imagens de documentos e exames, acima de 50 (só passam pelo `verify`, sem decodificar). O `User.avatar` leva o `FileValidator("avatar")`, para o que não passar pelo serializer.
- **CSV:** UTF-8 ou Windows-1252, que inclui o Latin-1 e o CSV do Excel (`€`, aspas curvas, travessão), sem bytes nulos, sem caracteres de controle (exceto tab/CR/LF) e sem começar com `<` (no texto inteiro, depois do BOM e dos espaços). Bytes que nem o Windows-1252 define (0x81, 0x8D, 0x8F, 0x90, 0x9D) são recusados.
- **ZIP:** os nomes das entradas são normalizados antes das checagens; caminho absoluto ou com `..` é recusado. Além do `vbaProject.bin`, no ODS é macro tudo em `Basic/` e `Scripts/`, menos os índices `script-lc.xml` e `script-lb.xml`, e há de haver um só `mimetype`.
- `Image.verify()` não garante imagem íntegra: um JPEG, GIF, AVIF ou HEIC cortado pode passar nos documentos e exames; PNG e WebP cortados em 90% foram recusados. No HEIC e no AVIF, o resultado muda com a imagem. A foto de perfil é decodificada, e a que perdeu pixels é recusada.
- A resposta protegida usa o `Content-Type` da extensão gravada pelo servidor; `sandbox=True` acrescenta `Content-Security-Policy: sandbox`. O `sandbox` só tem teste unitário: nenhuma rota o usa ainda.

*HEIC (decidido)*

- Aceito em **documentos e exames**; não na foto de perfil, que segue JPEG, PNG e WebP.
- Evidência: `pillow-heif` 1.9.0 (libheif 1.23.7) importa no Python 3.15.3 e na imagem do `app`; nos testes, HEIF válido passa no validador, e texto ou só o cabeçalho são recusados; um HEIF cortado, porém, pode passar no validador (ver *Arquivos*); o AVIF continua aberto pelo próprio Pillow.
- **Não testado:** foto de um iPhone real, e o que o Safari envia (costuma converter para JPEG) `[A VALIDAR]`.

*Limites*

- Foto 2 MB, documentos e exames 10 MB, constantes em `base/files.py`.
- Requisição inteira: 12 MB. Como o Django não limita o tamanho dos arquivos (`DATA_UPLOAD_MAX_MEMORY_SIZE` não os conta), `base.middleware.RequestSizeLimitMiddleware` responde 413 `request_too_large` pelo `Content-Length`, sem ler o corpo. As duas opções do Django também valem 12 MB.
- Não há `MEDIA_URL` nem rota `/media/`; o Vite repassa `/media/` ao Django, para o 404 ser o dele.

*Tema*

- O botão da topbar e a chave "Tema escuro" aplicam na hora em todas as guias; com sessão, gravam na conta, uma gravação de cada vez e na ordem dos cliques.
- Se a última gravação falhar, a tela volta ao último tema que o servidor confirmou e avisa.
- **No login** vale o tema da conta, mesmo que o navegador mostrasse outro. **Ao sair**, o navegador continua com o último (cookie). Sem sessão, só o cookie muda.
- A conta nova nasce clara, mesmo que o visitante tivesse escolhido o escuro antes do cadastro.

*Troca de senha*

- Só para conta com senha utilizável; a conta só Google continua em "Definir senha".
- A sessão atual continua (`update_session_auth_hash`); as outras sessões da conta caem. A confirmação recente (vincular e desvincular) é esquecida.
- Limite de tentativas: o do login (mesmo código e endereço). Senha atual errada conta; a certa zera o contador do código, mesmo que a nova seja recusada.
- A senha nova precisa ser diferente da atual; repetir a atual é recusado no campo `new_password` (CA-05.3).

*Ajuste pós-entrega (decisão do autor, 2026-12-24)*

- **A troca de senha recusa a senha nova igual à atual** (RF05.4, CA-05.3): o autor apontou na validação visual que repetir a senha atual era aceito.
- **Backend:** `accounts/services.py::change_password` confere a senha atual primeiro; com ela certa, recusa a nova igual (`user.check_password`) com 400 no campo `new_password` ("A nova senha deve ser diferente da senha atual."), sem gravar e sem contar tentativa. O contrato OpenAPI atualizou a descrição da rota.
- **Testes e verificação:** 412 testes Django (3 novos em `accounts/tests/test_password_change_api.py`), 573 no Vitest (1 novo em `frontend/src/tests/security-page.test.tsx`) e o E2E do perfil (9/9 nas três larguras, com a tentativa de repetir a senha); `ruff`, `ruff format`, `mypy`, `makemigrations --check`, `pre-commit`, ESLint, Prettier, `tsc`, build, `api:check`, `design:check` e `check_svg_only` limpos. CI do push (commit c78a6c8, HEAD 6701211): run 51636585870 (2026-12-24, 7 jobs verdes: https://github.com/LeandroFernandess/SIGP_V3/actions/runs/51636585870).
- **Também:** `base/tests/test_files.py` deixou de falhar quando o UUID aleatório do caminho continha "42" (o teste compara o nome inteiro com o pk, commit 6701211).

*Adaptações*

- **Configurações:** o cartão "Aparência" saiu; a chave do tema está em `/configuracoes/foto-e-tema`, com cartão próprio "Foto e tema". O Perfil mostra o avatar e o atalho para essa tela.
- **Componentes:** `ImageUpload` é novo (galeria e `design-system.html` regenerado, ícone `upload`); o `Avatar` cai nas iniciais se a imagem não carregar.
- **E2E:** o teste de layout grava o tema na conta (o cookie não vence com sessão); a J3c procura o formulário "Trocar senha"; o `playwright.config.ts` passou a usar `MEDIA_ROOT` temporário, porque o `testserver` escrevia na `media/` do projeto.

*Verificações*

- Backend: `ruff check`, `ruff format --check`, `mypy`, `check`, `check --deploy` com `DEBUG=False`, `makemigrations --check`, 409 testes Django (98% de cobertura), `pip check`, `pip-audit` (só o CVE já ignorado) e drift do contrato (`spectacular --validate --fail-on-warn` e `api:check`).
- Frontend: ESLint, `prettier --check`, `tsc`, 572 testes no Vitest (`src/lib` e `src/features`: instruções 98,35%, ramos 92%, funções 98,68%, linhas 99,66%; `src/tabs`: 98,05%, 93,47%, 97,34% e 99,3%), build (JavaScript inicial de 140,04 kB comprimido, limite 200 kB), `design:check`, `check_svg_only` e `npm audit --omit=dev` (zero; o completo acusa 8 achados em dependências de desenvolvimento, 6 moderados e 2 altos).
- E2E: 115 testes no Playwright + axe em 375, 768 e 1280 px passaram e 2 foram pulados (só de celular), no host: `testserver` em `127.0.0.1:18012` (banco `test_sigp_e2e`, `MEDIA_ROOT` temporário, Google simulado) e Vite em `127.0.0.1:15175`, com `spa-shell.spec.ts` contra o build servido pelo Django. Depois do ajuste no `playwright.config.ts`, `profile.spec.ts` e `spa-shell.spec.ts` também passaram (15/15) na configuração padrão.
- Visual: capturas em 375 px (claro) e 1280 px (escuro) de Foto e tema, Segurança e Perfil.
- Depois das correções da revisão independente, o E2E não foi repetido: elas mexem no backend e nos documentos.
- **CI:** run 51628354977 (2026-12-24, 7 jobs verdes, incluindo o E2E contra a stack do Compose e o build da imagem: https://github.com/LeandroFernandess/SIGP_V3/actions/runs/51628354977).

*Ambiguidades resolvidas*

- **Remover foto** pede confirmação (`ConfirmModal`), sem digitar texto.
- **`DELETE` sem foto** responde 200, como a remoção.
- **Recusa antes do envio:** a tela confere extensão e tamanho; o conteúdo, só a API.

*Dependências*

- Backend: `pillow-heif` 1.9.0. Nenhuma no frontend.

*Revisão da sprint*

Auto-revisão pelo próprio agente. Encontrado e corrigido pelos testes e por ela: o contrato declarava 204 para o `DELETE` da foto, que responde 200; o tema não voltava quando a falha chegava antes de a tela ser redesenhada; o foco se perdia depois de remover a foto (o diálogo o devolvia a um botão que já não existia); havia um vão no formulário "Trocar senha"; e o E2E escrevia na `media/` do projeto.

*Revisão independente (pós-implementação, 2026-12-24)*

Revisão somente leitura sobre `git diff bc786f7..2c7605d` (os oito commits da sprint), com um subagente independente que rodou 122 testes Django focados e os 572 do Vitest, `manage.py check`, `makemigrations --check --dry-run`, `spectacular --validate --fail-on-warn` (sem diferença em `schema.yml`), `ruff`, `mypy`, `tsc`, ESLint, `design:check`, `check_svg_only`, `pip check` e `pip-audit`; sondou limites de upload (Content-Length ausente, mentiroso, negativo, chunked), cabeçalhos de resposta, sessão, `/media/` com `DEBUG` ligado e desligado e o avatar entre duas contas. Não achou nada crítico nem alto. Achou **1 médio e 5 baixos**; os seis foram confirmados e corrigidos (commits 71bdcd1, 8f5599b, 2d517c9, 4a35823, 525d05e e 2ba79fa), com teste que falhava antes quando é código. Depois, um ajuste à parte (0f2fa7d) passou a aceitar o CSV do Excel em Windows-1252, que a primeira correção do CSV tinha passado a recusar.

1. **Foto de 50 megapixels decodificada em memória, ~650 MB por envio, sem limite de frequência (média).**
   - Cenário: um PNG sólido 8000×6250 de 158 KB passava e a regravação gastava 0,85 s e ~653 MiB (medição do revisor); a minha, com o código anterior, deu ~809 MiB. O endpoint aceita qualquer conta autenticada.
   - Causa: teto único de 50 MP para todas as imagens e a regravação fazendo cópias (`load`, `exif_transpose` sem `in_place`, `convert` mesmo em RGB).
   - Correção: teto por política em `base/files.py` — **16 MP na foto**, 50 MP em documentos e exames (que só passam pelo `verify`, sem decodificar); `reencode_image` aplica o EXIF com `in_place=True`, só converte quando o modo muda e fecha o `source`. Medido em processo separado: PNG 16 MP 229 → 117 MiB, JPEG 16 MP 229 → 118, PNG RGBA 239 → 178, JPEG girado pelo EXIF 230 → 169, WebP 16 MP 354 → 293; PNG 50 MP recusado na foto (46 MiB) e, como documento, 45 MiB (só `verify`).
   - Testes (`base/tests/test_files.py`): 12 MP passa, acima de 16 MP é recusado na foto e aceito em documento/exame, documentos acima de 50 MP recusados, transparência e `I;16` preservados. **Fica:** sem limite de frequência (risco abaixo); foto acima de 16 MP, como as do modo de alta resolução de alguns celulares, é recusada.
2. **Checagem de CSV contornável (baixa).**
   - Cenário: `b" " * 1500 + b"<html>…"`, `b"<body><img …>"` e `bytes(range(1, 256))` passavam como CSV.
   - Causa: recorte em 1024 caracteres antes de remover espaços, lista de tags curta e `latin-1` aceitando qualquer byte.
   - Correção: o texto inteiro é checado; começar por `<` (depois dos espaços) é recusado; caracteres de controle fora tab/CR/LF são recusados; o BOM sai antes da decodificação. Bytes indefinidos no Windows-1252 (0x81, 0x8D, 0x8F, 0x90, 0x9D) são recusados.
   - Testes: espaços longos + marcação, `<body>`, binário de 1 a 255, BOM com byte fora do UTF-8, e CSV UTF-8, Latin-1, Windows-1252 do Excel (`€`, aspas curvas, travessão) e com `<` no meio do campo aceitos.
3. **Macro no ZIP detectada por nome cru (baixa).**
   - Cenário: `./Basic/Standard/Module1.xml`, `Basic/Module1.xml`, `Basic/Standard/Sub/Module1.xml` e `word\vbaProject.bin` passavam; ODS com dois `mimetype` (um inválido e um válido) era aceito.
   - Correção: os nomes são normalizados (`\` → `/`, sem `./` nem `//`, minúsculas); caminho absoluto ou com `..` é recusado; é macro qualquer `vbaProject.bin` e, no ODS, tudo em `Basic/` e `Scripts/`, menos os índices `basic/script-lc.xml` e `basic/<lib>/script-lb.xml`; exige-se um só `mimetype`; a entrada principal é procurada pelo nome normalizado. O teste do ODS sem macro continua passando.
   - Testes: os quatro casos do revisor, nome com `..`, `mimetype` duplicado; entrada principal, zip bomb e os testes existentes mantidos.
4. **`User.avatar` sem validator no model (baixa).**
   - Causa: a validação existia só no serializer; um ModelForm ou atribuição direta escaparia.
   - Correção: `validators=[FileValidator("avatar")]` no campo e migração `accounts.0004_alter_user_avatar` (sem SQL, aplicada no host e no Compose).
   - Testes: `full_clean()` aceita o avatar regravado e recusa `.png` que é texto, SVG e arquivo acima de 2 MB; `save()` não valida.
5. **`Image.verify()` não garante imagem íntegra (baixa).**
   - Evidência: JPEG, GIF, AVIF e HEIC cortados em 90% passaram pelo validador; PNG e WebP cortados em 90% foram recusados. A foto de perfil é decodificada e recusa a cortada.
   - Decisão: não decodificar documentos/exames (traz de volta o custo de memória do item 1); a limitação passou a ser documentada assim no PRD e no README (antes só citava JPEG). Sem mudança de código.
6. **Licença do `pillow-heif` mal descrita no README e no `requirements.txt` (baixa).**
   - O código é BSD-3 e a wheel é declarada GPLv2 por embutir libheif e libde265 (LGPLv3) e x265 (GPLv2); o README dizia "libheif e x265 sob GPLv2" e o `requirements.txt` omitia o libde265. Ambos alinhados ao PRD e ao `LICENSES_bundled.txt`.

Depois das correções: 409 testes Django (98% de cobertura; `base/tests/test_files.py` de 49 para 64, `accounts/tests/test_avatar_api.py` de 21 para 26), 572 no Vitest, `ruff`, `mypy`, `makemigrations --check`, `pre-commit --all-files`, contrato sem diferença, frontend sem mudança. O E2E não foi repetido depois das correções (backend e documentos).

*Riscos e pendências*

- **iPhone real (HEIC)** e **PDF com `sandbox` em Chrome, Safari e Firefox:** `[A VALIDAR]`.
- **Documentos e exames:** os validadores e a resposta protegida só têm testes unitários; as rotas chegam nas Sprints 9 e 9B. A checagem não é antivírus (R21).
- **Licença:** a wheel do `pillow-heif` é GPLv2. O uso no servidor não distribui nada; distribuir a imagem Docker traria obrigações. As bibliotecas nativas dentro dela (libheif, libde265, x265) não são vistas pelo `pip-audit`.
- **Envio de foto** continua sem limite de frequência. Uma foto de até 16 megapixels é decodificada em memória (até ~293 MiB por envio, no WebP); documentos e exames, até 50 megapixels, só passam pelo `verify`.
- **Troca de senha** não avisa por e-mail.
- **Pillow, CVE-2026-137940** (revisto em 2026-12-24): o `pip-audit` não aponta versão corrigida; a exceção continua.
- **Produção:** o proxy precisa do teto de 12 MB (Sprint 13).
- Limite de 2 MB da foto segue `[A VALIDAR]` (RF04.2).
- **Não verificado:** aparelho real, Firefox, Safari/iOS e leitor de tela.

---

### Sprint 5B — Finanças (Open Finance via Pluggy Passport)

**Objetivo:** seção `finances` ("Finanças") visível só para o `SIGP01`, com espelho local dos dados do Open Finance do próprio autor lidos do Pluggy Passport.
**Requisitos:** RF24, RF03 (catálogo por dono), RF23.3 (fora do admin), RNF15.
**Bloqueios:** nenhum (D-40 decidida).

- [x] Configuração: `PLUGGY_CLIENT_ID`, `PLUGGY_CLIENT_SECRET`, `PLUGGY_ITEM_ID` e `FINANCES_OWNER_CODE` no `.env`/secrets e no `.env.example` (só placeholders); sem as credenciais a seção fica indisponível. — `core/settings.py` (as quatro variáveis, `NOME_FILE`, padrão `SIGP01`) e `.env.example`; sem as três credenciais, 503 `finances_not_configured` (`finances/permissions.py`, `finances/tests/test_access.py`, `base/tests/test_settings.py`).
- [x] `sections/registry.py` e `SectionPreference`: seção `finances` restrita ao `SIGP01` (fora do catálogo, do onboarding, das configurações e da sidebar dos demais; 404 na API); app `finances` com models `OwnedModel` (seção 10.2), migração e `section_data.py` para impacto e purga (D-09). — `Section(owner_only=True)` e `is_section_owner` em `sections/registry.py` e `sections/services.py`; app `finances` com quatro models `OwnedModel`, migrações `finances.0001_initial` e `sections.0002_alter_sectionpreference_section_key` e `section_data.py`; testes `test_access.py`, `test_models.py`, `test_section_data.py` e `e2e/finances-access.spec.ts`.
- [x] Adaptador `finances/providers/pluggy_passport.py`: `POST /auth` (`apiKey` de 2 h em memória, renovação em 401), `GET /accounts?itemId`, `GET /v2/transactions?accountId` com cursor `next` e `GET /bills?accountId`; filtro local por `creditCardMetadata.billId`; timeout, retry curto, HTTP 423 como limite operacional, sem logar segredo, valor ou descrição. — `finances/providers/` (`pluggy_passport.py`, `records.py`, `errors.py` e `pluggy_simulator.py`); `test_provider.py` (inclui um servidor HTTP local de verdade) e `test_simulator.py`.
- [x] `finances/sync.py` e `manage.py sync_finances`: tudo ou nada, upsert idempotente por id do provedor, vínculo da transação à fatura por `billId`, `FinanceSyncState` e comando para o cron diário; `POST /api/v1/finances/sync/` com trava de 5 minutos (429 com o tempo restante). — `finances/sync.py`, `management/commands/sync_finances.py` e a carência em `services.py`; `test_sync.py`, `test_command.py` e `test_api.py`.
- [x] API `/api/v1/finances/`: `summary/`, `accounts/`, `transactions/` (filtros por conta, período, texto, status e final; paginado de 20 em 20), `bills/`, `bills/<id>/`, `installments/` e `sync/`; só o `SIGP01`, com onboarding e seção ativa; outro usuário recebe 404. — `views.py`, `serializers.py`, `urls.py` e `permissions.py`, no `schema.yml`; `test_api.py`, `test_access.py` e as rotas em `base/tests/test_api_permissions.py`.
- [x] Regras do RF24: total da fatura por `totalAmount`; fatura aberta estimada pela soma das `PENDING` sem `billId` ao lado do saldo devedor; sinais normalizados guardando valor e tipo originais; parcelamentos agrupados por heurística e rotulados "agrupamento provável"; finais de cartão e cartão inativo; `Decimal` e formatos pt-BR. — `services.py`, `records.py` e `features/finances/format.ts`; `test_services.py`, `test_sync.py`, `test_api.py` e `tests/finances.test.tsx`.
- [x] Tela `/financas` nas quatro guias (Visão geral, Extrato, Cartões, Parcelamentos), botão "Atualizar", estados vazio, erro e carregando, só tokens do design system e SVG, 375 e 1280 px. — `pages/FinancesPage.tsx` e `features/finances/`; `tests/finances.test.tsx` (29 casos) e a J17 em 375, 768 e 1280 px.
- [x] Exportação e exclusão da conta (RF17) e purga ao desativar a seção (D-09) incluindo as tabelas de Finanças; registrar a inclusão na Sprint 11 se o RF17 ainda não existir. — a purga ao desativar está em `section_data.py`; o RF17 ainda não existe, e a inclusão das tabelas foi registrada na Sprint 11.
- [x] **Testes:** CA-24.1 a CA-24.16; adaptador contra HTTP simulado (cursor, 401, 423, timeout, 500); sync idempotente e tudo ou nada; permissões (outro usuário 404, seção inativa, onboarding); resposta sem CPF nem número completo; E2E J17 com a Pluggy simulada (375, 768 e 1280 px, axe). — cada CA é citado nos testes de `finances/tests/`, `tests/finances.test.tsx` ou `e2e/finances*.spec.ts`; J17 em `e2e/finances.spec.ts`. Números em *Verificações*.
- [x] README: seção Finanças, variáveis da Pluggy Passport, comando `sync_finances`, limitações (um CPF, fatura aberta estimada, 12 meses, secret de 180 dias). — seção "Finanças", tabela de variáveis, comando, cron, E2E e estrutura.

**Decisões da execução (Sprint 5B):** executada em 2026-12-24 na mesma VPS Linux das sprints anteriores e publicada no repositório `SIGP_V3` (commits `faf1d62` a `efa09de`).

*Ambiente (seção 0)*

| Ferramenta | Encontrado | Ação |
|---|---|---|
| Python | 3.15.3 na `.venv` | Nada instalado; `requirements*.txt` não mudaram (`requests` 2.34.2 já estava). |
| Node.js / npm | 26.15.1 / 12.2.2 | Mantidos. `package.json` e `package-lock.json` não mudaram. |
| Docker | stack `sigp_homolog` no ar | Não foi tocada durante a execução; no fim, `docker compose up -d app` recriou o `app` com o `docker-compose.yml` novo e aplicou `finances.0001_initial` e `sections.0002` no banco dela (`showmigrations` confirmou; `/health/` e o Vite responderam 200). |
| PostgreSQL do host | 18, porta 5432 | Migrações `finances.0001_initial` e `sections.0002` aplicadas em `sigp`. |
| Pluggy | credenciais no `.env` | Nenhuma chamada real: testes e E2E usam HTTP simulado. |

*API*

- Rotas da seção 24, regra 12, em `/api/v1/finances/`. `accounts/` devolve a lista inteira (são poucas contas, de um item); `transactions/`, `bills/` e `installments/` paginam de 20 em 20.
- Valores saem como texto decimal, com o sinal original; a tela normaliza. `summary/` leva a situação da sincronização, e a SPA não precisa de `GET sync/`.
- `POST sync/` é síncrono: 409 `sync_in_progress`, 429 `sync_rate_limited` com `Retry-After`, 502 (provedor), 503 (`provider_rate_limited` no 423, ou `finances_not_configured`), 504 (tempo limite) e 500 em erro interno. A tentativa conta para a carência mesmo quando o provedor falha.
- Outro usuário recebe 404 antes de qualquer outra conferência; a ordem das permissões é sessão, dono, onboarding, seção ativa e configuração.

*Restrição ao dono*

- `Section.owner_only` no catálogo; "dono" é superusuário **e** código igual a `FINANCES_OWNER_CODE`. O mesmo teste filtra catálogo, onboarding, impacto, ativação, gravação e purga.
- Na SPA, a seção fora do catálogo já cai no 404; o rótulo da guia interna passou a dizer "Página não encontrada" nesse caso.

*Adaptador Pluggy*

- HTTP direto com `requests` 2.34.2, **sem** `pluggy_sdk` e sem dependência nova. `apiKey` em memória, renovada 5 minutos antes das 2 h e uma vez em 401; `(5 s, 30 s)` de tempo limite; 2 tentativas em rede, 429 e 5xx; 423 não repete; sem redirecionamento; o log de URL do `urllib3` é filtrado. A paginação é sempre da conta pedida: um `next` com outro `accountId` é resposta inesperada.
- Só entram no espelho os campos listados. Nas descrições, categorias e nomes de conta, o nome do titular e CPF, CNPJ, número de cartão, conta e sequências de 8 ou mais dígitos viram "titular" ou "***" (nos dados do teste com o Santander, 13 de 1.058 descrições tinham o nome completo).

*Sincronização*

- Busca tudo, depois grava numa única `section_write`; nunca apaga. Uma fatura gravada nunca muda de cartão. Trava por usuário no cache (10 min) e estado `RUNNING`, que a tela mostra como interrompido depois de 10 minutos.
- O comando exige a seção ativa (D-09), não usa a carência do botão e sai com código diferente de zero em erro.

*Frontend*

- Quatro guias WAI-ARIA dentro da tela, montadas na primeira visita, para guardar filtros e página. Filtros do extrato são enviados pelo botão "Filtrar".
- A barra de guias quebra em duas linhas em 375 px, sem rolagem horizontal.
- Ilustração `finances.svg`, ícone `landmark` e `design-system.html` regenerado.

*Testes e E2E*

- `frontend/e2e/empty-fixture.json` foi trocado por `finances-owner.json`, conta superusuária com senha fictícia.
- O dono do E2E é **`SIGP9999`**, e não `SIGP99` como no roteiro da execução: a suíte cria mais de 99 contas, a sequence chegava a `SIGP99` e um cadastro respondia 500. A falha apareceu na primeira rodada completa e está reproduzida em `finances/tests/test_e2e_fixture.py`.
- A J17 usa uma conta só, então roda uma vez, no projeto `financas-dono`, conferindo cada tela nas três larguras; sem nova tentativa (a carência de 5 minutos a derrubaria). O CA-24.1 roda nos três projetos de largura.
- Uma rodada completa acusou 59 px de rolagem horizontal na J17 em 375 px: a medição saía antes de a sidebar virar gaveta (o trace mostra a medida antes do primeiro quadro na largura nova; com a tela assentada dá 0). A J17 passou a esperar o layout; depois disso, a suíte completa passou e a J17 passou mais três vezes, cada uma num banco novo.

*Verificações*

- Backend: 689 testes depois das correções da revisão (681 na execução; 507 antes da sprint); cobertura 98% no total, `finances` 99%, `sections` 98%, `accounts` 98%, `base` 98%, `core` 91%, `todos`, `shopping` e `dashboard` 100%.
- Depois das correções da revisão, limpos de novo: `ruff check`, `ruff format --check`, `mypy`, `check`, `makemigrations --check` (nenhuma migração nova), `spectacular --validate --fail-on-warn` (`schema.yml` sem diferença), `check_svg_only.py` e `pre-commit run --all-files`. O frontend não mudou, e o Vitest e o E2E **não** foram repetidos: os números abaixo são os da execução. O retrato lido da Pluggy simulada, que alimenta o E2E, saiu idêntico ao de antes das correções.
- Frontend: 660 testes no Vitest (antes, 629); cobertura 98,28% de instruções e 90,84% de ramos (`features/finances`: 96,29% e 87,94%).
- E2E: 137 passaram, 2 pulados (os de antes) e nenhuma falha, no host, com `testserver` e Vite em portas próprias.
- JS inicial: 150,09 kB com gzip (antes, 145,42; teto de 200).
- Limpos: `ruff`, `mypy`, `check`, `makemigrations --check`, `spectacular --validate --fail-on-warn`, `api:check`, ESLint, Prettier, `tsc`, `design:check`, `check_svg_only.py` e `pre-commit`.
- **CI:** run 51691795859 (2026-12-24, 7 jobs verdes no commit `efa09de`: frontend, backend, Drift do contrato, Interface só em SVG, E2E contra a stack do Compose com a fixture do dono carregada por `loaddata`, gitleaks e build da imagem: https://github.com/LeandroFernandess/SIGP_V3/actions/runs/51691795859). Antes, o run 51683363277 falhou só no backend porque o teste do gate da Pluggy herdava `GOOGLE_OAUTH_SIMULATED=true` do ambiente da etapa; corrigido em `0a94c31` (o `load_settings` isola os dois simuladores; teste local sob `GOOGLE_OAUTH_SIMULATED=true` e run 51684294021 verde nos 7 jobs). O run 51688579406, de um commit só de documentação, falhou no E2E pelo teste de tema escuro (`lists.spec.ts`: o axe pegou a cor no meio da transição, 1,05:1, quando o tema chega da sessão no Vite e a primeira pintura nasce clara); corrigido em `efa09de` (o helper `setAccountTheme` também grava o cookie `sigp_theme`, como o app faz ao trocar o tema; 6 repetições locais do teste e a suíte inteira passaram, 137 e 2 pulados).
- **Não verificado:** a Pluggy real, o confronto com o app do banco, aparelho real, Firefox, Safari/iOS e leitor de tela.
- **Validado pelo autor em 2026-12-25:** o sync com a Pluggy real funcionou e o autor conferiu os dados; ele apontou que o espelho não trazia investimentos nem empréstimos, o que gerou a Sprint 5C (D-41).

*Ambiguidades resolvidas*

- Compra em moeda estrangeira (13 no teste): grava o valor de `amountInAccountCurrency`, em reais.
- Fatura aberta estimada: seguida à letra (todas as `PENDING` sem `billId`), o que inclui parcelas futuras; a explicação na tela diz isso. Ver *Riscos e pendências*.
- Cartão inativo: `BLOCKED`/`CANCELLED`, ou sem transações na leitura e com limite de até R$ 1,00.
- Parcelas: a "paga" é o número da última `POSTED`; "prevista" é a `PENDING` com data à frente.
- Id de fatura repetido em outro cartão (decidido nas correções da revisão): o sync inteiro falha com `provider_bad_response` e o espelho não muda, em vez de gravar e deixar o lançamento sem fatura. Escolher qual dos dois cartões é o dono seria adivinhar. Lançamento que aponta para a fatura de outro cartão fica sem fatura, como já ficava.

*Dependências*

Nenhuma nova.

*Revisão da sprint*

Auto-revisão pelo próprio agente executor; a revisão independente está abaixo. Os CA-24.1 a 24.16 têm teste; não há `admin.py` em `finances`, rota em `/media/`, cor literal, raster, `TODO` nem teste pulado novo; a busca pelos segredos do `.env` e pelos identificadores do teste real não achou ocorrência nos arquivos versionados. Achado e corrigido na própria execução: a colisão do código da conta do E2E.

*Revisão independente (pós-implementação, 2026-12-24)*

Subagente somente leitura sobre `d12a71d..143681b`, no escopo de revisão de código e de segurança. Nenhum achado crítico ou alto; confirmou os requisitos principais (RF24.1/CA-24.1, ordem das permissões, dados pessoais e segredos, sync, models, API, frontend e CI/fixture). Achou 1 médio e 3 baixos, todos corrigidos em commits locais, com teste que falhava antes:

- **Médio, fatura trocava de cartão** (`9df955a`): um `billId` repetido em outra conta sobrescrevia o `account` da fatura e deixava lançamentos de um cartão ligados à fatura de outro. A conta agora só é definida na criação, e a repetição falha o sync (ver *Ambiguidades resolvidas*). O achado citava também o vínculo sem conferência de conta; essa parte já era garantida, porque só as faturas da conta eram consultadas. A conferência passou a ficar explícita no ponto do vínculo, com um teste que passa antes e depois e falha se as duas proteções saírem.
- **Baixo, categoria sem filtro** (`e4645c7`): nome do titular e CPF no campo `category` eram gravados e devolvidos (RF24.11, CA-24.13).
- **Baixo, nome cortado e documento com espaços** (`53765e2`): "PIX JOAO DA" (ou "JOAO D") e "CPF 123 456 789 01" passavam. Nome que acaba num conector no fim do texto é escondido, e CPF e CNPJ valem com espaço, ponto ou hífen. Os padrões novos rodam à parte dos antigos e se esconde a união dos trechos: numa alternação única, a primeira versão da correção deixava sobrar o dígito verificador de uma conta, o que apareceu numa comparação com entradas aleatórias contra o padrão antigo.
- **Baixo, `next` trocava a conta** (`bd4eb10`): a query do `next` sobrescrevia `accountId`, e os lançamentos de outra conta eram atribuídos à conta em leitura.

As verificações do backend foram repetidas depois das correções (números em *Verificações*). Nenhuma chamada à Pluggy real.

*Riscos e pendências*

- **Decisão do autor:** a fatura aberta estimada soma parcelas de meses seguintes. No teste real, 11 de 18 `PENDING` tinham data futura (faturas previstas até novembro de 2027). Alternativa: somar só a próxima fatura, pelo `billForecastDate`.
- O agrupamento por valor pode dividir uma compra cujas parcelas diferem em centavos (no teste, 62 grupos com o valor na chave e 43 sem ele).
- `PENDING` que o provedor deixa de informar continua no espelho (a regra é não apagar) e pode inflar a estimativa.
- As parcelas futuras aparecem no topo do extrato, por ser do mais novo para o mais antigo.
- Descrições podem trazer nomes de terceiros.
- O filtro de texto é por padrão, não é garantia: um nome cortado num conector e seguido de outro texto ("JOAO DA 12/05") ainda passa, e a bandeira e o nível do cartão entram sem filtro de nome.
- Se o provedor passar a devolver um id de fatura já gravado sob outro id de conta (por exemplo, numa reconexão do banco, caso não verificado), o sync falha em toda tentativa. A saída hoje é desativar a seção, que apaga o espelho, inclusive o histórico que o provedor não devolve mais.
- O sync síncrono pode passar dos 60 s do gunicorn no pior caso (rever na Sprint 13, com o cron).
- **Validação visual do autor (2026-12-25):** aprovada depois de a stack do Compose ser restaurada (commit `2317dd1`). A fatura aberta estimada continua somando as `PENDING` sem fatura, como a regra define; o autor não pediu ajuste na validação.
- Validado pelo autor em 2026-12-25: o primeiro sync com a Pluggy real funcionou; o autor apontou a falta de investimentos e empréstimos, atendida na Sprint 5C (D-41).

**Entrega:** seção Finanças funcionando só para o `SIGP01`, com os dados do Santander do autor conferidos contra o app do banco. **Verificada localmente em 2026-12-24 com o provedor simulado e no CI (run 51684294021, 7 jobs verdes: https://github.com/LeandroFernandess/SIGP_V3/actions/runs/51684294021).** A validação visual do autor foi aprovada em 2026-12-25 e o primeiro sync com a Pluggy real foi validado pelo autor na mesma data; ele pediu investimentos, empréstimos e patrimônio (Sprint 5C).

---

### Sprint 5C — Investimentos, empréstimos e patrimônio (extensão do RF24)

**Objetivo:** completar o espelho das Finanças com as posições de investimento e os contratos de empréstimo que o Pluggy Passport devolve e que a Sprint 5B não importou, e mostrar na Visão geral o patrimônio líquido estimado e os insights de investimentos e empréstimos.
**Requisitos:** RF24 (regras 14 a 16), RF24.11 (minimização), RF23.3 (fora do admin), RNF15.
**Bloqueios:** nenhum.

- [x] Modelos `FinanceInvestment` e `FinanceLoan` (seção 10.2), migração, registros fora do admin, purga e impacto em `section_data.py` (D-09) e contagens `investments_count` e `loans_count` no `FinanceSyncState`. — `finances/models.py`, migração `finances.0002`, `section_data.py`; `test_models.py`, `test_section_data.py` e `test_sync.py`. A migração só rodou nos bancos de teste.
- [x] Adaptador: `GET /investments?itemId` e `GET /loans?itemId` com paginação `page`/`totalPages`, teto de páginas, retry e HTTP 423; higienização em `records.py` sem `owner` (nome), `issuerCNPJ`, `code`, `isin`, `number`, `contractNumber`, `ipocCode`, `cnpjConsignee`, garantias, pagamentos e encargos; `Snapshot` com investimentos e empréstimos; simulador com posições e contratos fictícios. — `providers/pluggy_passport.py`, `providers/records.py` e `providers/pluggy_simulator.py`; `test_positions_provider.py` e `test_simulator.py`.
- [x] Sincronização e API: `investments/` e `loans/` (paginados de 20 em 20), `summary/` com patrimônio líquido, bloco de investimentos (aplicado, bruto, IR, IOF, líquido, rendimento bruto e líquido, rentabilidade, alocação por tipo e por indexador, próximos vencimentos, ativas e resgatadas) e bloco de empréstimos (contratado, saldo devedor, quantidade); rótulos em português vindos da API; `Decimal` em todo cálculo. — `sync.py`, `services.py`, `labels.py`, `serializers.py`, `views.py`, no `schema.yml`; `test_positions_services.py`, `test_positions_api.py`, `test_sync.py`, `test_command.py` e `test_access.py`.
- [x] Tela `/financas`: guias Investimentos e Empréstimos, Visão geral com patrimônio líquido e os dois blocos novos, estados vazios e de erro, só tokens do design system e SVG, 375, 768 e 1280 px. — `features/finances/` e `pages/FinancesPage.tsx`; `tests/finances.test.tsx` e a J18 nas três larguras.
- [x] **Testes:** CA-24.17 a CA-24.24; adaptador com paginação de investimentos, 401 e 423; sincronização idempotente e tudo ou nada incluindo as tabelas novas; permissões (outro usuário 404); resposta sem dados pessoais nem identificadores de contrato; Vitest dos cálculos e das telas; E2E da jornada J18 (Investimentos e Empréstimos, com a Pluggy simulada, 375, 768 e 1280 px, axe). — cada CA é citado em `finances/tests/`, `tests/finances.test.tsx` ou `e2e/finances.spec.ts`; J18 em `e2e/finances.spec.ts`. Números em *Verificações*.
- [x] README: Finanças com investimentos, empréstimos e patrimônio; limitações (sem histórico de aportes, sem rendimento medido pelo provedor no Open Finance, saldo devedor pode vir zerado). — seção "Finanças" (guias, leitura dos números, limitações, rotas) e o parágrafo do E2E.
- [x] PRD: registrar em "Decisões da execução (Sprint 5C)" os números verificados, os rótulos adotados e o que não foi verificado; incluir `FinanceInvestment` e `FinanceLoan` na lista da Sprint 11 (exportação e exclusão). — o bloco abaixo; as duas tabelas já constavam da lista da Sprint 11.

**Decisões da execução (Sprint 5C):** executada em 2026-12-25 na mesma VPS Linux e publicada no repositório `SIGP_V3` (commits `fad9572` a `2270510`; o `fad9572` é o PRD e os demais são código, testes e documentação).

*Feito*

- Dois modelos, a migração `finances.0002`, purga e impacto; leitura de `/investments` e `/loans` por `itemId`, na mesma transação tudo ou nada; `investments/`, `loans/` e os blocos novos do `summary/`; guias Investimentos e Empréstimos; patrimônio líquido, investimentos e empréstimos na Visão geral; J18.
- Python 3.15.3, Node 26.15, npm 12.2.2. Nenhuma dependência nova; `.env` não foi alterado, e a stack do Compose do autor não foi parada, recriada nem migrada.

*Formato*

- `FinanceInvestment` inclui `amount_profit` (rendimento informado pelo provedor), também acrescentado à §10.2: sem a coluna, a precedência do rendimento informado (regra 14) não teria de onde sair.
- `rate` de investimento é porcentagem (103 é "103% do CDI"). A taxa de empréstimo chega como **fração** e é guardada como veio; a tela multiplica por 100 (1,51817 é "151,82% ao ano", que corresponde a 8% ao mês compostos).
- `interest_rate_type` guarda `PRE_FIXED` ou `POST_FIXED`, conforme a primeira taxa diferente de zero (`preFixedRate`, depois `postFixedRate`), e não `SIMPLE`/`COMPOUND`.
- `remaining_installments` é `dueInstallments` + `pastDueInstallments`; `contractRemainingNumber` não é usado, por ser um prazo em unidade própria.
- Data do provedor à meia-noite UTC vale como o dia escrito; outro instante é convertido para `America/Sao_Paulo`.
- Posição `PENDING` ou `TOTAL_WITHDRAWAL` fica fora dos totais e é listada à parte; status nulo ou desconhecido conta como ativa. `outstanding_balance` zero aparece como R$ 0,00; só o nulo vira "sem saldo devedor informado". CET zero aparece como "—".
- Sem `amount_gross`, o bruto usa o `balance`, e o rendimento bruto da posição também. Alocação e vencimentos consideram só as ativas; sem indexador, a fatia se chama "Sem indexador"; com total zero, `share_pct` é nulo. O percentual de rendimento divide pelo aplicado das mesmas posições que entram no rendimento: posição sem `amount_original` fica fora dos dois lados.
- No patrimônio, o cartão entra pelo `balance` positivo e o empréstimo pelo saldo devedor informado.
- Nos textos livres (nome, emissor, produto) valem o filtro de dados pessoais e a remoção dos identificadores do próprio registro com 8 caracteres ou mais; com menos, o filtro apagava ticker e ano do nome ("PETR4 2030" virava "*** ***", corrigido em `36d9f9d`).

*Rótulos (`finances/labels.py`; código sem rótulo aparece como veio)*

- Tipo: Renda fixa, Fundo de investimento, Previdência (`SECURITY`), Renda variável, ETF, COE, Outro. Status: Ativa, Pendente, Resgatada; vazio é "Não informada".
- Subtipos: CDB, LCI, LCA, CRI, CRA, LC, Tesouro Direto, Debêntures, Ações, BDR, fundos (de investimento, multimercado, de renda fixa, de ações, de índice, imobiliário, no exterior, em participações, cambial, FI-Infra, Fiagro), Previdência, Derivativos, Opções, Dívida corporativa, Nota estruturada, Outro.
- Indexador: CDI, Selic, IPCA, IGP-M, Euro, Dólar. Periodicidade da taxa: Diária, Mensal, Anual.
- Empréstimo (`kind`): Empréstimo, Financiamento, Antecipação de recebíveis, Adiantamento a depositante. `loan_type`: as modalidades do Open Finance (Cheque especial, Crédito consignado, Financiamento de veículo etc.). Parcelas: Semanal a Anual, "Sem periodicidade regular", Outra. Taxa: "ao ano", "ao mês", "pré-fixada", "pós-fixada".

*Verificações*

- Backend: 843 testes, nenhuma falha; cobertura 99% no total (`finances`: `models.py` 99%, `records.py` 97%, `pluggy_passport.py` e `sync.py` 98%). Limpos: `makemigrations --check`, `ruff check`, `ruff format --check`, `mypy` (226 arquivos), `spectacular --validate --fail-on-warn`, `api:check`, `check_svg_only.py` e `pre-commit run --all-files`.
- Frontend: 799 testes no Vitest em 32 arquivos; cobertura 98,32% de instruções, 90,05% de ramos, 98,75% de funções e 99,43% de linhas. Limpos: ESLint, Prettier, `tsc`, `design:check`; `npm audit --omit=dev` sem vulnerabilidades.
- E2E: 156 passaram, 2 pulados (os de `tabs.spec.ts` que só valem no celular) e nenhuma falha, de 158, no host, com `testserver` e Vite em portas próprias (18012 e 15175).
- JS inicial: 154,60 kB com gzip (antes, 152,27; teto de 200); CSS 6,22 kB.
- **CI:** run 51826818086 (2026-12-25, 7 jobs verdes: frontend, backend, Drift do contrato, Interface só em SVG, E2E contra a stack do Compose, gitleaks e build da imagem: https://github.com/LeandroFernandess/SIGP_V3/actions/runs/51826818086). Antes dele, o run 51823261262 já tinha passado nos 7 jobs com o commit de documentação `f23841b`.
- **Migração:** `finances.0002` aplicada no banco do host e no do Compose (`docker compose restart app`; `showmigrations` confirma; `/health/` e o Vite responderam 200).
- **Não verificado pelo revisor:** a Pluggy real e o confronto com o app do banco; a validação visual e dos dados reais foi feita pelo autor em 2026-12-25. Aparelho real, Firefox, Safari/iOS e leitor de tela seguem não verificados.

*Revisão independente (pós-implementação)*

Revisão somente leitura sobre `3e6347c..f23841b` (`PRD.md` e `design_system` fora), no escopo de revisão de código e de segurança, com sondas e testes numa cópia temporária. Nenhum achado crítico ou alto; confirmou a minimização, a paginação, o 401 e o 423, o sync tudo ou nada e idempotente incluindo as tabelas novas, os cálculos em `Decimal`, as permissões e o CSRF, a purga e o impacto, a migração, a ausência de admin, o contrato sem drift e as telas. Achou 1 médio e 3 baixos, todos reproduzidos e corrigidos no commit `2270510`, com teste que falhava antes:

- **Médio, rentabilidade bruta inflada** (`services.py`): quando uma posição ativa não tinha `amount_gross`, o rendimento bruto não a incluía enquanto o total bruto usava o líquido dela, e o percentual dividia por um aplicado parcial (100,00% em vez de 0,10% num caso de teste). O bruto passou a usar o líquido nessa posição e o denominador só soma o aplicado das posições que entram no rendimento, nos dois rendimentos; posição sem `amount_original` fica fora dos dois lados.
- **Baixo, nome de titular em empréstimo** (`pluggy_passport.py`): `fetch_loans` não incorporava os nomes das próprias linhas nem os das posições lidas antes; agora a leitura de posições e contratos usa o mesmo filtro, que cresce com os nomes de cada lista.
- **Baixo, formatos que o filtro não pegava** (`records.py`): CPF/CNPJ com separadores repetidos (`123  456  789  01`) e cartão com pontos (`5555.4444.3333.1111`) passavam; os padrões agora aceitam separadores repetidos e pontos.
- **Baixo, valor que arredonda até o teto da coluna** (`records.py`): `999999999999.995` passava na conferência e estourava no INSERT (erro 500 `internal_error` em vez de `provider_bad_response`); agora o arredondamento vem antes da conferência do teto.

Desvios de especificação: o `amount_profit` foi acrescentado à §10.2 junto com o modelo; o restante são decisões de execução, registradas acima. O revisor não executou o E2E, a Pluggy real nem o Compose; a suíte E2E do host foi repetida depois das correções (156 passaram, 2 pulados) e o CI passou.

*Riscos e pendências*

- **Dados reais (2026-12-25):** o autor clicou em "Atualizar", a Pluggy real trouxe 4 posições e 1 contrato, e ele aprovou as telas na mesma data.
- Posição sem `amount_original` fica fora do rendimento e do percentual (as duas contas usam o mesmo aplicado).
- **Campos sem fonte confirmada:** `totalRemainingAmount` e `nextInstallmentAmount` não aparecem na documentação pública nem no SDK da Pluggy; são lidos se vierem e podem ficar sempre vazios.
- **Taxa de empréstimo:** a leitura como fração precisa ser conferida pelo autor no app do banco. A documentação e o SDK também divergem nos códigos de tipo e periodicidade da taxa ("AA" e `YEARLY`; os dois são aceitos).
- Posição ou contrato que o provedor deixa de informar continua no espelho (a regra é não apagar), segue no patrimônio e pode manter uma dívida já quitada. Se o provedor trocar o id numa reconexão (não verificado), o item duplica.
- O cheque especial pode contar duas vezes: saldo negativo da conta e saldo devedor do contrato.
- Posição em outra moeda seria somada como real.
- Um 403 em `/investments` ou `/loans` (produto sem acesso) derruba o sync inteiro, por ser tudo ou nada.
- O build passou a avisar de *chunk* acima de 500 kB (506,67 kB sem gzip). O app não usa `React.lazy`; dividir o código fica para depois.

**Entrega:** Finanças com investimentos, empréstimos e patrimônio líquido estimado, além do extrato, cartões e parcelamentos. **Verificada localmente em 2026-12-25** (host, E2E com `testserver` e Vite em portas próprias) **e no CI** (run 51826818086, 7 jobs verdes), com revisão independente feita em 2026-12-25; a validação visual e dos dados reais foi aprovada pelo autor em 2026-12-25.

---

### Sprint 6 — Lista de tarefas e Compras

**Objetivo:** duas seções CRUD simples, ponta a ponta.
**Requisitos:** RF07, RF08, RF06 (cartões).

- [x] App `todos`: model, serializer, services (concluir e reabrir), `OwnedViewSet` com filtros e contadores, rotina de exclusão da seção — `todos/` (migração `todos.0001_initial`), com `complete` e `reopen`, filtros `status`, `category` e `priority`, `counters/` e `section_data.py`; testes em `todos/tests/` (`test_api.py`, `test_access.py`, `test_services.py`, `test_section_data.py`, `test_concurrency.py`).
- [x] App `shopping`: model, serializer, services (marcar comprado, limpar comprados), `OwnedViewSet`, rotina de exclusão da seção — `shopping/` (migração `shopping.0001_initial`), com `purchase`, `unpurchase`, `clear-purchased` e `CheckConstraint` de quantidade; testes em `shopping/tests/` (`test_api.py`, `test_access.py`, `test_services.py`, `test_section_data.py`).
- [x] Telas `/tarefas` e `/compras` (lista responsiva, filtros, formulário, confirmação de exclusão, estados vazios em SVG) — `pages/TodosPage.tsx` e `pages/ShoppingPage.tsx`; `tests/todos.test.tsx`, `tests/shopping.test.tsx` e `e2e/lists.spec.ts` em 375, 768 e 1280 px.
- [x] Cartões no Início ("N tarefas pendentes", "N itens a comprar") — `GET /api/v1/dashboard/` (app `dashboard`) e `pages/HomePage.tsx`; o texto de Tarefas é "N pendentes", como na CA-06.1 (ver *Ambiguidades resolvidas*). Testes em `dashboard/tests/test_api.py`, `tests/dashboard.test.tsx` e no E2E J4/CA-06.1.
- [x] **Testes:** CA-SEC.1 a CA-SEC.6 nas duas apps; CA-02.6 (registros ligados por `owner`, repetido em cada app das Sprints 7–10); CA-07.1, CA-07.2, CA-08.1, CA-08.2, CA-06.1; E2E da jornada J4 (parte de Tarefas) — CA-SEC.1 em `test_access.py`; CA-SEC.2 em `test_api.py` e no Vitest; CA-SEC.3, 4 e 5, CA-02.6, CA-07.1, 07.2, 08.1 e 08.2 em `test_api.py` (os CA-07 e 08 também na tela); CA-06.1 em `dashboard/tests/test_api.py`, Vitest e E2E; CA-SEC.6 e J4 em `e2e/lists.spec.ts`. Números em *Verificações*.
- [x] README: seções disponíveis — seção "Seções disponíveis", com campos, ações, filtros, contadores, agrupamento e as rotas.

**Entrega:** Tarefas e Compras utilizáveis no desktop e no mobile, dentro das guias. **Verificada localmente em 2026-12-24** (host, E2E com `testserver` e Vite em portas próprias) **e no CI** (run 51658826899, 2026-12-24, 7 jobs verdes: https://github.com/LeandroFernandess/SIGP_V3/actions/runs/51658826899), com revisão independente feita em 2026-12-24. A validação visual do autor foi aprovada em 2026-12-24.

**Decisões da execução (Sprint 6):** executada em 2026-12-24 na mesma VPS Linux das sprints anteriores.

*Ambiente (seção 0)*

| Ferramenta | Encontrado | Ação |
|---|---|---|
| Python | 3.15.3 na `.venv` | Nada instalado; `requirements*.txt` não mudaram. |
| Node.js / npm | 26.15.1 / 12.2.2 | Mantidos. `package.json` e `package-lock.json` não mudaram. |
| PostgreSQL | 18.7 do sistema, em `127.0.0.1:5432` | Migrações `todos.0001_initial` e `shopping.0001_initial` aplicadas no banco `sigp`. Testes em `test_sigp` e `test_sigp_e2e`. |
| Docker + Compose | stack `sigp_homolog` no ar | Durante a execução não foi tocada; no fim, `docker compose restart app` aplicou `todos.0001_initial` e `shopping.0001_initial` no banco dela (`showmigrations` confirma; `/health/` e o Vite responderam 200). |
| Chromium (Playwright) | instalado | Nenhuma. |

*API*

- **Tarefas** (`/api/v1/todos/`): CRUD, `POST <id>/complete/` e `<id>/reopen/`, `GET counters/` e `GET options/`. **Compras** (`/api/v1/shopping/`): CRUD, `POST <id>/purchase/` e `<id>/unpurchase/`, `POST clear-purchased/` (200 `{"removed": n}`, inclusive `0`), `GET counters/` e `GET options/`. Todas com sessão, onboarding e seção ativa; registro de outra pessoa responde 404.
- **Conclusão e compra** são só de leitura no `POST`, `PUT` e `PATCH`; mudam pelas ações. Concluir de novo mantém a primeira data.
- **Contadores em rota própria** (`counters/`), e não dentro da listagem: são de todos os registros, sem filtros nem paginação, e a lista continua no formato paginado padrão.
- **Opções em rota própria** (`options/`): a tela mostra os rótulos da API, sem repeti-los.
- **Agrupamento** de Compras na consulta: ordem de declaração das categorias, depois nome sem diferença de caixa e `id`. A paginação de 20 continua, e uma categoria pode seguir na página seguinte.
- **Limites:** título 200; descrição 2.000; nome do item 100; quantidade de 1 a 2.147.483.647 (o teto da coluna), recusada no serializer e por `CheckConstraint`.
- **Início:** `GET /api/v1/dashboard/` devolve `{"cards": [{key, label, icon, path, count, summary}]}` das seções ativas, na ordem do catálogo. Cada app registra uma função `CardContent(count, summary)` com `register_card` no `AppConfig.ready()`; seção sem registro não tem cartão. `count` pode ser `null`, para resumos que não são contagem.

*Trava de escrita e desativação*

- Fecha a pendência "escrita concorrente durante a desativação" (Sprint 4). `sections.services.section_write(user, key)` abre a transação, trava a linha de `SectionPreference` com `select_for_update` e recusa com 403 `section_inactive` (desativada, indisponível ou sem linha). Todo serviço de escrita das duas apps roda nele e busca o registro de novo dentro do bloco.
- `set_enabled_sections` passou a **desativar antes de contar e apagar**. Só trocar a ordem em relação à purga não bastava: uma gravação entre a checagem de impacto e a desativação sobrevivia numa seção sem dados. Sem a confirmação, a transação volta atrás.
- `todos/tests/test_concurrency.py` (threads e `TransactionTestCase`) cobre os quatro casos; todos falhavam antes da correção. `sections/tests/test_section_write.py` cobre o bloco.

*Frontend*

- **Formulário embutido na tela**, não em modal: a guia continua trocável e fechável com o texto a salvo, e o fechamento pede confirmação (J5). A edição envia só o que mudou.
- **Marcar e desmarcar** é otimista, ignora o segundo clique até a resposta e volta atrás com aviso se a API recusar. Não há toast de sucesso nesse gesto, para não empilhar avisos.
- **Cache:** as chaves começam pela chave da seção; toda gravação invalida as listas, os contadores e o Início; desativar a seção descarta as consultas dela.
- **Foco:** volta a quem abriu o formulário; depois de excluir, ou se a linha marcada sai do filtro, vai para o botão principal.
- `List` ganhou `className` e `stacked` por coluna; ícone novo `pencil` (galeria regenerada).

*Adaptações*

- O dublê de API do Vitest responde às rotas novas; o teste de rotas privadas passou a enxergar as rotas de `ViewSet`, com o mesmo critério.
- **E2E:** comentários de `sections.spec.ts` e `tabs.spec.ts` atualizados; os testes anteriores continuam.
- **Pendências das Sprints 4 e 4B repetidas com dados reais** em `e2e/lists.spec.ts`: J8 com modal e contagens (CA-03.4, 03.5, 03.8 e 03.9), J5 com formulário de seção, CA-18.5 com histórico Início → Tarefas e CA-18.7 criando numa lista aberta em duas guias. Como o menu não duplica uma seção (RF18.2), as duas guias surgem pelo histórico: a primeira volta ao Início, a segunda abre Tarefas e a primeira avança.
- **CA-03.4:** o texto cita o "revelar" do cofre, que chega na Sprint 10; aqui a recusa foi verificada em `POST /api/v1/todos/` e `/api/v1/shopping/`.
- **CA-03.5:** a parte de Compras é real; a de Documentos continua com o handler de teste até a Sprint 9.

*Verificações*

- Backend: `ruff check`, `ruff format --check`, `mypy` (149 arquivos), `check`, `check --deploy` com `DEBUG=False`, `makemigrations --check`, `pip check`, `pip-audit` (só o CVE já ignorado) e drift do contrato (`spectacular --validate --fail-on-warn` e `api:types`, sem diferença). **507 testes Django** (412 antes), 98% de cobertura no total; por app: `accounts` 98%, `base` 98%, `sections` 98%, `todos` 100%, `shopping` 100%, `dashboard` 100%, `core` 92%.
- Frontend: ESLint, `prettier --check`, `tsc`, **629 testes no Vitest** (573 antes); cobertura de `src/{lib,features,tabs}`: instruções 98,64%, ramos 91,53%, funções 99,03%, linhas 99,72% (`src/tabs`: ramos 93,47%); build com JavaScript inicial de 145,42 kB comprimido (limite 200 kB), `design:check`, `check_svg_only`, `npm audit --omit=dev` (zero) e `pre-commit run --all-files`.
- E2E: **133 testes no Playwright + axe passaram e 2 foram pulados** (só de celular) em 375, 768 e 1280 px (antes: 115 e 2), no host: `testserver` em `127.0.0.1:18012` (banco `test_sigp_e2e`, `MEDIA_ROOT` temporário, Google simulado) e Vite em `127.0.0.1:15175`. `lists.spec.ts` são 18 deles (6 por largura).
- Visual: capturas em 375 e 1280 px (tema claro) de Início, Tarefas, Compras e do formulário. No tema escuro, o axe cobre Início, Tarefas e Compras com registros (`lists.spec.ts`), sem captura.

*Ambiguidades resolvidas*

- **Texto do cartão de Tarefas:** o item da sprint diz "N tarefas pendentes" e a CA-06.1, "3 pendentes". Ficou o da CA: o cartão já tem o título "Lista de tarefas".
- **"N itens a comprar"** conta linhas, não a soma das quantidades.
- **Limpar comprados** não pede texto digitado; a confirmação diz quantos saem.
- **Categoria inicial** "Outros" e **prioridade inicial** "Média".

*Dependências*

- Nenhuma nova.

*Revisão da sprint*

Auto-revisão pelo próprio agente; a revisão independente está abaixo. Achado e corrigido durante a execução:

- A janela entre a checagem de impacto e a desativação (ver *Trava de escrita*).
- O E2E achou o checkbox voltando ao valor antigo no próprio clique: o cache do TanStack Query avisa a tela num `setTimeout`. O valor clicado passou a ficar também em estado do componente até a resposta; o teste "fica marcada no próprio clique" falhava antes.
- O gancho de foco continuava vigiando a lista depois da primeira marcação e podia puxar o foco numa atualização qualquer; passou a vigiar só o checkbox clicado. Achado na releitura; o teste veio depois da correção e foi conferido contra o comportamento antigo, no qual falha.

*Revisão independente (pós-implementação, 2026-12-24)*

Revisão somente leitura sobre `git diff a2a5715..3da77df` (os oito commits da Sprint 6; `PRD.md` e `design_system` fora), no escopo do `lf-code-review` e do `lf-security-review`, numa cópia extraída do commit. Rodou 507 testes Django, 629 do Vitest, `ruff`, `ruff format --check`, `mypy`, `tsc`, ESLint, `design:check`, `api:check`, `check`, `makemigrations --check` e conferiu o `schema.yml` regenerado sem diferença; sondou 401/403/404/405/CSRF nas rotas novas, `owner` ignorado, quantidade 0/negativa/texto/1,5/2^31, filtros inválidos, paginação e, em transações seguradas, a desativação concorrente de duas seções com duas escritas, sem deadlock. **Nenhum defeito confirmado.** Registrou um desvio de especificação (baixo), corrigido no commit `073d2cf` (CI run 51658826899): o filtro de status de Tarefas repetia os rótulos no frontend, contra a §11.2; a rota `options/` passou a devolver `statuses` (`value`/`label`), a tela monta os botões com os rótulos da API, e contrato e tipos foram regenerados. O revisor não executou o E2E nem a stack do Compose; o E2E foi rodado no host depois da correção (133 passaram, 2 pulados) e está no CI. As limitações do revisor (aparelho real, Firefox, Safari/iOS, leitor de tela) são as pendências já registradas.

*Riscos e pendências*

- **Migração no Compose (resolvida em 2026-12-24):** no fim da execução o container `app` foi reiniciado, `showmigrations todos shopping` mostra `[X] 0001_initial`, e `/health/` e o Vite responderam 200.
- **Validação visual do autor:** aprovada em 2026-12-24. O CI passou (run 51658826899, 7 jobs verdes).
- **Trocar de registro em edição** (clicar em "Editar" de outro) descarta o que foi digitado, sem confirmação.
- **Edição em duas guias:** vale a última gravação, campo a campo; não há detecção de conflito.
- **Seções sem cartão:** as demais entram no Início nas sprints delas.
- **Não verificado:** aparelho real, Firefox, Safari/iOS e leitor de tela.

---

### Sprint 7 — Links úteis e Lista de desejos

**Objetivo:** mais duas seções CRUD.
**Requisitos:** RF12, RF14, RF06 (cartões).

- [x] App `bookmarks`: validação http/https, filtro por categoria, rotina de exclusão da seção; tela `/links` com links `noopener noreferrer` — `bookmarks/` (migração `bookmarks.0001_initial`), `base/validators.py` e `HttpUrlField`, filtro `category` e `section_data.py`; testes em `bookmarks/tests/` e `base/tests/test_validators.py`; `pages/BookmarksPage.tsx`, `features/sections/ExternalLink.tsx`, `tests/bookmarks.test.tsx` e `e2e/links-wishlist.spec.ts` (nova aba sem `window.opener`).
- [x] App `wishlist`: preço em Decimal (string na API), prioridade, ordenação, soma; tela `/desejos` — `wishlist/` (migração `wishlist.0001_initial`, `CheckConstraint` de preço e prioridade), `ordering` e `summary/`; testes em `wishlist/tests/` (`test_the_price_travels_as_a_decimal_string`, `OrderingTests`, `SummaryTests`); `pages/WishlistPage.tsx`, `tests/wishlist.test.tsx` e o E2E.
- [x] `src/lib/format.ts`: moeda e data em pt-BR com `Intl` — `money`, `date`, `moment`, `day`, `parseMoney` e `moneyInput`; `tests/format.test.ts` (65 casos). As Finanças passaram a usar o mesmo módulo.
- [x] Cartões no Início — "N links" e "N itens"; `BookmarkAndWishlistCardTests` em `dashboard/tests/test_api.py`, `tests/dashboard.test.tsx` e o E2E "os cartões novos levam às seções".
- [x] **Testes:** CA-SEC.1 a CA-SEC.6 nas duas apps; CA-12.1, CA-14.1, CA-RNF.4 — CA-SEC.1 em `test_access.py`; CA-SEC.2 em `test_api.py` e no Vitest; CA-SEC.3, 4, 5 e CA-02.6 em `test_api.py`; CA-SEC.6 em `e2e/links-wishlist.spec.ts` (375, 768 e 1280 px); CA-12.1 em `bookmarks/tests/test_api.py` e no E2E; CA-14.1 em `wishlist/tests/test_api.py`, Vitest e E2E; CA-RNF.4 em `tests/format.test.ts`. Números em *Verificações*.
- [x] README atualizado — estado, "Seções disponíveis", rotas, cartões, estrutura e o roteiro de seção nova.

**Decisões da execução (Sprint 7):** executada em 2026-12-25 na mesma VPS Linux das sprints anteriores. Ponto de partida `2c93c28`, com 689 testes Django e 660 do Vitest verdes (o roteiro citava 507 e 629, anteriores à 5B).

*Ambiente (seção 0)*

| Ferramenta | Encontrado | Ação |
|---|---|---|
| Python | 3.15.3 na `.venv` | Nada instalado; `requirements*.txt` não mudaram. |
| Node.js / npm | 26.15.1 / 12.2.2 | Mantidos. `package.json` e `package-lock.json` não mudaram. |
| PostgreSQL | 18.7 do sistema, em `127.0.0.1:5432` | Migrações `bookmarks.0001_initial` e `wishlist.0001_initial` aplicadas no banco `sigp`. Testes em `test_sigp` e `test_sigp_e2e`. |
| Docker + Compose | stack `sigp_homolog` no ar | Não tocada. O banco dela não recebeu as migrações novas (ver *Riscos e pendências*). |
| Chromium (Playwright) | instalado | Nenhuma. |

*API*

- **Links** (`/api/v1/bookmarks/`): CRUD, filtro `?category=` e `GET options/`. Campos `title` (até 200), `url` (até 2.000), `category`, `description` (até 2.000, opcional). Do mais novo para o mais antigo.
- **Desejos** (`/api/v1/wishlist/`): CRUD, `?ordering=priority` (padrão: prioridade e título), `price` ou `-price` (sem preço sempre no fim), `GET summary/` e `GET options/`. `priority` é 1 (Alta), 2 (Média, padrão) ou 3 (Baixa). `estimated_price` é texto decimal ou `null`, nunca negativo.
- **Soma em rota própria** (`summary/`): devolve `{total, count, priced}` de todos os desejos, numa consulta. Não muda com a ordem nem com a página, e a lista continua no formato paginado padrão.
- **Endereços:** só `http` e `https`, no serializer e no model (`base/validators.py`). `javascript:`, `data:`, `ftp:` e `file:` respondem 400 no campo.
- Todas as rotas exigem sessão, onboarding e seção ativa; registro de outra pessoa responde 404; `owner` enviado é ignorado; toda gravação passa por `section_write`.
- **Contrato:** o componente `PriorityEnum` das Tarefas passou a se chamar `TodoPriorityEnum` no `schema.yml`, porque agora há duas prioridades. É a única mudança no que já existia, e o frontend não usava o nome.

*Frontend*

- Telas `/links` (título, endereço, descrição, categoria e filtro) e `/desejos` (soma, ordenação, prioridade, preço e link), com formulário embutido, confirmação de exclusão, estados vazio, erro e carregando, e `useDirtyForm`.
- `ExternalLink`: `<a target="_blank" rel="noopener noreferrer">`, com ícone e o aviso "(abre em nova aba)" para leitor de tela. Ícone novo `external-link` (galeria regenerada).
- O preço é digitado em pt-BR e vai à API como texto decimal. O que não é um valor fica no campo, com a mensagem, e não é enviado; o negativo vai, e a API recusa.
- Falha na soma não esconde a lista.

*Formatação (`src/lib/format.ts`)*

- `money` (`R$ 1.234,56`), `date` e `moment` (instantes em `America/Sao_Paulo`), `day` (`aaaa-mm-dd` sem fuso), `parseMoney` e `moneyInput`. Valor vazio ou inválido mostra "—", nunca `NaN` nem `Invalid Date`.
- `features/finances/format.ts` reexporta `money`, `day` e `moment`. A data de Tarefas passou do fuso do navegador para o de São Paulo (RNF06).

*Verificações*

- Backend: 768 testes (antes, 689); cobertura 98% no total (antes, 98%); por app: `bookmarks`, `wishlist`, `todos`, `shopping` e `dashboard` 100%, `finances` 99%, `accounts`, `sections` e `base` 98%, `core` 91%.
- Frontend: 779 testes no Vitest (antes, 660); cobertura de `src/{lib,features,tabs}` (antes entre parênteses): instruções 98,47% (98,28), ramos 91,07% (90,73), funções 98,66% (98,49), linhas 99,40% (99,32). Ramos por pasta: `lib` 96,88% (96,04), `tabs` 93,53% (93,53) e `features` **87,73% (87,60), abaixo da meta de 90% quando medida sozinha**, como já estava antes da sprint.
- E2E: 155 passaram, 2 pulados (os de antes) e nenhuma falha (antes, 137 e 2), no host, com `testserver` e Vite em portas próprias: 52 em 375 px, 51 em 768, 51 em 1280 e a J17. `links-wishlist.spec.ts` são 18 (6 por largura). O roteiro citava `empty-fixture.json`, que não existe desde a 5B; usada `finances-owner.json` com `FINANCES_OWNER_CODE=SIGP9999`.
- JS inicial: 152,27 kB com gzip (antes, 150,09; teto de 200).
- Limpos: `ruff check`, `ruff format --check`, `mypy` (221 arquivos), `check`, `check --deploy` com `DEBUG=False`, `makemigrations --check`, `spectacular --validate --fail-on-warn` e `api:check` (sem diferença), `pip check`, `pip-audit` (só o CVE já ignorado), `npm audit --omit=dev` (zero), ESLint, Prettier, `tsc`, `design:check`, `check_svg_only.py` e `pre-commit run --all-files`; nenhum `.env` versionado.
- Visual: capturas em 375 e 1280 px de Links, Desejos (lista, formulário e tema escuro) e Início. O axe cobre os dois temas.
- **CI:** run 51725579976 (código, 7 jobs verdes: https://github.com/LeandroFernandess/SIGP_V3/actions/runs/51725579976) e run 51728312213 (correções da revisão, 7 jobs verdes: https://github.com/LeandroFernandess/SIGP_V3/actions/runs/51728312213).
- **Não verificado:** aparelho real, Firefox, Safari/iOS e leitor de tela.

*Ambiguidades resolvidas*

- **Categorias de link:** valores em inglês (`shopping`, `entertainment`, `studies`, `social`, `work`, `utilities`, `videos`, `other`) e rótulos em português; a inicial é "Outros".
- **Preço com mais de duas casas** é recusado, e não arredondado (nas Finanças o arredondamento vale para o que vem do provedor). Na tela, `12.50` é recusado: ponto só vale como separador de milhar.
- **Cartões:** contam registros ("1 link", "3 links", "1 item", "2 itens"), inclusive zero.
- **"Sem preço"** não é o mais barato nem o mais caro: fica no fim nas duas ordens de preço e não entra na soma.

*Dependências*

- Nenhuma nova.

*Revisão da sprint*

Auto-revisão pelo próprio agente, no escopo do `lf-code-review`, do `lf-security-review` (há exclusão de dados) e do `lf-design`. Sem defeito confirmado no diff. Não há `admin.py` nas duas apps, rota em `/media/`, cor literal, raster, `TODO`, teste pulado novo nem asserção antiga alterada. Retirar o validador de `http`/`https`, o limite mínimo do preço ou o tratamento do erro da soma faz testes falharem. Achado e corrigido na própria execução:

- As listas de `mypy` e de cobertura do `pyproject.toml` são explícitas: sem acrescentar as apps novas, as duas ferramentas as ignoravam sem avisar. O roteiro de seção nova do README passou a dizer isso.

*Revisão independente (pós-implementação, 2026-12-25)*

Revisão somente leitura sobre `git diff 2c93c28..3c74ad4` (os 13 commits da Sprint 7; `PRD.md` e `design_system` fora), no escopo do `lf-code-review` e do `lf-security-review`, numa cópia extraída do commit. Rodou `ruff`, `mypy`, `check`, `makemigrations --check`, `spectacular --validate --fail-on-warn` sem drift, 766 testes Django, cobertura dirigida 100% de `bookmarks`/`wishlist`/`dashboard`, Vitest com cobertura, lint, Prettier, `tsc`, `design:check`, build, `check_svg_only.py`, `npm audit --omit=dev`, `pip-audit` e o E2E novo `links-wishlist.spec.ts` (18/18 em 375, 768 e 1280 px, em portas próprias). Sondou isolamento por dono (404 em GET/PUT/PATCH/DELETE, `owner` ignorado), URL `http`/`https` (recusa de `javascript:`, variações de caixa, `data:`, `ftp:`, `file:`, `mailto:`, protocol-relative, quebras de linha, espaço interno, mais de 2.000 caracteres), preço `Decimal` (negativo, mais de 2 casas, `NaN`/`Infinity`, texto, mais de 12 dígitos, `CheckConstraint`; nulo aceito), prioridade 1–3, filtro, ordenação estável (sem preço no fim), `summary/` só do dono, paginação 20 e `assertNumQueries`, `section_write`, purga só do dono, cartões do dashboard, CSRF, 401/403 e envelope de erros. **Nenhum achado crítico, alto ou médio** e nenhum XSS, redirecionamento aberto, mass assignment de `owner` ou vazamento entre usuários. Três achados baixos, todos procedentes e corrigidos com teste que falhava antes:

- **Formatação de valor inválido** (`c9f6a97`): `day('2026-02-31')` devolvia `31/02/2026`, `date`/`moment` rolavam datas impossíveis (`2026-02-30` virava `02/03/2026`), data sem hora (`2026-12-24`) voltava um dia em São Paulo e `moneyInput('abc')` devolvia `NaN`. Agora dia fora do calendário e instante inválido mostram `—`, data sem hora é o próprio dia, valor não numérico no campo fica vazio e `-0` não recebe sinal (`-R$ 0,00` → `R$ 0,00`).
- **Zero negativo na API** (`fbef7a7`): `estimated_price: "-0.00"` era aceito e respondido como `-0.00` enquanto o banco gravava `0.00`. O serializer passou a normalizar zero para `0.00`.
- **Mensagem de preço negativo** (`fbef7a7`): o catálogo pt-BR do DRF 3.18.3 traz o erro de digitação "Certifque-se…"; o campo passou a usar a mensagem correta ("Certifique-se de que este valor seja maior ou igual a 0.").

Depois das correções: 768 testes Django (98% de cobertura), 779 no Vitest (instruções 98,47%, ramos 91,07%, funções 98,66%, linhas 99,40%), 155 E2E passaram e 2 pulados (rodados de novo no host), JS inicial 152,27 kB gzip, checks limpos e CI run 51728312213 verde nos 7 jobs. Notas do revisor registradas sem mudança: a API aceita notação científica e separador `_` em `estimated_price` (ex.: `1e2` → `100.00`, sempre normalizado para decimal válido) e o `URLValidator` aceita userinfo e porta fora da faixa em endereços `http`/`https`. As limitações do revisor (suíte E2E completa não repetida por ele, só a spec nova; aparelho real, Firefox, Safari/iOS e leitor de tela) são as pendências já registradas.

*Riscos e pendências*

- **Migração no Compose (resolvida em 2026-12-25):** o container `app` foi reiniciado, `showmigrations bookmarks wishlist` mostra `[X] 0001_initial`, e `/health/` e o Vite responderam 200.
- **Validação visual do autor:** aprovada em 2026-12-25.
- Com o filtro de categoria ligado, um link criado em outra categoria não aparece na lista; só o aviso "Link criado.".
- Trocar de registro em edição descarta o que foi digitado, sem confirmação; em duas guias vale a última gravação, campo a campo.
- O RF17 (exportação da conta) ainda não existe; quando chegar, precisa incluir as duas tabelas novas.

**Entrega:** Links e Desejos utilizáveis. **Verificada localmente em 2026-12-25** (host, E2E com `testserver` e Vite em portas próprias) **e no CI** (run 51728312213, 7 jobs verdes: https://github.com/LeandroFernandess/SIGP_V3/actions/runs/51728312213), com revisão independente feita em 2026-12-25. A validação visual foi aprovada pelo autor em 2026-12-25.

---

### Sprint 8 — Renda mensal e Lembretes

**Objetivo:** Renda mensal (salário) e Lembretes (regra de vencimento).
**Requisitos:** RF09, RF15, RF06 (cartões).
**Bloqueios:** nenhum (D-10 decidida).

- [x] App `income`: `MonthlySalary` (um por usuário, `CheckConstraint(amount > 0)`), endpoint `GET/PUT /api/v1/income/salary/`, rotina de exclusão; tela `/renda` com campo de moeda pt-BR — `income/` (migração `income.0001_initial`, `UniqueConstraint(owner)` e `CheckConstraint(amount > 0)`), `views.py` (`GET` devolve `{amount: null, updated_at: null}` sem salário; `PUT` cria ou substitui e responde 200), `cards.py` e `section_data.py`; `income/tests/` (`test_api.py`, `test_access.py`, `test_section_data.py`) e `dashboard/tests/test_api.py`. A tela ficou em `pages/IncomePage.tsx`, `features/income/` e `tests/income.test.tsx`.
- [x] App `reminders`: `services.compute_next_due()` com soma de meses e anos respeitando o fim do mês (sem dependência nova), `compute_status()`, ação "Feito hoje", rotina de exclusão; tela `/lembretes` — `reminders/` (migração `reminders.0001_initial`, índice `(owner, last_done_on)`, intervalo de 1 a 1.000), `POST /api/v1/reminders/<id>/done/`, `GET options/`, `cards.py` e `section_data.py`; `reminders/tests/` (`test_services.py` cobre fim de mês, bissexto e o dia em São Paulo) e `pages/RemindersPage.tsx`, `features/reminders/` e `tests/reminders.test.tsx`.
- [x] Cartões no Início: salário mensal, lembretes vencidos e próximos — `GET /api/v1/dashboard/` (Renda: `count` nulo e "salário mensal R$ 4.250,50" ou "Sem salário cadastrado"; Lembretes: `count` = vencidos e "N vencidos[, M próximos]"); `IncomeAndReminderCardTests` em `dashboard/tests/test_api.py`, `tests/dashboard.test.tsx` e `e2e/income-reminders.spec.ts`.
- [x] **Testes:** CA-SEC.1 a CA-SEC.6 nas duas apps; CA-09.1, CA-09.2, CA-09.3, CA-15.1, CA-15.2, CA-15.3 (data congelada); E2E da jornada J4 (parte de Lembretes) — CA-SEC.1 em `test_access.py` e o isolamento de Renda em `test_api.py`; CA-SEC.2, 3, 4, 5, CA-02.6, CA-09.1 a 09.3 e CA-15.1 e 15.2 em `test_api.py` e no Vitest; CA-15.3 em `dashboard/tests/test_api.py` (com `reminders.services.today` trocado por `mock`) e no E2E; CA-SEC.6 e J4 em `e2e/income-reminders.spec.ts` (375, 768 e 1280 px). Números em *Verificações*.
- [x] README atualizado — estado, "Seções disponíveis", Renda mensal, Lembretes, API e estrutura.

**Decisões da execução (Sprint 8):** executada em 2026-12-25 na mesma VPS Linux das sprints anteriores. Ponto de partida `d62f26b`, com 843 testes Django e 799 do Vitest verdes. Dois commits: `a14a79b` (implementação) e `935727b` (correções da revisão independente).

*Ambiente*

| Ferramenta | Encontrado | Ação |
|---|---|---|
| Python | 3.15.3 na `.venv` | Nada instalado; `requirements*.txt` não mudaram. |
| Node.js / npm | 26.15.1 / 12.2.2 | Mantidos; `package.json` e `package-lock.json` não mudaram. |
| PostgreSQL | 18.7 do sistema, em `127.0.0.1:5432` | Migrações `income.0001_initial` e `reminders.0001_initial` aplicadas no banco `sigp`. Testes em `test_sigp` e `test_sigp_e2e`. |
| Docker + Compose | stack `sigp_homolog` no ar | Migrações aplicadas também no banco do Compose; `showmigrations` confirma; `/health/` e o Vite responderam 200; as rotas novas responderam 401 sem sessão. |
| Chromium (Playwright) | instalado | E2E local com `testserver` (18012) e Vite (15175) em portas próprias, com a stack do Compose intacta. |

*API*

- **Renda** (`/api/v1/income/salary/`): `GET` devolve `{amount, updated_at}` e, sem salário, 200 com os dois nulos; `PUT` com `{"amount": "4250.50"}` grava e devolve o mesmo formato (200), criando ou substituindo o único registro do usuário. `amount` é texto decimal (`DecimalField(12,2)` > 0); zero e negativo respondem 400 no campo com "Informe um valor maior que zero.". `owner` enviado é ignorado.
- **Lembretes** (`/api/v1/reminders/`): CRUD, `GET options/` (`{categories, units, statuses}`) e `POST <id>/done/` ("Feito hoje": `last_done_on` vira hoje em São Paulo e a resposta já traz os campos recalculados). Corpo: `{id, title, category, category_label, interval_value, interval_unit, interval_unit_label, interval_label, last_done_on, notes, next_due_on, status, status_label, created_at, updated_at}`; os campos calculados são só de leitura e ignorados se enviados. Ordem: última vez mais antiga primeiro, empate por `id`; 20 por página.
- **Cálculos** (`reminders/services.py`): `compute_next_due` soma dias/semanas com `timedelta` e meses/anos pelo índice do mês, ajustando ao fim do mês (31/01 + 1 mês = 28/02, ou 29/02 em bissexto; 29/02 + 1 ano = 28/02). `compute_status` devolve `overdue` antes de hoje, `upcoming` até 7 dias e `on_time` depois, com "hoje" em `America/Sao_Paulo` (`timezone.localdate()`). `last_done_on` cuja combinação com o intervalo passa do ano 9999 é recusada no campo (400), inclusive no `PATCH`, mesclando com os valores atuais. `interval_value` é inteiro de 1 a 1.000; `interval_unit` é obrigatória.
- Todas as rotas exigem sessão, onboarding e seção ativa; registro de outra pessoa responde 404; a gravação passa por `section_write`; CSRF exigido em todas as escritas.
- **Cartões**: `GET /api/v1/dashboard/` devolve o cartão de Renda com `count` nulo e `summary` "salário mensal R$ 4.250,50" (ou "Sem salário cadastrado"); o de Lembretes com `count` igual aos vencidos e `summary` "N vencidos" mais ", M próximos" quando houver ("1 vencido", "1 próximo").

*Frontend*

- Tela `/renda`: estado vazio em SVG e o campo "Salário mensal (R$)" direto na tela (sem "Cancelar", porque é o cadastro inicial), campo de moeda pt-BR com máscara ao sair (`4.250,50` → `4250.50`; `12.50` recusado com "Informe um valor como 4.250,50."), erros da API no campo, cartão com o valor em reais e "Atualizado em …", botão "Alterar salário"; salvar sem mudar nada só fecha. Formulário embutido com `useDirtyForm`.
- Tela `/lembretes`: lista com título, "Categoria · a cada N unidade" e observações, última vez, próximo e Situação em selo (Vencido/danger, Próximo/warning, Em dia/success), botão "Feito hoje" com nome acessível "Feito hoje: título", editar (envia só o que mudou) e excluir com confirmação; paginação de 20; estados vazio ("Nenhum lembrete ainda"), erro e carregando. O formulário só abre com as opções carregadas; se `options/` falhar, mostra erro com "Tentar de novo" em vez de seletores vazios. "Feito hoje" com erro mostra toast e a linha continua como estava.
- Novo lembrete parte de 1 mês, categoria Outros e a data de hoje em São Paulo (`today()` em `lib/format.ts`, fuso do projeto); intervalo validado no cliente (inteiro de 1 a 1.000, foco volta ao campo) antes de enviar; a data continua obrigatória e a API recusa.
- `SectionForm` passou a aceitar `onCancel` opcional (sem ele, sem botão Cancelar); `DataSectionKey` ganhou `income` e `reminders`; `SectionRoute` mapeia as duas telas.
- O selo de situação usa texto e ícone (nunca só cor); os cartões do Início exibem o resumo vindo da API.

*Verificações*

- Backend: **916 testes** (antes, 843), 99% de cobertura no total; `income` 100% e `reminders` 99% (um ramo defensivo no `validate` do serializer). `ruff check`, `ruff format --check`, `mypy` (259 arquivos), `check`, `check --deploy` com `DEBUG=False`, `makemigrations --check`, `pip check`, `pip-audit` (só o CVE já ignorado), `pre-commit run --all-files` e `check_svg_only.py` limpos; `spectacular --validate --fail-on-warn` sem avisos e `schema.yml`/`schema.d.ts` sem drift.
- Frontend: **828 testes no Vitest** em 34 arquivos (antes, 799); cobertura 98,43% instruções, 90,12% ramos, 98,84% funções e 99,47% linhas; ESLint, Prettier, `tsc`, `design:check`, `npm audit --omit=dev` (zero) e build com **156,14 kB** de JS inicial (gzip; antes, 152,27; teto de 200) e CSS 6,22 kB (gzip).
- E2E: suíte completa local com **174 passaram e 2 pulados** (os de celular), com a stack do Compose intacta; depois das correções, `e2e/income-reminders.spec.ts` **18/18** (6 casos × 375, 768 e 1280 px, com axe, tema escuro, J4 e fechamento de guia suja).
- **CI:** run 51837559241 (commit `a14a79b`, 7 jobs verdes: https://github.com/LeandroFernandess/SIGP_V3/actions/runs/51837559241) e run 51841018906 (correções da revisão, commit `935727b`, 7 jobs verdes: https://github.com/LeandroFernandess/SIGP_V3/actions/runs/51841018906).
- **Migração:** `income.0001_initial` e `reminders.0001_initial` aplicadas no banco do host e no do Compose; `/health/`, Vite e as rotas novas (401) confirmados.
- **Não verificado:** aparelho real, Firefox, Safari/iOS e leitor de tela.

*Ambiguidades resolvidas*

- Sem salário, `GET` responde 200 com `{amount: null, updated_at: null}` (não 404), e o cartão diz "Sem salário cadastrado".
- O salário usa o mesmo campo de moeda pt-BR das outras telas: `12.50` é recusado (ponto só como milhar); zero ou negativo é recusado pela API com uma única mensagem no campo.
- O intervalo vai de 1 a 1.000 (teto que cabe em qualquer data sem estourar o calendário); a unidade é obrigatória (a tela inicia em Meses).
- Data cujo vencimento passa do ano 9999 é recusada no campo (400), no cadastro e no PATCH; o vencimento e a situação são calculados uma vez por item em `to_representation`, para `next_due_on`, `status` e `status_label` não divergirem na virada do dia.
- Novo lembrete começa com 1 mês, categoria Outros e a última vez igual a hoje em São Paulo; a pessoa pode mudar os três antes de salvar.
- `PUT` de lembrete mantém os campos omitidos com os valores atuais (defaults/`blank` do ModelSerializer, como nas outras apps); a tela usa `PATCH` e envia só o que mudou.
- Cartão de Lembretes: `count` é o número de vencidos; o resumo sempre traz "N vencidos" e acrescenta ", M próximos" quando M > 0 (o exemplo do RF06 diz "N lembretes vencidos"; o título do cartão já diz "Lembretes").
- O texto do intervalo é da API: `interval_label` ("a cada 1 mês", "a cada 2 meses"), no singular/plural correto.

*Dependências*

- Nenhuma nova.

*Revisão da sprint*

Auto-revisão pelo próprio agente, no escopo do `lf-code-review`, do `lf-security-review` e do `lf-design`. A revisão independente achou 2 médios e 4 baixos, todos corrigidos no commit `935727b` (abaixo). Achado na execução: um identificador local chamado `filter` num teste Vitest virou candidato a classe do Tailwind e mudou o `design-system.html` gerado; renomeado no teste, o arquivo voltou a bater com o versionado.

*Revisão independente (pós-implementação, 2026-12-25)*

Revisão somente leitura sobre `git diff d62f26b..a14a79b` numa cópia temporária, no escopo de revisão de código e segurança. Rodou 913 testes Django (cobertura 100% de `income`/`reminders`), 826 Vitest, o E2E novo 18/18 em três larguras (Django em 8011, Vite em 5174, banco próprio), `ruff`, `mypy`, `tsc`, ESLint, Prettier, `makemigrations --check`, contrato sem drift, `build`, `design:check` e `check_svg_only`. Nenhum achado crítico ou alto; isolamento por dono, CSRF, mass assignment, validação, contrato e cobertura conferidos. Dois médios e quatro baixos, todos reproduzidos e corrigidos no commit `935727b`, com teste novo que falhava antes:

- **Médio, data extrema estourava o vencimento** (`reminders/serializers.py`): `last_done_on` em `9999-12-31` (ou `9001-01-01` + 1.000 anos) era gravado, e aí a resposta, a lista e o detalhe rejeitavam o registro com 500; agora o `validate` do serializer calcula o vencimento com os campos mesclados (inclusive no PATCH) e recusa no campo `last_done_on` com 400, sem gravar. Testes cobrem POST (dias/semanas/meses/anos) e PATCH (data e intervalo).
- **Médio, "Feito hoje" falhava em silêncio** (`RemindersPage.tsx`): erro na ação não gerava aviso; agora mostra toast de erro (`formError(error) ?? error.message`) e a linha permanece como estava; teste cobre o 500.
- **Baixo, "Cancelar" morto no estado vazio de `/renda`** (`IncomePage.tsx`/`SectionForm.tsx`): o formulário inicial oferecia um Cancelar que nada fazia; `SectionForm` aceita `onCancel` opcional e o cadastro inicial não mostra o botão; teste cobre a ausência.
- **Baixo, falha de `options/` abria o formulário com seletores vazios** (`RemindersPage.tsx`): agora o formulário só aparece com as opções carregadas; se falharem, mostra erro com "Tentar de novo"; teste cobre a falha e a recuperação.
- **Baixo, resumo calculado três vezes por item** (`reminders/serializers.py`): `summarize()`/`today()` rodavam separados em cada campo derivado, podendo divergir na virada do dia; passou a ser calculado uma vez em `to_representation`.
- **Baixo, lacunas de teste e convenção**: `income` não tinha `tests/test_access.py`; os testes de acesso foram movidos para lá, e ganharam teste de CSRF para PUT/PATCH/DELETE de lembretes.

Notas do revisor sem mudança: `PUT` parcial mantém os campos com default (como nas outras apps); notação científica/`_` em Decimal é aceita como na Sprint 7; `counts()` percorre os lembretes em Python numa consulta (volume pessoal); `format_brl` usa espaço comum e o `Intl` do frontend usa NBSP.

*Ajuste pós-entrega (decisão do autor, 2026-12-25)*

- **Lembrete único (D-42, RF15, CA-15.4 a CA-15.6):** na validação visual da Sprint 8 o autor aprovou o restante e pediu lembretes que não se repetem, para o que acontece uma vez só (ex.: "teste ergométrico").
- **Backend:** `Reminder` ganhou `repeat` (padrão verdadeiro) e `done_on`; `interval_value` e `interval_unit` passaram a aceitar nulo no lembrete único (`reminders.0002_one_time_reminder`, que também readequou a `CheckConstraint` — quem repete tem intervalo de 1 a 1.000, unidade e não tem `done_on`; o único não tem intervalo — e a ordenação, com `done_on` nulos primeiro, para os feitos irem ao fim). `summarize()` usa a própria data como vencimento no único e devolve a situação `done` ("Feito") quando `done_on` está preenchido; `interval_label` devolve "única vez"; `counts()` não conta os feitos; `mark_done` grava `done_on` sem mudar a data (repetir mantém a primeira); `update_reminder` apaga `done_on` ao voltar a repetir e ao mudar a data do único. O serializer aceita `repeat: false` sem intervalo (grava os dois campos nulos, mesmo que venham válidos), exige intervalo e unidade quando `repeat` é verdadeiro (400 no campo, inclusive no PATCH), ignora `done_on` enviado e expõe `repeat`, `done_on` e a opção `done` em `options/`. A descrição da seção no catálogo (`sections/registry.py`) passou a "O que se repete ou acontece uma vez só.".
- **Frontend:** o formulário ganhou a caixa "Lembrete único": marcada, esconde Intervalo e Unidade e troca o rótulo de "Última vez" para "Data" (com a dica "Não se repete"); a lista mostra "Categoria · única vez", "—" na última vez e no próximo quando feito, "· feito em dd/mm/aaaa", o selo Feito em tom neutro e esconde o botão "Feito hoje" no que já foi feito; o toast do único diz "Lembrete concluído.".
- **Revisão independente (2026-12-25):** revisão somente leitura sobre `git diff 7fb72fa..0470a7c` numa cópia temporária, no escopo de código e segurança; rodou 85 testes de Lembretes e Início, 21 do Vitest, `ruff`, `mypy`, `tsc`, ESLint, Prettier, contrato sem drift e conferiu a migração no PostgreSQL. Nenhum achado crítico, alto ou médio; três baixos, tratados no commit `acc3036` com teste: (a) `interval_unit` com nulo sem `blank=True` fazia o `full_clean` do modelo recusar um único válido (corrigido no modelo, com o campo declarado à mão no serializer para a API não aceitar string vazia); (b) a descrição da seção no catálogo ainda dizia só "o que se repete" (atualizada); (c) o lembrete único descarta um intervalo válido enviado, mas um intervalo inválido (ex.: zero) é recusado antes pelo campo — comportamento documentado, sem mudança. Testes novos também cobrem `done_on` enviado pelo cliente (ignorado) e intervalo enviado no PATCH de um único (descartado).
- **Verificação:** 936 testes Django (cobertura 99%; 20 novos em Lembretes, Início e seções), 833 no Vitest (5 novos), E2E `income-reminders.spec.ts` 21/21 nas três larguras e suíte completa local com 177 passaram e 2 pulados (os de celular), JS inicial 156,38 kB gzip, `ruff`, `mypy`, `makemigrations --check`, `check`, ESLint, Prettier, `tsc`, `design:check`, `api:check`, `check_svg_only` e `pre-commit` limpos. Migração aplicada no banco do host e no Compose (app reiniciado; `/health/` e Vite 200; `/api/v1/reminders/` 401 sem sessão).
- **CI:** run 51858522480 (commit `acc3036`, HEAD do push, 7 jobs verdes: https://github.com/LeandroFernandess/SIGP_V3/actions/runs/51858522480). O job E2E precisou de uma segunda execução: na primeira, o J18 das Finanças (Sprint 5C) falhou por overflow de 59 px em 375 px, não reproduzido no host nem na reexecução; o run do commit anterior (`0470a7c`, run 51857114949) foi cancelado pelo `cancel-in-progress` ao chegar o push seguinte, depois de backend, frontend, contrato e SVG passarem..

*Riscos e pendências*

- **Validação visual do autor:** aprovada em 2026-12-25 para `/renda`, `/lembretes`, cartões do Início e tema escuro, com o pedido de lembrete único, atendido no ajuste pós-entrega acima e validado pelo autor em 2026-12-25.
- O status é calculado na leitura: o que muda de situação à meia-noite só aparece quando a lista ou o Início são recarregados; não há fila nem notificação (fora da V1).
- `counts()` do cartão percorre os lembretes do usuário em Python (uma consulta); o custo cresce com o número de lembretes, aceitável no volume pessoal.
- A recusa de data que estoura o calendário está na API; inserção direta no banco (shell/ORM) com data assim quebraria a serialização (não há admin para o model).
- **Instabilidade no E2E das Finanças (Sprint 5C):** o J18 falhou uma vez no CI por overflow de 59 px em 375 px com os detalhes da posição abertos; passou na reexecução e não se repetiu no host (375, 768 e 1280 px, mesmo estado). Fica para investigar junto da tela de Finanças.
- **Não verificado:** aparelho real, Firefox, Safari/iOS e leitor de tela.

**Entrega:** Renda e Lembretes com cálculos corretos. **Verificada localmente em 2026-12-25** (host, E2E com `testserver` e Vite em portas próprias) **e no CI** (runs 51837559241 e 51841018906, 7 jobs verdes), com revisão independente feita em 2026-12-25. A validação visual do autor em 2026-12-25 aprovou o conjunto e pediu o lembrete único, atendido no ajuste pós-entrega acima; o lembrete único foi validado visualmente pelo autor em 2026-12-25.

---

### Sprint 9 — Documentos

**Objetivo:** seção Documentos com arquivos privados.
**Requisitos:** RF11.
**Bloqueios:** nenhum (D-13 e D-14 decididas). Confirmar a lista final de categorias (RF11).

- [x] App `documents`: envio com os validadores da Sprint 5, metadados (`original_filename`, `content_type`, `size_bytes`), categorias do RF11, substituição, exclusão com remoção do arquivo, download protegido, rotina de exclusão da seção (com arquivos); tela `/documentos` com filtro por categoria e busca por nome — `documents/` (migração `documents.0001_initial`, índice `(owner, category)`), `FileValidator("document")` e `protected_file_response` de `base/files.py`, `section_data.py`; `documents/tests/` (`test_api.py`, `test_access.py`, `test_services.py`, `test_section_data.py`). A tela ficou em `pages/DocumentsPage.tsx`, `features/documents/`, `components/FileUpload.tsx` e `tests/documents.test.tsx`.
- [x] Ícone do tipo de arquivo (PDF, imagem, documento, planilha) com Lucide — `file_kind` na API (`documents/services.py`) e `KIND_ICONS` em `pages/DocumentsPage.tsx` (`file-text`, `image`, `file-spreadsheet`, `file`); `FileKindTests` em `documents/tests/test_services.py` e "cada tipo tem um desenho diferente" em `tests/documents.test.tsx`.
- [x] Middleware `buffering` (limite de corpo) documentado para a Sprint 13 — seção "Limite de corpo no proxy (produção, Sprint 13)" do `README.md`. É só documentação: nenhum arquivo de stack mudou.
- [x] Cartão no Início — "N documentos" / "1 documento" (`documents/cards.py`); `DocumentCardTests` em `dashboard/tests/test_api.py`, "enviar um documento noutra guia atualiza o cartão" no Vitest e o cartão no `e2e/documents.spec.ts`.
- [x] **Testes:** CA-SEC.1 a CA-SEC.6; CA-11.1, CA-11.2, CA-11.4, CA-11.5; sem sessão no download → 401; E2E da jornada J7 — CA-SEC.1 em `test_access.py`; CA-SEC.2 em `test_api.py` e no Vitest; CA-SEC.3, 4, 5 e CA-02.6 em `test_api.py`; CA-SEC.6 e J7 em `e2e/documents.spec.ts` (375, 768 e 1280 px); CA-11.1 em `SizeTests` (11 MB → 400 no campo) e no Vitest (aviso antes do envio); CA-11.2 em `DeleteTests`; CA-11.4 em `AcceptedAndRefusedTypeTests`; CA-11.5 em `ListTests` e no Vitest; 401 sem sessão em `DownloadTests` (sem nenhum byte) e no E2E. Números em *Verificações*.
- [x] README atualizado (limites e tipos aceitos) — estado, "Seções disponíveis", seção Documentos, API, limite no proxy, componentes e estrutura.

**Decisões da execução (Sprint 9):** executada em 2026-12-25 na mesma VPS Linux das sprints anteriores, sem `sudo`. Ponto de partida `0a723fd`, com 936 testes Django e 833 do Vitest verdes. Commits: `0ff02f2` (backend), `cbefba9` (tela), `0c594e3` (mypy e cobertura), `df5e7d2` (ajuste de layout), `3f48f52` (E2E), `6693f79` (README) e `9e65b6c` (este registro); publicados no `main` do `SIGP_V3` em 2026-12-25.

*Ambiente (seção 0)*

| Ferramenta | Encontrado | Ação |
|---|---|---|
| Python | 3.15.3 na `.venv` | Nada instalado; `requirements*.txt` não mudaram. |
| Node.js / npm | 26.15.1 / 12.2.2 | Mantidos; `package.json` e `package-lock.json` não mudaram. |
| PostgreSQL | 18.7 do sistema, em `127.0.0.1:5432` | `documents.0001_initial` aplicada no banco `sigp`. Testes em `test_sigp` e `test_sigp_e2e`. |
| Docker + Compose | stack `sigp_homolog` no ar | **Não operada durante a execução**, por instrução: nenhum comando `docker compose`, nada parado nem recriado, e a migração **não** foi aplicada no banco do Compose naquele momento. Houve um único `GET /health/` em `127.0.0.1:8000`, só leitura, depois do E2E (200), embora a instrução fosse não usar essa porta. Depois da entrega (2026-12-25), o `app` foi reiniciado e a migração foi aplicada no banco do Compose; `showmigrations` confirma `[X] 0001_initial`, `/health/` e o Vite respondem 200 e `/api/v1/documents/` responde 401 sem sessão. |
| Chromium (Playwright) | instalado | E2E local com `testserver` (18012) e Vite (15175) em portas próprias, `MEDIA_ROOT` numa pasta temporária. |

*API*

- **Rotas** (`/api/v1/documents/`): CRUD, `GET options/` (`{categories}`, na ordem do RF11) e `GET <id>/download/`.
- **Corpo:** `{id, name, category, category_label, description, original_filename, content_type, size_bytes, file_kind, file_kind_label, created_at, updated_at}`. Nenhuma resposta traz URL do arquivo; `file` é só de entrada.
- **Escrita:** `POST` em `multipart/form-data`, com `file` obrigatório. `PATCH` e `PUT` mudam os dados e, com `file`, substituem o arquivo; o antigo sai do disco depois do commit. Sem `file`, o atual fica. Se a gravação falhar, o arquivo novo é apagado.
- **Lista:** `?category=` e `?search=` (parte do nome, sem diferenciar maiúsculas), documentados no OpenAPI; 20 por página, mais novos primeiro (`-created_at`, `-id`), com número de consultas constante.
- **Download:** `attachment` com o nome original, `Content-Type` pela extensão gravada, `X-Content-Type-Options: nosniff` e `Cache-Control: private, no-store`. Arquivo ausente do disco responde 404.
- Todas as rotas exigem sessão, onboarding e seção ativa (inclusive o download); registro de outra pessoa responde 404; a gravação passa por `section_write`; CSRF exigido em todas as escritas.
- **Desativação (D-09):** o impacto mostra "N documentos" e "N arquivos, X MB", sem nomes; a exclusão apaga registros e arquivos depois do commit. A CA-03.5 passou a usar Compras e Documentos reais (7 registros e 2 arquivos).

*Frontend*

- Tela `/documentos`: "Novo documento", filtro "Todas" + categorias da API, busca por nome com Enter ou "Buscar", lista com ícone do tipo, nome, nome original, descrição, categoria e tamanho, "Baixar" (link comum, da mesma origem, sem `window.open`), editar, excluir com confirmação ("… e o arquivo serão apagados"), paginação de 20 e estados vazio (ilustração `documents`), sem resultados, erro e carregando.
- Formulário embutido com `useDirtyForm`; a edição envia só o que mudou (JSON, ou multipart quando há arquivo novo). Arquivo recusado na tela impede salvar, para não parecer que foi trocado.
- `components/FileUpload.tsx` novo; a checagem de tipo e tamanho saiu do `ImageUpload` para `lib/files.ts`, usada pelos dois, sem mudar os testes da foto e do tema.
- `lib/format.ts` ganhou `fileSize` (0 → "0 KB", menos de 1 KB → "1 KB", MB com uma casa); ícones `download`, `file`, `file-spreadsheet`, `file-text` e `image`; `design-system.html` regenerado com o `FileUpload`.

*Arquivo e validação*

- Validadores da Sprint 5 sem afrouxar: extensão, tamanho (10 MB) e conteúdo real; o `Content-Type` do navegador é ignorado. Entram PDF, JPEG, PNG, WebP, GIF, AVIF, HEIC/HEIF, DOCX, XLSX, XLS, ODS e CSV; DOCX com `vbaProject.bin`, `.docm`, SVG, texto com nome `.png` e executável com nome `.pdf` são recusados.
- `original_filename` guarda só o nome (sem caminho, com `/` ou `\`, e sem caracteres não imprimíveis); sem nada antes da extensão vira `arquivo.<ext>`; acima de 255, é cortado preservando a extensão.
- `content_type_for` (novo em `base/files.py`, usado também por `protected_file_response`) deriva o tipo da extensão gravada.
- O arquivo é gravado em `users/<user_uuid>/documents/<uuid4>.<ext>`, fora de qualquer URL pública; não há rota `/media/` (CA-11.3, coberta também em `documents`).

*Limite de corpo no proxy (Sprint 13)*

- O README descreve o middleware `buffering` do Traefik com `maxRequestBodyBytes=12582912` (12 MB, o mesmo teto do `RequestSizeLimitMiddleware`, que responde 413 `request_too_large`). Levar o middleware para a stack é da Sprint 13 (se a Sprint 9D precisar de envio maior, a rota dos livros terá de ter o seu).

*Verificações*

- Backend: **1.009 testes** (antes, 936), 99% de cobertura no total e 99% em `documents` (falta um ramo de `original_name` para nome sem extensão, que o envio não alcança). `ruff check`, `ruff format --check`, `mypy` (277 arquivos), `check`, `check --deploy` com `DEBUG=False`, `makemigrations --check`, `migrate`, `pip check`, `spectacular --validate --fail-on-warn` e `api:types` sem drift, `check_svg_only.py` e `pre-commit run --all-files` limpos; nenhum `.env` versionado. `pip-audit` não foi rodado (dependências inalteradas).
- Frontend: **888 testes no Vitest** em 36 arquivos (antes, 833); cobertura 98,51% instruções, 90,63% ramos, 98,9% funções e 99,5% linhas (`features/documents` com 93,93% de ramos); ESLint, Prettier, `tsc`, `design:check`, `npm audit --omit=dev` (zero) e build com **158,75 kB** de JS inicial (gzip; antes, 156,38; teto de 200) e CSS 6,26 kB (gzip).
- E2E: suíte completa local com **189 passaram e 2 pulados** (os de celular); `e2e/documents.spec.ts` são 12 deles (4 casos × 375, 768 e 1280 px, com axe, tema escuro, J7 e fechamento de guia suja).
- Conferência por mutação: sem o `delete_on_commit`, sem o descarte do arquivo órfão, sem o filtro de dono no download ou sem os arquivos no `purge`, testes de `documents` falharam.
- Conferência após a entrega (mesma data): 1.009 testes Django com cobertura 99%, 888 no Vitest (98,51% instruções, 90,63% ramos, 98,9% funções, 99,5% linhas), suíte E2E completa no host em portas próprias (189 passaram e 2 pulados, 12,0 min, `e2e/documents.spec.ts` 12/12), build com 158,75 kB de JS inicial (gzip), `ruff`, `mypy`, `tsc`, ESLint, Prettier, `design:check`, `api:check`, contrato sem drift, `makemigrations --check`, `check_svg_only` e nenhum `.env` versionado limpos.
- **CI:** run 51873979179 (commit `9e65b6c`, HEAD do push, 7 jobs verdes, inclusive o E2E contra a stack do Compose e o build da imagem: https://github.com/LeandroFernandess/SIGP_V3/actions/runs/51873979179).
- **Instabilidade no E2E das Finanças (Sprint 5C), reconfirmada:** o run 51876165802 (commit de documentação `e05c9c2`) falhou uma vez no job E2E, no J18 (overflow de 59 px em 375 px), o mesmo sintoma já registrado no bloco da Sprint 8; o J17 e o J18 rodaram de novo no host, em portas próprias, e passaram (2/2), e a reexecução do job no CI passou (run 51876165802, 7 jobs verdes: https://github.com/LeandroFernandess/SIGP_V3/actions/runs/51876165802). Continua para investigar junto da tela de Finanças.
- **Não verificado:** aparelho real (inclusive HEIC vindo de um iPhone), Firefox, Safari/iOS e leitor de tela.

*Ambiguidades resolvidas*

- **Categorias:** o bloqueio da sprint pede confirmar a lista final do RF11, e o autor ainda não confirmou. Ficaram as nove do RF11, na ordem: Pessoal, Profissional, Governo, Imóvel, Veículo, Financeiro, Saúde, Educação e Outros. Documento novo começa em Outros.
- Busca enviada por Enter ou "Buscar" (esvaziar o campo limpa na hora); não diferencia maiúsculas, mas diferencia acentos.
- Mudar o filtro ou a busca volta à página 1. Depois de enviar, o filtro e a busca continuam aplicados: um documento fora deles não aparece na lista, e o aviso "Documento enviado." confirma o envio.
- A resposta informa a família do arquivo (`file_kind`: PDF, imagem, planilha ou documento), para a tela escolher o ícone sem interpretar extensão.

*Dependências*

- Nenhuma nova.

*Revisão da sprint*

Auto-revisão pelo próprio agente, no escopo do `lf-code-review` e do `lf-security-review` (por inspeção), com conferência visual por capturas de tela; a revisão independente pós-implementação está abaixo. Nenhum achado crítico, alto ou médio na auto-revisão; os pontos baixos estão em *Riscos e pendências*. Achados corrigidos durante a execução: `documents` faltava nas listas do `mypy` e da cobertura no `pyproject.toml`; "Baixar" quebrava de linha na tabela; a enumeração de categorias gerava aviso de colisão no OpenAPI (`ENUM_NAME_OVERRIDES`).

*Revisão independente (pós-implementação, 2026-12-25)*

Revisão somente leitura sobre `git diff 0a723fd..9e65b6c` (45 arquivos, fora `PRD.md` e `design_system`), no escopo de revisão de código e segurança, numa cópia temporária. Rodou 1.009 testes Django (banco próprio `test_sigp_review`), 888 Vitest, conferiu `schema.yml` regenerado sem diferença, `makemigrations --check`, `design:check` e `tsc`, e fez sondas próprias de API para nomes com aspas, ponto e vírgula, barra invertida, acentos e mais de 300 caracteres, caractere de controle, curingas de SQL e XSS, além de cabeçalhos do download, validação pelo conteúdo real, isolamento por dono, atomicidade de substituição e exclusão, purga da seção, CSRF e 401. Nenhum achado confirmado e nenhum desvio de especificação. Limitações declaradas pelo revisor: não reexecutou o E2E nem o navegador real (axe, larguras e tema escuro são os resultados locais e do CI registrados), não houve proxy Traefik real nem banco do Compose, e não verificou aparelho real, Firefox, Safari/iOS nem leitor de tela. Riscos já registrados que reconfirmou: sem cota por pessoa, exclusão de conta sem apagar arquivos (Sprint 11), filtro sem aviso quando `options/` falha, CSV Windows-1252 servido como `charset=utf-8`, limite do proxy na Sprint 13 e categorias aguardando o autor.

*Riscos e pendências*

- **Stack do Compose:** resolvida depois da entrega: o `app` foi reiniciado em 2026-12-25 e a migração `documents.0001_initial` foi aplicada (`showmigrations` mostra `[X] 0001_initial`); `/health/` e o Vite respondem 200 e `/api/v1/documents/` responde 401 sem sessão.
- **Push e CI:** feitos em 2026-12-25 (run 51873979179, 7 jobs verdes).
- **Categorias do RF11:** confirmadas pelo autor em 2026-12-26: as nove do RF11, na ordem.
- **Validação visual do autor:** aprovada em 2026-12-26, para `/documentos`, cartão do Início e tema escuro.
- Não há cota de armazenamento por pessoa: cada arquivo tem até 10 MB, sem limite de quantidade.
- Apagar um `User` leva os registros em cascata, mas não os arquivos; a exclusão de conta (Sprint 11) precisa chamar a rotina de exclusão de cada seção.
- Se as categorias não carregarem e não houver formulário aberto, o filtro mostra só "Todas", sem aviso.
- CSV em Windows-1252 é baixado com `charset=utf-8` no `Content-Type` (mapa já existente); os bytes não mudam.
- O limite do proxy só vale em produção depois da Sprint 13; até lá, o teto é o do Django.

**Entrega:** documentos de vários formatos guardados e baixados com segurança. **Verificada localmente em 2026-12-25** (host, E2E com `testserver` e Vite em portas próprias) **e no CI** (run 51873979179, 7 jobs verdes), com revisão independente em 2026-12-25. A validação visual do autor foi aprovada em 2026-12-26, junto da lista de nove categorias do RF11.

---

### Sprint 9B — Exames médicos e histórico de resultados

**Objetivo:** exames com laudo, resultados, histórico em gráfico SVG e comparações.
**Requisitos:** RF10, RF06 (cartão).
**Bloqueios:** nenhum. A digitação e a revisão de resultados feitas aqui são a mesma tela que a Sprint 9C usa para revisar as sugestões da IA.

- [x] App `health`: models `MedicalExam`, `HealthMarker` e `ExamResult`; serializers; `OwnedViewSet` de exames com resultados aninhados; rotina de exclusão da seção (com arquivos) — `health/models.py`, `serializers.py`, `views.py` e `section_data.py`, migração `health.0001_initial`; `test_models.py`, `test_api.py` e `test_section_data.py` (purga com arquivos e CA-03.5).
- [x] `health/services.py`: `normalize_marker_name()`, `result_status()`, `marker_history(user, marker, period)`, `compare_exams(a, b)`, `compare_periods(marker_ids, p1, p2)` e junção/renomeação de marcadores — `test_services.py`, `test_markers.py` e `test_compare.py`; `compare_periods` recebe também `user` (ver *Ambiguidades resolvidas*).
- [x] Endpoints: `/api/v1/health/exams/`, `/exams/<id>/report/` (download e "Abrir laudo"), `/markers/` (autocompletar só do próprio usuário), `/markers/<id>/history/?from=&to=`, `/compare/exams/?a=&b=`, `/compare/periods/?…` — `health/urls.py`; `test_api.py`, `test_report.py`, `test_markers.py`, `test_compare.py` e `test_access.py`.
- [x] Tela `/exames`: lista com filtro por período e especialidade; formulário do exame com envio do laudo e tabela editável de resultados (autocompletar de marcador, unidade, faixa) — `pages/HealthPage.tsx` e `features/health/` (`ResultsEditor` próprio, para a 9C); `tests/health.test.tsx` e `e2e/health.spec.ts`.
- [x] Tela de histórico do marcador: componente `HealthTrendChart` (SVG próprio, tokens de cor, faixa sombreada, pontos fora da faixa com ícone), tabela equivalente e filtro de período — `HealthTrendChart.tsx`, `trend.ts` e `HistoryView.tsx`; `tests/health-chart.test.tsx`, o bloco "histórico" de `tests/health.test.tsx` e `e2e/health.spec.ts`.
- [x] Telas de comparação entre dois exames e entre dois períodos — `CompareExams.tsx` e `ComparePeriods.tsx`; blocos "comparar exames" e "comparar períodos" de `tests/health.test.tsx` e `e2e/health.spec.ts`.
- [x] Cartão no Início: resultados fora da faixa no último exame — `health/cards.py`; `test_card.py`, `tests/dashboard.test.tsx` e `e2e/health.spec.ts`.
- [x] **Testes:** CA-SEC.1 a CA-SEC.6; CA-10.1 a CA-10.10; Vitest do `HealthTrendChart` (escala, faixa, pontos, tabela, `aria`); E2E: enviar laudo → digitar resultados → ver histórico → comparar, com axe — CA-SEC.1 em `test_access.py`; CA-SEC.2 em `test_api.py` e no Vitest; CA-SEC.3, 4 e 5 em `test_api.py`; CA-02.6 em `test_models.py`; CA-SEC.6 em `e2e/health.spec.ts` (375, 768 e 1280 px); CA-10.1 em `test_report.py`; CA-10.2 e 10.3 em `test_api.py`; CA-10.4 em `test_services.py` e `test_api.py`; CA-10.5 em `test_services.py`, `test_markers.py`, Vitest e E2E; CA-10.6 em `test_services.py`, `test_compare.py`, Vitest e E2E; CA-10.7 em `test_compare.py`; CA-10.8 em `test_markers.py`, Vitest e E2E; CA-10.9 em `test_models.py`, `test_markers.py` e `test_api.py`; CA-10.10 em `test_services.py` e `test_api.py`; Vitest do gráfico em `tests/health-chart.test.tsx`. Números em *Verificações*.
- [x] README: como registrar exames e ler o histórico — seção "Exames médicos e controles" em *Seções disponíveis*, a linha da tabela-resumo e os endpoints na tabela da API.

**Decisões da execução (Sprint 9B):** executada em 2026-12-26 na mesma VPS Linux das sprints anteriores, sem `sudo`. Ponto de partida `befe1f8`, com 1.009 testes Django e 888 do Vitest verdes. Commits: `4e8cafa` (arquivos compartilhados em `base`), `47c54a9` (backend), `b70a1ff` (tela), `ad20c0c` (ajustes achados no E2E), `60e032a` (auxiliares de guias do E2E), `e000d8f` (README), `173de11` (este registro) e, depois da revisão independente, `73da303`, `47d22e3`, `c406bf7`, `615fb66`, `ffc569b`, `547512a` e `343bbe1` (correções); publicados no `main` do `SIGP_V3` em 2026-12-26.

*Ambiente (seção 0)*

| Ferramenta | Encontrado | Ação |
|---|---|---|
| Python | 3.15.3 na `.venv` | Nada instalado; `requirements*.txt` não mudaram. |
| Node.js / npm | 26.15.1 / 12.2.2 | Mantidos; `package.json` e `package-lock.json` não mudaram. |
| PostgreSQL | 18 do sistema, em `127.0.0.1:5432` | `health.0001_initial` aplicada no banco `sigp`. Testes em `test_sigp` e `test_sigp_e2e`. |
| Docker + Compose | stack `sigp_homolog` no ar | **Não operada durante a execução**, por instrução: nenhum comando `docker compose`, nada parado nem recriado, e a migração **não** foi aplicada no banco do Compose naquele momento. Depois da entrega (2026-12-26), o `app` foi reiniciado e `health.0001_initial` foi aplicada no banco do Compose; `showmigrations` mostra `[X]`, `/health/` e o Vite respondem 200 e `/api/v1/health/exams/` responde 401 sem sessão. |
| Chromium (Playwright) | instalado | E2E local com `testserver` (18013) e Vite (15176) em portas próprias, `MEDIA_ROOT` numa pasta temporária. |

*API*

- **Rotas** (`/api/v1/health/`): CRUD de `exams/`; `GET exams/<id>/report/` (`?inline=1`); `GET markers/` (`?search`, paginado), `PATCH markers/<id>/`, `POST markers/<id>/merge/` (`{target}`), `GET markers/<id>/history/` (`?from`, `?to`); `GET compare/exams/` (`?a`, `?b`); `GET compare/periods/` (`?from1&to1&from2&to2`, `markers` opcional); `GET options/` (`{specialties, exams, years}`). Não há `POST /markers/` nem exclusão de marcador: ele nasce do resultado digitado.
- **Exame:** `{id, collected_on, name, specialty, lab, doctor, notes, original_filename, content_type, size_bytes, results, results_count, out_of_range_count, created_at, updated_at}`; a lista já traz os resultados, com número de consultas constante, por coleta mais recente (`-collected_on`, `-id`), 20 por página, filtros `specialty`, `from` e `to`. Decimais vão como texto.
- **Escrita:** `multipart/form-data` ou JSON; `results` como lista ou texto JSON, até 200; o marcador vai pelo nome, nunca por id. `results` ausente ou em branco mantém os gravados; uma lista substitui todos (`[]` apaga). Erros em `results.<índice>.<campo>`; faixa invertida no `reference_max`. Item que não é objeto JSON responde em pt-BR em `results.<índice>.non_field_errors`; unidade só com caracteres invisíveis é recusada; `markers` em `compare/periods` com mais de 19 dígitos responde 400 (antes, 500). `options/` devolve `years` (anos com coleta, do mais recente ao mais antigo).
- **Laudo:** `attachment` com o nome original; `?inline=1` responde `inline` com `Content-Security-Policy: sandbox`; `nosniff` e `private, no-store`. Todas as rotas exigem sessão, onboarding e seção ativa; registro de outra pessoa responde 404; a gravação passa por `section_write`; CSRF em todas as escritas.
- **Desativação (D-09):** o impacto mostra exames, resultados, marcadores e arquivos com o tamanho, sem nomes; a exclusão apaga tudo e os arquivos depois do commit.

*Frontend*

- `/exames` tem quatro guias internas, comandadas pelo endereço (`?ver=historico&marcador=<id>`, `?ver=comparar`, `?ver=periodos`), então o voltar do navegador funciona. `features/finances/Views.tsx` passou para `components/Views.tsx`, com a opção de ser controlada.
- **Lista:** os resultados ficam recolhidos em "Ver resultados de …" (um exame pode ter dezenas); a contagem e quantos estão fora da faixa ficam sempre à vista.
- **Formulário:** embutido, com `useDirtyForm`; conferência local de marcador, valor, unidade e faixa, foco no primeiro campo errado; linha totalmente em branco é ignorada. A edição manda só o que mudou. `ResultsEditor` é controlado e separado do formulário, para a 9C.
- **Números digitados:** `92`, `92,5`, `0,85`, `0.85` e `1.234,5`; um único ponto seguido de três dígitos (`7.500`) é recusado como ambíguo. Até 10 dígitos inteiros e 4 casas, como a coluna.
- **Autocompletar:** `<input list>` com `<datalist>`, consultando `/markers/?search=` com 200 ms de espera.
- **Gráfico:** SVG próprio; largura do `viewBox` igual à do espaço (texto de 12 px legível no celular); pontos fora da faixa em losango; dica com data, valor e situação; faixa e limites só dos tokens. Faixa e tabela usam a referência do resultado mais recente de cada unidade; a tabela mostra a de cada exame.
- **Comparar períodos:** começa no ano passado contra o atual; a média aparece com as casas dos valores medidos e no mínimo 2; a escolha de marcadores é feita na tela, sobre a resposta.
- `lib/format.ts` ganhou `decimal`, `decimalPlaces`, `signedDecimal`, `signedPercent`, `parseDecimal`, `decimalInput` e `oneYearBefore`; ícones `arrow-up` e `arrow-down`; `design-system.html` regenerado.
- **Filtro de período (RF10.7):** campo "Ano" (além de De/Até e dos atalhos) na lista, no histórico e em "Comparar períodos"; "Comparar exames" ganhou o filtro por período sobre as escolhas de exame. O filtro de especialidade se solta quando a opção escolhida some das opções.
- `List` passa o índice à `rowKey` (a chave de "Comparar exames" pode repetir marcador e unidade); `CompareExams` usa `marker_id-índice`.
- **Componente compartilhado alterado:** `List` ganhou `relative` no contêiner com rolagem. Os textos `sr-only` das colunas distantes escapavam dele e criavam rolagem horizontal na página (achado no E2E com nomes longos).

*Arquivo e validação*

- Laudo: os validadores `EXAM` da Sprint 5 sem afrouxar (PDF, JPEG, PNG, WebP, GIF, AVIF, HEIC/HEIF, até 10 MB, conteúdo real); gravado em `users/<user_uuid>/health/<uuid4>.<ext>`; sem rota `/media/`. A troca apaga o antigo depois do commit e uma gravação que falha descarta o novo (`original_name` e `discarding_new_file` foram para `base/files.py`, usados também por Documentos).
- **PDF com `sandbox` (conferido):** no Chromium do Playwright (canal `chromium`), o leitor de PDF exibiu o laudo com o cabeçalho, igual ao controle sem ele.

*Verificações*

- Backend: **1.126 testes** (antes, 1.009), 99% de cobertura no total e 99% em `health`. `ruff check`, `ruff format --check`, `mypy` (299 arquivos), `check`, `check --deploy` com `DEBUG=False`, `makemigrations --check`, `migrate`, `pip check`, `spectacular --validate --fail-on-warn` e `api:types` sem drift, `check_svg_only.py` e `pre-commit run --all-files` limpos; nenhum `.env` versionado.
- Frontend: **1.011 testes no Vitest** (antes, 888); cobertura 97,91% instruções, 91,03% ramos, 98,11% funções, 98,97% linhas (antes, 98,51% instruções, 90,63% ramos, 98,9% funções, 99,5% linhas), `features/health` com 90,59% de ramos; ESLint, Prettier, `tsc`, `design:check`, `npm audit --omit=dev` (zero) e build com **167,77 kB** de JS inicial (gzip; antes, 158,75; teto de 200) e CSS 6,53 kB (antes, 6,26).
- E2E: suíte completa local com **198 passaram e 2 pulados (o caso só de celular em 768 e 1280 px), 13,3 min**; `e2e/health.spec.ts` são 9 deles (3 casos × 375, 768 e 1280 px, com axe, tema escuro e textos longos).
- Conferência por mutação (backend): sem o `delete_on_commit`, sem o descarte do arquivo órfão, sem a trava da seção, sem a conferência de dono do resultado, com a unificação de unidades quebrada, sem os arquivos no `purge`, sem o `sandbox` ou com o cartão ignorando os valores abaixo, testes de `health` falharam.
- Conferência após a entrega e as correções da revisão (mesma data): **1.132 testes Django** (antes 1.126) com cobertura 99% (99% em `health`), **1.018 no Vitest** (antes 1.011; 97,93% instruções, 91,23% ramos, 98,13% funções, 98,98% linhas), suíte E2E completa no host em portas próprias (198 passaram e 2 pulados, 16,7 min, `e2e/health.spec.ts` 9/9), build com 168,09 kB de JS inicial (gzip), `ruff`, `mypy` (299 arquivos), `tsc`, ESLint, Prettier, `design:check`, `api:check`, contrato sem drift (`schema.yml` e `schema.d.ts` com `years`), `makemigrations --check`, `check_svg_only` e `pre-commit` limpos.
- **CI:** run 51998607792 (commit `343bbe1`, HEAD do push) — backend, frontend, contrato e SVG verdes; o E2E falhou uma vez no J18 das Finanças (overflow de 59 px em 375 px, a mesma instabilidade já registrada nas Sprints 8 e 9, que não reproduz no host) e passou na reexecução do job (7 jobs verdes: https://github.com/LeandroFernandess/SIGP_V3/actions/runs/51998607792). O run anterior (51985840704, commit `173de11`) falhou pelo mesmo J18 e passou na reexecução; o run que fechou a Sprint 9 (51879702572) também tinha passado.

*Ambiguidades resolvidas*

- **Unidades:** só se unificam espaços, o `l` de litro e as duas letras µ; `mg` e `Mg`, `mm` e `mM` são diferentes. Nada é convertido (CA-10.8).
- **Marcadores:** o nome é comparado sem acento, caixa e espaços repetidos; vale a primeira grafia. Marcador que ficou sem resultado é mantido (dá para juntá-lo) e sai na desativação da seção.
- **Situação:** os limites contam como dentro; com um só limite, compara com ele; sem nenhum, "Sem referência".
- **Comparação:** diferença = B - A; variação = (B - A) / A, com uma casa, vazia se A = 0 ou se as unidades diferem. Marcador repetido no mesmo exame é pareado por unidade e o que sobrar aparece ao lado.
- **Assinatura:** `compare_periods(marker_ids, p1, p2, *, user)` recebe `user` além do que a sprint lista, para o isolamento por dono.
- **`options/`** devolve também os exames, para os seletores da comparação terem todos, e não só a primeira página.
- **Cartão:** "último exame" é o de coleta mais recente; `count` é o número de resultados fora da faixa.

*Dependências*

- Nenhuma nova.

*Revisão da sprint*

Auto-revisão pelo próprio agente, no escopo do `lf-code-review` e do `lf-security-review` (por inspeção), com conferência visual por capturas em 375, 768 e 1280 px; a revisão independente pós-implementação está abaixo. Achados corrigidos durante a execução: rolagem horizontal com nomes longos (tabela, unidade no título e caixas de marcação), rótulos do eixo y cortados com valores grandes, nome acessível do botão "Abrir exame" diferente do texto, campos de data espremidos no celular, lixeira quebrando de linha e comparação ainda consultando um exame excluído.

*Revisão independente (pós-implementação, 2026-12-26)*

Revisão somente leitura sobre `git diff befe1f8..173de11` (67 arquivos, fora `PRD.md` e `design_system`), no escopo de revisão de código e segurança, numa cópia temporária. Rodou 1.126 testes Django (banco próprio `test_sigp_review`), 1.011 Vitest, `ruff`, `mypy`, `makemigrations --check`, `spectacular --validate --fail-on-warn`, ESLint, `tsc`, `design:check`, `api:check` e o build, e fez sondas próprias de isolamento por dono em todas as rotas novas, validação de `results`, cabeçalhos e CSRF, atomicidade da criação, da troca de laudo e de resultados (rollback preserva o antigo e apaga o novo), cálculo de situação, diferença e percentual, normalização de marcadores, purga e cartão do Início. Achados confirmados e corrigidos, cada um com teste que falhava antes: dois médios (o filtro de especialidade ficava preso a uma opção que sumia e escondia a lista; `compare/periods` respondia 500 com `markers` de mais de 4.300 dígitos), dois baixos (chave React repetida em "Comparar exames" com resultados repetidos do mesmo marcador e unidade; unidade só com caractere invisível aceita) e um desvio de especificação (RF10.7 sem o modo "ano" no filtro de período e sem filtro de período em "Comparar exames"); também foi corrigida uma observação menor (item de `results` que não é objeto respondia em inglês). Correções nos commits `73da303`, `47d22e3`, `c406bf7`, `615fb66`, `ffc569b`, `547512a` e `343bbe1`. Limitações declaradas pelo revisor: não reexecutou o E2E nem navegador real; riscos já registrados reconfirmados sem alteração (ProtectedError ao apagar usuário, variação percentual com A negativo, perda de formulário sujo ao abrir outro exame, nomes de marcadores na URL, HEIC inline, ausência de cota).

*Riscos e pendências*

- **Push e CI:** feitos em 2026-12-26 (commits até `343bbe1`; run 51998607792, 7 jobs verdes depois da reexecução do E2E, que falhou uma vez no J18 das Finanças pela instabilidade já registrada).
- **Stack do Compose:** resolvida depois da entrega: o `app` foi reiniciado em 2026-12-26 e `health.0001_initial` foi aplicada (`showmigrations` mostra `[X]`); `/health/` e o Vite respondem 200 e `/api/v1/health/exams/` responde 401 sem sessão.
- **Exclusão de conta (Sprint 11):** `ExamResult.marker` é `PROTECT`, então `User.delete()` de quem tem resultados levanta `ProtectedError` (há teste que documenta). A exclusão de conta precisa rodar a purga de cada seção antes. Nada apaga usuários hoje.
- **Variação percentual com valor negativo:** a fórmula do requisito, seguida à risca, inverte o sinal quando A é negativo.
- **HEIC em "Abrir laudo":** navegadores, em geral, não exibem HEIC; resta "Baixar".
- Abrir outro exame (pela lista ou por um ponto do histórico) com um formulário alterado troca o formulário sem perguntar, como nas outras seções; numa tabela de resultados longa, a perda pesa mais.
- A busca de marcador e o filtro de especialidade vão na URL; um log de acesso no proxy (Sprint 13) registraria nomes de marcadores, embora nunca valores.
- Não há cota de armazenamento por pessoa.
- Observações menores registradas sem mudança: o estado vazio de `/exames` tem dois botões "Novo exame"; na comparação de períodos a média usa as casas do mínimo e do máximo; o campo "Ano" mostra o ano em curso mesmo sem exame nele; o filtro de período de "Comparar exames" não vai para o endereço.
- **Não verificado:** aparelho real, Firefox, Safari/iOS, Google Chrome (só o Chromium), leitor de tela e revisão visual do autor.

**Entrega:** o usuário guarda os laudos, acompanha cada marcador ao longo do tempo e compara coletas e períodos. **Verificada localmente em 2026-12-26** (host, E2E com `testserver` e Vite em portas próprias) **e no CI** (run 51998607792, 7 jobs verdes depois da reexecução do E2E), com revisão independente em 2026-12-26. A validação visual do autor foi aprovada em 2026-12-26, junto das nove categorias do RF11.

---

### Sprint 9C — Base de IA e leitura de laudos

**Objetivo:** infraestrutura comum de IA (provedor, consentimentos, limites, registro de uso) e leitura dos laudos com revisão.
**Requisitos:** RF10.3, §15.9, §15.10.
**Bloqueios:** nenhum (D-29, D-30, D-33, D-35 e D-36 decididas).

- [x] Serviço `hermes` em container no `docker-compose.yml` de desenvolvimento e no stack, só na rede interna, volume `hermes_data`, servidor de API habilitado por `API_SERVER_ENABLED` + `API_SERVER_KEY`, `API_SERVER_CORS_ORIGINS` vazio, provedor OpenCode Go (D-43; na entrega, Zen), ferramentas restritas (§15.10.4), `agent.max_turns` baixo e `gateway.api_server.max_concurrent_runs` definido; serviço de provisionamento de perfis — os dois containers subiram no Compose em 2026-12-26 e criaram, usaram e apagaram perfis de verdade (ver *Decisões da execução*); `max_concurrent_runs` segue o padrão do Hermes (comando no README)
- [x] Caminho até o Hermes pessoal do autor só para o `SIGP01` (§15.10.2), validado com um teste de que outro usuário nunca chega a ele — `ai/providers/destinations.py` e `ai/tests/test_providers.py`; o caminho de rede real até o host está pendente (ver *Decisões da execução*)
- [ ] Validar com chamadas reais: criação, uso e exclusão de perfis por usuário, restrição de ferramentas, entrega das ferramentas do SIGP (MCP ou requisição), envio de PDF e imagem, saída em JSON e tempo de resposta; registrar em "Decisões da execução" — em 2026-12-26, antes da D-43, foi validado com o modelo Go `deepseek-v4.1-flash` num perfil sem ferramentas: perfis criados e apagados de verdade, restrição de ferramentas, imagem e texto (o PDF vai como texto ou imagens), JSON e tempo; em 2026-12-28 o autor validou e aprovou as chamadas reais com 5 a 10 laudos pelo DeepSeek V4.1 Flash nos perfis do SIGP; falta a entrega das ferramentas do SIGP (Sprint 11B)
- [x] Medir custo, tempo e precisão com 5 a 10 laudos reais pelo DeepSeek V4.1 Flash (D-43) e registrar o custo por laudo; o catálogo inicial passa a ter só esse modelo liberado para todos — validado e aprovado pelo autor em 2026-12-28
- [x] App `ai`: `ai/providers.py` (cliente do Hermes, destino escolhido pelo usuário autenticado, tempo limite, tratamento de erro e recusa, chaves lidas de secret), provisionamento e exclusão do perfil, `AIModelOption`, `AILimit`, `AIUsage`
- [x] Consentimentos `ai_consented_at` e `health_ai_consented_at` (telas, endpoints, revogação em Configurações → Privacidade) e texto da política `[A VALIDAR jurídico]` — o texto segue `[A VALIDAR jurídico]`
- [x] `health/ai.py`: JSON Schema da extração e validação da resposta pelo serializer
- [x] Endpoint `POST /api/v1/health/exams/<id>/ai-read/` com limite diário, `AI_ENABLED`/`HEALTH_AI_ENABLED` e consentimento de saúde
- [x] Tela: botão "Ler valores com IA", progresso, sugestões na tabela de revisão da Sprint 9B
- [x] Registro de uso (tokens por chamada) sem conteúdo
- [x] **Testes:** CA-10.11 a CA-10.16, CA-16.9, CA-16.16 e CA-16.17 com o Hermes simulado; consultar `/v1/toolsets` e `/v1/skills`; E2E: enviar laudo → ler com IA (simulado) → corrigir uma linha → confirmar, com axe — `ai/tests/`, `health/tests/test_ai_*.py`, `tests/ai.test.tsx` e `e2e/ai.spec.ts`; `/v1/toolsets` e `/v1/skills` contra o simulador; a parte *Manual* de CA-16.16 e CA-16.17 foi validada no Compose em 2026-12-26 (ver *Decisões da execução*); a de CA-16.9 segue pendente
- [x] README: como ativar a leitura por IA, variáveis, limite diário e custo medido

**Entrega:** a pessoa envia o laudo, recebe os valores sugeridos e confirma com poucos ajustes.

**Decisões da execução (Sprint 9C):** executada em 2026-12-26 na mesma VPS, sem `sudo`, a partir de `0aa6ba2` (1.132 testes Django e 1.018 no Vitest verdes). Sem `git push`. Commits: `ecd64c4`, `2c7fa41`, `0b74ae0`, `6df8423`, `f9f5a49`, `94beced`, `0e06dc7`, `19b0874` e `b87275a` (registro); depois da revisão independente, `47fa9bb`, `409bcdf`, `ccec70b`, `7ee093f`, `aed34f1`, `adf4475`, `59097fb`, `fbd1f3b` e o desta atualização. Os fatos sobre o Hermes 1.1.1 (imagem fixada por digest no Compose) vieram dos testes do autor antes da sprint e **não** foram repetidos aqui.

*Ambiente*

- **Nenhum `docker compose up/down/restart`**, só `config -q` e consultas de leitura. Nenhum container `hermes` foi iniciado; nada em `~/.hermes` nem no host.
- A stack de desenvolvimento monta o repositório: o `app` parou de responder quando o código passou a importar `pypdfium2`, ausente da imagem antiga, e o banco dela não tem `accounts.0005` nem `ai.0001`. Ambos se resolvem com `docker compose up -d --build`.
- E2E com `testserver` e Vite em portas próprias (18019 e 15189) e banco `test_sigp_ai_e2e`.

*Decisões fora do enunciado*

- **Retenção zero:** `AIModelOption.zero_retention`; a leitura de laudos só usa modelo com essa marca (§15.10.3). Quem cadastra responde por ela.
- **Data e versão do aceite** (§15.10.5): `User.ai_consent_version` e `health_ai_consent_version`.
- **Ferramentas e skills conferidas antes de cada envio:** com qualquer toolset ligado ou skill além da `hermes-agent` no destino, 503 `ai_profile_unsafe` e o laudo não sai; o `ai_check` sai com erro em qualquer problema. Custa uma chamada a mais (`/v1/skills`). Vale para o Hermes pessoal do autor, que só passa a ler laudos com o servidor de API sem ferramentas **e sem skills** (§15.10.2).
- **Consentimento conferido duas vezes:** na entrada e de novo antes do envio.
- **Limite diário:** a leitura é reservada **antes** de o arquivo ser preparado, porque converter um PDF custa servidor: um laudo ilegível também conta, assim como a chamada que falhou no modelo. O lugar volta quando a falha é do serviço (sem modelo ou configuração), quando o consentimento é retirado no meio ou quando o provedor falha sem cobrar. Destino, perfil, ferramentas e skills são conferidos antes da reserva, sem abrir o arquivo. A desativação da seção IA mantém o uso do dia, para não zerar o limite.
- **Modelo:** o SIGP envia o apelido e também grava o modelo escolhido como padrão do perfil. As `model_routes` de um perfil **não** valem em `/p/<perfil>/` (verificado em container real na revisão); o provisionador as aplica no agente default com `hermes config set`, que reinicia o adaptador da API, e por isso só quando o conjunto muda (estado em `/opt/data/.sigp-provisioner-state.json`). Falha no CLI responde 500 e é tentada de novo no próximo pedido.
- **Agente default:** o provisionador tira as ferramentas dele, fixa `max_turns` 6 e desliga o plugin do app móvel na primeira criação de perfil; o passo manual saiu do README.
- **PDF escaneado** vai como imagens: exige um modelo que leia imagem, não PDF.
- **Recurso desligado:** `PUT /ai/consents/` recusa o aceite com 400 `ai_disabled`, sem gravar nada; revogar continua possível (LGPD, art. 8º, §5º).
- **Exclusão do perfil repetida:** `GET /ai/status/` de quem não tem o aceite da IA (fora o dono e o modo simulado) agenda outra vez a exclusão. Um perfil que sobrou de uma falha fica retido até a próxima consulta de estado ou revogação; a exclusão de conta (Sprint 11) precisa forçar a limpeza.
- **Provisionador:** recusa subir com chave vazia ou com `<...>` do arquivo de exemplo, confere a chave antes de ler o corpo e valida o `Content-Length`.
- **PID 1 do container `hermes` como root:** verificado na revisão com `ps`: o gateway roda como `hermes` (uid 10000) e os processos root são só os supervisores do s6. Sem mudança no Compose.
- **Seção inativa:** o `ai-read` responde 404, como no enunciado; o RF03.7 pede 403 `section_inactive` nos demais endpoints.
- **Código novo de erro:** 422 `ai_report_unreadable` para arquivo protegido ou corrompido.
- **Tela:** o laboratório lido só preenche o campo vazio; uma data de coleta diferente é apontada, sem sobrescrever. A leitura vale para o laudo salvo.
- **Compose:** `AI_ENABLED` e `HEALTH_AI_ENABLED` também em `environment`; o modelo padrão chega ao provisionador como `SIGP_DEFAULT_MODEL`, porque `environment` vazio apagaria o `env_file`.
- **Política de privacidade:** ganhou a seção de IA **sem** mudar `PRIVACY_POLICY_VERSION`. O envio tem aceite próprio; se o jurídico quiser novo aceite geral, basta mudar a versão `[A VALIDAR jurídico]`.
- **`ConfirmModal`:** confirmar dentro de um formulário também o enviava (o portal não isola eventos no React). Corrigido.
- **CA-10.15 no E2E:** a stack sobe com a leitura ligada e o caso intercepta `GET /ai/status/`; o 404 do endpoint é coberto no backend.

*Verificações*

- Backend: **1.293 testes** (antes da sprint, 1.132), cobertura 99% no total. Depois das correções da revisão, repetidos `ruff check`, `ruff format --check`, `mypy` (338 arquivos), `check`, `makemigrations --check`, `spectacular --validate --fail-on-warn` e `api:types` sem drift.
- `pip-audit` do `requirements.txt` (só a exceção já registrada), `check_svg_only.py` e `docker compose config -q` limpos na entrega; dependências e Compose não mudaram nas correções.
- Frontend: **1.040 no Vitest** (antes, 1.018); 97,92% instruções, 91,16% ramos, 98,2% funções, 99,02% linhas. ESLint, Prettier, `tsc`, `design:check`, `npm audit --omit=dev` (zero) e build com 170,69 kB de JS inicial (gzip; teto de 200).
- E2E no host (antes das correções da revisão; não repetido depois): **205 passaram, 2 pulados, 1 falhou e 1 não rodou** por causa da falha. A falha foi a J17 das Finanças (59 px de rolagem em 375 px, a instabilidade já registrada); J17 e J18 passaram ao repetir em banco novo. `e2e/ai.spec.ts`: 9 casos (3 × 375, 768 e 1280 px, com axe e tema escuro).
- CI não executado (sem push).

*Validação no container e chamadas reais (Hermes, 2026-12-26)*

- `docker compose up -d --build` recriou o `app` com o `pypdfium2`, subiu `hermes` e `hermes-provisioner` e aplicou `accounts.0005` e `ai.0001`; o banco do host recebeu as mesmas migrações. `/health/` e o Vite respondem 200.
- Provisionador real: `ensure_profile` criou `sigp-u-<uuid>` (primeira vez levou ~11 s, pelas chamadas ao CLI e pelo reinício do adaptador; depois 0,01 s), gravou `API_SERVER_KEY` derivada e `config.yaml` sem ferramentas; a chave derivada abriu `/p/<perfil>/v1/toolsets` (200, nenhuma ferramenta habilitada) e `/v1/skills` (só `hermes-agent`). `manage.py ai_check SIGP9988` contra o container real: "Ferramentas habilitadas: nenhuma; Skills: hermes-agent; Nenhum problema encontrado" (CA-16.17 manual).
- `model_routes` no perfil não valiam em `/p/<perfil>/v1/models`; depois da correção (achado 1) o provisionador gravou as rotas no agente default via `hermes config set` (`/p/<perfil>/v1/models` passou a listar o apelido), com o estado em `/opt/data/.sigp-provisioner-state.json`; o agente default ficou com `platform_toolsets.api_server []`, `agent.max_turns 6` e o plugin do app móvel desligado. Arquivo de estado presente, segunda chamada sem novo `config set`.
- Exclusão real pelo provisionador: 204 e `/p/<perfil>/` passou a 404; excluir de novo devolveu 404 tratado como ok. Na primeira tentativa logo depois do reinício do adaptador a exclusão falhou uma vez (o retry pelo `GET /ai/status/` cobre).
- CA-16.16 no Compose: `hermes` sem portas publicadas, só nas redes `sigp_internal` (interna) e `hermes_egress`, sem `DATABASE_URL` nem qualquer variável do ERP (`DATABASE_URL`, `POSTGRES`, `PLUGGY`, `GOOGLE_OAUTH`, `DJANGO_SECRET`, `VAULT_ENCRYPTION`: zero), `API_SERVER_CORS_ORIGINS` ausente; o `db` não está em `sigp_internal` (o Compose de desenvolvimento mantém o `127.0.0.1:5433`, pré-existente). Com `ps` no container: o gateway roda como `hermes` (uid 10000); os processos root são só os supervisores do s6.
- Chamadas reais num perfil sem ferramentas, com o modelo Go `deepseek-v4.1-flash` (não é Zen: a chave Zen não existe no host), usando o mesmo prompt e o mesmo parser do SIGP: **texto** 3,17 s, 1.188 tokens de entrada e 211 de saída, 5 resultados, nenhum para conferência; **imagem** (o PNG sintético do laudo) 3,56 s, 1.273 de entrada e 351 de saída, 3 resultados. O parser normalizou `15,2`, `6.500` e `13,0` corretamente. O Hermes pessoal do autor, com persona e ferramentas, gastou 18.483 e 38.007 tokens de entrada nos mesmos pedidos: o perfil restrito custa cerca de 15 vezes menos.
- Depois de aprovadas as chamadas reais com 5 a 10 laudos em 2026-12-28, continua **não validado**: a entrega das ferramentas do SIGP (MCP ou requisição; Sprint 11B), o caminho de rede até o Hermes pessoal do autor (escuta só em `127.0.0.1` e tem ferramentas ligadas, então o `SIGP01` recebe 503 `ai_profile_unsafe` por desenho) e `max_concurrent_runs`.

*Pendências*

- Validação visual do autor (a medição com 5 a 10 laudos foi validada e aprovada em 2026-12-28; ver o checklist de pendências da §21.2).
- Caminho de rede até o Hermes pessoal do autor (o que só escuta no `127.0.0.1` do host não é alcançável do container) e a restrição de ferramentas e skills dele (sem isso, o `ai-read` do `SIGP01` responde 503 `ai_profile_unsafe`).
- `gateway.api_server.max_concurrent_runs`: comando no README, não automatizado nem testado.
- Serviço no stack de produção (Sprint 13), exclusão do perfil junto com a conta (Sprint 11), admin de `AILimit` e do catálogo (Sprint 11F), revisão jurídica do texto.
- Parte *Manual* de CA-16.9 e validação visual do autor.

*Achados de segurança e desempenho*

- A leitura é síncrona e o gunicorn tem 3 processos × 2 threads: seis leituras lentas ao mesmo tempo ocupam o app inteiro.
- Ainda há duas repetições sem teto do preparo de um PDF, nos casos em que o lugar volta: não haver modelo que leia imagem para um PDF escaneado, e o provedor recusar o pedido sem cobrar.
- O `GET /ai/status/` de quem não tem o aceite chama o provisionador no próprio pedido: com ele preso, a resposta pode levar até 30 s, e sem provisionador configurado fica um aviso no log a cada consulta.

*Ajuste pós-entrega (decisão do autor, 2026-12-26)*

- **D-43:** depois de validar o login Google real e o sync real da Pluggy, o autor decidiu que **todos os usuários usam o plano Go dele**, restritos ao **DeepSeek V4.1 Flash**, com potência de raciocínio **média** (só baixa, média e alta existem) e sem escolha de modelo nem de potência. Revê a D-33 e atualiza RF16.10, RF23.2, §15.9, §15.10.3, §15.10.7, CA-16.14, CA-16.15, R27, R37 e os textos de privacidade.
- **Backend:** `AIModelOption.available_to_users` (`ai.0002_shared_model`), com um só ativo liberado e obrigatoriamente do plano Go (`ai_model_one_available_to_users`, `ai_model_available_is_go`); `plan` passou a ter `go` por padrão. `select_model` dos usuários comuns usa só `plan=go` + `available_to_users=True` + retenção zero; o dono segue com qualquer modelo do catálogo. `ai_model add --for-users` marca o modelo e `ai_model set-default` recusa reativar um liberado antigo enquanto outro estiver ativo (sem `IntegrityError` solto). O provisionador passou a `opencode-go` com `OPENCODE_GO_API_KEY` (lida do `.env.hermes`, nunca do `.env` do SIGP), grava `agent.reasoning_effort: medium` no `config.yaml` de cada perfil e mantém `max_turns` 6 e sem ferramentas; `ai_check` e `ai_model list` mostram o estado. `HermesClient.chat` aceita `reasoning_effort` em `model_options.reasoning` e recusa qualquer potência fora de low/medium/high antes da rede; a leitura de laudos envia `medium` para os usuários e deixa o dono com a potência do Hermes pessoal.
- **Frontend:** diálogo de consentimento, Política de privacidade e Configurações → Privacidade nomeiam o OpenCode Go e a DeepSeek (no lugar do OpenCode Zen e da hospedagem EUA/UE, que era o texto do Zen) e seguem `[A VALIDAR jurídico]`. A fixture `frontend/e2e/ai-models.json` tem o modelo `go` liberado para todos; `ai.spec.ts` e `ai.test.tsx` acompanham o texto.
- **Validação real (2026-12-26):** com a chave Go no `.env.hermes`, o Compose recriado e o catálogo só com o `deepseek-v4.1-flash` (`--plan go --for-users --pdf --image --zero-retention --default`), o provisionador criou o perfil de teste do `SIGP02` com `config.yaml` em `provider: opencode-go`, modelo `deepseek-v4.1-flash` e `agent.reasoning_effort: medium`, e o `.env` do perfil com `API_SERVER_KEY` e `OPENCODE_GO_API_KEY`. A chamada real pelo cliente do SIGP (`client.chat(..., reasoning_effort="medium")` via `/p/<perfil>/v1/chat/completions`) respondeu "OK" (736 tokens de entrada, 3 de saída), com `toolsets` vazio e só a skill `hermes-agent`; `ai_check SIGP02` passou e o perfil de teste foi apagado depois. O `modelo-e2e` simulado saiu do catálogo do Compose. A migração `ai.0002` foi aplicada no banco do host e no do Compose.
- **Verificação local:** 1.303 testes Django (host, banco de teste; os 2 testes de gate de settings do Compose são a falha ambiental já conhecida com `EMAIL_BACKEND` de arquivo), 1.040 Vitest (cobertura 97,9% das instruções), `ai.spec.ts` 9/9 nas três larguras com axe, `ruff`, `mypy` (63 arquivos), `makemigrations --check`, `check`, ESLint, Prettier, `tsc`, `design:check`, `api:check`, `check_svg_only` e build com 170,68 kB gzip de JS inicial.
- **Revisão independente:** somente leitura sobre `4e44353..6f8bfa2` numa cópia em `/tmp`, com 146 testes de `ai` + `health/tests/test_ai_read` e 182 de `base.tests.test_api_permissions` + `health.tests`, `ruff`, `mypy` e `makemigrations --check`. Nenhum defeito crítico, alto ou médio; um baixo confirmado e reproduzido — `ai_model set-default` reativando um modelo liberado antigo com outro liberado ativo violava a nova unicidade e deixava escapar `IntegrityError` —, corrigido em seguida com teste que falhava antes (commit `9fbb339`).
- **CI:** run 52040697280 (commit `7e22b22`, 7 jobs verdes: https://github.com/LeandroFernandess/SIGP_V3/actions/runs/52040697280). A primeira execução do E2E falhou no J17 das Finanças (overflow de 59 px em 375 px, a instabilidade já registrada nas Sprints 8 e 9C; 205 passaram, 2 pulados, 1 não rodou) e passou na reexecução do job: 207 passaram e 2 pulados, com o `ai.spec.ts` passando nas duas tentativas. O run do commit anterior (`6f8bfa2`, run 52039613303) foi cancelado pelo `cancel-in-progress` ao chegar este push, depois de backend, frontend, contrato e SVG verdes.

*Ajuste pós-entrega (decisão do autor, 2026-12-27)*

- **D-44:** o autor pediu (1) potência média por padrão, com escolha de alta pelo usuário; (2) limites próprios por pessoa de 5 horas e de 7 dias, exceto o `SIGP01`; (3) estudo de conformidade com a ToS do OpenCode e solução se houvesse infração; (4) levantamento das pendências antes da Sprint 9D. A decisão resultante está na D-44 e revê a D-43 no ponto do compartilhamento.
- **Estudo da ToS do OpenCode (2026-11-25, lida em 2026-12-27):** o documento em `https://opencode.ai/legal/terms-of-service` diz "You will only use the Services for your own internal use, and not on behalf of or for the benefit of any third party" e proíbe "resells, sublicenses, or otherwise makes the Services, or any account, API key, credentials, or Credits, available to any third party, except as expressly approved by OpenCode in writing"; a violação é fundamento para encerramento ("grounds for termination"). A documentação do Go diz que o plano é para clientes de agente de código, que o tráfego é monitorado e que Go e Go Plus cobrem o membro assinante e as API keys do workspace; **Go Teams** (US$ 20/membro/mês) é o plano em que cada membro tem cota própria, e service accounts não são cobertos. **Conclusão:** servir os demais usuários do SIGP com o plano Go pessoal do autor infringe a ToS e expõe a conta a suspensão. **Medida imediata:** `HERMES_SHARED_GO_ENABLED=false` por padrão; quem não é o `SIGP01` recebe 503 `ai_shared_go_disabled` e nenhum perfil é criado. **Alternativas apresentadas ao autor:** (a) Go Teams (cota e chave por membro, US$ 20/membro/mês); (b) conta Go própria por pessoa (BYOK, US$ 10/mês cada); (c) API paga de um provedor cujos termos permitam servir os usuários do SIGP (ex.: API direta da DeepSeek, a validar preço e termos; o saldo Zen do OpenCode segue sujeito à mesma ToS); (d) pedido de aprovação escrita ao OpenCode (`help@anoma.ly`). O estudo não é parecer jurídico.
- **Backend:** `User.ai_reasoning_effort` (`accounts.0006_user_ai_reasoning_effort`; `medium` padrão, `high` opção) e `PUT /api/v1/ai/preferences/`; `GET /ai/status/` passou a devolver `reasoning_effort` e `reasoning_efforts` (vazio e nulo para o dono). `AILimit` ganhou `five_hour_messages` (padrão 10) e `weekly_messages` (padrão 50) (`ai.0003_...`); `AIQuotaWindow` guarda o início da janela de 5 horas por pessoa e grupo de função (mensagens: chat + assistente; leitura de laudos separada), para que desativar e reativar a seção não zere a cota. A janela de 5 horas começa no primeiro uso e dura 5 horas; a semana começa segunda 00:00 UTC. O `SIGP01` não tem esses dois limites; o diário continua valendo. Novos 429 `ai_five_hour_limit` e `ai_weekly_limit`, com o horário de volta; 503 `ai_shared_go_disabled` para o compartilhamento desligado; `release_usage` desfaz a janela se a chamada era a única e não chegou ao modelo; a purga da seção IA preserva o uso dentro da semana (`ai/section_data.py`). Variáveis `AI_5H_MESSAGE_LIMIT` (20), `AI_WEEKLY_MESSAGE_LIMIT` (300), `HEALTH_AI_5H_LIMIT` (5), `HEALTH_AI_WEEKLY_LIMIT` (40) e `HERMES_SHARED_GO_ENABLED` (false). O provisionador aceita `reasoning_effort` no corpo (low/medium/high; padrão medium) e o grava no `config.yaml` do perfil; `ensure_profile` recusa criar perfil com o compartilhamento desligado e manda a escolha da pessoa.
- **Frontend:** Configurações → Privacidade ganhou o seletor "Potência de raciocínio" (Média/Alta), oculto para o dono; `useSavePreferences` grava e atualiza o estado. Texto de apoio explica que Alta raciocina mais e consome mais da cota.
- **Documentação:** README (variáveis, janelas, ToS, alternativas, API), `.env.example`, `PRD.md` (RF16.7, RF16.10, §15.10.3, §15.10.7, CA-16.14/15/18/19, D-44, R27, R37).
- **Testes:** 1.327 testes Django (host; antes 1.303), cobertura 99% no total; o subconjunto de `ai` e `health.tests.test_ai_read` rodou 170; 1.042 Vitest (antes 1.040; instruções 97,93%, ramos 91,16%, funções 98,21%, linhas 99,03%), ESLint/Prettier/tsc/`api:check` limpos; `ruff`, `mypy` (342 arquivos), `makemigrations --check` e `check` limpos; `schema.yml` e `schema.d.ts` regenerados sem drift; build com 170,90 kB gzip de JS inicial (teto 200) e `design:check` limpo. O E2E roda com o Hermes simulado, que não passa pelo portão do compartilhamento (não há chamada ao OpenCode).
- **Revisão independente:** somente leitura sobre `04d7950..98eff3f`, com 166 testes de `ai` + `health.tests.test_ai_read` e sondas de concorrência/limites em banco próprio. Nenhum achado crítico ou alto; **1 médio e 4 baixos, todos corrigidos com teste que falhava antes**: (1) `release_usage` rodava fora da transação e sem o lock da pessoa, então uma reserva concorrente não commitada ficava invisível e zerava a janela de 5 horas (agora trava a pessoa como `reserve_usage`, com teste de concorrência em `ai/tests/test_quota_concurrency.py`); (2) a purga da seção apagava a parte pré-semana de uma janela de 5 horas ainda aberta (o corte agora inclui o início das janelas ativas); (3) valor inesperado em `ai_reasoning_effort` (ex.: `low` ou `max`) passava no serviço e no provisionador (agora cai para `medium`); (4) o OpenAPI do `ai-read` não citava os novos 429/503 (corrigido em `health/views.py` e no contrato); (5) o texto de apoio do seletor não estava associado ao controle (virou `hint`, com `aria-describedby`). O revisor também conferiu status/preferências, agrupamento de cotas, reservas concorrentes, janela/semana, dono isento, portão do Go, provisionador, migrações e o seletor; não rodou a suíte completa, E2E, navegador real nem chamadas reais ao Hermes.
- **CI:** run 52054551039 (commit `36e64dc`), 7 jobs verdes (frontend, backend, drift do contrato, SVG, E2E contra a stack do Compose, gitleaks e build da imagem).
- **Pendências:** o caminho de rede até o Hermes pessoal, a entrega das ferramentas do SIGP, a parte manual de CA-16.9, a validação visual e a escolha do autor entre as alternativas de provedor para os demais usuários; as chamadas reais com 5 a 10 laudos foram validadas e aprovadas pelo autor em 2026-12-28. Checklist com as soluções sugeridas na §21.2 (2026-12-28). A instabilidade do J17/J18 das Finanças no CI segue registrada.

---

### Sprint 9D — Estudos: biblioteca, leitor e modo leitura

**Objetivo:** enviar livros em PDF e lê-los com conforto, sem IA.
**Requisitos:** RF22 (regras 1 a 7 e 9).
**Bloqueios:** nenhum.

- [ ] App `studies`: models `Book`, `BookBookmark`, `ReadingSettings`; `OwnedViewSet`; envio com validação de assinatura, `pypdf` (páginas, metadados, texto por página, recusa de PDF com senha); rotina de exclusão da seção e inclusão na exportação
- [ ] Arquivos privados pelo mesmo caminho do §15.4; `BOOK_MAX_UPLOAD_MB`
- [ ] Frontend `features/studies`: biblioteca (capas desenhadas com `pdfjs-dist`), leitor nos modos Texto e Página, modo leitura com tela cheia, temas Papel/Sépia/Noite, tipografia, navegação por teclado, toque e deslize, marcadores e progresso salvo
- [ ] `pdfjs-dist` com `isEvalSupported: false` e worker da mesma origem; CSP com `worker-src 'self'`
- [ ] **Testes:** CA-22.1 a CA-22.4, CA-22.6 a CA-22.9; E2E em 375 e 1280 px com axe nos três temas
- [ ] README: como enviar livros, limites e o que se perde no modo Texto

**Entrega:** biblioteca pessoal com leitura confortável.

---

### Sprint 10 — Senhas (cofre cifrado)

**Objetivo:** cofre de senhas com criptografia, reautenticação e rotação de chaves.
**Requisitos:** RF13.
**Bloqueios:** nenhum (D-21 decidida: login e endereço também cifrados).

- [ ] `vault/services.py`: `encrypt_secret`/`decrypt_secret` com `MultiFernet` a partir de `VAULT_ENCRYPTION_KEYS`. Falhar na inicialização se a chave estiver ausente ou inválida.
- [ ] Model `VaultEntry`, serializer de escrita com senha write-only (vazio mantém o valor atual), serializer de leitura sem senha e sem observações, `OwnedViewSet`, rotina de exclusão
- [ ] Permissão `RecentReauth` e endpoint `POST /api/v1/vault/<id>/reveal/` com `no-store` e limite de uso
- [ ] Tela `/senhas`: lista mascarada, modal de reautenticação (senha ou Google), revelação por 30 s em estado local, botão copiar
- [ ] Comando `rotate_vault_keys`
- [ ] Logs de evento sem valores. `VaultEntry` fora do admin
- [ ] **Testes:** CA-SEC.1 a CA-SEC.6; CA-13.1 a CA-13.6; reautenticação expirada → 403; contas sem senha seguem a confirmação pelo Google; E2E da jornada J6
- [ ] README: como gerar a chave Fernet, rotacionar e guardar a chave fora do servidor

**Entrega:** cofre utilizável e verificado contra os pontos da §15.3.

---

### Sprint 10B — Autenticação em dois fatores

**Objetivo:** 2FA por app autenticador ou passkey, exigido para exportar o cofre e para as melhorias do `SIGP01`.
**Requisitos:** RF21.
**Bloqueios:** nenhum (D-34 revista: sem SMS; D-38 decidida: passkey).

- [ ] `allauth.mfa` no modo headless: TOTP e códigos de recuperação
- [ ] Configurações → Segurança: ativar (QR code em SVG), ver e gerar novos códigos de recuperação, desativar
- [ ] Permissão `RecentMFA` (código do 2FA nos últimos 5 minutos) usada pela exportação com cofre e pelo RF20
- [ ] 2FA opcional no login por código SIGP, **obrigatório para o `SIGP01`**
- [ ] Endpoints de telefone do allauth desligados
- [ ] Chave de acesso (WebAuthn) com `fido2` (`MFA_SUPPORTED_TYPES = ["totp", "webauthn", "recovery_codes"]`), cadastro e remoção em Configurações → Segurança, uso na reautenticação; teste com autenticador virtual do Playwright `[A VALIDAR]`
- [ ] Códigos errados no limite de tentativas
- [ ] **Testes:** CA-21.1 a CA-21.8; E2E de ativação e de uso do código
- [ ] README: como ativar o 2FA e guardar os códigos de recuperação

**Entrega:** a pessoa protege a conta com app autenticador.

---

### Sprint 11 — Privacidade: exportação e exclusão de conta

**Objetivo:** completar o RF17 e a subpágina Privacidade.
**Requisitos:** RF17, RF05 (Privacidade).
**Bloqueios:** nenhum (D-16 decidida). Depende da Sprint 10B.

- [ ] Novo aceite quando a política mudar de versão (`consent_required` na sessão e permissão na API)
- [ ] Exportação em ZIP gerado em memória (um JSON por seção + arquivos + cofre decifrado), com segundo fator obrigatório (RF21), aviso sobre as senhas legíveis e `no-store` (D-16)
- [ ] Exclusão de conta com reautenticação + digitação do código, CASCADE, remoção dos arquivos e encerramento da sessão
- [ ] A exclusão de conta roda antes a purga de cada seção (arquivos, `ExamResult.marker` `PROTECT` e o perfil do Hermes) e depois o CASCADE (registrado nas Sprints 9, 9B e 9C)
- [ ] Incluir as tabelas de Finanças (`FinanceAccount`, `FinanceBill`, `FinanceTransaction`, `FinanceSyncState`, `FinanceInvestment`, `FinanceLoan`) na exportação (só do dono) e na exclusão da conta (RF24.11, registrado na Sprint 5B e na Sprint 5C)
- [ ] Texto da política atualizado com a retenção dos backups e a exclusão ao desativar seções `[A VALIDAR jurídico]`
- [ ] **Testes:** CA-17.2 a CA-17.6; a exportação de A não contém nada de B; E2E da jornada J10
- [ ] README: direitos do titular e como são atendidos

**Entrega:** o titular exporta e apaga os próprios dados sozinho.

---

### Sprint 11B — Seção IA: chat e histórico

**Objetivo:** conversar com a IA e manter o histórico.
**Requisitos:** RF16.
**Bloqueios:** nenhum (D-31, D-33 e D-37 decididas). As chamadas reais dos demais usuários dependem de um provedor conforme à ToS do OpenCode (P1 do checklist da §21.2) e as do `SIGP01` do caminho de rede até o Hermes pessoal (P2); tela e testes rodam com o Hermes simulado.

- [ ] Models `AIConversation` e `AIMessage`, `OwnedViewSet`, rotina de exclusão da seção, inclusão na exportação
- [ ] Endpoint de mensagem com resposta em streaming (`StreamingHttpResponse`, mesma origem) e interrupção; medir o comportamento com o gunicorn `gthread` `[A VALIDAR]`
- [ ] Prompt de sistema fixo, versionado no repositório, com o escopo do assistente e a lista do que nunca enviar
- [ ] Ferramentas do SIGP para a IA (§15.10.4): leitura de todas as seções da pessoa, propostas de adicionar, editar e remover com `AIAction`, cartão de confirmação, token curto por chamada, cofre só com serviço e categoria, saúde só com consentimento
- [ ] Modelo fixo para os usuários: o único modelo liberado no catálogo (hoje DeepSeek V4.1 Flash, plano Go, D-43), sem seletor de modelo; potência média por padrão, com escolha de alta pelo usuário (D-44)
- [ ] Tela `/ia`: lista de conversas, busca, renomear, excluir, conversa com streaming, botão de interromper, Markdown sem HTML (biblioteca registrada em "Decisões da execução")
- [ ] Limite diário e tamanho máximo de mensagem
- [ ] Conversas do `SIGP01` encaminhadas ao Hermes pessoal do autor (§15.10.2)
- [ ] **Testes:** CA-16.1 a CA-16.15; E2E: aceitar termo → nova conversa → resposta (simulada) → renomear → excluir, com axe
- [ ] README: como ligar a IA, variáveis, limites e consumo

**Entrega:** chat com IA funcionando, com histórico e proteção dos dados sensíveis.

---

### Sprint 11C — Assistente contextual em todas as seções

**Objetivo:** mini chat no canto inferior direito, ligado à tela aberta.
**Requisitos:** RF19.
**Bloqueios:** nenhum (D-31 decidida).

- [ ] Componente `AssistantWidget` (botão flutuante, painel, foco preso, Esc, espaço reservado no layout) integrado ao `AppShell` e às guias (um por guia)
- [ ] Textos de ajuda por seção e tela, versionados no repositório (`frontend/src/features/<secao>/help.md` ou equivalente)
- [ ] Contexto enviado: seção, tela, filtros, registro aberto, dados exibidos e ajuda da tela; ações pelas ferramentas da Sprint 11B com o cartão de confirmação dentro do mini chat
- [ ] Conversas do assistente salvas com a seção de origem
- [ ] **Testes:** CA-19.1 a CA-19.4; E2E em 375 e 1280 px com axe
- [ ] README: como escrever a ajuda de uma tela nova

**Entrega:** ajuda da IA disponível em qualquer tela.

---

### Sprint 11D — Melhorias do sistema pelo `SIGP01`

**Objetivo:** o `SIGP01` pede melhorias pela interface e recebe um pull request para revisar.
**Requisitos:** RF20.
**Bloqueios:** nenhum além do repositório no GitHub com a branch principal protegida e o CI da Sprint 0 (D-32 decidida: Hermes `sigp-dev` na VPS).

- [ ] Usuário do sistema operacional `sigp-dev` na VPS (sem `sudo`, fora do grupo `docker`), clone próprio, token *fine-grained* que só envia branches `ai/*` e abre PRs, perfil `sigp-dev` do Hermes com terminal e arquivos restritos ao clone (§15.10.10)
- [ ] Disparo do pedido pelo `/v1/runs` do Hermes (pedido como dado, não como comando), acompanhamento pelos eventos da execução, testes e PR feitos pelo agente
- [ ] Checagem no CI que falha se um PR com o rótulo do agente tocar em `.github/workflows/`, `.env*`, `docker-stack.yml` ou no próprio mecanismo
- [ ] Model `ImprovementRequest` e endpoints (só superusuário, 404 para os demais, `RecentMFA`)
- [ ] Integração com a API do GitHub pelo token *fine-grained* (disparar, acompanhar, ler diff, mesclar, fechar)
- [ ] Tela "Melhorias do sistema": novo pedido, andamento, resumo, arquivos, diff, CI, aprovar e mesclar, pedir ajustes, descartar
- [ ] **Testes:** CA-20.1 a CA-20.7 com o Hermes e o GitHub simulados; um teste real ponta a ponta num repositório de teste, registrado na sprint
- [ ] README: como funciona o fluxo, o que o agente não pode fazer e como publicar depois de mesclar

**Entrega:** o `SIGP01` pede, revisa e aprova melhorias sem sair do SIGP; a publicação continua pelo deploy normal.

---

### Sprint 11E — Estudos: tradução por IA

**Objetivo:** traduzir trechos e páginas dos livros.
**Requisitos:** RF22.8.
**Bloqueios:** nenhum.

- [ ] Model `BookTranslation`; endpoint de tradução de trecho e de página com idioma de destino, cache por livro, página, idioma e hash do texto, limite diário e aceite da IA
- [ ] Tela: selecionar trecho → traduzir; "traduzir esta página"; exibição abaixo ou lado a lado; escolha do idioma
- [ ] Página escaneada: tradução só com modelo que aceita imagem, senão mensagem
- [ ] **Testes:** CA-22.5 e um E2E de tradução de página com o Hermes simulado
- [ ] README: idiomas, custo e cache das traduções

**Entrega:** leitura com tradução sob demanda.

---

### Sprint 11F — Administração do `SIGP01` e agente pessoal

**Objetivo:** o `SIGP01` administra o sistema sem ver dados privados e consulta métricas pelo seu agente.
**Requisitos:** RF23.
**Bloqueios:** nenhum.

- [ ] Admin conforme o §15.6: registros permitidos, campos só leitura, ação de redefinir 2FA, middleware de 2FA recente, sessão curta, teste do registro permitido
- [ ] `GET /api/v1/admin/metrics/` com `SIGP_METRICS_TOKEN` (só leitura, sem conteúdo, limite de requisições) e configuração do Hermes pessoal do autor para consultá-lo
- [ ] Texto da política de privacidade sobre o acesso administrativo e o consumo de IA por usuário `[A VALIDAR jurídico]`
- [ ] **Testes:** CA-23.1 a CA-23.6
- [ ] README: como entrar no admin, o que ele mostra e como o agente do autor consulta as métricas

**Entrega:** administração segura e métricas para o autor.

---

### Sprint 12 — Endurecimento, acessibilidade e desempenho

**Objetivo:** fechar segurança, acessibilidade e desempenho antes do deploy.
**Requisitos:** RNF01, RNF07, RNF08, RNF09, RNF10, M6, M7.

- [ ] Trocar a CSP de report-only para aplicada (`SECURE_CSP`) e corrigir as violações
- [ ] `manage.py check --deploy` sem avisos com as configurações de produção (CA-RNF.1)
- [ ] Teste de cabeçalhos de segurança (CA-RNF.2)
- [ ] Logging em JSON em produção, sem dados pessoais
- [ ] Divisão de código por seção (`React.lazy`) e orçamento de bundle no CI (CA-RNF.10)
- [ ] Revisões: `lf-security-review`, `lf-qa-security`, `security-threat-model`, `design:accessibility-review`, `web-design-guidelines` e `lf-web-performance` (Lighthouse mobile e desktop), com correções registradas
- [ ] Teste de carga simples (1.000 registros por seção para um usuário; p95 < 300 ms nas listas, M6)
- [ ] Revisão final de `assertNumQueries` nas listas
- [ ] **Testes:** CA-RNF.1, CA-RNF.2, CA-RNF.3, CA-RNF.5, CA-RNF.10; regressão completa (API + Vitest + E2E) verde
- [ ] README: checklist de segurança de produção

**Entrega:** sistema pronto para produção, com evidências das revisões.

---

### Sprint 13 — Deploy em produção com Docker Swarm + Traefik

**Objetivo:** produção no ar com backup e restore testados.
**Requisitos:** RNF05, RNF12, seção 16.
**Bloqueios:** Sprints 0 a 12 concluídas e validadas (§18.1, deploy só no fim). Todas as decisões de deploy tomadas (D-08, D-15, D-18, D-19, D-22, D-23). A D-07 já está decidida: `SIGP01` criado primeiro (§16.6, passo 9).

- [ ] `docker-stack.yml` (traefik, app, db, redes e volumes) adaptado do SCSI
- [ ] Monitor externo da D-23 configurado no `/health/`, com teste de alerta (derrubar o serviço `app` por alguns minutos e confirmar o aviso)
- [ ] TLS da D-08 (A): certificado de origem do Cloudflare no Traefik pelo file provider, certificado e chave como Docker secrets, AOP exigido; teste de que uma conexão direta ao IP da VPS, sem passar pelo Cloudflare, é recusada
- [ ] Docker secrets criados e `settings.py` lendo `*_FILE`
- [ ] Serviço `hermes` no stack só na rede interna e caminho do `SIGP01` ao Hermes pessoal conforme o §15.10.2, perfis do SIGP separados do perfil pessoal, servidor de API sem exposição pública (teste de acesso externo à porta 8642 recusado)
- [ ] Hermes pessoal do autor no host rodando como serviço instalado (`hermes gateway install`) com o cron próprio, e gateway de mensageria (ex.: Telegram) ligado como canal de alerta (§16.10)
- [ ] `scripts/deploy.sh` (pull, build na VPS, `docker stack deploy`), `scripts/backup.sh` (pg_dump `-Fc` + tar + age + verificação + aviso de disco) e `scripts/restore.sh`; tarefa diária do Hermes do autor disparando só o `backup.sh`
- [ ] Cron do backup no host e rotação de logs do Docker
- [ ] OAuth Client de produção no Google com o callback do domínio; `FRONTEND_BASE_URL` e `HEADLESS_FRONTEND_URLS` de produção
- [ ] SPF, DKIM e DMARC do provedor de e-mail (D-18) configurados no Cloudflare
- [ ] Executar o passo a passo da §16.6
- [ ] **Restore de teste** em ambiente limpo (CA-RNF.6)
- [ ] Verificações: acesso direto ao IP de origem recusado, `/media/` sem 200, SPA sem erro de CSP, e-mail de recuperação entregue
- [ ] `docs/deploy.md`, `docs/backup.md` e `docs/runbook.md` (rotação de chave do cofre, restore, rollback, incidente)
- [ ] **Testes:** suíte completa verde na imagem de produção + smoke E2E no domínio (`/health/`, login, uma guia de cada seção ativa), CA-16.16 (sem credencial do ERP no container, porta 8642 fechada externamente) e alerta do gateway de mensageria recebido
- [ ] README: seção de produção apontando para `docs/`

**Entrega:** SIGP em produção com backup externo cifrado e restore comprovado.

---

# Parte 7 — Riscos, decisões e qualidade

## 19. Riscos

| # | Risco | Impacto | Probabilidade | Mitigação |
|---|---|---|---|---|
| R1 | Vazamento de dados entre usuários (IDOR) | Crítico | Média | §11.1, `OwnedViewSet` obrigatório, testes de acesso cruzado em todo endpoint |
| R2 | Perda da chave do cofre | Crítico (senhas irrecuperáveis) | Baixa | Cópia em gerenciador de senhas, runbook, teste de restore que revela uma senha |
| R3 | Vazamento da chave do cofre junto com o banco | Crítico | Baixa | Chave em Docker secret, fora do backup; backup cifrado com outra chave |
| R4 | Tomada de conta via Google | Alto | Baixa | `EMAIL_AUTHENTICATION=False` + vínculo explícito |
| R5 | Upload malicioso ou disco cheio | Alto | Média | Validação por assinatura de bytes, SVG proibido, limites de tamanho, attachment + `nosniff`, monitorar o disco |
| R6 | Portas do Docker contornando o `ufw` | Alto | Alta se não for tratado | AOP (mTLS) ou regras em `DOCKER-USER`, teste de acesso direto (Sprint 13) |
| R7 | Conflito do Caddy com o Traefik na 443 | Médio | Certa | Caddy desligado na janela de troca (D-08, A), com o passo de volta anotado no runbook |
| R8 | E-mail de recuperação não entregue | Alto | Baixa | Envio pelo Gmail com o próprio endereço Gmail no remetente (`DEFAULT_FROM_EMAIL = <GMAIL_ADDRESS>`), nunca um endereço do domínio do SIGP, que tem SPF `-all`; teste de envio no deploy |
| R9 | Dependências sem wheel para Python 3.15 | Médio | Média | Verificar na Sprint 0; plano B com Python 3.14 na imagem |
| R10 | Cores fora da paleta aprovada ou contraste abaixo de AA | Médio | Média | Tokens fixados na seção 12.2, teste automático de contraste (Sprint 1), revisão `lf-design` |
| R11 | Falha no backup sem ninguém perceber | Alto | Média | Verificação no script, código de saída, teste de restore mensal, aviso do Hermes a cada backup (D-19) |
| R12 | Tratamento de dados de saúde fora da LGPD | Alto | Média | Consentimento versionado, minimização, exclusão e exportação, revisão jurídica da política |
| R13 | Escopo cresce com features do SIGP antigo | Médio | Alta | Seção 20 + regra "nada fora dos RFs sem nova versão do PRD" |
| R14 | Instância única (um nó) | Médio | Média | Healthcheck, restart policy, rollback automático, restore testado (RTO 4 h) |
| R15 | Alguém se cadastra antes do superusuário e fica com o `SIGP01` | Médio | Baixa | `createsuperuser` como primeira ação depois do deploy, `check_first_user` como gate e recriação do banco vazio se falhar (§16.6) |
| R16 | Exclusão irreversível ao desativar uma seção por engano | Alto | Média | Modal com contagens, digitação do nome, `confirm_delete` na API, aviso de que não há como desfazer; recuperação só pelo backup, de forma manual e restrita ao autor |
| R17 | Contrato da API e tipos do frontend divergirem | Médio | Média | Tipos gerados do OpenAPI e checagem de drift no CI (RNF14) |
| R18 | CSRF ou sessão mal configurados na SPA | Alto | Média | Cliente HTTP único, mesma origem (D-26, decidida), testes de API sem CSRF, E2E de logout |
| R19 | Ferramentas do frontend incompatíveis entre si (ex.: TypeScript 7 × `typescript-eslint`) | Baixo | Média | Versões fixas no `package-lock.json`, TypeScript 6.0.3 até o suporte chegar, `npm ci` no CI |
| R20 | Memória alta com muitas guias montadas | Baixo | Média | Limite de 8 guias, `React.lazy` por seção, medir na Sprint 12 |
| R21 | Arquivo enviado com conteúdo malicioso para o próprio usuário (macro em `.xls`, fórmula em CSV) | Médio | Baixa | Download só para o dono, `attachment` + `nosniff`, recusa de `.docm`/`.xlsm` e de ZIP com `vbaProject.bin` |
| R22 | Valor de exame digitado errado leva a conclusão errada | Médio | Média | Faixa e unidade visíveis ao lado do valor, link para o laudo original em cada ponto do gráfico, aviso de que o SIGP não faz diagnóstico |
| R23 | ZIP de exportação com senhas legíveis vaza do computador da pessoa | Alto | Baixa | Reautenticação, aviso antes de baixar, geração em memória, nada guardado no servidor (D-16) |
| R24 | IA lê um valor errado do laudo | Médio | Média | Revisão obrigatória antes de salvar, página de origem em cada sugestão, validação de número, unidade e faixa (§15.9) |
| R25 | Custo da IA cresce sem controle | Médio | Baixa | Limite diário por usuário, registro de tokens, medição antes da D-30 |
| R26 | Laudo enviado a provedor externo sem base legal adequada | Alto | Média | Consentimento específico, política nomeando o provedor, revisão jurídica e da retenção de dados do provedor antes de ativar |
| R27 | Assinatura OpenCode Go do autor bloqueada ou encerrada por violar a ToS, ou limite mensal esgotado | Alto | **Mitigado pela D-44** | A ToS do OpenCode (2026-11-25) proíbe usar os Serviços "for your own internal use, and not on behalf of or for the benefit of any third party" e proíbe torná-los disponíveis a terceiros sem aprovação escrita; violação é fundamento para encerramento. Por isso o compartilhamento do plano Go com os demais usuários está **desligado** (`HERMES_SHARED_GO_ENABLED=false`, 503 `ai_shared_go_disabled`); só o `SIGP01` usa o Hermes pessoal/Go. Para reativar: Go Teams (US$ 20/membro/mês, cota e chave por membro), BYOK, API paga com termos que permitam o uso, ou aprovação escrita do OpenCode. O autor acompanha `/zen/go/v1/usage` (limite de US$ 100/mês no DeepSeek V4.1 Flash em 2026-12-26) e há limites diários, de 5 horas e semanais por pessoa |
| R28 | Agente de código introduz bug ou falha de segurança, ou alcança a produção pela VPS | Alto | Média | Usuário do SO isolado, sem `sudo` e sem Docker; PR obrigatório, CI verde, caminhos sensíveis bloqueados, revisão do `SIGP01`, deploy manual depois |
| R29 | Instrução escondida em dado do usuário manipula a IA | Médio | Média | Toda alteração exige confirmação na tela, saída sem HTML, cofre fora do alcance (§15.10.4 e .6) |
| R30 | Dado pessoal ou de saúde retido pelo provedor de IA | Alto | Média | Consentimentos separados, modelos sem treino, retenção zero para saúde, política nomeando os provedores |
| R31 | Perda do app autenticador trava a exportação | Baixo | Média | Códigos de recuperação; sem eles, só o `SIGP01` desativa o 2FA da conta, com registro `[A VALIDAR]` |
| R32 | Usuário do SIGP alcança dados ou conectores pessoais do autor pelo Hermes | Crítico | Média se os perfis não forem separados | Perfis do SIGP separados do pessoal, sem conectores, sem vault e sem ferramentas de máquina (§15.10.3 e .4) |
| R33 | Memória do Hermes mistura dados de usuários | Crítico | Baixa com um perfil por usuário | Um perfil por usuário (D-36); teste CA-16.9 |
| R34 | Sessão do `SIGP01` sequestrada dá acesso ao admin e ao agente pessoal do autor | Crítico | Baixa | 2FA obrigatório no login do `SIGP01`, segundo fator recente no admin, sessão curta, destino do Hermes decidido no servidor |
| R35 | Hermes da VPS fora do ar | Médio | Média | Funções de IA degradam com mensagem clara; o resto do SIGP funciona sem IA; monitor externo (D-23, C) |
| R36 | IA altera ou apaga dados por engano ou por instrução escondida | Alto | Média | Toda alteração exige confirmação na tela, registro em `AIAction`, cofre fora do alcance |
| R37 | Consumo da cota do plano Go cresce com muitos usuários (D-43) | Médio | Média | Compartilhamento desligado pela D-44; quando houver provedor próprio, limites diário, de 5 horas e semanal por pessoa (`AILimit`), `AIUsage`, alerta de consumo e cache de traduções |
| R38 | Livro protegido por direito autoral enviado ao sistema | Baixo | Média | Arquivos só do dono, sem compartilhamento; termo de uso sobre a responsabilidade da pessoa |
| R39 | Backup só na VPS se perde junto com ela (falha de disco, invasão, encerramento do plano) | Alto | Baixa | Cópia cifrada fora da VPS (recomendada, §16.8), snapshot da Hostinger se o plano permitir, teste de restore mensal |
| R40 | Gmail bloqueia ou limita envios (recuperação de senha não chega) | Médio | Baixa | Senha de app, poucos envios por dia, mensagem na tela orientando tentar mais tarde `[A VALIDAR limite]` |
| R41 | Passport é conta pessoal (um CPF), sem SLA; termos, preço ou produto podem mudar, e uso por outra pessoa exigiria plano pago | Alto | Média | Seção só do `SIGP01`; provedor atrás de adaptador trocável; espelho local preservado; demais usuários e uso comercial fora do escopo até plano pago (§20) |
| R42 | Client Secret do Passport expira em 180 dias ou o consentimento do banco expira e o sync para | Médio | Alta | Erro 401 tratado com mensagem clara no log e na tela; renovação do acesso documentada no README; espelho não é apagado; validade do consentimento no Passport `[A VALIDAR]` |
| R43 | Provedor muda a API (a v1 foi desligada com 410) ou impõe limite operacional (423) | Médio | Média | Só endpoints v2 verificados, filtro de fatura local, tratamento de 423 sem apagar dados, testes com respostas simuladas, adaptador isolado |
| R44 | Dados financeiros do autor no espelho local vazam por backup ou acesso indevido | Alto | Baixa | Só o `SIGP01` acessa (404 para os demais), sem CPF nem número completo no banco, fora do admin e dos logs, backup cifrado (§16.8) |
| R45 | Rendimento e patrimônio calculados pelo SIGP divergem do app do banco (o Open Finance não devolve `amountProfit`; investimentos e empréstimos vêm com defasagem) | Médio | Média | Fórmulas explícitas no RF24.14 e RF24.16, data de referência do provedor na tela, aviso de estimativa e de que o app do banco é a fonte oficial |

## 20. Fora do escopo e ideias futuras

Separadas do escopo. Só entram com nova versão aprovada do PRD.

- **Do SIGP antigo:** Gastos (fixos e de crédito), Relatório financeiro, Anotações, Treinos (musculação e corrida), Suporte, notificações por e-mail, tópicos dentro de tarefas, inclusão de compras em lote, telefone e data de nascimento no perfil.
- **Novas:** histórico de alterações e projeções do salário, conversão automática de unidades de exames, assistente com acesso à internet, alteração do cofre pela IA, livros em EPUB ou MOBI, destaques e anotações nos livros, leitura em voz alta, envio de lembretes por e-mail ou push (exigiria fila assíncrona), PWA/instalação no celular, passkeys, compartilhamento de listas entre usuários, comando `seed_demo` com proteção de produção (padrão do SCSI), migração de dados do Firebase (D-15), MkDocs.
- **Registro de 2026-12-10:** monitor de Gmail por cron do Hermes (script `gmail_monitor.py` existente, inerte e reaproveitável; consulta `in:inbox has:nouserlabels` e só acorda o modelo quando a saída muda; frequência e arquivamento automático a decidir em nova versão; nunca excluir permanentemente nem mover para lixeira/spam automaticamente, isso fica com o usuário). Consulta SQL direta pela IA, se voltar: role somente leitura sobre views, whitelist de tabelas, sem DDL, prévia com contagem de linhas afetadas e auditoria.
- **Open Finance para os demais usuários e outros bancos:** exigiria plano pago do agregador (Pluggy Connect/Dados ou equivalente), consentimento e conexão por pessoa, com o SIGP tratando vários itens; a seção Finanças desta versão atende só o `SIGP01` (RF24, D-40). Escrita, pagamento, Pix e iniciação de transação também ficam fora, assim como categorização própria, orçamento, projeções e notificações de gastos.

## 21. Decisões

Uma decisão pendente bloqueia as sprints indicadas em "Antes de". O responsável por todas é o autor do projeto.

### 21.1 Decididas

| ID | Decisão | Resultado (2026-12-16) | Onde está |
|---|---|---|---|
| D-01 | Origem do design system | EngendrarSystem como base, com as cores da paleta padrão do LF | §12 |
| D-02 | Seção IA na V1 | **Revista em 2026-12-16:** a seção IA entra na V1 com chat e histórico, assistente em todas as seções e melhorias pelo `SIGP01` | RF16, RF19, RF20 |
| D-03 | Identificador do login local | Usuário (código SIGP) + senha. Conta Google não pede senha (a verificação é do Google) e pode definir uma senha depois | RF01.3, RF01.5a |
| D-04 | Biblioteca do login Google | `django-allauth`, no modo headless (SPA) | RF01.5, §15.2 |
| D-05 | Vincular o Google a uma conta local | Permitido, com desvínculo só para quem tem senha; vincular e desvincular pedem a senha atual confirmada há pouco (decisão do autor em 2026-12-23) | RF01.5b, RF01.10 |
| D-06 | Formato depois do `SIGP99` | A contagem continua (`SIGP100`…) | RF02.1 |
| D-07 | Superusuário e código | Conta do autor, `SIGP01`, criada antes de qualquer outro usuário | RF02.7, §16.6 |
| D-08 | HTTPS e o Caddy | A: certificado de origem do Cloudflare no Traefik, só conexões do Cloudflare (AOP), Caddy desligado | §16.4 |
| D-09 | Desativar seção | **Apaga** os dados da seção (registros e arquivos), com confirmação, para economizar espaço e manter o controle | RF03.5 |
| D-10 | Modelo da Renda mensal | O usuário digita o salário mensal em reais; um valor por usuário | RF09 |
| D-11 | "Controles" em Exames | Histórico de resultados a partir dos laudos em PDF, com gráfico e comparação entre datas e períodos | RF10, Sprint 9B |
| D-12 | Login e sessão | Login uma única vez; a sessão vale para todas as telas, guias e abas | RF01.9, §15.1 |
| D-13 | Categorias de documentos | Pessoal, Profissional, Governo, Imóvel, Outros (+ Veículo, Financeiro, Saúde e Educação propostas para o "etc.") | RF11 |
| D-14 | Tipos de arquivo aceitos | PDF, imagens, DOCX e planilhas (SVG e arquivos com macro nunca) | §15.4 |
| D-15 | Migrar dados do SIGP antigo | Sem migração automática: o autor cadastra os dados à mão, pela interface, depois do deploy | Escopo |
| D-16 | Exportação e senhas do cofre | O ZIP inclui as senhas legíveis, com reautenticação e aviso | RF17.3 |
| D-17 | Ferramentas de qualidade | Conjunto da seção 8.1 (backend e frontend) | §8.1 |
| D-18 | E-mail | Gmail do autor por SMTP com senha de app | RF01, §14.5 |
| D-19 | Backup | Diário, na VPS, disparado pelo Hermes do autor no horário que ele definir, executando só o `backup.sh` | §16.8 |
| D-20 | Hasher de senha | Padrão do Django (PBKDF2) | §15.1 |
| D-21 | Campos cifrados do cofre | B: senha, observações, login e endereço cifrados; só serviço e categoria legíveis | RF13, §15.3 |
| D-22 | Onde gerar a imagem | Na VPS (`docker build` local) | §16.6 |
| D-23 | Aviso de site fora do ar | C: monitor externo gratuito no `/health/` | §16.10 |
| D-24 | Implementação das guias internas | Guias em React, com roteador em memória por guia e painéis mantidos montados | RF18 |
| D-25 | Framework da API | Django REST Framework 3.18.3 + drf-spectacular (OpenAPI) | §8, §9 |
| D-26 | Como servir a SPA | Mesma origem: o build vai na imagem do Django, o WhiteNoise serve os assets e a view `spa_shell` entrega a página inicial | §9.1, §16.3 |
| D-27 | Origem dos ícones SVG | Biblioteca Lucide (`lucide-react`), envolvida pelo componente `Icon`; logo e ilustrações em SVG próprio | §8, §12.4 |
| D-28 | Como os valores dos exames entram | Leitura por IA, com revisão obrigatória; digitação manual como alternativa | RF10.3, §15.9 |
| D-29 | Quando a IA entra | Na V1: seção IA, assistente contextual, melhorias pelo `SIGP01` e leitura de laudos | RF16, RF19, RF20, RF10.3 |
| D-30 | Provedor de IA | **Revista:** Hermes Agent com modelos do OpenCode (§15.10) | §15.10 |
| D-31 | O que a IA vê e faz | Ajuda, lê, adiciona, edita e remove; vê a tela atual e todas as seções da pessoa; cada alteração com confirmação; cofre só com serviço e categoria | RF16, RF19, §15.10.4 |
| D-32 | Onde roda o agente de melhorias do RF20 | **Hermes da VPS** no perfil `sigp-dev`, num usuário do sistema operacional isolado (decorre da D-30 revista) | RF20, §15.10.10 |
| D-33 | Modelos | **Revista pela D-43 em 2026-12-26:** era a escolha entre modelos Zen do catálogo; agora todos usam o plano Go do autor, só com o DeepSeek V4.1 Flash (D-43) | RF16.10, RF23 |
| D-34 | 2FA por SMS | **Revista:** sem SMS; app autenticador com códigos de recuperação | RF21 |
| D-35 | Rede até o Hermes | A: container `hermes` do SIGP na rede interna | §15.10.1 |
| D-36 | Isolamento no Hermes | A: um perfil por usuário | §15.10.1 |
| D-37 | Hermes do autor | O agente do `SIGP01` é o Hermes pessoal do autor, que consulta número de usuários e consumo de IA de cada um, sem aprender com os dados dos outros | RF23.6, §15.10.2 |
| D-38 | Métodos de 2FA além do app | B: chave de acesso (passkey) pelo WebAuthn do allauth | RF21 |
| D-39 | Confirmação de identidade em conta sem senha | Política adotada em 2026-12-23 (opção C): a senha do SIGP confirma em toda conta que tem senha; o app autenticador (TOTP, Sprint 10B) é o segundo passo forte das contas criadas pelo Google sem senha; a confirmação pelo Google fica só para definir a primeira senha. Sem publicar nem verificar o app no Google | RF01.5a, RF01.10, §15.2 |
| D-40 | Seção Finanças e provedor | Autor em 2026-12-24: seção `finances` ("Finanças"), rota `/financas`, só para o `SIGP01`, com leitura do Open Finance via Pluggy Passport (conta pessoal, um CPF) e espelho local; demais usuários e outros bancos ficam para depois | RF24, §15.11, Sprint 5B |
| D-41 | Investimentos, empréstimos e patrimônio nas Finanças | Autor em 2026-12-25: completar o espelho do RF24 com investimentos e empréstimos do Pluggy Passport e mostrar na Visão geral o patrimônio líquido estimado e os insights (rentabilidade, alocação por tipo e indexador, vencimentos, saldo devedor) | RF24 (regras 14 a 16), Sprint 5C |
| D-42 | Lembrete único | Autor em 2026-12-25: lembrete pode ser único (sem repetição e sem intervalo), com data própria, para coisas que acontecem uma vez só (ex.: "teste ergométrico"); feito, fica com situação "feito" e não conta mais no Início | RF15, CA-15.4 a CA-15.6, Sprint 8 (ajuste pós-entrega) |
| D-43 | Modelo e potência de todos os usuários | Autor em 2026-12-26: todos os usuários usam o plano Go dele, restritos ao DeepSeek V4.1 Flash (sem escolha de modelo); potência fixa na média, só baixa, média e alta; o `SIGP01` e o `sigp-dev` seguem no Hermes pessoal/Go. **Revista pela D-44 em 2026-12-27** | RF16.10, RF23, CA-16.14, CA-16.15, §15.10.3 |
| D-44 | Potência escolhível, cotas de 5 horas e semana, e conformidade com a ToS do OpenCode | Autor em 2026-12-27: potência **média por padrão**, com escolha de **alta** pelo usuário; cotas próprias por pessoa de **5 horas** (janela iniciada no primeiro uso) e **7 dias** (semana iniciada segunda 00:00 UTC), exceto o `SIGP01`; **compartilhamento do plano Go pessoal do autor desligado por padrão** (`HERMES_SHARED_GO_ENABLED=false`) porque a ToS do OpenCode (2026-11-25) proíbe usar os Serviços em benefício de terceiros e torná-los disponíveis a terceiros sem aprovação escrita. Alternativas registradas: Go Teams, BYOK, API paga ou aprovação escrita do OpenCode | RF16.7, RF16.10, CA-16.15, CA-16.18, CA-16.19, R27, §15.10.3 |
| — | Momento do deploy | Só com as Sprints 0 a 12 concluídas e validadas | §18.1, Sprint 13 |
| — | Seção Estudos e administração pelo `SIGP01` | Pedidos do autor em 2026-12-16 | RF22, RF23 |
| — | Exportar o cofre | Exige segundo fator (app autenticador ou passkey) | RF21, RF17.3 |
| — | Stack do frontend | React + TypeScript + Tailwind, interface baseada em SVG | §8, §12.4, RNF13 |

### 21.2 Pendentes

Nenhuma. Todas as decisões foram tomadas pelo autor em 2026-12-16. Dúvidas que surgirem durante a implementação ficam no bloco "Decisões da execução" de cada sprint; uma dúvida que mude escopo, segurança ou custo volta ao autor antes de seguir.

**Situação em 2026-12-26:** Sprints 0, 1, 2, 3, 4, 4B, 5, 5B, 5C, 6, 7, 8, 9, 9B e 9C implementadas e publicadas no repositório `SIGP_V3` do GitHub, com revisão independente em todas. A Sprint 4B passou no CI (run 51516338822, 7 jobs verdes) e foi validada visualmente pelo autor em 2026-12-24. A Sprint 5 foi publicada (CI run 51628354977, 7 jobs verdes), revisada de forma independente (1 achado médio e 5 baixos, corrigidos) e validada visualmente pelo autor em 2026-12-24; no ajuste pós-entrega decidido na mesma data, a troca de senha passou a recusar a senha nova igual à atual (RF05.4, CA-05.3; commit c78a6c8, CI run 51636585870). As migrações `accounts.0003_user_avatar` e `accounts.0004_alter_user_avatar` foram aplicadas no host e no Compose. As Sprints 1 e 2 foram validadas visualmente pelo autor (a Sprint 2 em 2026-12-23) e as Sprints 3 e 4 em 2026-12-23. As credenciais do Google estão configuradas e o fluxo com o Google real foi validado pelo autor em 2026-12-25. A corrida de dois vínculos Google simultâneos foi fechada em 2026-12-23 (commit cd5e896, CI run 51491401326) e a migração `accounts.0002_one_google_per_user` foi aplicada no host e no Compose. No ajuste pós-entrega da Sprint 3, decidido pelo autor em 2026-12-23, vincular e desvincular o Google passaram a exigir a senha atual confirmada há pouco (RF01.5b, RF01.10, CA-01.18 e CA-01.19), e a confirmação de identidade em conta sem senha passou a seguir a opção C (D-39). A Sprint 6 foi publicada (CI run 51658826899, 7 jobs verdes), revisada de forma independente em 2026-12-24 (nenhum defeito confirmado; um desvio de especificação baixo, corrigido no commit `073d2cf`) e as migrações `todos.0001_initial` e `shopping.0001_initial` foram aplicadas no host e no Compose; a validação visual do autor foi aprovada em 2026-12-24. Nenhuma decisão bloqueia. O deploy (Sprint 13) só começa com as Sprints 0 a 12 concluídas e validadas. Em 2026-12-24 o autor definiu a seção Finanças (RF24, D-40, Sprint 5B), com a integração Pluggy Passport validada por teste com o Santander fora do projeto. A Sprint 5B foi publicada (commits `faf1d62` a `efa09de`, CI run 51691795859, 7 jobs verdes), revisada de forma independente (1 achado médio e 3 baixos, corrigidos) e as migrações `finances.0001_initial` e `sections.0002_alter_sectionpreference_section_key` foram aplicadas no host e no Compose; a validação visual foi aprovada pelo autor em 2026-12-25 e o primeiro sync com a Pluggy real foi validado pelo autor na mesma data, que apontou a falta de investimentos e empréstimos e motivou a Sprint 5C; a fatura aberta estimada continua somando as `PENDING` sem fatura, sem ajuste pedido na validação. A stack do Compose passou a usar `restart: unless-stopped` (commit `2317dd1`, CI run 51712497221) depois de um reinício da VPS deixar os containers parados. A Sprint 7 (Links úteis e Lista de desejos) foi publicada (commits `c110597` a `3c74ad4`, CI run 51725579976, 7 jobs verdes), revisada de forma independente em 2026-12-25 (nenhum achado crítico, alto ou médio; três baixos corrigidos nos commits `c9f6a97` e `fbef7a7`, CI run 51728312213, 7 jobs verdes) e as migrações `bookmarks.0001_initial` e `wishlist.0001_initial` foram aplicadas no host e no Compose; a validação visual do autor foi aprovada em 2026-12-25. A Sprint 5C (investimentos, empréstimos e patrimônio, RF24 regras 14 a 16, D-41) foi publicada (commits `fad9572` a `2270510`, CI run 51826818086, 7 jobs verdes), revisada de forma independente em 2026-12-25 (1 achado médio e 3 baixos, corrigidos no commit `2270510`, CI run 51826818086, 7 jobs verdes) e a migração `finances.0002` foi aplicada no host e no Compose; a validação visual e dos dados reais foi aprovada pelo autor em 2026-12-25. A Sprint 8 (Renda mensal e Lembretes) foi publicada (commits `a14a79b` e `935727b`, CI runs 51837559241 e 51841018906, 7 jobs verdes), revisada de forma independente em 2026-12-25 (nenhum achado crítico ou alto; 2 médios e 4 baixos, corrigidos no commit `935727b`) e as migrações `income.0001_initial` e `reminders.0001_initial` foram aplicadas no host e no Compose; a validação visual do autor em 2026-12-25 aprovou o conjunto e pediu o lembrete único (D-42, RF15, CA-15.4 a CA-15.6), implementado no ajuste pós-entrega (commits `0470a7c` e `acc3036`, CI run 51858522480, migração `reminders.0002_one_time_reminder` aplicada no host e no Compose) e validado visualmente pelo autor em 2026-12-25. A Sprint 9 (Documentos) foi publicada (commits `0ff02f2` a `9e65b6c`, CI run 51873979179, 7 jobs verdes, inclusive o E2E contra a stack do Compose e o build da imagem), revisada de forma independente em 2026-12-25 (nenhum achado confirmado) e a migração `documents.0001_initial` foi aplicada no host e no Compose; a validação visual do autor foi aprovada em 2026-12-26, junto da lista de nove categorias do RF11. A Sprint 9B (Exames médicos e controles, RF10, D-11) foi publicada (commits `4e8cafa` a `343bbe1`, CI run 51998607792, 7 jobs verdes depois da reexecução do E2E, que falhou uma vez no J18 das Finanças pela instabilidade já registrada), revisada de forma independente em 2026-12-26 (dois achados médios, dois baixos e um desvio de especificação do RF10.7, corrigidos nos commits `73da303` a `343bbe1`) e a migração `health.0001_initial` foi aplicada no host e no Compose; a validação visual do autor foi aprovada em 2026-12-26. A Sprint 9C (base de IA e leitura de laudos, RF10.3, §15.9, §15.10, app `ai`) foi publicada (commits `ecd64c4` a `b87275a`, correções da revisão `47fa9bb` a `2a67ef6` e `871155a`; CI run 52020805454, 7 jobs verdes, inclusive o E2E contra a stack do Compose e o build da imagem), revisada de forma independente em 2026-12-26 (1 achado alto, 4 médios e 4 baixos, todos corrigidos) e validada no container `hermes` real e com chamadas reais em perfil sem ferramentas (ver o bloco da sprint); as migrações `accounts.0005` e `ai.0001` foram aplicadas no host e no Compose. A validação visual do autor está pendente. Em 2026-12-26, depois de o autor validar o login Google real e o sync real da Pluggy, ele decidiu (D-43) que **todos os usuários usam o plano Go dele**, restritos ao DeepSeek V4.1 Flash, com potência média e sem escolha de modelo nem de potência (RF16.10, §15.10.3); o ajuste pós-entrega da Sprint 9C implementou isso (migração `ai.0002_shared_model`, provisionador no `opencode-go`, `available_to_users` no catálogo e textos de privacidade). Ficam pendentes as chamadas reais pelo DeepSeek V4.1 Flash para medir custo, tempo e precisão, o caminho de rede até o Hermes pessoal do autor (que precisa ficar sem ferramentas e skills no servidor de API), a entrega das ferramentas do SIGP (Sprint 11B) e a parte manual de CA-16.9. O deploy (Sprint 13) segue bloqueado até as Sprints 0 a 12.

**Situação em 2026-12-27:** o ajuste D-44 (potência média por padrão com alta opcional, cotas de 5 horas e semana exceto o `SIGP01`, e bloqueio do compartilhamento do plano Go pessoal por infração à ToS do OpenCode) foi implementado, revisado de forma independente (1 achado médio e 4 baixos, corrigidos), commited em `98eff3f` e `36e64dc` e passou no CI (run 52054551039, 7 jobs verdes); as migrações `accounts.0006` e `ai.0003` foram aplicadas no host e no Compose. A Sprint 9D **não foi iniciada**: o autor condicionou o avanço à regularidade da conta OpenCode e à ausência de pendências; a conta estava sendo exposta pela D-43 (compartilhamento do Go), agora desligado por padrão (`HERMES_SHARED_GO_ENABLED=false`, 503 `ai_shared_go_disabled` para os demais), e a escolha do provedor para os demais usuários (Go Teams, BYOK, API paga ou aprovação escrita do OpenCode) está pendente. Seguem pendentes as chamadas reais com 5 a 10 laudos e custo por laudo, o caminho de rede até o Hermes pessoal do autor, a entrega das ferramentas do SIGP, a parte manual de CA-16.9, a validação visual da Sprint 9C e a instabilidade do J17/J18 das Finanças no CI.

**Situação em 2026-12-28:** o autor validou e aprovou as chamadas reais da Sprint 9C com 5 a 10 laudos pelo DeepSeek V4.1 Flash; o item "Medir custo, tempo e precisão" foi marcado e o restante do checklist de chamadas reais ficou limitado à entrega das ferramentas do SIGP (Sprint 11B). A Sprint 9D segue **não iniciada**; a IA dos demais usuários continua desligada por padrão (`HERMES_SHARED_GO_ENABLED=false`) até a escolha de um provedor conforme à ToS do OpenCode. As pendências e as soluções sugeridas estão no quadro abaixo.

**Checklist de pendências (2026-12-28):**

| # | Pendência | Situação | Solução sugerida | Quando |
|---|---|---|---|---|
| P1 | Provedor de IA para os demais usuários (ToS do OpenCode) | Compartilhamento do Go pessoal desligado (D-44); usuário comum recebe 503 `ai_shared_go_disabled`; escolha do autor pendente | (a) Go Teams, US$ 20/membro/mês, cada membro com cota e chave própria; (b) BYOK, cada pessoa com a própria conta Go (US$ 10/mês); (c) API paga de um provedor cujos termos permitam servir os usuários (conferir retenção zero e o tratamento de laudo, que é dado sensível, na LGPD); (d) aprovação escrita do OpenCode (`help@anoma.ly`), o único caminho para seguir no Go pessoal. Pedir (d) em paralelo não custa nada. Recomendação: pedir (d) e, conforme o número de usuários, decidir entre (a), (b) e (c) | Antes de ligar as chamadas reais dos usuários e da Sprint 11B; não bloqueia a Sprint 9D (Estudos não usa IA; a 11E usa) |
| P2 | Caminho de rede até o Hermes pessoal do autor (`SIGP01`) | O Hermes pessoal escuta só em `127.0.0.1` e o servidor de API tem ferramentas e skills; o `SIGP01` recebe 503 `ai_profile_unsafe` (CA-16.17) | Criar um perfil dedicado no Hermes pessoal (ex.: `sigp-owner`), sem ferramentas no `api_server` e só com a skill `hermes-agent`, expor o servidor de API na bridge do Docker (ex.: `172.17.0.1`) com `API_SERVER_KEY` e firewall restrito, e no SIGP apontar `HERMES_OWNER_API_BASE_URL` para `host.docker.internal` (`extra_hosts: host-gateway`) com `HERMES_OWNER_API_KEY` no `.env`; validar com `ai_check SIGP01` e uma leitura de laudo. O agente pessoal continua com as ferramentas dele no CLI | Antes da validação real do `SIGP01`; config e README, sem mudança de código |
| P3 | Ferramentas do SIGP para a IA (MCP ou requisição) | Planejado para a Sprint 11B; sem isso a IA não lê nem altera seções | Subir um servidor MCP dentro do SIGP (HTTP, rede interna) com token curto por chamada ligado a usuário e conversa, registrado no perfil pelo provisionador; ferramentas de leitura das seções e `AIAction` com cartão de confirmação. Alternativa: enviar as ferramentas na própria requisição (validar com spike antes) | Sprint 11B |
| P4 | Parte manual de CA-16.9 (isolamento entre A e B) | A rota está coberta por teste; a parte manual espera duas contas com Hermes ativo e conversa, que é da 11B | Fazer na validação da 11B com duas contas; ou autorizar agora uma sonda real com dois perfis de teste pelo cliente do SIGP (grava um texto só no perfil de A e pergunta por ele como B) | Sprint 11B ou agora, se autorizada |
| P5 | Validação visual da Sprint 9C (autor) | Pendente; a chamada real hoje depende de P1 e P2 | Validar a tela com `HERMES_SIMULATED=true` (consentimento, sugestões, linha para conferência, Configurações → Privacidade, seletor Média/Alta) e repetir a chamada real depois de P1/P2 | Quando o autor quiser |
| P6 | Instabilidade do J17/J18 das Finanças no CI (overflow de 59 px em 375 px) | Intermitente desde a Sprint 8 (também nas Sprints 9, 9B, 9C e D-44); não reproduz no host | Investigação dirigida (1 a 2 h): rodar a spec em 375 px listando os elementos com `scrollWidth > clientWidth`, corrigir o layout (quebra de texto, `min-width: 0`, `flex-wrap`) ou esperar o estado estável quando o teste medir durante transição, e confirmar com 20 execuções seguidas | Antes da Sprint 9D, se o autor quiser |
| P7 | `gateway.api_server.max_concurrent_runs` | Só comando no README; segue o padrão do Hermes (10), não definido nem testado | Fixar o valor na configuração do `hermes` do SIGP (ex.: 3 a 5, dado o gunicorn 3 × 2 threads) e testar; levar para a Sprint 13 (stack de produção) | Sprint 13 |
| P8 | Revisão jurídica dos textos de IA e privacidade (`[A VALIDAR jurídico]`) | Os textos nomeiam OpenCode Go e DeepSeek; laudo é dado sensível e o pedido vai ao exterior | Enviar ao jurídico uma única vez depois de P1, porque o texto muda com o provedor escolhido; a versão do aceite já fica guardada no perfil | Depois de P1 |
| P9 | Itens já alocados em sprints futuras | Serviço `hermes` no stack de produção (13); exclusão de conta e do perfil do Hermes, rodando antes a purga de cada seção, inclusive `ExamResult.marker` (`PROTECT`) (11); admin de `AILimit` e do catálogo (11F) | Manter nos checklists das sprints 11, 11F e 13; o item da purga de cada seção e do perfil do Hermes foi escrito na Sprint 11 | Sprints 11, 11F e 13 |
| P10 | Desempenho: leitura de laudo síncrona ocupa o gunicorn e há repetições sem teto no preparo do PDF | Risco registrado na Sprint 9C (3 processos × 2 threads; seis leituras lentas ocupam o app) | Limitar as leituras simultâneas (semáforo ou trava no banco com 429/503 "ocupado") e o número de tentativas do preparo; medir na Sprint 12 | Sprint 12 |

## 22. Checklist final de qualidade

Resultado da revisão deste documento (versão 1.3, 2026-12-24):

- [x] Só o `PRD.md` foi alterado. Nenhum código ou arquivo da aplicação foi gerado.
- [x] Todo RF (RF01–RF24) tem critério de aceite (seção 17) e aparece em pelo menos uma sprint (seção 18.2).
- [x] Toda sprint (0, 1, 2, 3, 4, 4B, 5, 5B, 6–9, 9B, 9C, 9D, 10, 10B, 11, 11B, 11C, 11D, 11E, 11F, 12, 13) tem checklist `- [ ]`, tarefa de testes automatizados e de atualização do README.
- [x] Os seis pontos críticos estão tratados: cofre §15.3, arquivos §15.4, LGPD §15.5 + RF17, Google §15.2 + D-04, IA RF16, RF19, RF20 + §15.10 + D-02 revista e D-31, formato do código RF02 + D-06.
- [x] Nenhuma regra, entidade ou texto de seguros do SCSI foi copiado (seção 5.1).
- [x] Nenhuma funcionalidade fora dos requisitos entrou no escopo. O que é necessário para os requisitos funcionarem (Início, LGPD, reautenticação) está justificado. As guias internas entraram por confirmação do autor. O resto está na seção 20.
- [x] As 44 decisões do autor (seção 21.1) estão aplicadas nas seções citadas na própria tabela, e nenhuma decisão segue pendente (seção 21.2).
- [x] Índice com links no início do documento; requisitos, critérios de aceite, riscos e decisões em ordem numérica.
- [x] Toda fonte inacessível ou não usada e toda informação não confirmada estão na seção 4 ou marcadas `[A VALIDAR]`.
- [x] Nenhum segredo, token, IP ou credencial real no documento. Só placeholders `<...>`.
- [x] Os 6 diagramas Mermaid renderizam sem erro com o `@mermaid-js/mermaid-cli` (teste de 2026-12-16, fora do projeto).
- [x] Revisão 1.2 (2026-12-21): pontos do registro de IA de 2026-12-10 conferidos contra este PRD e incorporados em §4, §15.8, §15.10, §16.1, §16.9, §16.10, §17 e §20; escolhas superadas por decisões de 2026-12-16 (endpoint direto do OpenCode, Claude Code no nível 3, VPS separada) não voltaram ao escopo.
- [x] Revisão 1.3 (2026-12-24): nova seção Finanças (RF24, D-40, Sprint 5B) só para o `SIGP01`, com o Pluggy Passport e as regras tiradas do teste com o Santander; CA-01.18 e CA-01.19 passaram a ser citados na Sprint 3 (correção do validador).

## 23. Matriz de cobertura do pedido

| Item do pedido | Onde está |
|---|---|
| Python e Django compatíveis, ambiente conferido | §0, §8 |
| `.venv` e `requirements.txt` na raiz | §9.3, §14.2, Sprint 0 |
| Projeto `core` + apps por domínio | §9.3, §9.4 |
| Código em inglês, PEP 8/257/484, recursos nativos | RNF11, §8 (justificativa do DRF), §11.2 |
| Interface pt-BR e `America/Sao_Paulo` | RNF06, Sprint 0 |
| Autenticação e permissões nativas | RF01, §15.1, §15.2 (Google pelo allauth, D-04) |
| `created_at`/`updated_at` | §10.1, CA-SEC.3 |
| `.env` ignorado e `.env.example` com placeholders | §14.5, Sprint 0 |
| Testes das regras principais com o runner do Django | §17, DoD §18.1 |
| README sempre atualizado | DoD §18.1 |
| Referência visual `design_system/design-system.html` (EngendrarSystem + paleta LF) | §12, D-01 |
| Frontend React + TypeScript + Tailwind | §8, §9, §12.3 |
| Interface baseada em SVG | §12.4, RNF13, CA-RNF.7 |
| PostgreSQL, Compose em dev, Swarm + Traefik em prod como no SCSI | §14.3, §16 |
| Multi-tenant e Celery/RabbitMQ fora; IA trazida ao escopo pelo autor | §3.2, D-02 revista, D-29 |
| Seção IA com chat e histórico | RF16, Sprint 11B |
| Assistente no canto inferior direito de todas as seções | RF19, Sprint 11C |
| Melhorias do sistema pelo `SIGP01` | RF20, §15.10.10, Sprint 11D, D-32 |
| Hermes como agente: um perfil por usuário em container, Hermes pessoal do autor para o `SIGP01`, modelos do OpenCode | §15.10, D-30, D-33, D-35, D-36, D-37, D-43 |
| IA que ajuda, lê, adiciona, edita e remove, vendo a tela atual | RF16, RF19, §15.10.4, D-31 |
| Compartilhamento do plano Go do autor **desligado por padrão** (ToS do OpenCode); quando houver provedor conforme, só o DeepSeek V4.1 Flash com potência média ou alta; o `SIGP01` usa o Hermes pessoal | RF16.10, RF23, D-43, D-44 |
| 2FA sem SMS: app autenticador ou passkey | RF21, D-34, D-38 |
| Migração manual, Gmail, backup pelo Hermes, imagem na VPS | D-15, D-18, D-19, D-22, §16 |
| Admin do Django para o `SIGP01`, sem dados privados | RF23, §15.6 |
| Agente do autor consulta usuários e consumo de IA | RF23.6, §15.10.2 |
| Página de Estudos: PDFs, modo leitura, tradução por IA | RF22, Sprints 9D e 11E |
| Deploy só com o sistema inteiro validado | §18.1, Sprint 13 |
| 2FA para exportar o cofre | RF21, RF17.3, Sprint 10B, D-34 |
| Leitura de laudos por IA com revisão | RF10.3, §15.9, Sprint 9C, D-28 a D-30 |
| Referências Awwwards, Mobbin, EngendrarSystem | §5.3–§5.5, §4 |
| Código por usuário (`SIGP01`, `SIGP02`…) | RF02, D-06, D-07 |
| Superusuário `SIGP01` | RF02.7, CA-02.7, §16.6 |
| Escolha de seções (lista completa) | RF03 |
| Salário mensal | RF09, D-10 |
| Histórico e comparação de exames a partir de PDFs | RF10, D-11, Sprint 9B |
| Documentos: PDF, imagens, DOCX e planilhas; categorias | RF11, §15.4, D-13, D-14 |
| Desativar seção apaga os dados | RF03.5, D-09, CA-03.5 a CA-03.10 |
| Sidebar, foto de perfil, tema dark/light | RF04 |
| Estudo do SIGP antigo | §5.2, §4 |
| Login com usuário ou Google; Google sem senha; definir senha depois | RF01.3, RF01.5, RF01.5a, D-03 |
| Vincular o Google | RF01.5b, D-05 |
| Login uma vez, sessão em todas as telas e guias | RF01.9, RF01.10, §15.1, D-12 |
| Guias internas ao lado da sidebar | RF18, CA-18.x, Sprint 4B, D-24 |
| Hasher padrão do Django | §15.1, D-20 |
| Preparação do ambiente pelo agente | §0 |
| Ferramentas de qualidade | §8.1, DoD §18.1 |
| Skills de design, segurança e revisão (Claude + LF) | §4, DoD §18.1, Sprint 12 |
| Interface responsiva no design system | RNF01, §12.5 |
| Validação e controle de acesso em páginas privadas | RNF02, RNF03, §11.1 |
| Persistência e testes das regras de negócio | RNF04, §17 |
| Plano de deploy com variáveis, custos e backup | §14.5, §16 |
| Sprints pequenas com `- [ ]` | §18 |
| Decisões pendentes | §21.2 |
| Análise do SCSI: reaproveitado, adaptado, fora | §5.1 |
| Pontos críticos 1–6 | §15.2–§15.5, §15.10, RF02, RF16, D-02, D-04, D-06 |
| Seção Finanças só para o `SIGP01`, com Open Finance | RF24, D-40, §15.11, Sprint 5B |
| Dados do Open Finance: contas, cartões, extrato, faturas e parcelamentos | RF24, §4 (Pluggy Passport), §5.6 |

## 24. Glossário

| Termo | Significado |
|---|---|
| **SIGP** | Sistema Inteligente de Gestão Pessoal |
| **Código SIGP** | Identificador público, sequencial e imutável do usuário (`SIGP01`); é o "usuário" do login local |
| **Seção** | Módulo funcional que o usuário ativa ou desativa (ex.: Compras). Desativar apaga os dados dela |
| **Guia interna** | Painel dentro do SIGP, ao lado da sidebar, com estado e histórico próprios; várias ficam abertas ao mesmo tempo |
| **SPA** | Single Page Application: o frontend React carrega uma vez e troca de tela sem recarregar a página |
| **API / endpoint** | Rotas do backend em `/api/v1/` que a SPA chama para ler e gravar dados |
| **DRF** | Django REST Framework, biblioteca de API que segue os padrões do Django |
| **OpenAPI** | Descrição formal da API, usada para gerar os tipos TypeScript do frontend |
| **allauth headless** | Modo do `django-allauth` próprio para SPAs: expõe o login social como API, sem telas próprias |
| **Dono (`owner`)** | Usuário a quem um registro pertence; a base do isolamento |
| **IDOR** | Insecure Direct Object Reference: acessar um objeto de outra pessoa trocando o ID na URL |
| **Cofre** | A seção Senhas, com valores cifrados |
| **Fernet / MultiFernet** | Formato de criptografia simétrica autenticada da biblioteca `cryptography`; o MultiFernet permite rotacionar chaves |
| **Reautenticação** | Confirmar a identidade de novo antes de uma ação sensível |
| **CSRF** | Ataque em que outro site dispara ações usando a sessão do usuário; bloqueado pelo token `X-CSRFToken` |
| **AOP** | Authenticated Origin Pulls: o Cloudflare apresenta certificado de cliente à origem, que recusa conexões fora do Cloudflare |
| **Docker secret** | Valor sensível entregue ao container como arquivo em `/run/secrets/`, fora de variáveis de ambiente e imagens |
| **Advisory lock** | Trava do PostgreSQL usada para que só uma réplica rode as migrations |
| **RPO / RTO** | Perda máxima de dados aceitável / tempo máximo para restabelecer o serviço |
| **CSP** | Content Security Policy: cabeçalho que limita de onde o navegador carrega scripts, estilos e imagens |
| **TOTP / 2FA** | Código de 6 dígitos gerado a cada 30 s por um app autenticador; segundo fator além da senha |
| **Hermes Agent** | Agente de IA na VPS do autor; no SIGP, um perfil por usuário (container), o Hermes pessoal do autor para o `SIGP01` e um perfil de desenvolvimento |
| **Modo leitura** | Estado da tela em que só o livro aparece, com tema e tipografia de leitura |
| **Perfil do Hermes** | Instância isolada do Hermes, com memória, sessões e configuração próprias |
| **Servidor de API do Hermes** | Servidor HTTP do Hermes compatível com OpenAI, habilitado por `API_SERVER_ENABLED` e protegido por `API_SERVER_KEY`, na porta 8642; só o backend do SIGP o chama |
| **Gateway do Hermes** | Processo do Hermes que mantém o servidor de API e os canais de mensageria (ex.: Telegram) e executa o cron; no host, roda como serviço instalado |
| **MCP** | Model Context Protocol: formato pelo qual o SIGP expõe ferramentas do próprio sistema ao Hermes |
| **Single-owner** | Instância do Hermes com um único dono; por isso o SIGP usa um perfil por usuário |
| **OpenCode Zen / Go** | Planos do OpenCode: Zen cobra por uso e dá acesso a vários modelos; Go é uma assinatura para agentes de código |
| **Pull request (PR)** | Pedido de mudança no código, revisado e testado antes de entrar na versão principal |
| **SVG** | Formato de imagem vetorial em texto; nítido em qualquer tamanho e colorível pelo tema |
| **LGPD** | Lei Geral de Proteção de Dados (Lei 13.709/2018) |
| **DoD** | Definition of Done: o que toda sprint precisa cumprir para ser dada como concluída |
| **Open Finance** | Compartilhamento de dados bancários entre instituições autorizadas pelo Banco Central, com o consentimento do cliente; o SIGP não é instituição autorizada e acessa por um agregador |
| **Pluggy Passport** | Produto pessoal e gratuito da Pluggy (um CPF, até 5 conexões) para ler os próprios dados bancários; é o provedor da seção Finanças |
| **Pluggy Connect / Dashboard** | Produto comercial do Dashboard da Pluggy, com widget e connect token, usado quando cada usuário conecta a própria conta (fora do escopo desta versão) |
| **`itemId`** | Identificador de uma conexão bancária no Pluggy; no Passport, aparece em "Conexões na API" |
| **Fatura aberta (estimada)** | Soma das transações pendentes sem `billId` de um cartão; a API não devolve a fatura aberta como objeto |
| **`[A VALIDAR]`** | Informação ainda não confirmada em fonte; precisa de checagem antes de virar fato |

## 25. Histórico de versões

| Versão | Data | Mudanças |
|---|---|---|
| 1.11 | 2026-12-28 | Aprovação do autor para as chamadas reais da leitura de laudos com 5 a 10 laudos (Sprint 9C, item "Medir custo, tempo e precisão" marcado) e **checklist de pendências** com soluções sugeridas (§21.2): provedor de IA conforme a ToS do OpenCode, caminho até o Hermes pessoal, ferramentas do SIGP, CA-16.9 manual, validação visual, instabilidade do J17/J18 das Finanças, `max_concurrent_runs`, revisão jurídica, itens das Sprints 11/11F/13 e desempenho. Corrigido o item da Sprint 11B que ainda dizia potência fixa (D-44) e acrescentado o item da purga de cada seção na Sprint 11. |
| 1.10 | 2026-12-27 | Ajuste pós-entrega da Sprint 9C, por decisão do autor (D-44): potência média por padrão com escolha de alta (`User.ai_reasoning_effort`, `PUT /api/v1/ai/preferences/`); limites por pessoa de 5 horas e semana (`AIQuotaWindow`, `AILimit.five_hour_messages`/`weekly_messages`, `ai_five_hour_limit`, `ai_weekly_limit`), exceto o `SIGP01`; estudo da ToS do OpenCode (2026-11-25) e **compartilhamento do plano Go pessoal desligado por padrão** (`HERMES_SHARED_GO_ENABLED=false`, 503 `ai_shared_go_disabled`), com alternativas registradas (Go Teams, BYOK, API paga, aprovação escrita). Atualiza RF16.7, RF16.10, §15.10.3, §15.10.7, CA-16.14/15/18/19, D-43 (revista), D-44, R27 e R37. |
| 1.9 | 2026-12-26 | Ajuste pós-entrega da Sprint 9C, por decisão do autor (D-43): **todos os usuários usam o plano Go do autor**, restritos ao DeepSeek V4.1 Flash, com potência média (só baixa, média e alta) e sem escolha de modelo nem de potência; `AIModelOption.available_to_users` (um só ativo, plano Go), provisionador no `opencode-go` com `agent.reasoning_effort: medium`, `reasoning_effort` validado no cliente do Hermes e textos de privacidade atualizados (RF16.10, RF23, CA-16.14, CA-16.15, §15.10.3). |
| 1.8 | 2026-12-26 | Sprint 9C: base de IA (app `ai`: `AIModelOption`, `AILimit`, `AIUsage`, consentimentos com data e versão, limite diário, registro de uso, provisionador de perfis e cliente do Hermes) e **leitura de laudos por IA** com revisão na tela de exames (RF10.3, §15.9, §15.10); serviços `hermes` e `hermes-provisioner` no Compose, `.env.hermes`, CI. Validações de container e chamadas reais registradas no bloco da sprint; custo em modelos Zen e ferramentas do SIGP (Sprint 11B) pendentes. |
| 1.7 | 2026-12-26 | Sprint 9B: seção **Exames médicos e controles** (RF10, D-11) — app `health` com laudo privado, resultados com marcador/valor/unidade/faixa e situação calculada, histórico de cada marcador em gráfico SVG com tabela e filtro de período (incluindo o modo ano), comparação entre dois exames e entre dois períodos, autocompletar e junção/renomeação de marcadores, purga da seção e cartão no Início. |
| 1.6 | 2026-12-25 | Sprint 9: seção **Documentos** (RF11, §15.4) — app `documents` com arquivo privado, envio validado pelo conteúdo, metadados (`original_filename`, `content_type`, `size_bytes`), substituição, exclusão com remoção do arquivo, download protegido, purga da seção com arquivos e cartão no Início; tela `/documentos` com filtro por categoria, busca por nome e ícone por tipo; limite de corpo do Traefik documentado para a Sprint 13. |
| 1.5 | 2026-12-25 | Sprint 8, ajuste pós-entrega: lembrete único (sem repetição e sem intervalo), por decisão do autor na validação visual (RF15, CA-15.4 a CA-15.6, D-42, entidade `Reminder` e Sprint 8). |
| 1.4 | 2026-12-25 | Sprint 5C: o RF24 ganhou investimentos, empréstimos e patrimônio (regras 14 a 16, CAs CA-24.17 a CA-24.24, entidades `FinanceInvestment` e `FinanceLoan`, D-41, §15.11 e jornada J18), depois de o autor validar o sync real e apontar os dados que faltavam. |
| 1.3 | 2026-12-24 | Nova seção **Finanças** (`finances`, RF24, D-40, Sprint 5B), só para o `SIGP01`: leitura do Open Finance via Pluggy Passport, com os fatos verificados no teste com o Santander (`/auth`, `/accounts`, `/v2/transactions` com cursor e 410 na v1, `/bills`, HTTP 423, fatura por `totalAmount`, fatura aberta estimada, sinais, parcelamentos prováveis, finais de cartão). Novos RNF15, CAs CA-24.1 a CA-24.16, riscos R41–R44, §5.6, §15.11, variáveis `PLUGGY_*`, entidades `Finance*` e jornada J17. Corrigida a citação dos CA-01.18 e CA-01.19 na Sprint 3. |
| 1.2 | 2026-12-21 | Revisão contra o registro de IA de 2026-12-10: incorporados fatos e regras que faltavam (operação do servidor de API do Hermes, single-owner, sem credencial do ERP nem SQL livre para a IA, `agent.max_turns` e `max_concurrent_runs`, risco contratual do Go, alerta pelo gateway de mensageria, serviço do Hermes pessoal, referências de custo dos planos Hostinger, itens futuros de monitor de Gmail e SQL direto). Escolhas superadas por decisões de 2026-12-16 não foram reintroduzidas. |
| 1.1 | 2026-12-16 | Revisão estrutural: índice com links no início, histórico movido para esta seção, requisitos e critérios de aceite em ordem numérica, riscos e decisões ordenados, os 6 diagramas Mermaid renderizados sem erro, objetivos, personas, rotas, jornadas e custos atualizados com IA, Estudos, 2FA e administração. |
| 1.0 | 2026-12-16 | decididas as últimas pendências: D-08 (opção A: certificado de origem do Cloudflare no Traefik, só conexões do Cloudflare, Caddy desligado), D-23 (opção C: monitor externo de disponibilidade) e D-38 (opção B: chave de acesso/passkey como segundo fator, além do app autenticador). Não há decisões pendentes. |
| 0.9 | 2026-12-16 | o SMS saiu do 2FA (D-34 revista, depois dos problemas do autor com o Twilio); a D-38 passa a tratar de métodos extras de 2FA (chave de acesso / passkey). Decididas: D-15 (o autor migra os dados do SIGP antigo à mão), D-18 (e-mail pelo Gmail), D-19 (backup diário na VPS, disparado pelo Hermes) e D-22 (imagem gerada na VPS). D-08 e D-23 reexplicadas, ainda pendentes. |
| 0.8 | 2026-12-16 | decididas D-21 (login e endereço cifrados), D-31 (a IA ajuda, lê, adiciona, edita e remove, com confirmação de cada alteração), D-33 (cada usuário escolhe o modelo entre os do Zen; o `SIGP01` usa os do Go), D-34 (a pessoa escolhe app autenticador ou SMS), D-35 (Hermes do SIGP em container na rede interna), D-36 (um perfil do Hermes por usuário) e D-37 (o agente do `SIGP01` é o Hermes pessoal do autor e consulta usuários e consumo de IA). Novos: seção **Estudos** com leitor de livros em PDF, modo leitura e tradução por IA (RF22); administração do sistema pelo `SIGP01` no Django Admin, sem dados privados (RF23). O deploy só acontece com o sistema inteiro pronto e validado. Nova pendência: D-38 (provedor de SMS). |
| 0.7 | 2026-12-16 | a IA do SIGP passa a ser o **Hermes Agent da VPS**, usando os modelos do OpenCode (Go e Zen). Cada usuário tem o seu Hermes, isolado, e existe um Hermes central do sistema (D-30 revista, §15.10). Novas decisões: D-35 (como o SIGP alcança o Hermes), D-36 (como cada usuário fica isolado) e D-37 (o que o Hermes central pode aprender com os usuários). A D-32 foi revista. |
| 0.6 | 2026-12-16 | a IA entra no escopo (D-02 revista e D-29): seção IA com chat e histórico de conversas (RF16), assistente contextual no canto inferior direito de todas as seções (RF19) e melhorias do sistema pedidas pelo `SIGP01` na própria interface, entregues como pull request revisado (RF20). Os provedores são o OpenCode Zen e o OpenCode Go do autor (D-30). Exportar as senhas do cofre passa a exigir autenticação em dois fatores (RF21). Novas decisões pendentes: D-31 a D-34. |
| 0.5 | 2026-12-16 | a exportação de dados inclui as senhas do cofre legíveis (D-16). Os valores dos laudos de exames serão lidos por IA e revisados pelo usuário (D-28), numa sprint própria (9C). Isso cria duas decisões pendentes: quando a leitura por IA entra, já que a IA estava adiada (D-29), e qual serviço e modelo usar (D-30). |
| 0.4 | 2026-12-16 | a Renda mensal guarda o salário mensal digitado (D-10). Exames médicos ganharam histórico de resultados, gráfico e comparação entre datas e períodos (D-11), numa sprint própria (9B). Documentos aceitam PDF, imagens, DOCX e planilhas (D-14) e têm novas categorias (D-13). A D-16 e a D-21 foram reescritas de forma mais clara. Nova decisão pendente: D-28. |
| 0.3 | 2026-12-16 | o frontend passou de templates do Django para uma SPA em React + TypeScript + Tailwind, com interface baseada em SVG. O Django virou API (seção 9). Desativar uma seção agora apaga os dados dela (D-09). As guias internas são implementadas em React (D-24). A seção IA fica para uma versão futura (D-02). O Google usa o modo headless do allauth, com vínculo de contas permitido (D-04 e D-05). |
| 0.1–0.2 | 2026-12-16 | Primeira versão do PRD a partir do prompt refinado e decisões iniciais (D-01, D-03, D-06, D-07, D-12, D-17, D-20). |
