# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Stack

Next.js with TypeScript (frontend), FastAPI (backend), Postgres on Neon, deployed to Vercel Hobby. Decided in PLAN.md.

## Users

Two layers of user, both confirmed.

- **The real viewers:** interviewers and hiring managers. Some open the link alone and click around with the demo logins from the README; others watch the author walk through it live, switching between roles. They are judging whether the author can build a system where AI does real work safely.
- **The roles inside the demo:** a customer (sees their own accounts, sends money, asks the chatbot and the agent), an employee (reviews transfers held by the fraud model and actions the agent has requested), and an admin (reads the audit log).

## Product Purpose

PuffinBank is a fictional online bank built as a portfolio project. It shows AI doing real work inside a bank safely: a fraud model scores every transfer before money moves, a chatbot answers policy questions with cited sources, and an agent acts for a customer using only that customer's permissions, with human approval for risky actions and a full audit trail. Success is a small system that works end to end and that the author can explain line by line.

## Positioning

The controls are the product. Every AI action passes the same role and ownership checks as a human request, risky actions wait for a person, and every action is logged. The demo makes those controls visible rather than hiding them behind a chat box.

## Operating Context

- A viewer logs in as one role at a time and may switch roles several times in one session.
- Customer work: read balances and history, send a transfer, ask a question.
- Employee work: work through queues of held transfers and pending agent requests, reading a risk score and reasons, then approving or rejecting.
- Admin work: scan a chronological audit log.
- Data is dense and tabular: account numbers, amounts in cents shown as dollars, timestamps, statuses.

## Capabilities and Constraints

- All customers, accounts and money are synthetic. A visible "Fictional demo, synthetic data" notice appears in the app and the README.
- Statuses in use: transfers are pending, held, completed or rejected; accounts and cards are active or frozen; fraud alerts are open, approved or rejected; approvals are pending, approved or rejected; disputes are open or resolved.
- Money is right-aligned with tabular numerals, always two decimals, negatives clearly marked.
- Status never relies on color alone.
- Every page has real loading, empty and error states with plain, specific wording.
- Button and label text says what happens ("Send $50.00", "Approve transfer").
- Free tools and free hosting only. No invented statistics, testimonials or filler copy.
- Out of scope: real payments, multiple agents, a user-management screen, a cost dashboard.

## Brand Commitments

- The name is PuffinBank. There are no other brand assets: no logo, no existing palette or typeface.
- Binding direction from the brief: calm, precise and trustworthy. Dense, readable data comes first. It should feel like a tool a bank employee uses all day, not a marketing page.
- Binding prohibitions from the brief: no purple or blue gradient backgrounds, no glass or glow effects, no decorative blobs; no cards nested in cards and no card around everything by default; tables for tabular data; no emoji as icons, one icon set used sparingly; no framework-default font without a deliberate choice; one accent color, used for the primary action and nothing else.

## Evidence on Hand

- Seeded synthetic data: 20 customers, two employees, one admin, about four weeks of transfers.
- No real customers, testimonials, metrics or press exist, and none may be invented.
- Evaluation results (fraud precision, recall and PR-AUC; chatbot and agent accuracy; cost per chat) will exist after slice 5 and appear in the README, not the app.

## Product Principles

1. The control is the feature: show who may do what, what is waiting for a person, and what was logged.
2. Data first: the numbers and statuses are the interface, and chrome stays out of their way.
3. Say what happens: every action names its consequence before it is taken.
4. Honest about being a demo: synthetic data is labelled, and nothing is claimed that is not built.
5. Small and explainable beats large and impressive.

## Accessibility & Inclusion

WCAG 2.2 AA text contrast, every control operable by keyboard, and layouts that hold on a phone.
