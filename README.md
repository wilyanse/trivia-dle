# Triviadle — Project Tracker & Scope

> **A daily trivia × Wordle game.** One question a day, five guesses, progressive
> letter-feedback and clues. Plus accounts, streaks/stats, opt-in extra practice
> modes, and a community-driven, scraped-and-LLM-generated trivia pipeline.

---

## 📌 How to use this document (READ FIRST)

**This file is APPEND-ONLY.** It is the single source of truth for scope,
decisions, tickets, and cost. The rules:

- **Never rewrite or delete existing sections.** History stays.
- Updates are made by **appending** to the running logs:
  - `## 🗒️ Decision Log` — new decisions get a new dated entry.
  - `## 💸 Cost Changelog` — every cost-affecting change gets a dated line.
  - `## 📓 Ticket Activity Log` — status changes (`TODO → IN PROGRESS → DONE`,
    blocks, re-scopes) get a new dated line. The tables below show the
    *original* scope; the activity log is the live status.
- New tickets get the **next free ID** in their track (`FE-`, `BE-`, `OPS-`,
  `PIPE-`) and are appended to the relevant backlog table.
- Ticket ID scheme: `FE-###` frontend · `BE-###` backend/API · `PIPE-###`
  data/scraping/LLM pipeline · `OPS-###` infra/devops.
- Status vocabulary: `TODO` · `IN PROGRESS` · `BLOCKED` · `REVIEW` · `DONE`.
- Priority: `P0` (MVP-critical) · `P1` · `P2` · `P3`.

_Initialized: 2026-08-21._

---

## 🎯 The core game (the main feature)

A single daily question, shared by everyone (rolls over at **00:00 UTC**). Five
guesses. Feedback ramps up each guess:

| Guess | Input rule | What you get |
|------:|------------|--------------|
| **1** | Free-form. Any number of words / characters. | The question + a blank line. **No color feedback yet.** |
| **2** | Locked to the answer's exact character count. Word count revealed. | Per-**letter** 🟩/🟨/⬜ feedback (Wordle-style) across the full phrase. |
| **3** | Locked to exact character count. | Letter grid continues **+ clue #1**. |
| **4** | Locked to exact character count. | Letter grid continues **+ clue #2**. |
| **5** | Locked to exact character count. | Letter grid continues **+ clue #3** (final). |

- 🟩 green = right letter, right position · 🟨 yellow = right letter, wrong
  position · ⬜ gray = not in the answer.
- Win = exact match (after normalization). Lose = 5 wrong guesses; answer is
  revealed.
- Shareable emoji-grid result (Wordle-style, no spoilers).

**Open mechanic questions** (tracked as `BE-` tickets / assumptions below):
do spaces occupy fixed, pre-filled positions in the grid? How are punctuation,
casing, accents, and articles ("the", "a") handled in the character lock and in
match/normalization? Are near-miss synonyms on guess 1 accepted or rejected?

---

## 🧱 Locked decisions (see Decision Log for rationale/dates)

| Area | Decision |
|------|----------|
| **Frontend** | React + **Vite** SPA. Served **static from S3 + CloudFront** (not an ECS container — cheaper, simpler for an SPA). |
| **Backend** | **Python** API (FastAPI). Handles game, auth, stats, and orchestrates the pipeline. |
| **Datastore** | **PostgreSQL** (RDS `db.t4g.micro` for MVP → Aurora Serverless v2 as we scale). |
| **Daily rollover** | **Global 00:00 UTC.** Everyone gets the same puzzle. Streak = played each UTC day. |
| **Auth** | **Local email/password + JWT first**, migrate to **Cognito** in the cloud phase. |
| **Content (day 1)** | **Phased:** seed from an external trivia dataset + hand-curated set → scraping/LLM pipeline later. |
| **Topic requests** | **Vote-gated:** public requests need N upvotes before the pipeline runs. Allowlisted sources + QA gate underneath. |
| **IaC** | **Terraform.** |
| **Compute** | **ECS on Fargate, arm64 / Graviton.** Docker images built `linux/arm64`. |
| **Cost posture** | **Cheapest viable MVP** (<1k DAU): scale-to-low, avoid NAT GW, use free tiers, Fargate Spot where safe. |
| **Repo** | **Monorepo:** `apps/frontend`, `apps/backend`, `services/pipeline`, `infra/`. |
| **LLM provider** | **Claude (Anthropic)** for question/clue generation and moderation assist (default; revisit at pipeline phase). |

> ⚠️ **Deviation flagged:** the original brief said "frontend and backend into
> ECS tasks." Because we chose a Vite SPA, the frontend is best served static
> (S3 + CloudFront). If FE-on-ECS is still wanted, `OPS` can add an `nginx`
> arm64 image + Fargate service instead — noted as an alternative, not the plan.

---

## 🏗️ Architecture (target cloud shape)

