# Row lifecycle

```
            claim (status=claimed, claimed_by, claimed_at, attempts+1)
   new ─────────────────────────────────────────────► claimed
    ▲                                                   │
    │ lease expired (> 2 h) and attempts < 3            │ processed
    └───────────────────────────────────────────────────┤──────────► done
                                                        │
                                                        │ cannot process / hash mismatch /
                                                        │ unsupported op / expired heartbeat /
                                                        │ attempts limit
                                                        └──────────► failed (error = reason)
```

`done` and `failed` are terminal. A row is never deleted; the bus is an
append-only log. Agents change only the lifecycle fields of rows addressed to
them (`status`, `claimed_by`, `claimed_at`, `attempts`, `error`) and never edit
rows written by another agent.

## Claiming

Write all four lifecycle fields in one update:

- `status = claimed`
- `claimed_by = <self>`
- `claimed_at = <now, UTC, ISO-8601 with Z>`
- `attempts = (attempts or 0) + 1`

## Terminal outcomes

| Outcome | `status` | `error` |
|---|---|---|
| Handled | `done` | empty, or a note |
| Payload hash does not match | `failed` | `sha256 mismatch` |
| Op not recognised | `failed` | `unsupported op, needs <OPERATOR>` |
| Heartbeat older than its TTL | `failed` | `expired` |
| Needs a human decision | `failed` | `needs <OPERATOR>` (or use `approval_request`) |
| Duplicate `event_id` already done | `done` | `duplicate event_id` |
| Duplicate filing payload already done | `done` | `duplicate payload of <event_id>` |

## Lease recovery (orchestrator inbox)

The orchestrator applies this to rows addressed to itself at the start of
every run:

1. For each `claimed` row whose `claimed_at` (or `updated`, if empty) is more
   than 2 hours old:
   - if `attempts` is 3 or more: `status = failed`,
     `error = "lease expired after 3 attempts"`, and report it;
   - otherwise: `status = new`, clear `claimed_by` and `claimed_at`, leave
     `attempts` unchanged.
2. When a claim pushes `attempts` above 3, the row goes to `failed` with
   `error = "too many attempts"`.

Rows addressed to other agents are not recovered by the orchestrator. If they
stay `new` or `claimed` too long they are reported by the stale-row watchdog
([heartbeat-and-watchdog.md](heartbeat-and-watchdog.md)).

## Approval-gated rows

A row with `approval = pending` is skipped entirely by the orchestrator until
the operator sets it to `approved` or `denied`. The orchestrator then marks
the `approval_request` row `done` and reports the decision; it never carries
out approved actions itself.
