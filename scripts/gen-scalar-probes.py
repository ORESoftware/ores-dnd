#!/usr/bin/env python3
"""Generate boundary and adversarial probe instances for the contract corpus.

Every probe is written under contracts/instances/<Decl>/{valid,invalid}/probe-*.json
and is therefore judged by *both* schema authorities (tjsv parity) and by every
runtime decoder (Rust, TypeScript, Dart) through the conformance harness. The
verdict for a scalar probe is computed here from the authored JSON Schema's own
`pattern` / `minLength` / `maxLength` — so a probe whose verdict disagrees with
what the runtimes do is a real finding, never an authoring slip.

Regenerate with `python3 scripts/gen-scalar-probes.py`; it is idempotent and
removes stale `probe-*.json` files first.
"""
import glob, json, os, re, sys

ROOT = os.path.join(os.path.dirname(__file__), "..")
INSTANCES = os.path.join(ROOT, "contracts", "instances")
SCHEMA = json.load(open(os.path.join(ROOT, "contracts", "authored.schema.json")))["$defs"]

def scalar_verdict(decl, value):
    d = SCHEMA[decl]
    if not isinstance(value, str):
        return False
    n = len(value)  # Python len() counts code points, like JSON Schema
    if "minLength" in d and n < d["minLength"]: return False
    if "maxLength" in d and n > d["maxLength"]: return False
    return re.fullmatch(d["pattern"].lstrip("^").rstrip("$"), value) is not None

# ---------------------------------------------------------------------------
# Scalars: (slug, value). The verdict is derived from the schema.
# ---------------------------------------------------------------------------
SCALARS = {
    "SafeId": [
        ("one-char", "a"),
        ("len-128", "a" * 128),
        ("len-129", "a" * 129),
        ("all-punctuation-classes", "a._:-b"),
        ("leading-dot", ".a"),
        ("leading-underscore", "_a"),
        ("leading-colon", ":a"),
        ("trailing-hyphen", "a-"),
        ("space-inside", "a b"),
        ("tab-inside", "a\tb"),
        ("newline-inside", "a\nb"),
        ("slash", "a/b"),
        ("non-ascii-letter", "é"),
        ("astral-symbol", "a😀"),
        ("nul-byte", "a\u0000b"),
        ("html-angle", "a<b>"),
        ("percent-encoded", "a%20b"),
        ("only-digits", "0123456789"),
    ],
    "ProtocolId": [
        ("v1", "ores.dnd/v1"),
        ("v999", "ores.dnd/v999"),
        ("v1000", "ores.dnd/v1000"),
        ("v0", "ores.dnd/v0"),
        ("v01", "ores.dnd/v01"),
        ("dot-unescaped", "ores_dnd/v1"),
        ("dot-any-char", "oresXdnd/v1"),
        ("trailing-space", "ores.dnd/v1 "),
        ("leading-space", " ores.dnd/v1"),
        ("uppercase", "ORES.DND/V1"),
        ("no-version", "ores.dnd/v"),
        ("empty", ""),
    ],
    "MediaType": [
        ("shortest", "a/b"),
        ("len-255", "a" * 128 + "/" + "b" * 126),
        ("type-len-128", "a" * 128 + "/b"),
        ("subtype-len-128", "a/" + "b" * 128),
        ("vendor-tree", "application/vnd.ores.dnd+json"),
        ("all-token-chars", "a!#$&^_.+-0/b!#$&^_.+-9"),
        ("uppercase-type", "Text/plain"),
        ("uppercase-subtype", "text/Plain"),
        ("wildcard-subtype", "text/*"),
        ("wildcard-type", "*/plain"),
        ("parameters", "text/plain;charset=utf-8"),
        ("space", "text/ plain"),
        ("leading-dot-type", ".text/plain"),
        ("leading-dot-subtype", "text/.plain"),
        ("no-slash", "textplain"),
        ("two-slashes", "text/plain/extra"),
        ("empty-type", "/plain"),
        ("empty-subtype", "text/"),
        ("unicode", "text/plaín"),
    ],
    "MediaTypePattern": [
        ("exact", "text/plain"),
        ("wildcard", "text/*"),
        ("wildcard-longest-type", "a" * 128 + "/*"),
        ("wildcard-type-too-long", "a" * 129 + "/*"),
        ("wildcard-both", "*/*"),
        ("wildcard-type", "*/plain"),
        ("wildcard-with-suffix", "text/*x"),
        ("wildcard-with-prefix", "text/x*"),
        ("double-wildcard", "text/**"),
        ("uppercase-wildcard", "TEXT/*"),
        ("parameters-wildcard", "text/*;q=1"),
        ("bare-wildcard", "*"),
        ("regex-dot", "text/."),
    ],
    "Traceparent": [
        ("version-00", "00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01"),
        ("version-ff", "ff-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-00"),
        ("uppercase-hex", "00-4BF92F3577B34DA6A3CE929D0E0E4736-00F067AA0BA902B7-01"),
        ("trace-id-31-hex", "00-4bf92f3577b34da6a3ce929d0e0e473-00f067aa0ba902b7-01"),
        ("trace-id-33-hex", "00-4bf92f3577b34da6a3ce929d0e0e47366-00f067aa0ba902b7-01"),
        ("span-id-15-hex", "00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b-01"),
        ("flags-1-hex", "00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-1"),
        ("non-hex", "00-4bf92f3577b34da6a3ce929d0e0e473g-00f067aa0ba902b7-01"),
        ("trailing-field", "00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01-xx"),
        ("spaces", "00 4bf92f3577b34da6a3ce929d0e0e4736 00f067aa0ba902b7 01"),
        ("empty", ""),
    ],
    "ErrorCode": [
        ("one-char", "x"),
        ("digit-first", "0-fail"),
        ("len-64", "a" * 64),
        ("len-65", "a" * 65),
        ("trailing-hyphen", "a-"),
        ("leading-hyphen", "-a"),
        ("uppercase", "Commit-Failed"),
        ("underscore", "commit_failed"),
        ("space", "commit failed"),
        ("dot", "commit.failed"),
        ("unicode", "commité"),
        ("empty", ""),
    ],
}

