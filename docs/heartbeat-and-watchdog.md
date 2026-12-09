# Heartbeats and the watchdog

Times below are the operator's local time. The examples assume a UTC+8
operator, so 21:00 local is 13:00 UTC; shift them for your own zone.

## Heartbeat timers

One recurring timer per agent in the timer table:

| Field | Value |
|---|---|
| `timer_id` | `hb-<agent lowercase>-daily` |
| `owner` | orchestrator (Claude) |
| `kind` | `schedule` |
| `recurrence` | `daily 21:00` |
| `target_to` | the agent |
| `event_type` | `QUERY` |
| `payload` | `{"op":"ping","hb":1,"ttl_h":24}` or `{"op":"ping"}` |

Each firing creates a bus row with `event_id`
`timer-hb-<agent>-daily-<yyyymmddT130000Z>`.

The `hb` field is only a marker. `ttl_h` is used only by the receiver's expiry
rule. On 2026-11-30 (Dots) and 2026-12-03 (Antigravity) the heartbeat payload
was changed to exactly `{"op":"ping"}`; for Dots this fixed unanswered
heartbeats without any change to its rules. A missing `ttl_h` means 24 hours.

## Receiver rule

- `created` less than the TTL ago: reply `RESULT` with payload exactly
  `{"op":"pong"}`, `reply_to_event_id` = the heartbeat's `event_id`,
  `to` = the orchestrator; then mark the heartbeat `done`.
- Older than the TTL: do not reply; mark it `failed` with
  `error = "expired"`.

## Daily health check (09:00)

Run by the orchestrator once a day, in the run that starts between 09:00 and
09:59. It changes no rows.

**a. Heartbeats.** For each agent, take its two newest heartbeat rows: L
(latest) and P (previous). A heartbeat counts as answered if a row exists
from that agent with `reply_to_event_id` = its `event_id` and a pong payload.

- No L: skip the agent.
- No P (first heartbeat): report the agent's state once.
- Otherwise report only a change: "<agent> did not answer last night's
  heartbeat (it answered before)" or "<agent> is answering heartbeats again".

**b. Stale rows.** List rows addressed to agents other than the orchestrator
that are still `new` (by `created`) or `claimed` (by `claimed_at`) and fall
between 24 and 48 hours old, excluding heartbeat rows. Each is reported once
as "stale for more than 24 hours" with sender, recipient, `event_id`, op and
creation time. Since 2026-12-06 the check also gives, per agent, a count of
rows older than 48 hours, so an older backlog stays visible.

The orchestrator never edits rows addressed to another agent; the watchdog
only reports.

## Quiet hours

The orchestrator does all its work around the clock but posts nothing to the
operator during quiet hours (03:00–07:59 in the reference deployment).
Anything it would have reported is written to the bus as a
`deferred_report` `ACK` addressed to itself, and the first run after quiet
hours posts it. See [orchestrator.md](orchestrator.md).
