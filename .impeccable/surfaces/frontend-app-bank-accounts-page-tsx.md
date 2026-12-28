---
version: 1
slug: "frontend-app-bank-accounts-page-tsx"
primary_target: "frontend/app/(bank)/accounts/page.tsx"
related_targets: []
---

# Customer accounts and transfers

Scope: `/accounts` (accounts, history, Send money), and by extension every Operate page of PuffinBank. Mode: Operate.

Audience and job: a viewer logged in as a demo customer reads balances and history and sends a transfer. Interviewers judge whether the money handling is precise and safe.

## Direction contract

THESIS: Every money movement reads like a cheque you are about to sign: an exact figure, the sum in words, one blue signature. Refuses the white-cards fintech dashboard.

OWN-WORLD: Safety Paper. Cool pale green ground (#EEF3EF), near-white surfaces, green-black ink, a deep ink-green top bar, hairline rules, near-square corners. Libre Franklin for text, Source Code Pro for account numbers and references. Signature blue (#1F3FBF) on the primary action only. Statuses are icon plus word plus color; a held or rejected row tints its whole row while columns stay fixed. Every record carries a TR- reference. Amounts share one right-aligned column.

STORY: The viewer sees what they have, sees what happened, and sends money knowing exactly what will leave the account and what remains.

FIRST VIEWPORT: Top bar with wordmark, navigation, demo notice and user. Left column: accounts table, then history table newest first. Right column, 400px: the Send money form with the boxed amount, the amount in words beneath it, the balance after, and the blue "Send $250.00" button.

FORM: Cheques and deposit slips, candidate 3 of 7 on the grounded list. seed:46f8659c18b28a67. Signature move: the amount written out in words wherever money is about to move. Motion: 160ms state transitions only.

FINISH: unreviewed and undocumented is unfinished; this build ends with the finish review, the verdict, DESIGN.md, and every shipping raster carrying its provenance

Unresolved: the design audit and DESIGN.md are scheduled for slice 5, per PLAN.md.
