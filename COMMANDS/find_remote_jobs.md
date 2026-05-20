# Command: find_remote_jobs

## Objetivo

Encontrar vagas remotas ou hibridas flexiveis alinhadas aos objetivos de candidato.

## Buscas recomendadas

```bash
python run.py linkedin-search --keywords "python backend junior remoto" --location "Brazil" --limit 10
python run.py linkedin-search --keywords "automacao python junior" --location "Brazil" --limit 10
python run.py linkedin-search --keywords "desenvolvedor fullstack junior javascript api" --location "Brazil" --limit 10
```

## Regras

- Limite inicial: 10 resultados por busca.
- Salvar vagas em `JOBS/pending`.
- Deduplicar automaticamente em `DATA/applications.json`.
- Nao abrir fluxo de candidatura nesta etapa.

## Filtros mentais

Priorizar:

- remoto;
- junior/estagio/trainee;
- backend, automacao, IA aplicada ou fullstack;
- Python, C#, JavaScript, APIs, SQL, Git, Linux.

Evitar:

- taxa;
- comissao pura;
- senioridade alta;
- vaga sem descricao tecnica;
- promessa exagerada.
