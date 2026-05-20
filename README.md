# Curriculo Bot AI

[![CI](https://github.com/SadDako/curriculo-bot-ai/actions/workflows/ci.yml/badge.svg)](https://github.com/SadDako/curriculo-bot-ai/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.12+](https://img.shields.io/badge/python-3.12+-blue.svg)](https://www.python.org/downloads/)
[![Code style: ruff](https://img.shields.io/badge/code%20style-ruff-000000.svg)](https://github.com/astral-sh/ruff)
[![Security: pre-commit](https://img.shields.io/badge/security-pre--commit-brightgreen.svg)](.pre-commit-config.yaml)

Sistema de automacao assistida para encontrar, analisar e preparar candidaturas de tecnologia com scoring, memoria local, dashboard FastAPI e workflows em Markdown.

O projeto foi desenhado para operar com revisao humana: ele organiza vagas, calcula aderencia, prepara curriculos/cartas/respostas e mantem historico local sem depender de APIs pagas de IA.

![Dashboard preview](docs/dashboard-preview.svg)

## Visao Geral

Curriculo Bot AI combina automacao de navegador, analise baseada em regras e um cockpit web para transformar um processo manual de candidatura em um fluxo rastreavel:

- coleta de vagas por fonte configurada;
- deduplicacao e normalizacao de registros;
- scoring por stack, senioridade, modalidade, salario e riscos;
- geracao de artefatos de candidatura a partir de templates;
- dashboard local para triagem, foco, fila, empresas e timeline;
- logs e memoria operacional mantidos fora do Git por seguranca.

## Stack

- Python 3.12+
- FastAPI + Jinja2
- Playwright
- BeautifulSoup
- python-dotenv
- Rich
- GitHub Actions

## Arquitetura

```text
AUTOMATION/PLAYWRIGHT   Scrapers, sessoes locais e utilitarios de navegador
dashboard/              FastAPI, templates, assets e servicos do cockpit
COMMANDS/               Playbooks operacionais para fluxos de candidatura
PROMPTS/                Prompts reutilizaveis para analise e preparacao
SYSTEM/                 Regras, modos, scoring e manual operacional
TEMPLATES/              Modelos seguros de curriculo, carta e respostas
DATA/                   Historico local ignorado pelo Git
GENERATED/              Artefatos gerados ignorados pelo Git
JOBS/                   Vagas locais ignoradas pelo Git
LOGS/                   Logs locais ignorados pelo Git
```

## Funcionalidades

- Dashboard local com kanban, metricas, foco, timeline e detalhes de vaga.
- Persistencia local para candidaturas, empresas, logs e memoria.
- Scoring customizado para priorizar oportunidades com melhor aderencia.
- Preparacao de curriculo, carta e respostas com base em templates.
- Automacao Playwright com sessao persistente local e opt-in explicito.
- Protecoes contra path traversal em artefatos e headers HTTP seguros.
- CI com compilacao Python e smoke test de padroes comuns de segredo.

## Diferenciais

- Repositorio pronto para uso publico: dados pessoais, sessoes e gerados ficam fora do Git.
- Fluxo honesto de candidatura: o sistema evita inventar experiencia e mantem revisao humana.
- Arquitetura simples de auditar: arquivos Markdown/JSON, CLI e dashboard local.
- Design orientado a recrutadores e DevSecOps: README, security policy, license, CI e `.env.example`.

## Instalacao

```bash
git clone https://github.com/<seu-usuario>/curriculo-bot-ai.git
cd curriculo-bot-ai
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
playwright install chromium
```

No Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
playwright install chromium
```

## Configuracao

Crie um `.env` local a partir do exemplo:

```bash
cp .env.example .env
```

Variaveis disponiveis:

| Variavel | Padrao | Descricao |
| --- | --- | --- |
| `JOBAGENT_ENV` | `development` | `development`, `test` ou `production`. |
| `DASHBOARD_HOST` | `127.0.0.1` | Host do dashboard local. |
| `DASHBOARD_PORT` | `8501` | Porta do dashboard. |
| `DASHBOARD_ALLOWED_HOSTS` | `127.0.0.1,localhost` | Hosts aceitos pelo FastAPI. |
| `ENABLE_BROWSER_AUTOMATION` | `false` | Habilita fluxos Playwright quando `true`. |
| `JOBAGENT_SESSION_DIR` | `.sessions` | Diretorio local de cookies/storage do navegador. |

## Execucao Local

Dashboard:

```bash
python dashboard.py
```

CLI principal:

```bash
python run.py --help
```

Exemplos de fluxo:

```bash
python run.py analyze-folder --folder JOBS/pending
python run.py prepare --job-file JOBS/pending/<vaga>.md
```

## Seguranca

Este repositorio foi preparado para publicacao sem dados sensiveis.

- `.env`, cookies, storage state, sessoes Playwright e arquivos de segredo sao ignorados.
- `DATA/`, `GENERATED/`, `JOBS/`, `LOGS/`, `ANALYTICS/`, `PROFILE/`, `RESUMES/`, `LINKEDIN/` e `TASKS/` guardam dados locais e nao entram no Git.
- Automacao de navegador vem desabilitada por padrao.
- Dashboard usa `TrustedHostMiddleware`, headers de seguranca e nao expõe stack traces em producao.
- Artefatos HTML sao servidos como texto para reduzir risco de execucao acidental.
- CI executa compilacao Python e uma varredura basica contra chaves comuns.

Veja tambem [SECURITY.md](SECURITY.md).

## Contribuindo

Contribuicoes sao bem-vindas. Antes de abrir um PR:

- leia [CONTRIBUTING.md](CONTRIBUTING.md) para o fluxo de trabalho;
- siga o [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md);
- instale os hooks locais com `pre-commit install` para varredura de segredos antes do commit.

## Roadmap

- Adicionar testes unitarios para scoring e parser de vagas.
- Criar fixtures publicas sinteticas para demonstracao do dashboard.
- Exportar relatorios em PDF.
- Adicionar suporte opcional a provedores locais de LLM.
- Implementar auditoria automatica com ferramenta dedicada de secret scanning.

## Licenca

MIT. Veja [LICENSE](LICENSE).
