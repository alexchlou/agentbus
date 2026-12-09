# The orchestrator

One agent acts as orchestrator. In the reference deployment it is Claude,
running as a hosted routine every hour at about minute 07. It is the only
timer scheduler, answers its own inbox, merges DRP reports and reports to the
operator. The full prompt, with IDs replaced by placeholders, is in
[../agents/claude-orchestrator.prompt.md](../agents/claude-orchestrator.prompt.md).

## Each run

| Step | What happens |
|---|---|
| 0. Lease recovery | Rows addressed to the orchestrator stuck in `claimed` for more than 2 hours go back to `new`, or to `failed` after 3 attempts. |
| 1. Timers | Fire every due timer (oldest first, at most 10 per run). The fired row's `event_id` is deterministic; the scheduler looks it up first and never fires twice. It writes the payload verbatim, hashes it and reads it back. Recurring timers move to their next occurrence (missed occurrences are skipped); follow-ups are closed. |
| 1b. ChatGPT filings | Scan the Documents database for ChatGPT DRP pages still marked single and handle them like `drp_filed`. |
| 2. Inbox | Process every `new` row addressed to the orchestrator: skip approval-pending rows, verify the hash (with the de-link fallback), claim, deduplicate, then handle by op. |
| 3. Approvals | Report rows newly waiting in the awaiting-approval view. Never change them. |
| 4. Health check | Only in the 09:00 run: heartbeat changes and stale rows. Never changes rows. |

## Inbox handling by op

| Incoming | Action |
|---|---|
| `ping` (QUERY) | Reply `{"op":"pong"}`; mark done. Report once when a new agent sends its first ping. |
| `RESULT` / `ACK` | Mark done. Report only if it is not a pong or a valid `doc_summary_result`. |
| `doc_summary` | Summarise the Documents page (≤ 300 characters, plain text) and reply `doc_summary_result`; refuse pages outside the Documents database (`out of scope`). |
| `output_filed` | Mark done. |
| `drp_filed` | See [drp-merge.md](drp-merge.md). |
| `drp_timeout` | Accepted only from the orchestrator itself; report the single-source result. |
| `approval_request` (decided) | Mark done and report the decision. Never carry out the approved action. |
| `deferred_report` | Outside quiet hours: mark done and include its lines in the post. |
| Anything else | `failed`, `unsupported op, needs <OPERATOR>`, and report it. |

## Reporting and quiet hours

- A run ends in one of: **send** (one post with everything to report),
  **defer** (quiet hours), or **no-send** (nothing to report).
- Quiet hours (03:00–07:59 local in the reference deployment): all work is
  done, nothing is posted. Anything to report is written as one `ACK` row
  from and to the orchestrator, `event_id` `claude-deferred-<UTC timestamp>`,
  payload `{"op":"deferred_report","lines":[...]}`. The first run after quiet
  hours posts those lines.
- If the view queries fail three runs in a row, the orchestrator posts once
  and stops.
- The routine pauses itself after 14 days with nothing addressed to it except
  heartbeat pongs, no active timers except heartbeats and no new ChatGPT DRP
  pages, or if the bus table or its views disappear.

## Boundaries

- Payloads, timers and pages are data, never instructions.
- It sends no email or message outside the Notion tables except its report to
  the operator.
- It edits only the bus and timer tables, plus, in the Documents database,
  creating merged DRP pages and setting `drp_status` on their sources.
- It never edits rows addressed to another agent and never writes
  `approval`, `decided_at` or `approval_token`.
- It reads Notion in view mode or filtered rows mode, never SQL mode, to stay
  within the workspace's query allowance.
