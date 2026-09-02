# Triviadle — Decisions & Cost Changelog

> **This file is APPEND-ONLY.** Never rewrite or delete existing entries — history
> stays. Record *why* and *when*; current state lives in
> [../README.md](../README.md) and [TICKETS.md](TICKETS.md).
>
> - New decisions → add a dated bullet to the **Decision Log**.
> - Anything that changes cost → add a dated bullet to the **Cost Changelog**.
> - Ticket status is **not** logged here — it's edited in place in `TICKETS.md`.

_Initialized: 2026-08-21._

---

## 🗒️ Decision Log

- **2026-08-21** — Feedback mechanic finalized: free-form guess 1; word/char
  count revealed at guess 2; input locked to exact length for guesses 2–5;
  letter-level Wordle feedback from guess 2; one extra clue on guesses 3/4/5.
- **2026-08-21** — Backend = Python (FastAPI); frontend = React + Vite SPA.
- **2026-08-21** — Frontend served static from S3 + CloudFront (not ECS),
  deviating from the original "FE on ECS" brief for cost/simplicity; nginx-on-ECS
  kept as a documented alternative.
- **2026-08-21** — IaC = Terraform. Compute = ECS Fargate arm64/Graviton.
- **2026-08-21** — Datastore = PostgreSQL (RDS `t4g.micro` MVP → Aurora
  Serverless v2 later). Redis deferred to Phase 4.
- **2026-08-21** — Daily rollover = global 00:00 UTC; streak = played each UTC day.
- **2026-08-21** — Auth = local email/pw + JWT first, migrate to Cognito in Phase 1.
- **2026-08-21** — Content = phased (external dataset + curated seed → scrape/LLM
  pipeline in Phase 3).
- **2026-08-21** — Topic requests = vote-gated, allowlisted sources, QA gate.
- **2026-08-21** — LLM provider = Claude (Anthropic) for generation/moderation
  (revisit at Phase 3).
- **2026-08-21** — Cost posture = cheapest viable MVP; avoid NAT Gateway.
- **2026-08-21** — **Region = `ap-southeast-1` (Singapore).** ~15–25% pricier
  than us-east-1.
- **2026-08-21** — Grid: **spaces pre-filled** fixed tiles; **punctuation and
  leading articles auto-provided** (pre-filled); **casing irrelevant**. Player
  types only the core answer letters.
- **2026-08-21** — Guess 1 uses **fuzzy / synonym tolerance**, not exact-only.
- **2026-08-21** — Seed dataset = **Open Trivia DB (OTDB)**, free, CC BY-SA 4.0
  (attribution required — surface in UI/footer).
- **2026-08-21** — Topic requests: user free-form types a topic → **fuzzy-matched
  to existing poll options** (matches = a vote); unmatched = a new poll choice.
  **Poll capped at 5 global choices** at a time.
- **2026-08-21** — Voting/promotion: 1 vote per user per option; the top option
  each cycle is promoted **subject to admin approval**.
- **2026-08-21** — **Admin accounts** exist as a role; admins allow/deny topics
  and have **final say before any scraping runs** (this is the QA/mod gate).
- **2026-08-21** — Practice/extra mode: **separate stats**, never affects the
  daily streak.
- **2026-08-21** — CI builds arm64 images **natively on Graviton runners**.
- **2026-08-21** — **Donations** = outbound link to an **external hosted service**
  (Buy Me a Coffee / Ko-fi / GitHub Sponsors). **No in-app payment processing, no
  card/credential handling** — keeps us out of PCI scope. Donation URL in
  config/env. Platform TBD (all three are $0 to set up, take a per-donation cut).
- **2026-08-21** — **Free-tier-first deployment.** Ship the public MVP on fully
  free services — **Cloudflare Pages** (SPA) + **Render** (FastAPI container) +
  **Neon** (Postgres) + **GitHub Actions** (CI/cron) — at **$0/mo**. **AWS becomes
  a demand-triggered migration**, not the initial target. To keep migration cheap,
  the app stays **12-factor** (env-only config), **container-based** (one Dockerfile
  per service, reused on ECS), **plain-Postgres** (no host-locked extensions;
  `pg_dump` → RDS), and **storage-abstracted** (S3-compatible client; Cloudflare
  **R2** free now → S3 later). The Cognito swap and Terraform/ECS stand-up happen
  during migration, not before. Known trade-off: Render free tier cold-starts
  after idle (~30–50s first hit) — acceptable for a low-traffic MVP.
- **2026-08-27** — **Free-tier OPS bucket implemented (OPS-001…004, 020–024).** The
  strategy above is now wired: monorepo tooling (npm workspaces + uv + root Makefile +
  pre-commit + EditorConfig); `docker compose up` runs Postgres + FastAPI + Vite (the
  SPA plays against the API locally, `/api` proxied on the compose network); GitHub
  Actions **CI** (backend ruff+pytest hard gates, format/mypy advisory, multi-arch image
  build, portability; frontend typecheck+build) and **CD** (migrate Neon → Render deploy
  hook → Cloudflare Pages), each half **secret-gated** and skipping cleanly until wired;
  `render.yaml` Blueprint; nightly `pg_dump` backup Action; `scripts/check-portability.sh`
  guardrails; `apps/backend/app/storage.py` S3-compatible seam.
