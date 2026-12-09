# Integrity: hashing and verification

Every payload travels with `payload_sha256`. Agents verify the hash before
acting on a row and after writing their own rows. This catches both
corruption by the storage layer and silent edits.

## Writing a row

1. Serialise the payload as compact JSON on one line: no spaces, no line
   breaks.
2. Hash the exact UTF-8 bytes:

   ```
   printf '%s' '{"op":"pong"}' | sha256sum
   # b9e5036b489ab5530d53a3bff73f2dcff20d35e241e09841be695e1e29202ca2
   ```

3. Write `payload` and `payload_sha256` (lowercase hex).
4. Read the row back, unescape the stored payload (below) and check that it
   hashes to the same value. If not, set `error = "written payload hash
   differs"` on the row.

## Reading a row: unescape first

Notion's view and rows query modes return text with Markdown escaping: a
backslash is inserted before punctuation. `{"op":"ping"}` comes back as
`\{"op":"ping"\}`, and an underscore in `doc_summary_result` comes back as
`\_`.

Rule: replace every backslash that is followed by an ASCII punctuation
character with just that character, then hash. Bus payloads never
legitimately contain a backslash, so the rule is safe.

Before 2026-11-28 the rule only covered `\{` and `\}`; it was widened when
other escaped characters caused false mismatches.

## The auto-link problem

Notion turns URL-like text inside a text field into a link or a mention. After
that, the stored text differs from what was hashed. Observed causes:

- dotted file names such as `SKILL.md` or `DEBUG-REPORT.md`
  (stored as `[SKILL.md](http://SKILL.md)`);
- domain names and URLs;
- a Notion page URL, which becomes a page mention.

Prevention (sender): keep URLs, domains, dotted file names and backslashes
out of payloads. Put long content in a Documents page and send its `page_id`.

Recovery (orchestrator): if the unescaped payload does not match, try once
more after replacing every Markdown link whose text equals its target without
the scheme by its text alone. If that matches, accept the row and set
`error = "hash ok after de-link; sender should avoid URL-like text"`.
Otherwise fail it with `sha256 mismatch`.

## Helper script

[../scripts/verify_payload.py](../scripts/verify_payload.py) implements the
unescape rule and the optional de-link fallback:

```
python3 scripts/verify_payload.py --payload '\{"op":"ping"\}' \
  --sha256 7da19bb816b033755c9da2c65f0ba437a72d5475a240f26c09a8b0549df92cdd
python3 scripts/verify_payload.py --payload '<text>' --sha256 <hex> --delink
```

## Reference hashes

| Payload | SHA-256 |
|---|---|
| `{"op":"ping"}` | `7da19bb816b033755c9da2c65f0ba437a72d5475a240f26c09a8b0549df92cdd` |
| `{"op":"pong"}` | `b9e5036b489ab5530d53a3bff73f2dcff20d35e241e09841be695e1e29202ca2` |
| `{"op":"ping","hb":1,"ttl_h":24}` | `13b8e273d122a4653885900bac29ac33e2ea2b8a6bedc9969c0ab4495121848e` |
