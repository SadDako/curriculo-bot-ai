# Pesos do Scoring Engine

O score final vai de 0 a 100. O objetivo nao e encontrar vaga perfeita, mas decidir com consistencia onde candidato deve investir energia.

## Pesos principais

| Criterio | Peso maximo | Como pontuar |
| --- | ---: | --- |
| Stack compativel | 30 | Python, C#, JavaScript, APIs, SQL, Git, Linux, Playwright, automacao |
| Area alvo | 18 | Backend, IA aplicada, automacao, fullstack, integracoes |
| Senioridade | 16 | Estagio, trainee, junior e pleno inicial flexivel |
| Modalidade/localizacao | 10 | Remoto, hibrido flexivel, Brasil/LATAM |
| ATS match | 12 | Repeticao honesta de termos da vaga no curriculo |
| Qualidade da empresa/vaga | 8 | Descricao clara, produto real, processo objetivo |
| Salario/beneficios | 6 | Faixa informada, bolsa/salario coerente, transparencia |

## Penalidades

| Risco | Penalidade |
| --- | ---: |
| Blacklist ou custo para participar | -45 |
| Senioridade claramente acima do perfil | -25 |
| 4+ anos obrigatorios | -20 |
| Descricao confusa ou suspeita | -12 |
| Presencial inviavel | -15 |
| Stack sem ponte com objetivos | -18 |
| Promessa exagerada ou comissao pura | -25 |

## Faixas de decisao

- 85 a 100: aplicar com prioridade maxima.
- 70 a 84: aplicar no modo BALANCED.
- 58 a 69: aplicar apenas em AGGRESSIVE ou salvar para revisao.
- 45 a 57: salvar se a empresa for boa.
- 0 a 44: rejeitar.
