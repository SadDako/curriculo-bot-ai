# Command: optimize_resume

## Objetivo

Adaptar o curriculo de candidato para uma vaga especifica com foco em ATS e honestidade tecnica.

## Entrada

- Descricao da vaga.
- `RESUMES/master_resume.md`.
- `RESUMES/backend_resume.md` ou `RESUMES/frontend_resume.md`.
- `PROFILE/SKILLS.md`.
- `PROFILE/PROJECTS.md`.
- `KNOWLEDGE/ats_keywords.md`.

## Processo

1. Extrair palavras-chave da vaga.
2. Separar requisitos obrigatorios e desejaveis.
3. Mapear skills reais de candidato.
4. Escolher curriculo base.
5. Reordenar resumo, skills e projetos.
6. Inserir termos ATS correspondentes sem criar experiencia falsa.
7. Gerar versao em Markdown.
8. Criar nota de estrategia com:
   - termos usados;
   - lacunas;
   - pontos para estudar antes da entrevista.

## Prompt operacional

Otimize o curriculo de candidato para esta vaga. Use apenas informacoes existentes na workspace. Aumente match ATS com termos reais da descricao, mas nao invente experiencia. Priorize Backend, Automacao, IA aplicada e Fullstack. Entregue curriculo final e uma estrategia curta de entrevista.
