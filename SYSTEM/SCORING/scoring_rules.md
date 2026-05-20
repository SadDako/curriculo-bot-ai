# Scoring Rules

## Objetivo

Padronizar a decisao do JobAgent para que candidato invista tempo nas vagas com maior chance real.

## Pontuacao

O score vai de 0 a 100 e deve considerar:

- compatibilidade tecnica;
- area alvo;
- senioridade;
- modalidade;
- ATS match;
- qualidade da vaga;
- salario/transparencia;
- estimativa salarial heuristica;
- riscos operacionais da vaga;
- penalidades.

## Regras obrigatorias

1. Perfil real de candidato vem antes de qualquer palavra-chave.
2. Vaga junior com stack parcial boa pode valer mais que vaga senior com stack perfeita.
3. Requisitos irreais reduzem score mesmo quando a area parece boa.
4. Remoto e hibrido flexivel aumentam prioridade.
5. Salario claro aumenta confianca, mas ausencia de salario nao elimina sozinha.
6. Empresas na blacklist devem ser rejeitadas.
7. Empresa com memoria positiva pode receber bonus moderado.
8. Estimativa salarial deve ser local e heuristica, sem API paga.
9. Vaga desativada, comissao pura, empresa suspeita e requisitos irreais devem aparecer claramente no Risk Analysis.

## Penalidades fortes

- Curso pago ou taxa: rejeitar.
- Comissao pura: rejeitar.
- Senioridade senior: reduzir muito.
- 5+ anos obrigatorios: reduzir muito.
- Dados sensiveis antes de processo formal: rejeitar.
- CAPTCHA/challenge: parar automacao.

## Saida obrigatoria

Toda analise deve produzir:

- score;
- decision;
- fit_summary;
- matched_skills;
- missing_skills;
- risks;
- ats_keywords;
- score_breakdown;
- resume_strategy;
- cover_letter_angle.
- salary_estimation;
- ai_summary;
- stack_detection;
- risk_analysis;
- match_reasoning.
