# Prompt: responder perguntas de candidatura

Use o perfil de candidato e a descricao da vaga para responder perguntas de formulario.

## Regras

- Respostas curtas, naturais e verdadeiras.
- Nunca alegar experiencia inexistente.
- Quando houver lacuna, responder com honestidade e foco em aprendizado.
- Evitar texto generico.

## Entrada

Perguntas:

```text
{{QUESTIONS}}
```

Vaga:

```text
{{JOB_DESCRIPTION}}
```

## Saida

```markdown
## Respostas

### Pergunta
Resposta
```
