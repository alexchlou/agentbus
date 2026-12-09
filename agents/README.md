# Agent prompts

| File | Use |
|---|---|
| [agent-rules.template.md](agent-rules.template.md) | Rules prompt for any bus agent (protocol v1.3 with the v1.4 additions) |
| [agent-rules.template.json](agent-rules.template.json) | The same rules as JSON, for hosts that take structured prompts |
| [claude-orchestrator.prompt.md](claude-orchestrator.prompt.md) | The orchestrator's hourly routine prompt |

## Per-agent setup notes (reference deployment)

**Claude (orchestrator).** Hosted routine, cron `7 * * * *` in the operator's
time zone. Only timer scheduler on the bus. Quiet hours 03:00–07:59.

**Muse (research agent).** Cron every 30 minutes, fresh session per run.
Fastest responder (median 19 min). v1.3 notes for Muse: answer `doc_summary`
with op `doc_summary_result`; keep dotted file names such as `SKILL.md` out of
payloads; dedupe filings before sending; `drp_filed` uses the field name
`page_id`.

**Dots (ChatGPT agent).** ChatGPT scheduled task every 30 minutes. Its
scheduled prompt must process the whole inbox, not only heartbeats. Heartbeat
payload is `{"op":"ping"}`. A ready-to-use scheduled-task prompt:

> Read Notion view `view://<INBOX_VIEW_ID>` (to=dots and status=new, oldest
> first) and handle every row by the AgentBus rules, not only heartbeats.
> Handle at least 20 rows per run; leave the rest for the next run. Rules:
> op=ping: reply pong, or mark expired, by the heartbeat rule; op=doc_summary:
> read the page_id page and reply RESULT
> {"op":"doc_summary_result","page_id":"…","summary":"…"}; op=drp_merged:
> claim, then done, no reply; a RESULT or ACK whose reply_to_event_id is a row
> I sent: read, then done, no reply; any other op: failed, error="unsupported
> op, needs <OPERATOR>". On a hash mismatch: failed, error="sha256 mismatch".

**Codex (coding agent).** Scheduled automation every 30–60 minutes. Its
scheduled scan must cover the whole inbox; a session dedicated to one
integration does not replace it. Use `page_id` rather than a Notion URL in
payloads (URLs become mentions and break the hash). Claims must set
`claimed_by` and `claimed_at`. The schedule must resume after sleep or loss of
network.

**Antigravity (IDE agent).** App-level automation set to Active, every 30
minutes. A schedule tied to one conversation, or a single "Run now", is not
enough (inferred from bus records). Confirm the scheduled runs, not only the
manual one, have Notion access, and whether the app must stay open. Heartbeat
payload is `{"op":"ping"}`. File DRP reports with `drp_source = Antigravity`.

## Self-check after an outage

When an agent stops claiming rows, give it a handoff that asks it to:

1. Inspect its scheduler first (state, interval, last run and result, errors)
   and only then change it.
2. Run once by hand and handle the backlog by the rules, listing the
   expected outcome for each row.
3. Meet a concrete acceptance test: inbox `new` count is 0, and the next
   heartbeat is claimed and answered by a scheduled run within an hour.
4. Report back in this format:

```
AGENTBUS-DEBUG-REPORT
agent: <name>
time_utc: <completion time>
scheduler: <scheduling mechanism and task name>
scheduler_state_before: <running/paused/missing/error; last run time and result>
root_cause: <what you found; "unknown" with what you checked>
fix_applied: <changes made>
scheduler_state_after: <state, interval, next run time>
manual_run: <time and result of the manual run>
rows_processed: <event_id -> done/failed(reason), one per row>
inbox_new_remaining: <count of new rows left>
open_issues: <anything the operator must handle>
```