# ---------------------------------------------------------------------------
# Objects: (slug, verdict, value). Verdicts follow the authored schema.
# ---------------------------------------------------------------------------
def item(**kw):
    d = {"kind": "text", "mediaType": "text/plain", "data": "hello"}
    d.update(kw)
    return d

def envelope(**kw):
    e = {"protocol": "ores.dnd/v1", "dragId": "drag-0001", "sourceRuntime": "typescript-webview",
         "allowedOperations": ["copy"], "items": [item()]}
    e.update(kw)
    return e

def policy(**kw):
    p = {"targetId": "zone-a", "allowedOperations": ["copy"], "acceptedKinds": ["text"]}
    p.update(kw)
    return p

ASTRAL = "\U0001F600"  # one code point, two UTF-16 units, four UTF-8 bytes

OBJECTS = {
    "DndItem": [
        ("name-255-astral", True, item(name=ASTRAL * 255)),
        ("name-256-astral", False, item(name=ASTRAL * 256)),
        ("name-empty", False, item(name="")),
        ("data-empty", True, item(data="")),
        ("data-astral", True, item(data=ASTRAL * 3)),
        ("kind-uppercase", False, item(kind="Text")),
        ("media-type-uppercase", False, item(mediaType="Text/Plain")),
        ("data-not-string", False, item(data=123)),
        ("name-null", False, item(name=None)),
    ],
    "DndEnvelope": [
        ("operations-3", True, envelope(allowedOperations=["copy", "move", "link"])),
        ("operations-4-duplicates", False, envelope(allowedOperations=["copy", "copy", "copy", "copy"])),
        ("operations-empty", False, envelope(allowedOperations=[])),
        ("items-64", True, envelope(items=[item()] * 64)),
        ("items-65", False, envelope(items=[item()] * 65)),
        ("drag-id-128", True, envelope(dragId="d" * 128)),
        ("drag-id-129", False, envelope(dragId="d" * 129)),
        ("source-runtime-unsafe", False, envelope(sourceRuntime="web view")),
        ("form-id-unsafe", False, envelope(formId="form x")),
        ("form-id-null", False, envelope(formId=None)),
        ("traceparent-uppercase", False, envelope(traceparent="00-4BF92F3577B34DA6A3CE929D0E0E4736-00F067AA0BA902B7-01")),
        # NB: a top-level DndEnvelope is decoded *semantically* by every runtime
        # (docs/DESIGN.md), so "ores.dnd/v2" is a contract-valid instance the
        # runtimes reject on purpose; it is probed structurally through
        # DndSessionInput below instead.
        ("protocol-v1000", False, envelope(protocol="ores.dnd/v1000")),
        ("items-not-array", False, envelope(items={"kind": "text"})),
        ("extra-nested-property", False, envelope(items=[dict(item(), extra=1)])),
    ],
    "DndDropPolicy": [
        ("max-items-1", True, policy(maxItems=1)),
        ("max-items-64", True, policy(maxItems=64)),
        ("max-items-0", False, policy(maxItems=0)),
        ("max-items-65", False, policy(maxItems=65)),
        ("max-items-float", False, policy(maxItems=1.5)),
        ("max-items-string", False, policy(maxItems="3")),
        ("max-total-bytes-int32-max", True, policy(maxTotalBytes=2147483647)),
        ("max-total-bytes-int32-overflow", False, policy(maxTotalBytes=2147483648)),
        ("max-total-bytes-0", False, policy(maxTotalBytes=0)),
        ("max-total-bytes-negative", False, policy(maxTotalBytes=-1)),
        ("media-types-64", True, policy(acceptedMediaTypes=["text/*"] * 64)),
        ("media-types-65", False, policy(acceptedMediaTypes=["text/*"] * 65)),
        ("media-types-empty", False, policy(acceptedMediaTypes=[])),
        ("media-types-wildcard-type", False, policy(acceptedMediaTypes=["*/plain"])),
        ("kinds-4", True, policy(acceptedKinds=["text", "uri", "json", "bytes"])),
        ("kinds-5-duplicates", False, policy(acceptedKinds=["text"] * 5)),
        ("kinds-empty", False, policy(acceptedKinds=[])),
        ("operations-4-duplicates", False, policy(allowedOperations=["copy"] * 4)),
        ("target-id-128", True, policy(targetId="z" * 128)),
        ("target-id-129", False, policy(targetId="z" * 129)),
        ("form-id-unsafe", False, policy(formId="form x")),
    ],
    "DndTelemetryEvent": [
        ("item-count-0", True, {"phase": "drag-start", "dragId": "drag-0001", "sourceRuntime": "flutter", "itemCount": 0}),
        ("item-count-int32-max", True, {"phase": "drop", "dragId": "drag-0001", "sourceRuntime": "flutter", "itemCount": 2147483647}),
        ("item-count-negative", False, {"phase": "drop", "dragId": "drag-0001", "sourceRuntime": "flutter", "itemCount": -1}),
        ("item-count-int32-overflow", False, {"phase": "drop", "dragId": "drag-0001", "sourceRuntime": "flutter", "itemCount": 2147483648}),
        ("item-count-float", False, {"phase": "drop", "dragId": "drag-0001", "sourceRuntime": "flutter", "itemCount": 1.5}),
        ("phase-unknown", False, {"phase": "drag-hover", "dragId": "drag-0001", "sourceRuntime": "flutter", "itemCount": 1}),
        ("target-id-unsafe", False, {"phase": "drop", "dragId": "drag-0001", "sourceRuntime": "flutter", "itemCount": 1, "targetId": "zone a"}),
    ],
    "DndDropResult": [
        ("error-code-64", True, {"dragId": "drag-0001", "accepted": False, "errorCode": "e" * 64}),
        ("error-code-65", False, {"dragId": "drag-0001", "accepted": False, "errorCode": "e" * 65}),
        ("error-code-uppercase", False, {"dragId": "drag-0001", "accepted": False, "errorCode": "Commit-Failed"}),
        ("accepted-string", False, {"dragId": "drag-0001", "accepted": "true"}),
        ("operation-unknown", False, {"dragId": "drag-0001", "accepted": True, "operation": "teleport"}),
    ],
    "DndSessionSnapshot": [
        ("error-code-not-reject-code", False, {"state": "cancelled", "dragId": "drag-0001", "errorCode": "commit-failed"}),
        ("state-unknown", False, {"state": "hovering"}),
        ("drag-id-unsafe", False, {"state": "dragging", "dragId": "drag 1"}),
    ],
    "DndSessionInput": [
        ("preferred-operation-unknown", False, {"kind": "enter", "targetId": "zone-a", "policy": policy(), "preferredOperation": "teleport"}),
        ("target-id-unsafe", False, {"kind": "leave", "targetId": "zone a"}),
        ("policy-invalid-nested", False, {"kind": "enter", "targetId": "zone-a", "policy": policy(maxItems=0)}),
        ("envelope-invalid-nested", False, {"kind": "start", "envelope": envelope(dragId="")}),
        ("envelope-other-major-structural", True, {"kind": "start", "envelope": envelope(protocol="ores.dnd/v3")}),
    ],
    "DndSessionTrace": [
        ("description-512", True, {"id": "t", "description": "d" * 512, "inputs": [{"kind": "cancel"}], "expected": [{"state": "idle"}]}),
        ("description-513", False, {"id": "t", "description": "d" * 513, "inputs": [{"kind": "cancel"}], "expected": [{"state": "idle"}]}),
        ("description-512-astral", True, {"id": "t", "description": ASTRAL * 512, "inputs": [{"kind": "cancel"}], "expected": [{"state": "idle"}]}),
        ("id-128", True, {"id": "i" * 128, "inputs": [{"kind": "cancel"}], "expected": [{"state": "idle"}]}),
        ("id-129", False, {"id": "i" * 129, "inputs": [{"kind": "cancel"}], "expected": [{"state": "idle"}]}),
        ("id-uppercase", False, {"id": "Trace", "inputs": [{"kind": "cancel"}], "expected": [{"state": "idle"}]}),
        ("steps-256", True, {"id": "t", "inputs": [{"kind": "cancel"}] * 256, "expected": [{"state": "idle"}] * 256}),
        ("steps-257", False, {"id": "t", "inputs": [{"kind": "cancel"}] * 257, "expected": [{"state": "idle"}] * 257}),
        ("inputs-empty", False, {"id": "t", "inputs": [], "expected": [{"state": "idle"}]}),
        ("expected-empty", False, {"id": "t", "inputs": [{"kind": "cancel"}], "expected": []}),
        ("expected-invalid-nested", False, {"id": "t", "inputs": [{"kind": "cancel"}], "expected": [{"state": "idle", "dragId": ""}]}),
    ],
}

def write(decl, lane, slug, value):
    d = os.path.join(INSTANCES, decl, lane)
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, f"probe-{slug}.json"), "w") as f:
        json.dump(value, f, ensure_ascii=False)
        f.write("\n")

def main():
    for stale in glob.glob(os.path.join(INSTANCES, "*", "*", "probe-*.json")):
        os.remove(stale)
    counts = {"valid": 0, "invalid": 0}
    for decl, probes in SCALARS.items():
        seen = set()
        for slug, value in probes:
            assert slug not in seen, (decl, slug); seen.add(slug)
            lane = "valid" if scalar_verdict(decl, value) else "invalid"
            write(decl, lane, slug, value); counts[lane] += 1
    for decl, probes in OBJECTS.items():
        seen = set()
        for slug, ok, value in probes:
            assert slug not in seen, (decl, slug); seen.add(slug)
            lane = "valid" if ok else "invalid"
            write(decl, lane, slug, value); counts[lane] += 1
    print(f"wrote {counts['valid']} valid + {counts['invalid']} invalid probes")

if __name__ == "__main__":
    main()
