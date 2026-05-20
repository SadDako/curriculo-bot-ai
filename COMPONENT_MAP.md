# Component Map

## Application

- `dashboard.py`
  - Entry point: `python dashboard.py`
- `dashboard/app.py`
  - FastAPI app factory and static mount.
- `dashboard/routes/main.py`
  - HTTP routes for dashboard, kanban, focus, analytics, artifacts and actions.
- `dashboard/services/data.py`
  - File-based data layer and compatibility fallbacks.
- `dashboard/services/paths.py`
  - Workspace paths.

## Templates

- `templates/base.html`
  - Global shell, sidebar include, command palette and keyboard shortcuts.
- `templates/dashboard.html`
  - Premium homepage with hero, filters and kanban.
- `templates/job_detail.html`
  - Technical individual job page.
- `templates/focus.html`
  - Focus Mode page.
- `templates/analytics.html`
  - Analytics overview.
- `templates/queue.html`
  - Shared queue view for Queue, Apply and Saved pages.
- `templates/companies.html`
  - Company intelligence page.
- `templates/timeline.html`
  - Operational timeline.
- `templates/settings.html`
  - Local settings and shortcuts.

## Components

- `components/sidebar_navigation.html`
  - SidebarNavigation.
- `components/metrics_hero.html`
  - MetricsHero.
- `components/kanban_board.html`
  - Kanban board wrapper.
- `components/kanban_column.html`
  - KanbanColumn.
- `components/job_card.html`
  - JobCard.
- `components/score_badge.html`
  - ScoreBadge.
- `components/priority_badge.html`
  - PriorityBadge.
- `components/action_bar.html`
  - ActionBar for cards.
- `components/focus_session.html`
  - FocusSession.
- `components/focus_empty.html`
  - Empty state for Focus Mode.
- `components/filters.html`
  - Compact collapsible filters.
- `components/job_table.html`
  - Legacy operational table preserved for `/jobs`.
- `components/job_row.html`
  - Legacy table row and HTMX row update.
- `components/bars.html`
  - Simple SSR bar charts.
- `components/metrics.html`
  - Legacy metrics cards preserved.

## Static

- `static/tailwind.css`
  - Local CSS design system and responsive layout.
- `static/htmx.min.js`
  - Lightweight local HTMX-compatible helper used by existing interactions.
