# Triviadle — Ticket Board

> **This is the working board — edit status *in place*.** Change a row's **Status**
> as work moves; no separate activity log. Rationale/decisions go (append-only) in
> [DECISIONS.md](DECISIONS.md); the overview is in [../README.md](../README.md).
>
> - **ID scheme:** `FE-###` frontend · `BE-###` backend/API · `PIPE-###`
>   data/scraping/LLM pipeline · `OPS-###` infra/devops. New tickets take the next
>   free ID in their track.
> - **Status:** `TODO` · `IN PROGRESS` · `BLOCKED` · `REVIEW` · `DONE`.
> - **Priority:** `P0` (MVP-critical) · `P1` · `P2` · `P3`.
> - **Phase:** `0`–`4` are time-ordered. Phase **`MIG`** = the **AWS-migration
>   track** — demand-triggered, only started once traffic/reliability justify
>   leaving the free tier. Free-tier hosting (Cloudflare Pages + Render + Neon)
>   carries Phases 0–4.
> - Once the repo is live, consider migrating this board to **GitHub Issues +
>   Projects** and leaving a pointer here.

---

## 🎨 Frontend (`FE-###`)

| ID | Phase | Pri | Status | Title | Notes / acceptance |
|----|:-----:|:---:|:------:|-------|--------------------|
| FE-001 | 0 | P0 | DONE | Scaffold Vite + React + TS app | Router, base layout, env config, lint/format, Vitest. |
| FE-002 | 0 | P0 | DONE | Design system + theme | Tokens, light/dark, accessible tile colors (🟩/🟨/⬜ must pass contrast + not rely on color alone). **WCAG AA contrast fixed** on tile + keyboard feedback colors (2026-09-02). |
| FE-003 | 0 | P0 | DONE | Game board — guess 1 (free-form) | Any-length text input, submit, show question + blank line, no color. |
| FE-004 | 0 | P0 | DONE | Game board — letter grid (guesses 2–5) | Length-locked input; **spaces/punctuation/leading articles pre-filled & non-editable**; per-letter tile coloring; on-screen + physical keyboard states. |
| FE-005 | 0 | P0 | DONE | Progressive clue panel | Reveal clue #1/#2/#3 on guesses 3/4/5; persists. |
| FE-006 | 0 | P0 | DONE | Game state + local persistence | Server-authoritative state persisted per identity (guest token in localStorage) + DailyState cached by UTC date; resumes mid-game and locks a finished daily (replay blocked). |
| FE-007 | 0 | P0 | DONE | Win/lose + share card | Emoji-grid share (no spoilers), copy-to-clipboard, reveal answer on loss. **Fixed** shared-score bug that under-reported wins solved on guesses 2–5 (2026-09-02). |
| FE-008 | 0 | P0 | DONE | Auth screens (local) | Wired to local JWT endpoints: guest (lazy), signup (guest upgraded in place), login (guest history merged), logout; loading + error states. |
| FE-021 | 0 | P2 | DONE | Donate ("buy me a coffee") link | Footer button + optional small modal; opens external donation page (Ko-fi / BMC / GH Sponsors) in a new tab (`rel="noopener"`); URL from config/env; accessible label + coffee icon. **No in-app payment handling.** |
| FE-009 | 0 | P1 | DONE | Stats modal | Wired to `GET /api/stats` (auth-only); streak, max streak, win %, guess-distribution histogram (loss bar reconstructed = played − wins), played count; loading + error states. |
| FE-010 | 0 | P1 | DONE | Countdown to next puzzle | To 00:00 UTC; label timezone clearly. |
| FE-011 | 1 | P1 | DONE | Wire to production API base URL | Typed API client (mirrors openapi.json) with env-driven `VITE_API_BASE_URL`; same-origin `/api/*` in prod, Vite dev proxy → :8000. Grading is server-authoritative — no answer leak until terminal. |
| FE-013 | 2 | P1 | DONE | Extra/practice mode UI | Wired to `POST/GET /api/practice[/{session_id}[/guess]]`; real categories from `/api/categories`; reuses the shared GameBoard; separate result, never touches the daily streak. Guest-friendly. |
| FE-014 | 2 | P1 | DONE | Settings: category opt-in + allow-repeats toggle | Wired to `GET/PATCH /api/me` + `GET /api/categories`; display name, allow-repeats, and category opt-in persist to the profile (verified across reload); log out; guests prompted to sign in. |
| FE-015 | 2 | P2 | TODO | Play history browser | Past dailies, results, replays (practice only). |
| FE-016 | 3 | P2 | DONE | Topic request + voting UI | Wired to `GET/POST /api/topics` + `POST/DELETE /api/topics/{id}/vote`; free-form request (fuzzy-match=vote, new choice otherwise), upvote toggle, status chips, empty/loading/error states; account-only actions (guests see a sign-in prompt). |
| FE-017 | 3 | P2 | TODO | Moderation/QA review UI (admin) | Approve/reject generated questions; flag content. |
| FE-018 | 4 | P2 | IN PROGRESS | Accessibility & i18n pass | **Screen-reader tile labels landed** (graded tiles announced) + **WCAG-AA** tile/keyboard contrast (2026-09-02). Remaining: full keyboard nav, reduced-motion, i18n string extraction. |
| FE-019 | 4 | P3 | TODO | PWA / offline shell + install | Cache app shell; offline state. |
| FE-020 | 4 | P3 | TODO | Leaderboards view | Daily/weekly, opt-in display name. |
| FE-012 | MIG | P1 | TODO | Swap auth to Cognito | AWS-migration only. Replace local JWT flow; token refresh; keep guest play. |