```
                 ┌──────────────┐
   Browser ──▶   │  CloudFront   │  ── static SPA ──▶  S3 (React/Vite build)
                 │   (CDN + TLS) │
                 └──────┬────────┘
                        │  /api/*  (cache-bypass)
                        ▼
                 ┌──────────────┐        ┌───────────────────┐
                 │     ALB       │ ─────▶ │  ECS Fargate       │
                 │  (HTTPS)      │        │  backend (arm64)   │
                 └──────────────┘        │  FastAPI           │
                                         └─────┬───────┬──────┘
                                               │       │
                              ┌────────────────┘       └──────────────┐
                              ▼                                        ▼
                     ┌─────────────────┐                     ┌──────────────────┐
                     │  RDS Postgres    │                     │  Cognito (later)  │
                     │  (t4g.micro)     │                     │  user pool        │
                     └─────────────────┘                     └──────────────────┘

   Pipeline (Phase 3):  EventBridge/cron ──▶ Fargate scraper task ──▶ SQS ──▶
                        Fargate worker (clean + LLM generate) ──▶ QA gate ──▶ Postgres
```

Local dev mirrors this with **docker-compose** (Postgres + backend +
Vite dev server), no AWS required.

---

## 📁 Monorepo layout (proposed)

```
trivia-dle/
├── README.md                 ← this tracker (append-only)
├── apps/
│   ├── frontend/             React + Vite SPA (TypeScript)
│   └── backend/              FastAPI service (Python)
├── services/
│   └── pipeline/             scraper agent + data cleaning + LLM generation (Python)
├── packages/
│   └── shared-types/         OpenAPI-generated TS client + shared contracts
├── infra/
│   └── terraform/            VPC, ECR, ECS, ALB, RDS, S3/CloudFront, Cognito, etc.
├── docker-compose.yml        local dev stack
├── Makefile / Taskfile       common commands (up, test, lint, migrate, deploy)
└── .github/workflows/        CI/CD (test, build/push images, terraform plan/apply)
```

Tooling: **pnpm workspaces** (TS side), **uv** (Python deps), orchestrated by a
root `Makefile`. Backend contract published as **OpenAPI** and codegen'd into
`packages/shared-types` so the SPA stays typed.

---

## 🗺️ Roadmap / phases

- **Phase 0 — Local MVP.** Monorepo scaffold, docker-compose, Postgres, FastAPI,
  Vite SPA, core daily game with **seeded** questions, local JWT auth, basic
  streak/stats. *Playable end-to-end on localhost.*
- **Phase 1 — Cloud (cheapest MVP).** Terraform, ECR, Fargate backend, S3+CF
  frontend, RDS, CI/CD, custom domain/TLS, **migrate auth → Cognito**.
- **Phase 2 — Accounts & extra modes.** Category opt-in, extra practice
  questions (same mechanic as daily), repeats toggle, richer stats/history.
- **Phase 3 — Content pipeline.** Vote-gated topic requests, scraping agent,
  cleaning pipeline, LLM question+clue generation, QA/moderation gate.
- **Phase 4 — Hardening & scale.** Observability, caching, rate limiting,
  autoscaling, cost optimization, leaderboards.

---

# ✅ Your task lists

Grouped as you asked: **Frontend**, **Backend**, **DevOps** — plus a **Pipeline**
track (Phase 3) that spans backend/ML. Tables are the original scope; live status
lives in the Ticket Activity Log.

## 🎨 Frontend developer (`FE-###`)

| ID | Phase | Pri | Title | Notes / acceptance |
|----|:-----:|:---:|-------|--------------------|
| FE-001 | 0 | P0 | Scaffold Vite + React + TS app | Router, base layout, env config, lint/format, Vitest set up. |
| FE-002 | 0 | P0 | Design system + theme | Tokens, light/dark, accessible colors (🟩/🟨/⬜ must pass contrast + not rely on color alone). |
| FE-003 | 0 | P0 | Game board — guess 1 (free-form) | Text input any length, submit, show question + blank line, no color. |
| FE-004 | 0 | P0 | Game board — letter grid (guesses 2–5) | Char-count-locked input, per-letter tile coloring, on-screen + physical keyboard states. |
| FE-005 | 0 | P0 | Progressive clue panel | Reveal clue #1/#2/#3 on guesses 3/4/5; persists on screen. |
| FE-006 | 0 | P0 | Game state + local persistence | Track guesses/results per day in localStorage; resume mid-game; block replay of finished daily. |
| FE-007 | 0 | P0 | Win/lose + share card | Emoji-grid share string (no spoilers), copy-to-clipboard, reveal answer on loss. |
| FE-008 | 0 | P0 | Auth screens (local) | Sign up / log in / log out against backend JWT; guest play allowed. |
| FE-009 | 0 | P1 | Stats modal | Streak, max streak, win %, guess-distribution histogram, played count. |
| FE-010 | 0 | P1 | Countdown to next puzzle | To 00:00 UTC; label timezone clearly. |
| FE-011 | 1 | P1 | Wire to CloudFront/API base URL | Env-driven API origin; handle `/api` routing behind CDN. |
| FE-012 | 1 | P1 | Swap auth to Cognito (Hosted UI or SDK) | Replace local JWT flow; token refresh; keep guest play. |
| FE-013 | 2 | P1 | Extra/practice mode UI | Unlocked only after daily is done; category picker; same board component reused. |
| FE-014 | 2 | P1 | Settings: category opt-in + allow-repeats toggle | Persist to backend profile. |
| FE-015 | 2 | P2 | Play history browser | Past dailies, results, replays (practice only). |
| FE-016 | 3 | P2 | Topic request + voting UI | Submit topic, browse requests, upvote; show pipeline status (queued/generating/live). |
| FE-017 | 3 | P2 | Moderation/QA review UI (admin) | Approve/reject generated questions; flag content. |
| FE-018 | 4 | P2 | Accessibility & i18n pass | Full keyboard, screen-reader labels for tiles, reduced-motion, string extraction. |
| FE-019 | 4 | P3 | PWA / offline shell + install | Cache app shell; offline "come back online" state. |
| FE-020 | 4 | P3 | Leaderboards view | Daily/weekly, opt-in display name. |

