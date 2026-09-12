# ores-dnd agent instructions

Read and follow `ORESoftware/my-ai/AGENTS.md` and `ORESoftware/my-ai/SHARED.md` before repository or fleet work.

Repository-specific invariants:

1. `contracts/main.tsp` and `contracts/authored.schema.json` are independent human-authored authorities. Never generate one from the other and commit it as authority.
2. Run `tjsv check` fail-closed before merging contract changes.
3. Every runtime must consume the shared `ores.dnd/v1` semantics and conformance fixtures, including the `DndSessionTrace` corpus (edit `scripts/gen-traces.py`, never the generated JSON); runtime-specific UI APIs may differ. The state machine and policy order are specified in `docs/DESIGN.md`.
4. Never emit dragged `data` into logs, traces, analytics, crash reports, or form telemetry.
5. Storage/form side effects must pass through explicit opt-in adapters; decoding a drop never mutates application state by itself.
6. Prefer zed-pkg dependency edges from `*-pub-lib-core` and keep per-app wiring thin.

<!-- BEGIN ores-agents-pointer: managed by ORESoftware/my-ai; edit there, not here -->

## Canonical agent instructions

Before doing anything else in this repository, also read:

    .ores/agents/AGENTS.md

That path is a symlink to `~/codes/oresoftware/my-ai/AGENTS.md`, whose canonical copy is
<https://github.com/ORESoftware/my-ai/blob/main/AGENTS.md>.

It exists at a fixed path *inside* the repository because some agents cannot walk up past
the repository root, so machine-wide instructions one or more directories above are
invisible to them. This pointer plus that path make the same file reachable from a working
directory anywhere in the tree.

The symlink is deliberately **not committed**: it names an absolute path that is only valid
on a machine with `~/codes/oresoftware/my-ai` checked out, so committing it would produce a
broken link for everyone else and for CI. `.ores/` is git-ignored for that reason. If
`.ores/agents/AGENTS.md` is missing on your machine, create it with:

    mkdir -p .ores/agents
    ln -sfn "$HOME/codes/oresoftware/my-ai/AGENTS.md" .ores/agents/AGENTS.md

or run `~/codes/oresoftware/my-ai/scripts/link-repo-agents.sh` once to do it for every git
repository under `~/codes`, and `--check` to verify them.

A missing `.ores/agents/AGENTS.md` is a setup gap on the reader's machine, never a reason to
skip the canonical instructions: fetch them from the URL above instead.

<!-- END ores-agents-pointer -->
