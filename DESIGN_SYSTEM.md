# Design System

## Direcao

AI Recruiting Cockpit com visual inspirado em Linear, Raycast, Vercel, Arc Browser e Notion AI:

- dark mode nativo;
- glow sutil;
- bordas suaves;
- espacamento generoso;
- hierarquia forte;
- cards em vez de tabela na home;
- foco operacional.

## Tokens principais

- Background: `#070a0f` / `#0B0F14`
- Surface: `#11161D`
- Card: `#151B23`
- Border: `#232A35`
- Primary: `#58A6FF`
- Success: `#3FB950`
- Warning: `#D29922`
- Danger: `#F85149`
- Text: `#E6EDF3`
- Muted: `#8B949E`

## Layout

- Sidebar fixa em desktop.
- Main content com respiro de 28px.
- Hero operacional na home.
- Kanban com 4 colunas: APPLY, REVIEW, SAVE, REJECT.
- Detalhe da vaga em duas colunas.
- Focus Mode centralizado e limpo.

## Componentes visuais

- `hero`
- `hero-metrics`
- `kanban-board`
- `kanban-column`
- `job-card`
- `score-badge`
- `mini-badge`
- `action-bar`
- `focus-session`
- `artifact-card`
- `timeline-card`

## Interacoes

- Hover com deslocamento leve.
- Transicoes curtas de cor, borda e transform.
- Skeleton loaders locais.
- Command palette simples com `Ctrl K`.
- Atalhos:
  - `F`: Focus Mode
  - `/`: filtro de stack
  - `R`: remoto
  - `A`: apply only quando filtro estiver disponivel

## Principios de UX

- Homepage mostra apenas decisao operacional.
- Dados tecnicos profundos ficam na pagina individual.
- Quick actions sempre perto do card ou sticky na pagina.
- Focus Mode reduz overload mental.