## ⚙️ Backend developer (`BE-###`)

| ID | Phase | Pri | Title | Notes / acceptance |
|----|:-----:|:---:|-------|--------------------|
| BE-001 | 0 | P0 | Scaffold FastAPI service | Config, health check, structured logging, pytest, OpenAPI on. |
| BE-002 | 0 | P0 | Postgres schema + migrations | `users`, `questions`, `daily_puzzles`, `plays/guesses`, `stats`, `categories`. Alembic. |
| BE-003 | 0 | P0 | Seed loader | Import external trivia dataset + hand-curated set into `questions`; tag categories. |
| BE-004 | 0 | P0 | Daily puzzle selector | Deterministic pick per UTC date; one row in `daily_puzzles`; never repeats a used question. |
| BE-005 | 0 | P0 | Answer normalization + match engine | Case/accent/punctuation folding, article handling, char-count derivation; **decide space handling**. Unit-tested. |
| BE-006 | 0 | P0 | Guess evaluation endpoint | Server-authoritative 🟩/🟨/⬜ per letter; never leaks answer; enforces per-guess input rules (free-form g1, locked g2–5). |
| BE-007 | 0 | P0 | Game session/state API | Start/resume today's game, submit guess, return clues at g3–5, enforce 5-guess cap, idempotent per user/day. |
| BE-008 | 0 | P0 | Local auth (email/pw + JWT) | Hashing (argon2/bcrypt), signup/login/refresh, guest→account merge path. |
| BE-009 | 0 | P0 | Stats & streak service | Update on completion; streak resets on missed UTC day; guess distribution. |
| BE-010 | 0 | P1 | Anti-cheat basics | Don't send answer to client; rate-limit guesses; validate char-count server-side. |
| BE-011 | 1 | P1 | Cognito integration | Verify Cognito JWTs; map to `users`; migrate/link existing local accounts. |
| BE-012 | 1 | P1 | Config for cloud | 12-factor env, secrets via SSM Parameter Store, DB via managed secret, CORS for CDN origin. |
| BE-013 | 2 | P1 | Extra/practice game endpoints | Non-daily sessions; **do not** affect daily streak; separate practice stats. |
| BE-014 | 2 | P1 | Category opt-in + allow-repeats logic | Filter question pool by user prefs; respect repeats flag in selection. |
| BE-015 | 2 | P2 | Profile & preferences API | Read/write settings; display-name for leaderboards. |
| BE-016 | 3 | P2 | Topic request + voting API | Create request, upvote (1/user), thresholds, status transitions, admin actions. |
| BE-017 | 3 | P2 | Moderation/QA gate API | Queue generated questions for review; approve→publish; audit trail. |
| BE-018 | 4 | P2 | Leaderboard queries | Materialized/aggregated; opt-in only; cache. |
| BE-019 | 4 | P3 | Caching + rate limiting layer | Redis (or in-memory→Redis) for daily puzzle, guess limits. Revisit datastore decision. |
| BE-020 | 4 | P3 | Metrics/tracing | OpenTelemetry, request metrics, DB slow-query logging. |

## 🔎 Data / scraping pipeline (`PIPE-###`, Phase 3)

| ID | Phase | Pri | Title | Notes / acceptance |
|----|:-----:|:---:|-------|--------------------|
| PIPE-001 | 3 | P1 | Source allowlist + compliance policy | Only ToS/robots-friendly sources; documented; robots.txt + rate-limit + attribution respected. **Legal review.** |
| PIPE-002 | 3 | P1 | Scraper agent | Fetch topic pages for approved requests; polite crawling; raw-content store (S3). |
| PIPE-003 | 3 | P1 | Cleaning/normalization pipeline | Strip boilerplate, de-dup, language filter, produce clean text chunks. |
| PIPE-004 | 3 | P1 | LLM question+clue generator | Claude generates Q + answer + 3 progressive clues per topic; structured/validated output. |
| PIPE-005 | 3 | P0 | Content safety + QA scoring | Auto-filter unsafe/low-quality; factuality/answerability checks before QA queue. |
| PIPE-006 | 3 | P2 | Orchestration | EventBridge/cron → scraper (Fargate) → SQS → worker → QA gate. Retries, DLQ. |
| PIPE-007 | 3 | P2 | Dedup vs existing catalog | Prevent near-duplicate questions/answers entering the pool. |
| PIPE-008 | 4 | P3 | Cost/usage guardrails | Cap LLM spend per day; budget alarms; per-request token limits. |

## 🚀 DevOps (`OPS-###`)

