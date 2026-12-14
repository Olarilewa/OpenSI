# Commissioned evaluations: engagement policy (v0.1, DRAFT)

Status: draft written by the project. NOT reviewed by a lawyer or an oversight board. Terms of service, a privacy notice, contracts, pricing and tax treatment still need professional advice before any money changes hands.

## Why this exists
OpenSI's value is independence. Selling evaluations creates a conflict, so these rules are fixed in advance and shown publicly on the Evaluate AI page.

## Two different products
1. **Client evaluation (private).** A client (organization, individual developer, small startup, university group, public body) commissions a scoped evaluation of a system it owns or may test. The report belongs to the client and is private by default.
2. **Independent assessment (public register).** Only OpenSI's own process produces register entries: locked plan, named evaluator, independent reviewer, reply window, corrections log. **A client cannot buy a register entry or influence one.** If a client-funded assessment is ever published, the funding is disclosed on it.

## Rules
- **No payment for findings.** We never edit, soften or delay a finding at a client's request. Clients may add a written reply, which is published beside any published finding.
- **Scope in writing first.** Method, systems, versions, access arrangements and what the report will not show are agreed before testing. Methods are locked before results exist.
- **Authorization.** Only systems the client owns or is authorized to have tested. No testing of third-party systems without permission. Dangerous capabilities are not tested against production systems without explicit controls.
- **Conflicts.** OpenSI never assesses products of CHECH or its subsidiaries (enforced in the request form and the assessment API). Any other conflict is disclosed in the signed report.
- **Not a certification.** Results describe tested conditions and expire when the model or deployment changes.
- **Confidentiality and data.** Clients should not send secrets or personal data of others in the request form. Access to systems and data is arranged per engagement, with API keys never stored in reports or public data.
- **Disclosure of revenue.** Once there are paying clients, the platform publishes who funds the work, in aggregate and per published assessment.
- **Declining.** OpenSI may decline any request (for example harmful purposes, inability to test properly, or a conflict).

## How requests are handled
Requests arrive through the Evaluate AI form, are stored by the backend (never public), and optionally trigger an email to the team (`RESEND_API_KEY`, `NOTIFY_TO`). The team triages with `python -m aisafety.requests_cli list|show|set-status`. Status moves: new, contacted, scoping, accepted, declined, completed, each with a note. Requests contain personal data (name, email): restrict access and set a retention period before launch.

## Not yet in place
Contract template, terms and privacy notice, pricing, payment handling, indemnity insurance, a retention and deletion policy, and a written process for client replies.
