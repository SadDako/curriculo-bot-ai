# Regras do JobAgent

## Regras inegociaveis

- Nao usar OpenAI SDK.
- Nao usar Anthropic SDK.
- Nao depender de API paga de IA.
- Nao enviar candidatura automaticamente.
- Nao preencher informacoes falsas.
- Nao alterar historico de candidaturas sem registrar data, fonte e motivo.
- Nao aplicar em vagas de empresas ou termos presentes na blacklist.

## Regras de automacao

- Playwright deve usar sessao persistente quando possivel.
- Cookies e storage state devem ficar fora do Git.
- A automacao deve usar delays humanos, scroll gradual e typing com variacao.
- O bot deve parar antes de qualquer botao final de envio.
- Capturas, HTMLs ou dados brutos sensiveis devem ficar em pastas ignoradas pelo Git quando necessario.

## Regras de analise

- Vagas alinhadas com Backend, Automacao, IA e Fullstack tem prioridade.
- Python, C#, JavaScript, APIs, SQL, Git, Linux e Automacao devem pesar positivamente.
- Vagas que exigem senioridade alta sem abertura para junior/pleno inicial devem receber penalidade.
- Vagas com pagamento incerto, promessa exagerada, taxa para participar ou descricao vaga devem receber alerta.
- Vagas remotas ou hibridas flexiveis tem prioridade quando o restante for compativel.

## Regras de documentos

- Curriculo deve ser ATS-friendly.
- Cover letter deve ser curta, especifica e humana.
- Respostas devem ser honestas e consistentes com o perfil.
- Nunca adicionar certificacoes, empregos, formacoes ou numeros inventados.

## Regras de memoria

- Registrar cada vaga analisada em `DATA/applications.json`.
- Atualizar metricas agregadas em `DATA/metrics.json`.
- Salvar relatorios em `GENERATED/reports`.
- Evitar duplicidade por URL, empresa + titulo e hash da descricao.
