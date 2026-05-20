# Contribuindo com Curriculo Bot AI

Obrigado por considerar contribuir. Este guia descreve o fluxo basico de trabalho para manter o projeto seguro, simples e previsivel.

## Codigo de Conduta

Toda interacao no repositorio segue o [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md). Reportes de violacao podem ser feitos por issue marcada como `conduct`.

## Como abrir um issue

- Use o titulo no formato `area: descricao curta` (ex.: `dashboard: queue ordering bug`).
- Forneca passos minimos de reproducao, comportamento esperado e comportamento observado.
- Issues de seguranca devem ser marcados como `security` e nao devem incluir tokens, cookies ou dados pessoais reais. Veja [SECURITY.md](SECURITY.md).

## Como abrir um pull request

1. Faca fork do repositorio e crie uma branch a partir de `main`:
   ```bash
   git checkout -b feat/short-description
   ```
2. Instale dependencias e hooks locais:
   ```bash
   python -m venv .venv
   pip install -r requirements.txt
   pip install pre-commit
   pre-commit install
   ```
3. Mantenha o escopo do PR pequeno e focado.
4. Garanta que `python -m compileall -q .` roda sem erros.
5. Rode `pre-commit run --all-files` antes de subir.
6. Atualize documentacao relevante (`README.md`, `SECURITY.md`, manuals em `SYSTEM/`).
7. Abra o PR descrevendo o que mudou, motivo e como testar.

## Padroes de codigo

- Python 3.12+, indentacao com 4 espacos, sem `print` em codigo de producao.
- Use `from __future__ import annotations` em modulos novos.
- Prefira `pathlib.Path` em vez de strings de path.
- Mantenha funcoes pequenas e nomes em ingles para codigo, portugues para documentacao operacional.

## Seguranca

- Nunca comite dados reais de candidatura, cookies, sessoes Playwright, `.env`, tokens ou arquivos de `PROFILE/`, `LINKEDIN/`, `JOBS/`, `RESUMES/`, `GENERATED/`, `LOGS/`, `ANALYTICS/`, `TASKS/`, `SYSTEM/MEMORY/`.
- O hook `pre-commit` roda `gitleaks` automaticamente. Se algo for sinalizado, corrija antes de commitar.
- Issues que envolvam credenciais ou dados pessoais devem ser tratados em canal privado quando possivel.

## Testes manuais minimos

Antes de propor um merge, valide:

- `python dashboard.py` sobe sem erros e responde em `http://127.0.0.1:8501`.
- `python run.py --help` lista os comandos sem stack trace.
- Nenhum arquivo de `DATA/`, `GENERATED/`, `JOBS/`, `LOGS/` aparece em `git status`.

## Licenca

Ao contribuir voce concorda em licenciar sua contribuicao sob a MIT License do projeto.