> **Implemented from the Claude Design import** (`Triviadle UI design`, imported
> via DesignSync 2026-08-21) as a React + Vite SPA under `apps/frontend`. The
> daily game is playable end-to-end client-side against the seed puzzle; other
> screens are built and themed but not yet wired to a backend. `REVIEW` = UI done,
> awaiting backend integration. Run: `cd apps/frontend && npm install && npm run dev`.

## ⚙️ Backend (`BE-###`)

| ID | Phase | Pri | Status | Title | Notes / acceptance |
|----|:-----:|:---:|:------:|-------|--------------------|
| BE-001 | 0 | P0 | REVIEW | Scaffold FastAPI service | Config, health check, structured logging, pytest, OpenAPI on. |
| BE-002 | 0 | P0 | REVIEW | Postgres schema + migrations | `users`, `questions`, `daily_puzzles`, `plays/guesses`, `stats`, `categories`. Alembic. |
| BE-003 | 0 | P0 | REVIEW | Seed loader | Import **Open Trivia DB** (CC BY-SA 4.0, attribution in footer) + curated set; tag categories. Auto-generated OTDB clues now form a real **easy→hard ladder** — new signal each rung, never leaks the answer before the final clue (2026-09-02). |
| BE-004 | 0 | P0 | REVIEW | Daily puzzle selector | Deterministic pick per UTC date; one `daily_puzzles` row; never repeats a used question. |
| BE-005 | 0 | P0 | REVIEW | Answer normalization + match engine | **Case-insensitive**; punctuation + leading articles pre-filled (never judged); spaces pre-filled; derive core-letter char-count. Unit-tested. |
| BE-006 | 0 | P0 | REVIEW | Guess evaluation endpoint | Server-authoritative per-letter 🟩/🟨/⬜; **guess 1 = fuzzy/synonym match**; never leaks answer; enforce per-guess input rules. |
| BE-007 | 0 | P0 | REVIEW | Game session/state API | Start/resume today's game, submit guess, return clues at g3–5, 5-guess cap, idempotent per user/day. |
| BE-008 | 0 | P0 | REVIEW | Local auth (email/pw + JWT) | argon2/bcrypt hashing, signup/login/refresh, guest→account merge. |
| BE-009 | 0 | P0 | REVIEW | Stats & streak service | Update on completion; streak resets on missed UTC day; guess distribution. |
| BE-010 | 0 | P1 | REVIEW | Anti-cheat basics | Answer never sent to client; rate-limit guesses; server-side length validation. |
| BE-012 | 1 | P1 | TODO | 12-factor config + portability | Env-only config (works on Render now, ECS later); DB via connection-string secret; storage via S3-compatible client (R2 now → S3 later); CORS for the SPA origin. **CORS hardened**: credentialed CORS disabled so a wildcard origin can never combine with `allow-credentials` (2026-09-02). |
| BE-013 | 2 | P1 | REVIEW | Extra/practice game endpoints | Non-daily sessions; **separate stats**, never affect daily streak. |
| BE-014 | 2 | P1 | TODO | Category opt-in + allow-repeats logic | Filter pool by user prefs; respect repeats flag in selection. |
| BE-015 | 2 | P2 | REVIEW | Profile & preferences API | Read/write settings; display-name for leaderboards. |
| BE-016 | 3 | P2 | REVIEW | Topic request + voting API | Free-form request → **fuzzy-match to poll (vote) → else new choice**; poll capped at **5 global choices**; 1 vote/user/option; status transitions; admin actions. |
| BE-017 | 3 | P2 | TODO | Moderation/QA gate API | Queue generated questions for review; approve→publish; audit trail. |
| BE-021 | 3 | P1 | TODO | Admin roles + topic approval | Admin flag on users; allow/deny topic requests; **admin approval required before a topic enters the scrape pipeline**; audit log. Gates PIPE-002. |
| BE-018 | 4 | P2 | TODO | Leaderboard queries | Materialized/aggregated; opt-in only; cache. |
| BE-019 | 4 | P3 | TODO | Caching + rate limiting layer | Upstash Redis (free) now / ElastiCache later for daily puzzle + guess limits. |
| BE-020 | 4 | P3 | TODO | Metrics/tracing | OpenTelemetry, request metrics, DB slow-query logging. |
| BE-011 | MIG | P1 | TODO | Cognito integration | AWS-migration only. Verify Cognito JWTs; map to `users`; link existing local accounts. |

