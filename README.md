# trace-claim — Claim & Evidence Chain Tracker

Record the provenance, evidence, and verification status of every conclusion — making knowledge traceable and auditable.

## Why This Tool

In any collaborative environment, new conclusions, experimental results, rules, and project statuses appear every day. Without source tracking, it quickly becomes impossible to tell which claims have been verified, which were casual remarks, and which are outdated. `trace-claim` solves this: every claim is bound to evidence, and every trace report provides an evidence-sufficiency assessment.

Zero external dependencies — pure Python standard library.

## Quick Start

```bash
# Record a claim
python3 trace_claim.py claim "Author Name" "Claim content here" "tag1,tag2"

# Add evidence to a claim
python3 trace_claim.py evidence <claim_id> "Source" "source_type" "Evidence content"

# View trace report
python3 trace_claim.py trace <claim_id>

# List claims (filter by status or tag)
python3 trace_claim.py list [status] [tag]

# Global overview
python3 trace_claim.py summary
```

**Source types:** `observation` | `file` | `reference` | `test_result`

**Claim statuses:** `claimed` | `verified` | `disputed` | `withdrawn`

## Features

- Pure Python standard library, zero external dependencies
- Data persisted to JSON — human-readable and auditable
- Dual interface: CLI and Python API
- Automatic evidence-sufficiency assessment (based on source diversity)
- Simple and composable: fits into scripts, CI pipelines, or research workflows

## File Structure

```
trace-claim/
├── trace_claim.py      # Core library + CLI
├── claims_store.json   # Data store (auto-generated)
├── README.md           # This file
├── LICENSE             # MIT
├── pyproject.toml      # Package metadata
└── .gitignore
```

## Use Cases

- Recording provenance of public decisions
- Tracking verification chains of experimental results
- Auditing who said what and when, with what evidence
- Pre-publication checks: does a claim have sufficient evidence?

## License

MIT — see LICENSE.
