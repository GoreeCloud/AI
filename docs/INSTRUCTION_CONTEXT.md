# AI-OS local instruction-context admission (development)

This first, deliberately non-operational server component validates a fixed
root/discovery context received in memory from an independently authorized
owner-side adapter. It does not directly acquire documents, use the network, invoke a
provider, change prompts, create a tool grant or add an API route. Do not
pass request-supplied paths, snapshots or pins to it. Do not serialize the
LocalContext object, its records or their private content into logs, API
responses, test data, public repositories or external provider context.

The approved manifest is an independently pinned JSON schema version 1 with
exactly the six root and two discovery record names (see
server/app/instruction_context.py) and SHA-256 digests. It is a **separate
context-admission manifest**, not the UCLI AI-OS wiki inventory and not
a competing canonical policy. It cannot be generated automatically from
observed drift. Use existing qualified UCLI/owner-scoped acquisition and
verification rather than introducing another filesystem or cloud CLI.
No live acquisition transport, real manifest, private document bytes or
runtime registration is included here.

The fixed order loads the root Directive, roles reference and remaining root
records before the master index and agent discovery reference. Scope labels
preserve owning authority but are not access grants. All contents require
independent authorization and policy enforcement; reference text cannot
override runtime permissions or become automatic provider instructions.
No repository-local/task-specific discovery or semantic conflict resolution
is claimed. The component fails closed on missing/extra records, duplicate
manifest keys, invalid schema/pin, changed bytes, unsafe names, invalid UTF-8,
empty or oversized content. Bounds: 8 KiB manifest, 512 KiB per record,
2 MiB aggregate. Returns immutable ordered local references and an aggregate
summary only; no stale success cache. Caller must provide a quiescent
owner-approved snapshot, not a concurrent untrusted object.

## Owner-side acquisition contract

The internal acquire_local_context function requires explicit boolean owner
approval, an independently pinned manifest and a trusted bounded reader.
The manifest and all eight expected digests are validated before any read.
The reader receives only fixed relative record names in the required order
and the remaining per-record/aggregate byte allowance. Every returned record
is verified immediately; on drift, invalid content, oversized response or
reader failure, stop without retry or returning partial context. Reader
errors are replaced with the generic refusal. Recovery requires a new full
read under the same approved pin. No permission or model access is granted.

The callback is a trusted internal dependency, not a public API input or
sandbox. It must independently enforce authorization, source identity,
scope, byte limits before allocation, timeout and cancellation. This
component alone cannot preempt a blocked reader. The actual OpenCloud/UCLI
binding and explicitly approved real context pins remain unqualified.

Synthetic checks (no dependencies beyond stdlib):
```sh
cd server
python3 -B -m unittest discover -s tests -p test_instruction_context.py -v
```

Later acceptance requires a qualified read-only acquisition adapter, separate
approved context pins, applicable repository instruction inheritance, a
local-only review/selection boundary, deny-first policy and consent,
cancellation, resource limits, and independently verified MIPS integration.
Do not automatically append private authority text to a model prompt.
This development component is not a deployed autonomous agent or a grant
of remote execution. Existing agent-plan and agent-run behavior is unchanged.
