# How we worked with AI agents

```mermaid
flowchart TD
    H["Human team<br/>decides scope, arbitrates, submits"]
    P["Pilot session · Claude<br/>splits work, reconciles reports, integrates, commits"]
    H <--> P
    RAW["Brévane raw exports<br/>CSV, JSONL, memos, interviews"]

    subgraph D["1 · Understand the data"]
        E1["Round 1 · 4 Claude agents<br/>cash, field, interviews, messages"]
        E2["Round 2 · 5 Claude agents<br/>P&L, customers, capacity, weak signals"]
        DEV["...including 1 devil's advocate<br/>hunts dataset traps, downgrades our own findings"]
        R["2 Claude research agents<br/>levers elsewhere, levers at Brévane"]
        E1 --> E2
        E2 --- DEV
        E2 --> R
    end

    subgraph C["2 · Challenge the idea"]
        G1["GPT reviewer<br/>re-reads our research"]
        J["2 simulated GPT jurors, 3 review rounds<br/>62 and 64 at first, 75 and 76 at the end"]
        X["Second Claude session<br/>contradicts the pitch"]
    end

    SPEC["SPEC.md · one shared contract<br/>API shapes, interfaces, acceptance criteria"]

    subgraph B["3 · Build in parallel, tests first"]
        LA["Lot A · Claude<br/>database, rules, replay"]
        LB["Lot B · Claude<br/>AI and API"]
        LC["Lot C · Claude<br/>screens"]
        LD["Lot D · Claude<br/>image, CI, docs"]
    end

    INT["Integration by the pilot session"]
    QA["GPT reviewer<br/>code review and end-to-end tests"]
    LIVE["Hosted app"]

    RAW --> E1
    P --> D
    D -->|written reports and scripts| C
    C -->|objections| P
    P --> SPEC
    SPEC --> LA & LB & LC & LD
    LA & LB & LC & LD --> INT
    INT --> QA
    QA -->|defects| INT
    INT --> AUD["GPT auditor, read-only<br/>architecture and scaling"]
    AUD -->|weak points| INT
    INT --> LIVE
```

## Who did what

| Stage | Agents | Output | Why this choice |
|---|---|---|---|
| Pilot | 1 Claude session, all day | Task split, arbitration, integration, commits | One place where decisions are made, so parallel agents never negotiate with each other |
| Data, round 1 | 4 Claude agents | One report each: cash, field work, interviews, messages | Four angles on the same exports, read independently |
| Data, round 2 | 5 Claude agents, one of them a devil's advocate | P&L, customers, capacity, weak signals, dataset traps | Round 1 findings were too flattering. One agent had a single job: prove them wrong |
| Research | 2 Claude agents | What else can be automated, and what pays | Scope the product before writing code |
| Outside view | 1 GPT agent | Review of our research | A different model family does not share the same blind spots |
| Simulated jury | 2 GPT agents | Scores and objections over three review rounds | 62 and 64 on the first pitch, 75 and 76 on the last one |
| Contradiction | 1 second Claude session | Counter-arguments to the pitch | Keep the pilot from defending its own idea |
| Build | 4 Claude agents, one lot each | Data and rules, AI and API, screens, delivery | Separate folders, one written contract, no shared files |
| Review | 1 GPT agent | Independent review: new dictations, recomputed invoices, README claims ([findings](REVUE.md)) | The model that wrote the code does not sign it off |
| Architecture audit | 1 GPT agent, read-only | Load measurements and weak points ([summary](PASSAGE-A-L-ECHELLE.md)) | Know what breaks first before anyone asks |

The juror scores come from simulated jurors reading a pitch. They measured our progress, they say nothing about
the real jury.

## What kept it honest

- **Specification, then tests, then code.** The four lots build from [`SPEC.md`](../SPEC.md). Each lot writes its
  tests from that file, watches them fail, then implements. Departures are logged in [`ECARTS.md`](../ECARTS.md).
- **Real invoices as the yardstick.** The rules are compared with the amounts of invoices Brévane really issued in the exports, not
  against values an agent made up.
- **The devil's advocate changed the product.** It showed that a naive join on Lyon's empty work-order references
  inflates missed billing about threefold, and that missed billing does not explain Brévane's losses. We dropped the claims
  that did not survive.
- **AI never computes money.** At build time and at run time, amounts come from Python rules with a source.

## What this diagram does not claim

- Agents did not run unattended: the human team chose the product, settled disagreements and submits.
- The research reports (in French) are working notes and are not in this repository.
- Review found defects and will not have found all of them. See "Known limits" in the [README](../README.md).
