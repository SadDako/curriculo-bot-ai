# Command: stealth_mode

## Objetivo

Executar automacao web com ritmo humano e seguranca operacional.

## Modo

Ler `SYSTEM/MODES/STEALTH.md` antes de agir.

## Execucao recomendada

```bash
python run.py linkedin-login
python run.py linkedin-search --keywords "python backend junior remoto" --location "Brazil" --limit 5
```

## Limites

- Parar em CAPTCHA ou challenge.
- Nao enviar aplicacoes.
- Nao aceitar termos.
- Nao abrir volume alto.
- Registrar qualquer incidente em `LOGS/automation_events.md`.
