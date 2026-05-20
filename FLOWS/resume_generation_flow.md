# Resume Generation Flow

## Objetivo

Gerar curriculo ATS adaptado por vaga, mantendo veracidade e consistencia com a workspace.

## Entrada

- Vaga em `JOBS/pending`.
- Perfil em `PROFILE/`.
- Curriculos base em `RESUMES/`.
- Termos ATS em `KNOWLEDGE/ats_keywords.md`.

## Passos

1. Analisar a vaga:

```bash
python run.py analyze --job-file JOBS/pending/<arquivo>.md
```

2. Conferir `score`, `matched_skills`, `missing_skills` e `ats_keywords`.
3. Escolher base:
   - backend: `RESUMES/backend_resume.md`;
   - frontend/fullstack: `RESUMES/frontend_resume.md`;
   - geral: `RESUMES/master_resume.md`.
4. Gerar documentos:

```bash
python run.py prepare --job-file JOBS/pending/<arquivo>.md
```

5. Revisar linguagem:
   - sem senioridade exagerada;
   - sem experiencia inventada;
   - termos ATS presentes quando verdadeiros;
   - projetos conectados ao problema da vaga.

## Saida

- Curriculo em Markdown.
- Cover letter.
- Estrategia de entrevista no relatorio.
