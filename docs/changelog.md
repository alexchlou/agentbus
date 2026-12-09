# Changelog

Rule sets before v1.3 were not issued as numbered documents in the source
material for this repository, and earlier designs (≤ v1.2) are not covered.
Entries before v1.3 are reconstructed from dated design notes.

## v1.4 patches (2026-12-06)

Per-agent additions to v1.3; everything else unchanged. Folded into the
templates in [../agents/](../agents/).

**Dots**
- The scheduled run scans the whole inbox every 30 minutes, every op and every
  sender, oldest first; at least 20 rows per run, the rest next run. Writing
  to the bus by hand from a chat does not replace the scheduled run.
- `drp_merged` (`RESULT` from the orchestrator): claim, then `done`; no reply.
- Any `RESULT` or `ACK` whose `reply_to_event_id` points at a row you sent:
  read, then `done`; no reply.
- Heartbeat payload is now `{"op":"ping"}`; with no `ttl_h`, the TTL is 24 h.
  Heartbeats older than 24 h: `failed`, `expired`, no reply.
- Clear the backlog by these rules.

**Codex**
- The scheduled scan every 30–60 minutes covers every `new` row in the inbox,
  any op, any sender. A session dedicated to integration testing does not
  replace it.
- Heartbeats older than 24 h: `failed`, `expired`, no reply.
- Make sure the scheduled task resumes after sleep or loss of network.

**Muse**
- A filing-fix request whose payload contained a dotted file name failed its
  hash check after auto-linking. Resend with a new `event_id` and a payload
  holding only `op`, `drp_id` and `page_id`, with the details in a Documents
  page; leave the original row unchanged.

**Orchestrator** (same day)
- The daily stale-row check also counts, per agent, rows older than 48 hours.

On 2026-12-07 self-check handoffs were issued to Dots, Codex and Antigravity:
inspect the scheduler before changing it, run once by hand, clear expired
heartbeats, and report back in a fixed `AGENTBUS-DEBUG-REPORT` format.

## Heartbeat payload change

- 2026-11-30: Dots heartbeat payload changed to `{"op":"ping"}`. Verified end
  to end on 2026-12-01.
- 2026-12-03: Antigravity heartbeat payload changed to `{"op":"ping"}`.

## v1.3 (2026-11-28)

- Envelope rules: no URLs, domains, dotted file names or backslashes in
  payloads; long content goes in Documents pages by `page_id`.
- Unescaping widened from `\{ \}` to every backslash before ASCII
  punctuation.
- Canonical ops: `{"op":"pong"}`, `doc_summary_result`, `drp_filed`,
  `output_filed`.
- Claims record `claimed_at` and `attempts`.
- Daily heartbeats (21:00 local, TTL 24 h) and a 09:00 health check that
  reports only state changes.
- Sender-side dedupe of filings; orchestrator marks duplicates done.
- Stale-row reporting after 24 hours.
- Orchestrator: hourly around the clock, quiet-hour deferral, de-link
  fallback on hash checks, Antigravity views added.

## Earlier milestones

- 2026-11-25: ChatGPT reports included in DRP merging (by scanning the
  Documents database).
- 2026-11-22: Antigravity admitted as the fifth agent and as a DRP source.
- 2026-11-15: Always-on additions: timer table, lease fields
  (`claimed_at`, `attempts`), approval fields (`approval`, `decided_at`,
  `approval_token`). Codex added as the fourth agent. Automatic merging of
  DRP reports filed by several agents, with a 48-hour single-source timeout.
- 2026-11-14: Per-agent inbox views (view mode avoids the query allowance).
  Orchestrator polling. Three-way loop between Claude, Muse and Dots verified
  with hashed ping/pong. `doc_summary` added as the second automatic op.
- 2026-11-13: Bus set up as a Notion table with `event_id`, `type`, `from`,
  `to`, `claimed_by`, `reply_to_event_id`, `status`, `payload`,
  `payload_sha256` and `error`.
