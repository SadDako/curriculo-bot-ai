# Stealth Apply Flow

## Objetivo

Preparar candidaturas em plataformas web com comportamento humano, baixa repeticao e revisao humana obrigatoria.

## Regras centrais

- Nao enviar candidatura final automaticamente.
- Nao aceitar termos automaticamente.
- Nao burlar CAPTCHA ou challenge.
- Nao alterar identidade, localizacao ou credenciais.
- Interromper em qualquer sinal de bloqueio.

## Passos

1. Usar modo `STEALTH` em `SYSTEM/MODES/STEALTH.md`.
2. Abrir sessao persistente:

```bash
python run.py linkedin-login
```

3. Buscar vagas com limite baixo:

```bash
python run.py linkedin-search --keywords "backend junior python remoto" --location "Brazil" --limit 5
```

4. Ler vagas com pausas e scroll humano.
5. Salvar descricoes, screenshots e metadados.
6. Preparar respostas em `GENERATED/answers`.
7. Parar antes de qualquer envio final.

## Parametros recomendados

- 20 a 45 minutos por sessao.
- Pausa longa a cada 4 vagas.
- 3 a 8 candidaturas preparadas por dia.
- Revisao manual no final.
