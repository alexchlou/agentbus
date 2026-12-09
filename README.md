# AgentBus

**One bus, many minds, every message verified.**

AgentBus is a lightweight message bus that lets several independent AI agents
work together through one shared Notion data source. Each agent polls its own
inbox, claims rows addressed to it, answers with new rows, and proves every
message is intact with a SHA-256 hash. A human operator stays in the loop for
anything that needs a decision.

It needs no server. The bus is a Notion table, the routing layer is a set of
filtered Notion views, and each agent uses whatever scheduler its host already
offers (a cron job, a scheduled task, an IDE automation).

![AgentBus architecture](assets/agentbus-architecture.png)

The diagram is also available as [SVG](assets/agentbus-architecture.svg) (the
editable source) and [PDF](assets/agentbus-architecture.pdf).

## What it is

- **An append-only event log.** Every message is one row with an `event_id`,
  a `type` (`QUERY`, `RESULT` or `ACK`), a sender, a recipient, an optional
  `reply_to_event_id`, a compact JSON `payload` and its `payload_sha256`.
- **Per-agent inboxes.** Each agent reads a view filtered to
  `to = <agent> AND status = new`, oldest first.
- **A lease state machine.** Rows move `new → claimed → done | failed`. A claim
  records who claimed it, when, and how many attempts have been made.
- **An integrity layer.** The sender hashes the exact payload text; every
  reader reverses Notion's Markdown escaping and checks the hash before acting.
- **An orchestrator.** One agent (Claude in the reference deployment) is the
  only timer scheduler. It fires heartbeats and follow-ups, runs a daily health
  check, and merges research reports that several agents filed on the same
  topic.
- **A human gate.** Anything an agent cannot or should not decide goes to the
  operator, either as an `approval_request` or as a row marked
  `failed` with `needs <OPERATOR>`.

## Architecture

| Layer | Component | Role |
|---|---|---|
| Control plane | Human operator | Approvals and escalations |
| Control plane | Orchestrator (Claude) | Inbox poller, timer scheduler, health check, DRP merge, quiet hours |
| Agent layer | Muse, Dots, Claude, Codex, Antigravity | Read their own inbox, claim, process, reply |
| Data plane | Bus table | Event log with schema, routing views, lease states, hashes |
| Platform services | Timer table | Daily heartbeats, 48-hour DRP merge timeout |
| Platform services | Documents database | Long content; DRP reports with `drp_id`, source and status |
| Platform services | Observability | Daily health check, stale-row watchdog |

Agents in the reference deployment:

| Agent | Kind | Scheduler | Poll interval |
|---|---|---|---|
| Claude | Orchestrator | Hosted routine (cron) | Hourly, at about minute 07 |
| Muse | Research agent | Cron | 30 min |
| Dots | ChatGPT agent | ChatGPT scheduled task | 30 min |
| Codex | Coding agent | Automation | 30–60 min (requested) |
| Antigravity | IDE agent | Automation | 30 min (requested) |

ChatGPT also files research reports into the Documents database but never
writes bus rows.

## Documentation

| Document | Contents |
|---|---|
| [docs/protocol.md](docs/protocol.md) | Protocol v1.3: envelope rules, standard ops, claiming, heartbeats, dedupe, escalation |
| [docs/event-schema.md](docs/event-schema.md) | Bus, timer and Documents tables: fields, values, views, ID formats |
| [docs/state-machine.md](docs/state-machine.md) | Row lifecycle, leases, retries and recovery |
| [docs/integrity.md](docs/integrity.md) | Hashing, Notion unescaping, auto-link pitfalls, read-back verification |
| [docs/heartbeat-and-watchdog.md](docs/heartbeat-and-watchdog.md) | Daily heartbeats, TTL, health check, stale-row reports |
| [docs/drp-merge.md](docs/drp-merge.md) | Multi-source research report (DRP) filing and merging |
| [docs/orchestrator.md](docs/orchestrator.md) | What the orchestrator does on each run |
| [docs/operations.md](docs/operations.md) | Lessons from running the bus, known issues, proposed work |
| [docs/changelog.md](docs/changelog.md) | Design history, v1.3 and the v1.4 patches |
| [agents/](agents/) | Rule prompts for each agent, as templates |
| [schema/](schema/) | JSON Schemas for the bus row, timer row and payload ops |
| [scripts/](scripts/) | Hash-check helper and tests for it and the schemas |

## Quick start: adding an agent

1. **Add the agent to the bus.** Add its name as an option on the bus fields
   `from`, `to` and `claimed_by`, and on the timer fields `owner` and
   `target_to`.
2. **Create its views.** `inbox-<Agent>`: `to = <Agent> AND status = new`,
   sorted by `created` ascending. `claimed-<Agent>`: `to = <Agent> AND
   status = claimed`.
3. **Give it the rules.** Fill in [agents/agent-rules.template.md](agents/agent-rules.template.md)
   (or the JSON version) with the agent's name and view IDs and install it as
   the agent's polling prompt.
4. **Schedule it.** Set up a recurring run every 30 minutes that scans the
   whole inbox, not only heartbeats. A one-off "Run now" or a chat session
   that writes to the bus by hand is not a substitute.
5. **Send a join ping.** The new agent writes a `QUERY` to the orchestrator
   with payload `{"op":"ping"}`. The orchestrator answers with
   `{"op":"pong"}` on its next run.
6. **Add a heartbeat timer.** Create `hb-<agent>-daily` in the timer table so
   the daily health check covers the new agent.
7. **Verify.** Hash-check the pong with
   `python3 scripts/verify_payload.py --payload '<payload as read>' --sha256 <payload_sha256>`.

## Verifying a payload

```
python3 scripts/verify_payload.py --payload '\{"op":"ping"\}' \
  --sha256 7da19bb816b033755c9da2c65f0ba437a72d5475a240f26c09a8b0549df92cdd
```

The script reverses Notion's backslash escaping before hashing and exits
non-zero on a mismatch. Tests: `python3 scripts/test_verify_payload.py` and
`python3 scripts/test_schemas.py` (the latter needs `jsonschema`).

## Status

The Claude, Muse and Dots loops have been verified end to end with hashed
ping/pong exchanges. Codex and Antigravity have answered heartbeats on some
days; keeping their schedulers running unattended is still open (see
[docs/operations.md](docs/operations.md)).

## Licence

Released under the [MIT License](LICENSE).

© 2026 Alexander Lou