| ID | Phase | Pri | Title | Notes / acceptance |
|----|:-----:|:---:|-------|--------------------|
| OPS-001 | 0 | P0 | Repo + monorepo tooling | pnpm workspaces, uv, Makefile, pre-commit hooks, EditorConfig. |
| OPS-002 | 0 | P0 | docker-compose local stack | Postgres + backend + Vite dev; seed on up; one-command boot. |
| OPS-003 | 0 | P0 | Dockerfiles (arm64) | Multi-stage, `linux/arm64`, non-root, small base; backend + pipeline images. |
| OPS-004 | 0 | P1 | CI: test + lint | GitHub Actions on PR: python + TS tests, lint, type-check, build. |
| OPS-005 | 1 | P0 | Terraform baseline | State backend (S3 + DynamoDB lock), VPC (public subnets, **no NAT GW**), VPC endpoints for ECR/S3/logs. |
| OPS-006 | 1 | P0 | ECR + image push in CI | Build multi-arch (arm64), push on merge to main, tag by SHA. |
| OPS-007 | 1 | P0 | ECS Fargate service (backend) | arm64, min task count, Fargate Spot where safe, health checks, autoscaling stub. |
| OPS-008 | 1 | P0 | ALB + HTTPS | ACM cert, listener rules, target group to backend. |
| OPS-009 | 1 | P0 | RDS Postgres | `db.t4g.micro`, single-AZ (MVP), gp3, automated backups, secret in Secrets Manager/SSM. |
| OPS-010 | 1 | P0 | S3 + CloudFront frontend | Private S3 + OAC, SPA fallback to index.html, cache policy, `/api/*` → ALB origin. |
| OPS-011 | 1 | P1 | DNS + domain | Route 53 hosted zone, records, TLS. |
| OPS-012 | 1 | P1 | CD: deploy pipeline | terraform plan on PR, apply on main (gated); ECS rolling deploy; DB migrate step. |
| OPS-013 | 1 | P1 | Secrets management | SSM Parameter Store (free tier) for config, Secrets Manager only for DB creds. |
| OPS-014 | 1 | P1 | Cognito user pool (Terraform) | Pool, app client, domain; supports FE-012/BE-011. |
| OPS-015 | 2 | P2 | Observability baseline | CloudWatch dashboards, log retention limits (cost!), basic alarms (5xx, CPU, DB). |
| OPS-016 | 3 | P2 | Pipeline infra | EventBridge schedule, SQS + DLQ, Fargate task defs for scraper/worker, S3 raw bucket. |
| OPS-017 | 3 | P2 | Budget alarms + cost tags | AWS Budgets, cost allocation tags per service, LLM spend alarm. |
| OPS-018 | 4 | P2 | Backups/DR + IaM least-priv review | Snapshot policy, restore runbook, tighten roles. |
| OPS-019 | 4 | P3 | Autoscaling + multi-AZ (scale phase) | RDS multi-AZ / Aurora Serverless v2, ECS target-tracking, CloudFront tuning. |

---

## 💸 Estimated monthly cost

**Assumptions:** `us-east-1`, arm64/Graviton, **cheapest viable MVP**, <1k DAU,
single-AZ, no NAT Gateway (public subnets + VPC endpoints), free tiers applied
where perpetual. Figures are approximate and rounded; year-1 AWS free tier can
cut this materially (esp. RDS + CloudFront).

### Phase 1 — Cloud MVP (steady state)

| Service | Config | Est. $/mo |
|---------|--------|----------:|
| ECS Fargate (backend) | 1× 0.25 vCPU / 0.5 GB, arm64, always-on | ~$8 |
| Application Load Balancer | 1 ALB + low LCU | ~$18 |
| RDS PostgreSQL | `db.t4g.micro`, single-AZ, 20 GB gp3 | ~$14 |
| S3 + CloudFront | SPA + assets, low traffic (CF free tier) | ~$2 |
| ECR | few GB image storage | ~$1 |
| CloudWatch | logs/metrics, short retention | ~$4 |
| Route 53 | 1 hosted zone (+~$1/mo amortized domain) | ~$2 |
| SSM Parameter Store | standard params | $0 |
| Secrets Manager | 1 DB secret | ~$0.40 |
| Cognito | <50k MAU (free tier) | $0 |
| **Subtotal (Phase 1)** | | **≈ $49/mo** |

**Biggest fixed costs:** ALB (~$18) and RDS (~$14). **Levers to shave:** Fargate
Spot (−~60% on compute), RDS free tier (year 1, ~−$14), pause/scale-down non-prod,
consider API Gateway HTTP API instead of ALB if backend stays small.

### Phase 3 — add-on: content pipeline (variable)

| Item | Assumption | Est. $/mo |
|------|-----------|----------:|
| Scraper/worker Fargate | scheduled/short-lived tasks | ~$5–10 |
| SQS + EventBridge | low volume (free tier) | ~$0 |
| S3 raw content | few GB | ~$1 |
| LLM generation (Claude) | ~30–100 Q/day, capped | ~$5–25 |
| **Subtotal (Phase 3)** | | **≈ $11–36/mo** |

### Running total

| Milestone | Est. $/mo |
|-----------|----------:|
| Phase 0 (local only) | ~$0 (dev laptops) |
| Phase 1 (cloud MVP) | **≈ $49** |
| Phase 1 + Phase 3 pipeline | **≈ $60–85** |
| Year-1 with AWS free tier | **≈ $25–40** |

> Update this via the **Cost Changelog** whenever a service, size, or
> optimization changes.

---

## 🗒️ Decision Log