## 🔎 Data / scraping pipeline (`PIPE-###`, Phase 3)

| ID | Phase | Pri | Status | Title | Notes / acceptance |
|----|:-----:|:---:|:------:|-------|--------------------|
| PIPE-001 | 3 | P1 | TODO | Source allowlist + compliance policy | Only ToS/robots-friendly sources; robots.txt + rate-limit + attribution respected. **Legal sign-off required before shipping.** |
| PIPE-002 | 3 | P1 | TODO | Scraper agent | Fetch topic pages for **admin-approved** requests; polite crawling; raw-content store (R2 now → S3 later). |
| PIPE-003 | 3 | P1 | TODO | Cleaning/normalization pipeline | Strip boilerplate, de-dup, language filter, produce clean chunks. |
| PIPE-004 | 3 | P1 | TODO | LLM question+clue generator | Claude generates Q + answer + 3 progressive clues; structured/validated output. |
| PIPE-005 | 3 | P0 | TODO | Content safety + QA scoring | Auto-filter unsafe/low-quality; factuality/answerability checks before QA queue. |
| PIPE-006 | 3 | P2 | TODO | Orchestration | Free: **GitHub Actions cron** → scraper → clean → generate → QA gate. AWS later: EventBridge + SQS + Fargate. Retries, DLQ. |
| PIPE-007 | 3 | P2 | TODO | Dedup vs existing catalog | Prevent near-duplicate questions/answers entering the pool. |
| PIPE-008 | 4 | P3 | TODO | Cost/usage guardrails | Cap Claude spend/day; budget alarms; per-request token limits. |

## 🚀 DevOps (`OPS-###`)

### Free-tier hosting (Phases 0–4)

