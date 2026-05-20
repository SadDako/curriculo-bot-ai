# Modo BALANCED

## Objetivo

Equilibrar qualidade, seguranca e volume. Este e o modo padrao do JobAgent para rotina diaria de candidaturas.

## Parametros operacionais

- Aplicacoes alvo por dia: 6 a 12.
- Score minimo para aplicar: 70.
- Score minimo para salvar: 55.
- Revisao humana: obrigatoria antes de envio.
- Tempo por vaga: 8 a 15 minutos.
- Profundidade de personalizacao: alta para vagas acima de 80, media para 70 a 79.

## Criterios de decisao

Priorizar vagas com:

- backend, automacao, IA aplicada, fullstack ou integracoes;
- stack contendo Python, C#, JavaScript, APIs REST, SQL, Linux, Git ou Playwright;
- senioridade compativel com estudante de ADS em crescimento;
- descricao clara de responsabilidades;
- empresa com produto, operacao tecnica real ou cultura de aprendizado.

Reduzir prioridade quando:

- a descricao for generica;
- houver muitos requisitos obrigatorios fora do perfil;
- a vaga for presencial sem justificativa forte;
- o processo exigir atividades excessivas antes de contato humano.

## Estrategia de execucao

1. Buscar vagas por termos de alta aderencia.
2. Analisar e pontuar.
3. Gerar relatorio para vagas com score >= 55.
4. Preparar curriculo para vagas com score >= 70.
5. Registrar aprendizado em `SYSTEM/MEMORY`.
6. Atualizar metricas em `ANALYTICS`.

## Automacao

- Delays medios: 2s a 7s.
- Movimento de mouse antes de cliques importantes.
- Digitar em campos com variacao de velocidade.
- Alternar buscas e pausas para evitar comportamento repetitivo.
- Encerrar sessao se surgir CAPTCHA, bloqueio, desafio de seguranca ou comportamento inesperado.
