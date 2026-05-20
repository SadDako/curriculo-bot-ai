# Workflow do JobAgent

## 1. Captura da vaga

A vaga pode entrar por:

- arquivo Markdown em `JOBS/pending`;
- JSON exportado por scraper;
- coleta Playwright do LinkedIn ou Indeed;
- texto colado manualmente pelo usuario.

Todo registro deve conter, quando possivel:

- titulo;
- empresa;
- localizacao;
- URL;
- modalidade;
- descricao completa;
- requisitos;
- fonte;
- data de captura.

## 2. Deduplicacao

Antes de analisar:

1. Verificar URL em `DATA/applications.json`.
2. Verificar combinacao `empresa + titulo`.
3. Gerar hash normalizado da descricao.
4. Se duplicada, marcar como `duplicate` e nao gerar nova candidatura.

## 3. Analise de compatibilidade

Avaliar:

- stack tecnica;
- senioridade;
- aderencia aos objetivos;
- requisitos obrigatorios;
- lacunas;
- riscos;
- sinais de baixa qualidade;
- possibilidade de narrativa honesta.

Pontuacao sugerida pelo scoring engine em `SYSTEM/SCORING`:

- 85-100: aplicar com prioridade maxima.
- 70-84: aplicar no modo BALANCED.
- 58-69: aplicar apenas em AGGRESSIVE ou salvar para revisao.
- 45-57: salvar se a empresa for boa.
- 0-44: rejeitar.

## 4. Estrategia de candidatura

Para vagas aprovadas:

1. Selecionar base de curriculo: master, backend ou frontend.
2. Destacar habilidades que aparecem na vaga.
3. Reordenar bullets por relevancia.
4. Gerar carta curta com foco em valor pratico.
5. Preparar respostas provaveis.

## 5. Revisao humana

Antes de qualquer envio:

- revisar curriculo;
- revisar cover letter;
- conferir respostas;
- confirmar salario, localizacao e modalidade;
- confirmar se a empresa nao esta na blacklist.

## 6. Automacao segura

Playwright pode:

- abrir LinkedIn;
- manter login;
- pesquisar vagas;
- extrair descricoes;
- identificar Easy Apply;
- salvar dados;
- preparar formulario.

Playwright nao deve:

- clicar em enviar candidatura final;
- aceitar termos em nome do usuario;
- burlar CAPTCHA;
- falsificar dados.

## 7. Registro

Depois da revisao ou candidatura manual:

- mover vaga para `JOBS/applied`, `JOBS/rejected` ou `JOBS/saved`;
- atualizar `DATA/applications.json`;
- atualizar `DATA/metrics.json`;
- atualizar `ANALYTICS/daily_metrics.json`;
- registrar aprendizados em `SYSTEM/MEMORY`;
- atualizar tarefas em `TASKS/TODAY.md`, `TASKS/PENDING.md` ou `TASKS/COMPLETED.md`;
- manter documentos gerados em `GENERATED`.

## 8. Modos operacionais

O comportamento do JobAgent muda conforme o modo:

- `AGGRESSIVE`: mais volume, score minimo menor e personalizacao media.
- `BALANCED`: padrao diario, boa relacao entre qualidade e velocidade.
- `SAFE`: baixa frequencia, maxima revisao e delays longos.
- `STEALTH`: sessoes humanas, pausas variadas e interrupcao em desafios de seguranca.