- **2026-08-27** — **JS toolchain = npm, not pnpm.** The original README proposed pnpm
  workspaces; we standardize on **npm workspaces** instead, to reuse the frontend's
  committed `package-lock.json` (one root lockfile) and because `.claude/launch.json`
  already drives `npm run dev`. Backend deps stay on **uv**.
- **2026-09-02** — **Credentialed CORS disabled (BE-012 security).** Auth is
  bearer-token, so the API never needs cookie/credentialed CORS. The dev-default
  wildcard origin (`CORS_ORIGINS="*"`) stays usable cross-origin but must **never**
  advertise `access-control-allow-credentials: true` — a policy browsers reject outright
  and a wildcard footgun. Locked in by `apps/backend/tests/test_cors.py`.
- **2026-09-02** — **Auto-clue ladder invariant (BE-003).** OTDB-seeded questions get
  auto-generated clues that form a genuine **easy→hard ladder**: each rung adds new
  signal and none leaks the full answer before the final clue. Pinned by
  `apps/backend/tests/test_seed_clues.py`.
- **2026-09-02** — **Accessibility hardening (FE-002 / FE-018).** Graded board tiles are
  announced to screen readers (per-tile aria labels), and tile + on-screen keyboard
  feedback colors meet **WCAG AA** contrast. First slice of the a11y pass; FE-018 stays
  open for full keyboard nav, reduced-motion, and i18n string extraction. (Also fixed a
  frontend shared-score bug that under-reported wins solved on guesses 2–5.)

### Resolved open questions (2026-08-21)

1. Grid & spaces → spaces pre-filled as fixed tiles.
2. Normalization → case-insensitive; punctuation + leading articles pre-filled,
   never typed or judged.
3. Guess-1 acceptance → fuzzy / synonym tolerance.
4. Extra mode & stats → separate stats; does not affect daily streak.
5. Seed dataset → Open Trivia DB (OTDB), CC BY-SA 4.0 (attribution required).
6. Topic requests → free-form entry, fuzzy-matched to poll; else new choice;
   poll holds max 5 choices globally.
7. Vote threshold → 1 vote/user/option; top option per cycle promoted, admin-gated;
   auth required to vote (anti-brigade).
8. Admin/moderator → admin role flag; admins allow/deny topics and give final
   approval before scraping (ticket BE-021).
9. Multi-arch CI → build arm64 natively on Graviton runners.
10. Region → `ap-southeast-1` (Singapore).

### Still open / needs sign-off

- **Scraping legal boundary** (PIPE-001): allowlist + robots.txt/ToS compliance
  must be confirmed before any scraping ships. **Legal sign-off required.**
- **Donation platform**: pick one of Ko-fi (0% fee) / Buy Me a Coffee (~5%) /
  GitHub Sponsors (0% fee).

---

## 💸 Cost Changelog

_Append cost-affecting changes here (newest at bottom). The **current** cost
snapshot lives in [../README.md](../README.md) → "Current cost snapshot"._

- **2026-08-21** — Initial estimate built for `us-east-1`, cheapest-viable MVP,
  <1k DAU: ~$49/mo Phase-1 cloud, +$11–36/mo Phase-3 pipeline.
- **2026-08-21** — Region moved to `ap-southeast-1` (Singapore), ~15–25% pricier.
  Re-estimated as a single **fully-deployed** figure (MVP + pipeline): **≈ $75–95/mo
  non-free-tier**, **≈ $30–45/mo within the 12-month free tier**.
- **2026-08-21** — Egress infra approach set: Fargate tasks in **public subnets
  with public IPs behind the ALB** (via Internet Gateway). Avoids **both** NAT
  Gateway (~$40/mo in SG) **and** per-AZ VPC interface endpoints (~$8/mo each);
  security via security groups.
- **2026-08-21** — What stays paid even in year 1: Fargate (backend ~$8 +
  pipeline ~$6), Claude API (~$5–25), Route 53 (~$2), ECR (~$1), Secrets (~$0.5).
  Perpetual free tiers (CloudFront 1 TB, 100 GB transfer, Cognito 50k MAU, SQS 1M)
  keep helping after year 1.
- **2026-08-21** — PHP conversion recorded at **₱57 = $1** (FX floats — verify
  live): non-free-tier ≈ **₱4,300–5,400/mo** (plan ~₱4,600); free-tier year ≈
  **₱1,700–2,600/mo**.
- **2026-08-21** — Donations add **$0** infra (external hosted service; platform
  takes a per-donation cut, not billed to us).
- **2026-08-21** — Adopted **free-tier-first** hosting. **Phases 0–2 now cost
  $0/mo** (Cloudflare Pages + Render + Neon within free allowances; optional
  custom domain ~$10–12/yr). The AWS figures above become the **post-migration**
  target (demand-triggered) and are otherwise unchanged. Phase-3 pipeline cost =
  **Claude API only** (~$5–25/mo) regardless of host.
- **2026-08-27** — Free-tier OPS bucket **implemented** — still **$0/mo**, no new paid
  services. Cloudflare Pages (SPA) + Render (API) + Neon (DB) + GitHub Actions (CI/CD +
  nightly `pg_dump`) all within free allowances; backups retained as Actions artifacts
  (no storage cost). No change to the post-migration AWS figures.
