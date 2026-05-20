# Behavior Patterns

## Objetivo

Definir padroes de automacao seguros e humanos para reduzir repeticao mecanica. Este arquivo nao autoriza burlar CAPTCHA, fraudar identidade ou ignorar limites de plataforma.

## Sessao normal

- Abrir navegador persistente.
- Esperar carregamento inicial.
- Fazer uma busca.
- Ler resultados com scroll gradual.
- Abrir poucas vagas por vez.
- Salvar descricao.
- Pausar.
- Repetir com variacao limitada.

## Delays

- Clique simples: 800ms a 2400ms apos movimento.
- Campo de texto: digitar com 35ms a 140ms por caractere.
- Leitura de vaga: 8s a 35s.
- Pausa longa: 45s a 180s a cada bloco de vagas.

## Movimento

- Mover mouse antes de clique.
- Evitar trajetorias perfeitamente retas quando possivel.
- Nao clicar imediatamente apos carregamento.
- Alternar scrolls pequenos e medios.

## Condicoes de parada

- CAPTCHA.
- Challenge de login.
- Bloqueio temporario.
- Mudanca inesperada de layout.
- Muitas falhas de seletor.
- Sensacao de comportamento repetitivo demais para um usuario humano.