- **2026-08-21** — Feedback mechanic finalized: free-form guess 1; word/char
  count revealed at guess 2; input char-locked for guesses 2–5; letter-level
  Wordle feedback from guess 2; one extra clue on each of guesses 3/4/5.
- **2026-08-21** — Backend = Python (FastAPI); frontend = React + Vite SPA.
- **2026-08-21** — Frontend served static from S3 + CloudFront (not ECS),
  deviating from original "FE on ECS" brief for cost/simplicity; nginx-on-ECS
  kept as documented alternative.
- **2026-08-21** — IaC = Terraform. Compute = ECS Fargate arm64/Graviton.
- **2026-08-21** — Datastore = PostgreSQL (RDS `t4g.micro` MVP → Aurora
  Serverless v2 later). Redis deferred to Phase 4.
- **2026-08-21** — Daily rollover = global 00:00 UTC; streak = played each UTC day.
- **2026-08-21** — Auth = local email/pw + JWT first, migrate to Cognito in
  Phase 1.
- **2026-08-21** — Content = phased (external dataset + curated seed → scrape/LLM
  pipeline in Phase 3).
- **2026-08-21** — Topic requests = vote-gated, allowlisted sources, QA gate.
- **2026-08-21** — LLM provider = Claude (Anthropic) for generation/moderation
  (revisit at Phase 3).
- **2026-08-21** — Cost posture = cheapest viable MVP; avoid NAT Gateway.
- **2026-08-26** — _(Backend Phase 0, BE-001…010)_ **Answer normalization & grid:**
  the leading article (`the`/`a`/`an`), inter-word spaces, digits, and punctuation are
  **pre-filled tiles — never typed or judged**. The letter grid is built over the
  answer's **core letters** only; matching is case-insensitive and accent-folded
  (Unicode NFKD). Reference: `"The Great Barrier Reef"` → core `GREATBARRIERREEF`,
  lens `[5,7,4]`; per-word templates encode internal punctuation (`"AC/DC"` → `"__/__"`).
  _Resolves open questions #1 (spaces pre-filled) and #2 (folding/articles)._
- **2026-08-26** — **Guess-1 acceptance = fuzzy.** Guess 1 is free-form and wins on an
  exact normalized match (with or without the article), a curated alias
  (`accepted_answers`), or within a small Levenshtein distance (~1 edit per 6 chars).
  Guesses 2–5 are length-locked to the core-letter count (server strips non-letters and
  requires the letter count to equal the answer core). _Resolves open question #3._
- **2026-08-26** — **Grading contract** (server-authoritative, matches planned FE types):
  two-pass Wordle per letter, `LetterState = correct|present|absent`; word-level share
  cell per word, `WordCell = g|y|x` (g=all letters correct, y=any correct/present,
  x=none). Structure (word count / lens / templates / article) is revealed **only after
  guess 1**; the answer is **never** sent until terminal (won or 5th miss). Clues unlock
  when the player reaches guess 3/4/5 (clue _i_ at guess _i_+2) and persist.
- **2026-08-26** — **Seed content = Open Trivia DB (CC BY-SA 4.0) + hand-curated set.**
  Attribution + license preserved on every imported row. A bundled offline snapshot
  guarantees a seeded boot; optional live OTDB top-up via `OTDB_FETCH`.
  _Resolves open question #5._
- **2026-08-26** — **Local auth/identity:** a guest is a real `users` row
  (`is_guest=true`) addressed by a guest JWT. Signup with a guest token upgrades that row
  **in place** (history preserved); `POST /api/auth/merge` folds a guest's non-colliding
  plays into an existing account and recomputes stats. Passwords hashed with argon2.
- **2026-08-26** — **Portability guardrails:** plain-Postgres schema only
  (Neon-compatible) — generic SQLAlchemy column types, Python-side defaults, generic
  `JSON`, **no extensions**. One multi-arch Dockerfile (amd64 now / arm64 later). SQLite
  is used only to run tests without a daemon.
- **2026-08-26** — **Base images = AWS ECR Public official-image mirror.** The
  Dockerfile base (`PYTHON_IMAGE`) and the compose Postgres (`POSTGRES_IMAGE`) default to
  `public.ecr.aws/docker/library/*` instead of Docker Hub: it avoids Docker Hub pull-rate
  limits, aligns with the project's AWS/ECR/Graviton posture, and boots in networks where
  `docker.io` is blocked. Both are overridable via build-arg / env for anyone who prefers
  Docker Hub.
- **2026-08-26** — **Doc reconciliation:** the backend brief referenced
  `docs/DECISIONS.md`, `docs/TICKETS.md`, and `apps/frontend/src/game/logic.ts`, none of
  which exist yet in this branch. Per this README's append-only rule, backend decisions
  and ticket status are recorded **here** (the canonical tracker), and the backend now
  serves as the **reference implementation** of the mechanic for the frontend to mirror.
- **2026-08-27** — **Deploy free-tier first, AWS on demand.** Two buckets of infra
  work. The **free-tier bucket** ships now at **$0/mo** with no region lock-in:
  SPA → **Cloudflare Pages**, API → **Render** free web service, Postgres → **Neon**,
  CI/CD + nightly backup → **GitHub Actions**, object storage → **Cloudflare R2**. The
  **AWS bucket** (Terraform/ECS/ALB/RDS/Cognito — the `MIG`/OPS-005…019 rows) is
  **demand-triggered**, not built yet. The backend stays a portable container so the
  same image later runs on ECS Fargate arm64. Runbook: `docs/deploy-free-tier.md`.
