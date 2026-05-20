# Daily Apply Flow

## Objetivo

Executar uma rodada diaria completa de descoberta, analise, preparacao e registro de candidaturas para candidato.

## Entrada

- Modo operacional: `BALANCED` por padrao.
- Preferencias: `PROFILE/JOB_PREFERENCES.md`.
- Memoria: `SYSTEM/MEMORY/`.
- Historico: `DATA/applications.json`.

## Passos

1. Ler `SYSTEM/OPERATING_MANUAL.md`.
2. Ler `TASKS/TODAY.md` e `TASKS/PRIORITIES.md`.
3. Verificar pendencias em `TASKS/PENDING.md`.
4. Executar buscas controladas:

```bash
python run.py linkedin-search --keywords "python backend junior remoto" --location "Brazil" --limit 10
python run.py linkedin-search --keywords "automacao python junior remoto" --location "Brazil" --limit 10
```

5. Analisar cada arquivo novo em `JOBS/pending`:

```bash
python run.py analyze --job-file JOBS/pending/<arquivo>.md
```

6. Preparar documentos para vagas `apply`:

```bash
python run.py prepare --job-file JOBS/pending/<arquivo>.md
```

7. Registrar empresas relevantes em `SYSTEM/MEMORY/companies_memory.md`.
8. Atualizar metricas em `ANALYTICS`.
9. Registrar resumo do dia em `LOGS/daily_run.md`.

## Saida esperada

- Vagas salvas em Markdown e JSON.
- Relatorios em `GENERATED/reports`.
- Curriculos em `GENERATED/resumes`.
- Cover letters em `GENERATED/cover_letters`.
- Aplicacoes prontas para revisao humana.

## Condicoes de parada

- CAPTCHA, challenge, login inesperado ou bloqueio.
- Mais de 45 minutos de automacao continua.
- Mais candidaturas preparadas que o limite do modo.
- Falhas repetidas de seletor.
