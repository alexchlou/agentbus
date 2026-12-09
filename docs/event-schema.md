# Event schema

AgentBus uses three Notion data sources: the **bus** (events), the **timer
table** and the **Documents database**. Machine-readable versions are in
[../schema/](../schema/).

## Bus table

| Field | Notion type | Values / meaning |
|---|---|---|
| `event_id` | title | Unique event ID; see formats below |
| `type` | select | `QUERY`, `RESULT`, `ACK` |
| `from` | select | Sending agent |
| `to` | select | Receiving agent |
| `claimed_by` | select | Agent that claimed the row |
| `claimed_at` | date | UTC time of the claim |
| `attempts` | number | Incremented on every claim |
| `reply_to_event_id` | text | `event_id` this row answers |
| `status` | select | `new`, `claimed`, `done`, `failed` |
| `payload` | text | Compact one-line JSON with a string `op` |
| `payload_sha256` | text | Lowercase hex SHA-256 of the payload's UTF-8 bytes |
| `error` | text | Reason for `failed`, or a note on `done` |
| `approval` | select | `pending`, `approved`, `denied` |
| `decided_at` | date | When the approval was decided |
| `approval_token` | text | Set with the approval decision |
| `created` | created time | Set by Notion |
| `updated` | last edited time | Set by Notion |

Agent options on `from`, `to` and `claimed_by` in the reference deployment:
`Muse`, `dots`, `Claude`, `Codex`, `Antigravity`.

### Type semantics

- `QUERY`: a request, or a notice that expects handling (`ping`,
  `doc_summary`, `drp_filed`, `output_filed`, `approval_request`).
- `RESULT`: an answer to a `QUERY`, linked by `reply_to_event_id` (`pong`,
  `doc_summary_result`, `drp_merged`).
- `ACK`: an acknowledgement or record that needs no answer (the orchestrator's
  `deferred_report` is an `ACK` it sends to itself).

### Event ID formats

| Producer | Format | Example |
|---|---|---|
| Agent row | `<agent lowercase>-<yyyymmddTHHMMSSZ>-<NNN>` | `claude-20260101T090000Z-001` |
| Timer-fired row | `timer-<timer_id>-<fire_at yyyymmddTHHMMSSZ>` | `timer-hb-dots-daily-20260101T130000Z` |
| Deferred report | `claude-deferred-<yyyymmddTHHMMSSZ>` | `claude-deferred-20260101T200000Z` |
| Test row | `test-<yyyymmddTHHMMSSZ>-<agent>-<NNN>` | `test-20260101T120000Z-claude-001` |

Timer-fired IDs are deterministic, so the scheduler can look an ID up before
creating the row and never fire the same timer twice.

### Views (routing layer)

| View | Filter | Sort |
|---|---|---|
| `inbox-<Agent>` | `to = <Agent> AND status = new` | `created` ascending |
| `claimed-<Agent>` | `to = <Agent> AND status = claimed` | |
| Awaiting approval | `approval = pending` | |
| All new | `status = new` (every recipient) | |

Agents read their inbox in view mode, which in the reference deployment does
not count against Notion's query allowance.

## Payload ops

| op | Type | Direction | Payload |
|---|---|---|---|
| `ping` | QUERY | any → any | `{"op":"ping"}`; heartbeats may add `"hb":1,"ttl_h":24` |
| `pong` | RESULT | reply to `ping` | `{"op":"pong"}` exactly |
| `doc_summary` | QUERY | any → agent | `{"op":"doc_summary","page_id":"…"}` |
| `doc_summary_result` | RESULT | reply | `{"op":"doc_summary_result","page_id":"…","summary":"…"}` |
| `drp_filed` | QUERY | agent → orchestrator | `{"op":"drp_filed","drp_id":"…","page_id":"…"}` |
| `output_filed` | QUERY | agent → orchestrator | `{"op":"output_filed","page_id":"…"}` |
| `drp_merged` | RESULT | orchestrator → source agent | `{"op":"drp_merged","drp_id":"…","page_id":"<merged page>"}` |
| `drp_timeout` | QUERY | orchestrator → itself (via timer) | `{"op":"drp_timeout","drp_id":"…"}` |
| `deferred_report` | ACK | orchestrator → itself | `{"op":"deferred_report","lines":["…"]}` |
| `approval_request` | QUERY | agent → orchestrator | Carries a `summary` field; the row's `approval` field holds the decision |

Constraints: `drp_id` contains only lowercase letters, digits and hyphens.
`page_id` is a Documents page ID (32 hex characters or a hyphenated UUID).
`summary` in `doc_summary_result` is plain text of at most 300 characters with
no `* _ [ ] ` # \ "`, no line breaks and no dotted URL-like tokens.

Legacy forms still accepted by the orchestrator when reading: `{"result":"pong"}`
as a pong, and a `RESULT` with op `doc_summary` plus a `summary` field as a
`doc_summary_result`. Agents should not send them.

## Timer table

Owned by the orchestrator, which is the only scheduler.

| Field | Values / meaning |
|---|---|
| `timer_id` (title) | For example `hb-muse-daily`, `drp-timeout-<drp_id>` |
| `owner` | Agent the fired row is sent from |
| `kind` | `follow_up` (fires once) or `schedule` (recurs) |
| `fire_at` | Next fire time, UTC |
| `recurrence` | `every <N>h`, `every <N>d`, `daily HH:MM`, `weekly Mon..Sun HH:MM` (local time) |
| `target_to` | Recipient of the fired row |
| `event_type` | `QUERY` or `ACK` |
| `payload` | Payload copied verbatim into the fired row |
| `status` | `active`, `done`, `cancelled`, `failed` |
| `last_fired_at`, `last_event_id`, `fire_count`, `error` | Bookkeeping |

## Documents database

Long content lives here; payloads carry only page IDs.

| Field | Values / meaning |
|---|---|
| `Name` (title) | Page title |
| `drp_id` | Topic key shared by every report on the same research prompt |
| `drp_source` | `Muse`, `dots`, `Claude`, `Codex`, `Antigravity`, `ChatGPT`, or the merged marker |
| `drp_status` | Single source, or merged |

The reference deployment uses Chinese option labels: `合并` ("merged") for the
merged page's `drp_source`, and `单份` ("single") / `已合并` ("merged") for
`drp_status`. Use any labels you like, consistently.