- **2026-08-27** — **Monorepo tooling (OPS-001).** **npm workspaces** for the TS side
  (aligning to the frontend's committed `package-lock.json` rather than the originally
  proposed pnpm — one lockfile, and `.claude/launch.json` already drives `npm run dev`),
  **uv** for Python, a root **Makefile** as the command surface, **pre-commit** hooks
  (ruff + hygiene + portability), and **EditorConfig**.
- **2026-08-27** — **CI/CD on GitHub Actions (OPS-004/023).** PRs run ruff-lint and
  pytest as hard gates, with `ruff format`/mypy advisory and a multi-arch image build;
  merge to `main` runs Alembic migrations against Neon **then** triggers the Render
  deploy (so no image boots on an un-migrated schema). A nightly `pg_dump` job (OPS-022)
  retains a 14-day backup artifact. CD is secret-gated and skips cleanly until wired.
- **2026-08-27** — **Portability guardrails (OPS-024).** `scripts/check-portability.sh`
  (pre-commit + CI) enforces: plain-Postgres only (no extensions / no PG-only dialect
  types), one Dockerfile per service, 12-factor config (no committed secrets/DSNs), and
  all object storage through the S3-compatible seam (`app/storage.py`) so **R2 ↔ S3 is
  an endpoint swap**, never a code change. Details: `docs/portability.md`.
- **2026-08-27** — **Render free-tier cold starts, accepted + mitigated.** Free web
  services spin down after ~15 min idle (~30–60 s cold start). We accept it for a daily
  game (SPA shows a "waking up" state), and document levers: disable `SEED_ON_STARTUP`
  after first deploy, or an external keep-warm ping. The real fixes (paid tier / AWS)
  stay demand-triggered.
- **2026-08-27** — _(BE-013 Practice)_ **Practice = separate tables, not a `mode` flag.**
  New `practice_plays` / `practice_guesses` / `practice_stats` tables keep the daily
  invariants (unique play per user/day, streak join) untouched and make it structurally
  impossible for practice results to reach the daily streak. Practice reuses the daily
  `app/game/*` engine and reveal rules verbatim (grading parity). `PracticeState` mirrors
  `DailyState` minus the daily-only fields, plus an **opaque `session_id`** (a
  `secrets.token_urlsafe` token, so sessions are non-enumerable). Practice requires an
  identity (guest token fine) and is **not** gated on the daily being finished — the FE
  keeps that as a UI-only gate. Selection filters by category and, when
  `allow_repeats=false`, excludes already-played questions but **falls back to the full
  pool** rather than dead-ending. _Resolves open question #4._
