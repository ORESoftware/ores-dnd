# Changelog

All notable changes to `ores-dnd`. The protocol tag stays `ores.dnd/v1`; every
entry below is additive or tightens what was already invalid.

## Unreleased

### Contract
- 160 generated boundary/adversarial probe instances
  (`scripts/gen-scalar-probes.py`): every scalar's length and charset edges,
  astral-plane code-point counting, int32 edges, array bounds at N and N+1,
  explicit `null` for optional properties. Scalar verdicts are derived from
  the authored schema itself; both authorities and all three runtimes agree.
- Runtimes: an explicit JSON `null` for an optional property is refused
  (Rust `wire::non_null` on every `Option` field; Dart `_rejectUnknown`) —
  previously Rust and Dart treated it as absence, unlike the schema.
- Bounded scalars in both authorities: `SafeId` (ids), `ProtocolId`,
  `MediaType` / `MediaTypePattern` (canonical lowercase, no parameters),
  `Traceparent` (W3C), `ErrorCode` (kebab-case); array bounds on operations,
  kinds, items, media patterns and trace steps; `data ≤ 1 048 576` chars.
- `DndDropPolicy`, `DndRejectCode`, the session state machine
  (`DndSessionInput` → `DndSessionSnapshot`) and `DndSessionTrace`.
- `itemCount` bounds stated in both authorities (fixes the parity finding on
  the first release).

### Runtimes
- Every JSON document crossing the WASM ABI (`evaluate_policy_json`,
  `negotiate_operation_json`, `replay_trace_json`, `validate_*`,
  `WasmDndSession.apply`) and every `decodeDeclaration` call (Rust, TypeScript,
  Dart) is refused above `DECLARATION_JSON_MAX_BYTES` (4 MiB, UTF-8) before it
  is parsed; `negotiate_operation_json` also enforces the 3-operation bound and
  `replay_trace_json` the trace's structural rules.
- Rust: `ores-dnd-core` modularised (`envelope`, `policy`, `session`, `ports`,
  `bindings`, `corpus`, `wire`); new `ores-dnd-mash`, `ores-dnd-leptos`,
  `ores-dnd-dioxus`; `ores-dnd-wasm` session ABI.
- TypeScript: `policy`, `session`, `corpus`, `dom`, `pointer`, `htmx`, `wasm`,
  `wire` modules.
- Dart/Flutter: `ores_dnd` policy/session/corpus/wire; `ores_dnd_flutter`
  controller-driven widgets.

### MASH endpoint hardening
- `RouterOptions`: body limit (413), bounded `dragId` replay window + durable
  `already_committed` (409 `duplicate-drag`), `HX-Request` requirement (403
  `missing-hx-request`), `Cache-Control: no-store`.

### Enforcement
- tjsv runtime-conformance gate (`npm run conformance`) across all three
  languages, retained as a CI artifact; 23 session traces replayed by every
  core; 136-instance corpus.

## 0.1.0 — 2026-09-11
- First release: codec, ports and DataTransfer/Flutter adapters (PR #1).