| ID | Phase | Pri | Status | Title | Notes / acceptance |
|----|:-----:|:---:|:------:|-------|--------------------|
| OPS-001 | 0 | P0 | REVIEW | Repo + monorepo tooling | **npm** workspaces (aligned to the FE lockfile), uv, root Makefile, pre-commit hooks, EditorConfig. |
| OPS-002 | 0 | P0 | REVIEW | docker-compose local stack | Postgres + backend + **Vite dev** (proxies /api → api); seed on up; one-command boot. Verified: SPA on :5173 plays against the API. |
| OPS-003 | 0 | P0 | REVIEW | Dockerfiles (multi-arch) | Multi-stage, non-root; **amd64 + arm64** verified via buildx (2-platform manifest). Backend image done; pipeline image when services/pipeline exists. |
| OPS-004 | 0 | P1 | REVIEW | CI: test + lint | Actions on PR: backend ruff+pytest (hard), format/mypy (advisory), multi-arch build, portability; **frontend typecheck + build**. |
| OPS-024 | 0 | P0 | REVIEW | Portability guardrails | Enforced in CI + pre-commit (`scripts/check-portability.sh`): 12-factor, single Dockerfile per service, **plain-Postgres only**, **S3-compatible storage** (`app/storage.py`, R2 → S3 by config). |
| OPS-020 | 1 | P0 | REVIEW | Frontend deploy — Cloudflare Workers (Git-connected) | Assets-only Worker (`apps/frontend/wrangler.jsonc`, SPA `not_found_handling`) deployed via **Workers Builds** connected to GitHub — builds on push, no CI token. Build var `VITE_API_BASE_URL`. Supersedes legacy Pages `wrangler pages deploy`. See docs/deploy-free-tier.md §3a. |
| OPS-021 | 1 | P0 | REVIEW | Backend deploy — Render (free) | `render.yaml` Blueprint: Docker web service, /health, singapore, free plan, autoDeploy off. Cold-start documented + mitigated. Needs Render service + DATABASE_URL/CORS. |
| OPS-022 | 1 | P0 | REVIEW | Managed Postgres — Neon (free) | Migrations in CD (`alembic upgrade head`) + nightly `pg_dump` backup Action (14-day artifact, restore runbook). Needs Neon DB + DATABASE_URL secret. |
| OPS-023 | 1 | P1 | REVIEW | Free CD | `deploy.yml` on merge to main: guard → migrate (Neon) → Render deploy hook (API only). SPA CD moved to Cloudflare Workers Builds (OPS-020), so no Cloudflare secrets in Actions. Skips until wired. |
| OPS-015 | 2 | P2 | TODO | Observability (free) | Render + Neon dashboards, structured logs, uptime check (e.g. free pinger); basic error alerting. CloudWatch comes with migration. |
| OPS-016 | 3 | P2 | TODO | Pipeline infra (free) | GitHub Actions cron schedule; R2 raw bucket; job retries. AWS equivalent lives in OPS-M06. |
| OPS-017 | 3 | P2 | TODO | Budget alarms + usage caps | Cap Claude API spend; alert on free-tier usage limits (Render hours, Neon compute, Pages builds). |
| OPS-018 | 4 | P2 | TODO | Backups/DR | Neon backups + scheduled `pg_dump` to R2; documented restore runbook. |

### AWS migration track (`MIG` — demand-triggered)

| ID | Phase | Pri | Status | Title | Notes / acceptance |
|----|:-----:|:---:|:------:|-------|--------------------|
| OPS-005 | MIG | P0 | TODO | Terraform baseline | State backend (S3 + DynamoDB lock); VPC with **public subnets + IGW (no NAT GW, no interface endpoints for MVP)**; security groups lock down tasks. |
| OPS-006 | MIG | P0 | TODO | ECR + image push in CI | Build arm64 **natively on Graviton runners**; push on merge; tag by SHA. |
| OPS-007 | MIG | P0 | TODO | ECS Fargate service (backend) | arm64, min task count, Fargate Spot where safe, health checks, autoscaling stub. Reuse Render image. |
| OPS-008 | MIG | P0 | TODO | ALB + HTTPS | ACM cert, listener rules, target group to backend. |
| OPS-009 | MIG | P0 | TODO | RDS Postgres + data migration | `db.t4g.micro`, single-AZ, gp3, backups, secret; **`pg_dump` Neon → RDS** cutover. |
| OPS-010 | MIG | P0 | TODO | S3 + CloudFront frontend | Move SPA off Pages: private S3 + OAC, index.html fallback, cache policy, `/api/*` → ALB origin. |
| OPS-011 | MIG | P1 | TODO | Route 53 + domain | Hosted zone, records, TLS (Pages/free DNS handles this pre-migration). |
| OPS-012 | MIG | P1 | TODO | CD: Terraform pipeline | terraform plan on PR, apply on main (gated); ECS rolling deploy; DB migrate step. |
| OPS-013 | MIG | P1 | TODO | Secrets management | SSM Parameter Store for config; Secrets Manager only for DB creds. |
| OPS-014 | MIG | P1 | TODO | Cognito user pool (Terraform) | Pool, app client, domain; supports FE-012/BE-011. |
| OPS-M06 | MIG | P2 | TODO | Pipeline infra (AWS) | EventBridge schedule, SQS + DLQ, Fargate task defs for scraper/worker, S3 raw bucket. AWS version of OPS-016. |
| OPS-019 | MIG | P3 | TODO | Autoscaling + multi-AZ (scale phase) | RDS multi-AZ / Aurora Serverless v2, ECS target-tracking, CloudFront tuning. |
