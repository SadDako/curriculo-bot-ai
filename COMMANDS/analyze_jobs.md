# Command: analyze_jobs

## Objetivo

Analisar em lote as vagas salvas em `JOBS/pending` e gerar relatorios de decisao.

## Execucao

```bash
python run.py analyze-folder --folder JOBS/pending
```

## O que a IA deve observar

- Score final.
- Decisao: apply, save, review ou reject.
- Tecnologias encontradas.
- Senioridade real.
- Riscos e penalidades.
- Palavras-chave ATS.

## Saida esperada

- Relatorios em `GENERATED/reports`.
- Historico em `DATA/applications.json`.
- Metricas atualizadas em `ANALYTICS/daily_metrics.json`.
