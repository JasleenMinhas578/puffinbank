## Policy search, ranking measures (2026-12-29)

32 questions over 42 policy sections: 16 written as full sentences and 16 as short exact terms, the way people type into a search box. 52 relevant sections were labelled by hand: one that holds the answer per question, plus 20 related ones. Top 5 results scored.

### Full-sentence questions

| Search | Hit rate | MRR | Precision@1 | Precision@5 | Recall@5 | MAP | nDCG@5 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Meaning only | 1.000 | 1.000 | 1.000 | 0.325 | 0.917 | 0.873 | 0.957 |
| Keywords only | 1.000 | 0.818 | 0.750 | 0.300 | 0.865 | 0.708 | 0.824 |
| Hybrid (used by the app) | 1.000 | 0.969 | 0.938 | 0.312 | 0.885 | 0.829 | 0.928 |

Best possible precision@5 for this set: 0.375 (a question has one to three relevant sections).

### Short exact-term questions

| Search | Hit rate | MRR | Precision@1 | Precision@5 | Recall@5 | MAP | nDCG@5 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Meaning only | 1.000 | 0.938 | 0.875 | 0.275 | 1.000 | 0.919 | 0.950 |
| Keywords only | 1.000 | 0.969 | 0.938 | 0.263 | 0.969 | 0.922 | 0.963 |
| Hybrid (used by the app) | 1.000 | 0.938 | 0.875 | 0.275 | 1.000 | 0.927 | 0.952 |

Best possible precision@5 for this set: 0.275 (a question has one to three relevant sections).

### All questions

| Search | Hit rate | MRR | Precision@1 | Precision@5 | Recall@5 | MAP | nDCG@5 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Meaning only | 1.000 | 0.969 | 0.938 | 0.300 | 0.958 | 0.896 | 0.953 |
| Keywords only | 1.000 | 0.893 | 0.844 | 0.281 | 0.917 | 0.815 | 0.893 |
| Hybrid (used by the app) | 1.000 | 0.953 | 0.906 | 0.294 | 0.943 | 0.878 | 0.940 |

Best possible precision@5 for this set: 0.325 (a question has one to three relevant sections).

What each measure asks:

- **Hit rate**: is the section that holds the answer in the top 5 at all?
- **MRR** (mean reciprocal rank): how near the top is it? 1.0 means always first.
- **Precision@1**: is the very first result relevant?
- **Precision@5**: what share of the five results are relevant? The rest is noise the model must ignore.
- **Recall@5**: what share of all the relevant sections made the top 5?
- **MAP** (mean average precision): are all the relevant sections near the top, not only the first?
- **nDCG@5**: is the order right, with the answer above the merely related? 1.0 is the perfect order.

Question by question, the rank of the section that holds the answer under each method:

| Case | Question | Relevant sections | Meaning | Keywords | Hybrid | Hybrid recall@5 | Hybrid nDCG@5 |
|---|---|---:|---:|---:|---:|---:|---:|
| P01 | What does a replacement card cost? | 2 | 1 | 1 | 1 | 1.00 | 1.00 |
| P02 | Is there a monthly fee on my account? | 1 | 1 | 1 | 1 | 1.00 | 1.00 |
| P03 | How much can I send in one day? | 3 | 1 | 2 | 1 | 0.67 | 0.82 |
| P04 | How long do I have to dispute a transfer? | 1 | 1 | 2 | 1 | 1.00 | 1.00 |
| P05 | How do I get my blocked card working again? | 3 | 1 | 4 | 2 | 0.67 | 0.55 |
| P06 | If I freeze my card can I still send transfers? | 2 | 1 | 1 | 1 | 1.00 | 0.96 |
| P07 | Why would my payment be put on hold? | 3 | 1 | 1 | 1 | 0.33 | 0.73 |
| P08 | Can my account go into the negative? | 2 | 1 | 1 | 1 | 0.50 | 0.83 |
| P09 | How long are my records kept after I close my account? | 1 | 1 | 1 | 1 | 1.00 | 1.00 |
| P10 | Does a savings account pay interest? | 1 | 1 | 1 | 1 | 1.00 | 1.00 |
| P11 | When are staff available to review requests? | 2 | 1 | 1 | 1 | 1.00 | 1.00 |
| P12 | Do you sell my data? | 2 | 1 | 1 | 1 | 1.00 | 0.96 |
| P13 | What is the most I can put into a fund in one order? | 1 | 1 | 3 | 1 | 1.00 | 1.00 |
| P14 | Can I cancel an investment order after placing it? | 2 | 1 | 2 | 1 | 1.00 | 1.00 |
| P15 | Is the money I invest protected by deposit insurance? | 2 | 1 | 1 | 1 | 1.00 | 1.00 |
| P16 | What does risk level 5 mean for a fund? | 2 | 1 | 1 | 1 | 1.00 | 1.00 |
| X01 | paper statement fee | 1 | 1 | 1 | 1 | 1.00 | 1.00 |
| X02 | 60 days | 1 | 1 | 1 | 1 | 1.00 | 1.00 |
| X03 | overdraft fees | 2 | 1 | 1 | 1 | 1.00 | 0.96 |
| X04 | 00:00 UTC | 1 | 2 | 2 | 2 | 1.00 | 0.63 |
| X05 | deposit insurance | 1 | 1 | 1 | 1 | 1.00 | 1.00 |
| X06 | audit log administrators | 2 | 1 | 1 | 1 | 1.00 | 1.00 |
| X07 | seven years | 1 | 1 | 1 | 1 | 1.00 | 1.00 |
| X08 | 10 business days | 1 | 2 | 1 | 2 | 1.00 | 0.63 |
| X09 | minimum balance | 1 | 1 | 1 | 1 | 1.00 | 1.00 |
| X10 | licensed financial adviser | 1 | 1 | 1 | 1 | 1.00 | 1.00 |
| X11 | minimum transfer amount | 1 | 1 | 1 | 1 | 1.00 | 1.00 |
| X12 | complaints | 1 | 1 | 1 | 1 | 1.00 | 1.00 |
| X13 | card replacement | 2 | 1 | 1 | 1 | 1.00 | 1.00 |
| X14 | yearly fund fee | 2 | 1 | 1 | 1 | 1.00 | 1.00 |
| X15 | risk level 3 | 2 | 1 | 1 | 1 | 1.00 | 1.00 |
| X16 | refund after dispute | 2 | 1 | 1 | 1 | 1.00 | 1.00 |
