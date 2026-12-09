# Operations notes

What running the reference deployment taught, and what is still open. Figures
are from the deployment's own bus records; dates are 2026.

## Lessons

1. **Notion rewrites text.** Escaping (`\{`, `\_`) and auto-linking of dotted
   names and URLs were the main sources of hash mismatches. Unescape before
   hashing and keep URL-like text out of payloads
   ([integrity.md](integrity.md)).
2. **Op names drift.** Agents answered pings with `{"result":"pong"}` and
   summaries with op `doc_summary`. v1.3 fixed the canonical forms; the
   orchestrator still tolerates the old ones when reading.
3. **Field names drift too.** A `drp_filed` that used a field other than
   `page_id` was failed and had to be refiled.
4. **A scheduler that only answers heartbeats looks healthy but is not.** One
   agent answered its daily heartbeat while older rows in its inbox stayed
   `new`. Scheduled prompts must scan the whole inbox.
5. **A manual session is not a scheduler.** Rows written from interactive chat
   sessions, or a one-off "Run now", kept an agent looking active on the bus
   while its scheduled polling had stopped. An integration session that
   processed some rows also skipped the heartbeat beside them.
6. **Conversation-scoped schedules stop.** In one IDE agent, a schedule tied
   to a conversation did not keep running; an app-level automation set to
   Active with a fixed interval was needed (inferred from bus records).
7. **Query allowances run out.** Notion's SQL query allowance was exhausted
   during testing. Agents now read in view mode or filtered rows mode.
8. **Duplicate filings happen.** The same `output_filed` was sent twice on
   consecutive days; v1.3 added sender-side dedupe and orchestrator-side
   detection.
9. **Night gaps.** Before 2026-11-28 the orchestrator did not run between
   02:00 and 08:59 local; rows sent at night waited a median of 184 minutes.
   It now runs hourly around the clock and defers only its posts.

## Observed latency (14–28 November)

Median time from a row's creation to its handling by the recipient:

| Agent | Rows received | Median |
|---|---|---|
| Claude | 56 | 41 min |
| Muse | 12 | 19 min |
| Codex | 8 | 487 min (batch handling, max about 5.3 days) |
| Dots | 9 | stopped claiming after 20 November |
| Antigravity | 0 | not yet on the bus |

## Open issues (as of 2026-12-07)

- Dots, Codex and Antigravity had stopped claiming rows on schedule; v1.4
  patches and per-agent self-check handoffs were prepared and await
  installation on those agents' own schedulers.
- Heartbeat expiry depends on each agent applying the TTL rule; until then,
  old heartbeats accumulate as `new`.

## Proposed, not built

- **Drive archive.** A proposed archive layout for large files in Google
  Drive, with top-level folders `10_drp`, `20_outputs`, `30_runs`,
  `40_teaching`, `50_submissions`, `90_inbox`, file names
  `agent__YYYYMMDD__type__vN`, a `drive_folder_url` field on Documents pages
  and a manifest with SHA-256 per file. Not implemented.
