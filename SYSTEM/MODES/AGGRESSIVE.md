# Modo AGGRESSIVE

## Objetivo

Maximizar volume de oportunidades sem abandonar aderencia minima ao perfil de candidato. Use este modo quando houver pouco tempo, muitas vagas novas ou necessidade de aumentar rapidamente o pipeline.

## Parametros operacionais

- Aplicacoes alvo por dia: 12 a 25.
- Score minimo para aplicar: 58.
- Score minimo para salvar: 45.
- Revisao humana: obrigatoria antes de envio.
- Tempo por vaga: 4 a 8 minutos.
- Profundidade de personalizacao: media.
- Fontes prioritarias: LinkedIn, Indeed, remoto Brasil, remoto LATAM, estagio/junior/trainee.

## Criterios de decisao

Aplicar quando:

- a vaga mencionar Python, C#, JavaScript, APIs, SQL, automacao, backend ou fullstack;
- a senioridade for junior, estagio, trainee ou pleno inicial com requisitos flexiveis;
- a modalidade for remota, hibrida flexivel ou localmente viavel;
- nao houver taxa, curso obrigatorio pago, promessa exagerada ou descricao suspeita.

Salvar para revisao quando:

- o score ficar entre 45 e 57;
- a empresa parecer boa, mas a descricao estiver incompleta;
- a vaga exigir 1 ou 2 tecnologias que candidato ainda esta desenvolvendo.

Rejeitar quando:

- exigir senioridade claramente acima do perfil;
- exigir muitos anos de experiencia como requisito eliminatorio;
- envolver custos, comissao pura, dados sensiveis fora de contexto ou spam.

## Estrategia de curriculo

- Usar `RESUMES/backend_resume.md` como base para vagas de Python, C#, APIs e SQL.
- Usar `RESUMES/frontend_resume.md` somente quando a vaga tiver JavaScript, HTML, CSS ou React como nucleo.
- Reordenar skills para espelhar os 5 termos tecnicos mais fortes da vaga.
- Manter narrativa honesta: desenvolvedor em formacao, foco pratico, automacao, backend e integracoes.

## Automacao

- Delays medios: 1.2s a 4s entre acoes.
- Pausas longas a cada 5 a 8 vagas.
- Nunca enviar candidatura final sem confirmacao humana.
- Registrar toda vaga analisada em `DATA/applications.json` e memoria diaria.
