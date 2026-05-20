# Command: apply_jobs

## Objetivo

Preparar candidaturas de alta qualidade para vagas ja analisadas. Este comando nao envia candidatura final automaticamente.

## Entrada

- Arquivos em `JOBS/pending`.
- Relatorios em `GENERATED/reports`.
- Modo operacional atual.

## Passos

1. Ler `SYSTEM/OPERATING_MANUAL.md`.
2. Ler o modo atual em `SYSTEM/MODES`.
3. Conferir blacklist e memoria de empresas.
4. Selecionar vagas com score acima do limite do modo.
5. Rodar:

```bash
python run.py prepare --job-file JOBS/pending/<vaga>.md
```

6. Revisar curriculo gerado em `GENERATED/resumes`.
7. Revisar carta em `GENERATED/cover_letters`.
8. Preparar respostas para perguntas comuns.
9. Registrar em `TASKS/PENDING.md` como aguardando revisao humana.

## Saida esperada

- Curriculo adaptado.
- Cover letter curta.
- Respostas base.
- Registro de status.
- Nenhuma submissao final sem candidato.
