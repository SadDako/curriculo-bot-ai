# Command: daily_run

## Objetivo

Executar a rotina diaria completa do AI Job Operating System.

## Modo padrao

BALANCED.

## Workflow

1. Abrir `TASKS/TODAY.md`.
2. Conferir pendencias em `TASKS/PENDING.md`.
3. Ler `SYSTEM/MEMORY/daily_log.md` para evitar repeticao.
4. Buscar vagas remotas com termos prioritarios.
5. Salvar vagas em `JOBS/pending`.
6. Rodar analise local em lote:

```bash
python run.py analyze-folder --folder JOBS/pending
```

7. Preparar documentos para vagas aprovadas:

```bash
python run.py prepare --job-file JOBS/pending/<vaga>.md
```

8. Atualizar:
   - `TASKS/PENDING.md`
   - `SYSTEM/MEMORY/daily_log.md`
   - `SYSTEM/MEMORY/companies_memory.md`
   - `ANALYTICS/daily_metrics.json`

9. Encerrar com resumo:
   - vagas encontradas;
   - vagas analisadas;
   - vagas preparadas;
   - melhores oportunidades;
   - aprendizados;
   - proximas acoes.

10. Registrar resumo operacional:

```bash
python run.py daily-summary
```

## Condicoes de parada

- CAPTCHA ou challenge.
- Bloqueio da plataforma.
- Mais de 45 minutos de sessao continua.
- Mais candidaturas que o limite do modo.
- Sinais de empresa suspeita.