- **2026-08-27** — _(BE-015 Prefs)_ **Profile & preferences API.** `users.allow_repeats`
  (bool) plus a `user_categories` opt-in join table (empty set = all categories).
  `GET/PATCH /api/me` are auth-only (401 for anon, like `/api/stats`); `PATCH` is a partial
  update and replaces the whole opt-in set when `categories` is sent (unknown names dropped
  silently so a stale FE list can't 500). `GET /api/categories` is **public** and returns
  every seeded category with its live active-question count.
- **2026-08-27** — _(BE-016 Topics)_ **Topic request + voting API.** A single **global**
  poll of at most **5** choices. `POST /api/topics` fuzzy-matches the request to an existing
  option (loose-normalized equality → containment → small Levenshtein) — a match casts the
  caller's vote; no match creates a new choice **iff** the poll has room, else **409**.
  **1 vote per user per option** (`topic_votes` unique constraint); `POST`/`DELETE
  /api/topics/{id}/vote` toggle it. Voting requires a **real account** — a guest token is
  rejected with **403** (anti-brigade), anon with **401**; reads are public with
  `voted=false` when not signed in. Option status is `queued|generating|live` (admin
  promotion is BE-021, out of scope here).
- **2026-09-02** — **Credentialed CORS disabled (BE-012 security).** Auth is
  bearer-token, so the API never needs cookie/credentialed CORS. The dev-default
  wildcard origin (`CORS_ORIGINS="*"`) still answers cross-origin requests but must
  **never** advertise `access-control-allow-credentials: true` — a policy browsers
  reject outright and a wildcard footgun. Locked in by `apps/backend/tests/test_cors.py`.
- **2026-09-02** — **Auto-clue ladder invariant (BE-003).** OTDB-seeded questions get
  auto-generated clues that form a genuine **easy→hard ladder**: each rung adds new
  signal and none leaks the full answer before the final clue. Pinned by
  `apps/backend/tests/test_seed_clues.py`.
- **2026-09-02** — **Accessibility hardening (FE-002 / FE-018).** Graded board tiles are
  announced to screen readers (per-tile aria labels) and tile + on-screen keyboard
  feedback colors meet **WCAG AA** contrast — the first slice of the a11y pass (FE-018
  stays open for full keyboard nav, reduced-motion, i18n). Also fixed a frontend
  shared-score bug that under-reported wins solved on guesses 2–5.

---

## ❓ Open questions & assumptions (resolve as tickets)

1. **Grid & spaces:** are word-separator spaces pre-filled fixed tiles, or must
   the player type them? (Affects FE-004, BE-005.)
2. **Normalization:** casing, accents, punctuation, and leading articles — folded
   or significant for match/char-count? (BE-005.)
3. **Guess-1 acceptance:** exact-only, or fuzzy/synonym tolerance on the free-form
   guess? (BE-005/BE-006.)
4. **Extra mode & stats:** assumed practice games do **not** affect the daily
   streak and have separate stats. (BE-013.) Confirm.
5. **Seed dataset:** which external source (e.g. Open Trivia DB) and license? (BE-003.)
6. **Vote threshold N** for topic requests, and anti-brigading. (BE-016.)
7. **Scraping legal boundary:** confirmed allowlist + robots/ToS compliance
   before any scraping ships. (PIPE-001 — legal sign-off required.)
8. **Admin/moderator roles:** who reviews QA queue; how are admins provisioned? (BE-017.)
9. **Multi-arch CI:** build arm64 natively (Graviton runners) or emulate? (OPS-006.)
10. **Region:** `us-east-1` assumed for cost; confirm target region/latency needs.

---

## 📓 Ticket Activity Log

_Append status changes here (newest at bottom). Format:
`YYYY-MM-DD · TICKET-ID · STATUS · note`._

- 2026-08-21 · ALL · TODO · Backlog created; nothing started yet.
- 2026-08-26 · BE-001 · REVIEW · FastAPI scaffold: config (12-factor), health check, JSON logging, pytest, OpenAPI at /api/openapi.json (dumped to apps/backend/openapi.json).
- 2026-08-26 · BE-002 · REVIEW · Postgres schema + Alembic: categories, questions, daily_puzzles, users, plays, guesses, stats. Plain-Postgres/Neon-safe generic types.
- 2026-08-26 · BE-003 · REVIEW · Seed loader: bundled curated set + OTDB snapshot (CC BY-SA 4.0, attribution preserved), idempotent; optional live OTDB fetch.
- 2026-08-26 · BE-004 · REVIEW · Daily selector: deterministic per-UTC-date pick, one row/date, never reuses a question (unique constraint), race-safe.
- 2026-08-26 · BE-005 · REVIEW · Normalization + match engine: article/space/punct pre-fill, accent folding, core/lens derivation, two-pass grading. Unit-tested vs reference (GREATBARRIERREEF, [5,7,4]).
- 2026-08-26 · BE-006 · REVIEW · Guess evaluation: server-authoritative letter states + word cells; fuzzy guess-1; length-locked g2–5; answer never leaked pre-terminal.
- 2026-08-26 · BE-007 · REVIEW · Game session API: GET /api/daily + POST /api/daily/guess; start/resume, clue unlocks g3–5, 5-guess cap, idempotent per user/UTC-day.
- 2026-08-26 · BE-008 · REVIEW · Local auth: argon2 + JWT signup/login/refresh, guest play, guest→account upgrade-in-place and /auth/merge.
- 2026-08-26 · BE-009 · REVIEW · Stats & streak service: updates on completion, resets on missed UTC day, guess distribution; GET /api/stats.
- 2026-08-26 · BE-010 · REVIEW · Anti-cheat basics: answer withheld until terminal, server-side length validation, per-user sliding-window + per-play min-interval guess limits.
- 2026-08-26 · BE-001…010 · REVIEW · `docker compose up` boots a migrated+seeded playable API on :8000; 35 pytest tests pass; OpenAPI published. Phase 0 backend complete (Cognito/pipeline out of scope). Ready for operator review.
- 2026-08-27 · OPS-001 · REVIEW · Monorepo tooling: npm workspaces (root package.json), uv (.python-version, `make install`), enhanced root Makefile, .pre-commit-config.yaml (ruff + hygiene + portability), .editorconfig, expanded .gitignore. uv install + venv verified.
- 2026-08-27 · OPS-002 · REVIEW · docker-compose local stack verified end-to-end on this branch: `make up` → migrated + seeded (14 curated + 8 OTDB) → guest auth → today's daily served, answer withheld. Vite dev service deferred to FE-001 (no apps/frontend yet).
- 2026-08-27 · OPS-003 · REVIEW · Backend Dockerfile confirmed multi-arch: `docker buildx build --platform linux/amd64,linux/arm64` produces a 2-platform manifest list (amd64 for Render, arm64 for ECS/Graviton). Multi-stage, non-root, ECR-mirror base. Pipeline image deferred (services/pipeline not created yet).
- 2026-08-27 · OPS-004 · REVIEW · CI (.github/workflows/ci.yml) on PR + push: ruff-lint + pytest as hard gates, ruff-format/mypy advisory, multi-arch image build, portability guardrails. Steps validated locally (35 tests pass, lint clean); runs on Actions once pushed. TS jobs deferred to FE-001.
- 2026-08-27 · OPS-020 · BLOCKED · Cloudflare Pages deploy deferred — needs apps/frontend (FE-001). Intended shape (build/output + secrets) documented in docs/deploy-free-tier.md; CD has a placeholder deploy-frontend job.
- 2026-08-27 · OPS-021 · REVIEW · Render Blueprint (render.yaml): Docker web service from apps/backend, /health check, singapore region, free plan, autoDeploy off (CD gates on migrations). Cold-start caveat documented + mitigated. Needs operator to create the Render service + set DATABASE_URL/CORS_ORIGINS.
- 2026-08-27 · OPS-022 · REVIEW · Neon: runbook + migrations run in CD (alembic upgrade head) + nightly pg_dump backup workflow (PG-16 client, 14-day artifact, restore documented). Needs operator to create the Neon DB + set the DATABASE_URL secret.
- 2026-08-27 · OPS-023 · REVIEW · Free CD (.github/workflows/deploy.yml) on merge to main: secret-guarded → migrate (Neon) → Render deploy hook. Skips cleanly until DATABASE_URL + RENDER_DEPLOY_HOOK_URL are set. Frontend→Pages deferred (OPS-020).
- 2026-08-27 · OPS-024 · REVIEW · Portability guardrails: scripts/check-portability.sh (pre-commit + CI, passing) enforces plain-Postgres / one-Dockerfile-per-service / 12-factor / S3-seam; added app/storage.py S3-compatible abstraction (lazy boto3, R2↔S3 by config) + storage extra. docs/portability.md.
- 2026-08-27 · BE-013 · REVIEW · Practice endpoints: POST /api/practice, POST /api/practice/{session_id}/guess, GET /api/practice/{session_id}. Separate practice_plays/guesses/stats tables; reuses the daily grading + reveal rules (parity); opaque session token; category filter + allow_repeats with graceful fallback; never touches the daily streak.
- 2026-08-27 · BE-015 · REVIEW · Profile & preferences API: GET/PATCH /api/me (auth-only) with display_name, allow_repeats, and category opt-in (user_categories); public GET /api/categories with live question counts.
- 2026-08-27 · BE-016 · REVIEW · Topic request + voting API: GET /api/topics (public), POST /api/topics (fuzzy-match=vote / else new choice, cap 5), POST+DELETE /api/topics/{id}/vote (1/user/option). Account-only voting (guest→403, anon→401); statuses queued|generating|live.
- 2026-08-27 · BE-013/015/016 · REVIEW · Alembic 0002 migration added (practice + prefs + topics tables), openapi.json regenerated, 63 pytest tests pass (28 new). Unblocks FE-013/014/016. Ready for operator review.
- 2026-08-27 · OPS-INTEGRATION · note · Merged practice-endpoints (BE-013/015/016) + the frontend SPA onto the devops branch. JS toolchain standardized on **npm workspaces** (was pnpm) to reuse the FE lockfile. Trackers also maintained in docs/TICKETS.md + docs/DECISIONS.md.
- 2026-08-27 · OPS-002 · REVIEW · Vite dev service added to docker-compose (proxies /api → api on the compose network). Full stack verified: `docker compose up` → SPA on :5173 plays against the seeded API; /api/categories + practice endpoints live.
- 2026-08-27 · OPS-004 · REVIEW · CI gains a frontend job: npm ci → typecheck (`tsc -b --noEmit`) → `vite build`. Backend jobs unchanged. Verified locally (typecheck + build green).
- 2026-08-27 · OPS-020 · REVIEW · Cloudflare Pages deploy implemented in CD (`deploy-frontend`: build → `wrangler pages deploy apps/frontend/dist`), secret-gated. No longer BLOCKED — apps/frontend integrated.
- 2026-08-27 · OPS-023 · REVIEW · CD extended: independent frontend gate (Pages) alongside backend (migrate → Render). Either half deploys once its own secrets exist; both skip cleanly otherwise.
- 2026-09-02 · BE-003 · REVIEW · Auto-clue ladder: auto-generated OTDB clues now ramp easy→hard — each rung adds new signal, none leaks the answer before the final clue. Pinned by tests/test_seed_clues.py. (Merged from claude/triviadle-auto-clues.)
- 2026-09-02 · BE-012 · TODO · CORS hardened: credentialed CORS disabled so the wildcard dev origin can never combine with access-control-allow-credentials (browser-rejected + a security footgun). tests/test_cors.py. Broader 12-factor/portability ticket still open. (Merged from claude/triviadle-cors-hardening.)
- 2026-09-02 · FE-007 · DONE · Fixed shared-score bug that under-reported wins solved on guesses 2–5; share.test.ts added. (Merged from claude/triviadle-shared-score-fix.)
- 2026-09-02 · FE-018 · IN PROGRESS · Screen-reader labels for graded board tiles (per-tile aria) landed. Remaining: full keyboard nav, reduced-motion, i18n string extraction. (Merged from claude/triviadle-tile-a11y-labels.)
- 2026-09-02 · FE-002 · DONE · WCAG AA contrast fixed on tile + on-screen keyboard feedback colors. (Merged from claude/triviadle-wcag-contrast.)

---

## 💸 Cost Changelog

_Append every cost-affecting change here (newest at bottom). Format:
`YYYY-MM-DD · ±$ · note`._

- 2026-08-27 · $0/mo · **Free-tier deploy path introduced** (Cloudflare Pages + Render +
  Neon + GitHub Actions CI/CD + nightly pg_dump + Cloudflare R2). Runs the app end-to-end
  before any AWS spend. The Phase-1 AWS estimate (≈$49/mo, above) is now **demand-triggered**,
  not the default path — nothing in the free-tier bucket incurs charges. Only non-free
  levers, both deferred: Render paid tier (removes cold starts) and the AWS migration.
