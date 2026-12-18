# Proposals

Design proposals and change specifications for pychonet, documented for review (maintainer
and/or external reviewers) before implementation. No code changes land from this folder
without an approved proposal.

Proposal IDs are stable and never reused. Status values:

| Status | Meaning |
|---|---|
| `Proposed` | Drafted, awaiting review / second opinion |
| `Approved` | Review complete, implementation queued |
| `Partially implemented` | Some items merged — see Notes for what remains |
| `Implemented` | Merged — link the commit here |
| `Rejected` | Not proceeding — record the rationale here |

## Index

| ID | Title | Status | Created | Notes |
|---|---|---|---|---|
| [001](001-bytes-edt-normalization.md) | Accept bytes EDT in `setMessage()` / `setMessages()` | Proposed | 2026-12-16 | Maintainer review positive; second opinion pending. Downstream compatibility audited against echonetlite_homeassistant. |
| [002](002-api-polish-items.md) | Small API polish items (getMessage contract, import placement, example scripts) | Proposed | 2026-12-16 | Three independently approvable fixes; zero behaviour change for working callers. |
| [003](003-reliability-findings.md) | Reliability findings (dead getIdentificationNumber, silent callback exceptions, CI gaps) | Proposed | 2026-12-16 | Direction-level only — each finding needs a design decision before it becomes an implementation spec. |
| [004](004-release-r-residual-items.md) | Residual items from #99 (Release R rev.4 / MRA 1.4.0) | Partially implemented | 2026-12-17 | R1 (dead-helper removal) and R5 (MRA version notes) merged as 097bb41 (#100, 2026-12-18). R2 awaits the list-decoder decision; R3 rides with the next release cut; R4 is a recorded known limitation. |

## Process

1. Proposals are drafted as self-contained documents (no repo access assumed) so they can be
   shared with reviewers verbatim.
2. On implementation, update the status here and add a CHANGES.txt entry.
3. This folder is reference material only — it is not shipped with the package
   (`[tool.setuptools] packages` covers `pychonet` and `pychonet.lib` only).