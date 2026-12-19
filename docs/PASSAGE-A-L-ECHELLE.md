# Scaling Relais: what holds, what breaks, what it costs

An independent GPT agent audited the architecture on 19 December 2026, read-only, on revision `9c5b3b9`. This page sums up its
report. **[Measured]** local experiment · **[Read]** from the code · **[Assumed]** projection or budget · **[Advice]** recommendation.

**Verdict.** Today Relais is fit for a pilot on fictional data. [Advice] It needs indexed search and precomputed months before 500
employees, configurable branches before a third site, and accounts and data separation before a second company.

## Measurements

[Measured] Brévane's exports were copied and renumbered to simulate larger companies. Times are medians of five requests, in
milliseconds, on a shared laptop, without network. They are not measurements of the hosted app or of many users at once.
The script that generated the larger companies is not in this repository, so these figures are not reproducible here.

| Employees simulated | Jobs | Database | Open a job | Search | Replay a month, Lyon | Replay a month, Paris |
|---|---:|---:|---:|---:|---:|---:|
| 150 | 34,112 | 23 MB | 2.0 | 71 | 243 | 892 |
| 300 | 68,224 | 47 MB | 1.9 | 162 | 551 | 2,043 |
| 500 | 113,714 | 79 MB | 2.5 | 264 | 701 | 3,734 |
| 1,500 | 341,120 | 239 MB | 2.2 | 839 | 1,857 | 9,913 |

## What holds

- **Billing rules are pure Python.** [Measured] Their 29 tests run without a database.
- **One connector per source system.** [Read] Paris and Lyon exports enter one shared model.
- **Opening a job takes about 2 ms** at every size tested, before users add entries. [Measured]
- **No write was lost** in runs of 320 ticket confirmations, up to 32 threads. [Measured]

## Five weak points

| Weak point | Where it breaks | Remedy [Advice] |
|---|---|---|
| Entries were erased at each restart | First restart [Measured] | Fixed after the audit for a single server: outside demo mode the working copy is kept. Migrations and tested backups are still missing |
| Branches are written in the code | Third branch: the import fails [Measured] | Move branches, rates and default owners to configuration |
| One writer at a time (SQLite) | A lock held over 5 s returns an error. At 32 threads, 95% of writes finish within 556 ms [Measured] | Shorter transactions, then PostgreSQL once several servers must write |
| Search reads every job | Over 250 ms at 500 employees, 3.07 s with four searches at once [Measured] | Text index, direct access by job number, pagination |
| The monthly replay is computed on demand | Over 2 s from about 4,400 jobs a month in one branch [Measured] | Precompute closed months |

The 250 ms and 2 s limits are targets chosen by the auditor. [Assumed]

## Missing before several companies share one instance

[Read] No company key in the data, no real accounts, tracking links that never expire, and no tamper-proof audit log. Since the
audit, the server reserves approvals for accounting, but it still trusts the name it is given. [Advice] Start with one database per company, chosen by the server, and test two companies that use the same job numbers.

## Costs

- **AI model: about $0.006 to $0.008 per dictation.** [Assumed] 1,500 to 2,500 input tokens and 300 output tokens, at the public
  price of Claude Sonnet 5.5 ($2 and $10 per million). At one dictation per completed job, that is $13 to $18 a month for 150
  employees and $44 to $58 for 500, before tax, hosting and human review. No real bill was measured.
- **Another trade: 15 to 26 person-days.** [Assumed] For a separate pilot with documented exports, sample invoices and a contact on
  site. It leaves out shared hosting, writing into accounting software and real payments.

## Roadmap [Advice]

1. **A real pilot, one company.** Accounts and roles, backups and migrations, less data sent to the AI model.
2. **More volume, more branches.** Branches as configuration, indexed search, precomputed months.
3. **Several companies.** One database each, separate secrets, audit log. PostgreSQL if several servers must write.
