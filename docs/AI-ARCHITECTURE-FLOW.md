# Relais | AI Architecture Flow

**Revenue protection for field-service businesses**  
**ARN&SAM** · Arnaud & Samy · Synthetic data

## A. How we built Relais in one day

**Over 40 agent sessions, with up to 12 in parallel.** Counts come from our team’s session history.

**Claude Fable 5.2** was our lead orchestrator in Claude Code. We used **HERDR** to launch separate background sessions and pass messages between agents. The orchestrator read the agents’ screens and reviewed permission requests before granting them.

**Claude Opus 5.5** wrote tests, built the product and added features. **GPT-6.3 Astra** ran at maximum effort for independent audits, simulated judging, design, the proposal and the slides.

```mermaid
---
config:
  flowchart:
    curve: linear
    nodeSpacing: 28
    rankSpacing: 28
    padding: 11
    wrappingWidth: 245
---
flowchart TB
    Lead["Claude Fable 5.2<br/>Claude Code + HERDR"] --> Scope["Claude + Astra scope the work<br/>SPEC.md → build plan"]
    Scope --> A["Opus A<br/>Rules and KPIs"]
    Scope --> B["Opus B<br/>AI and API"]
    Scope --> C["Opus C<br/>Screens"]
    Scope --> D["Opus D<br/>Release gate"]
    A --> Review["GPT-6.3 Astra reviews<br/>Fixes in REVUE.md"]
    B --> Review
    C --> Review
    D --> Review
    Review --> O["3 Opus agents<br/>Feature council"]
    Review --> G["3 Astra agents<br/>Feature council"]
    O --> Features["8 features in 20 minutes<br/>Separate files"]
    G --> Features
    Features --> Gate["Frozen snapshot<br/>Tests + Docker checks"]
    Gate --> Boat["Boat · primary"]
    Gate --> Render["Render · backup"]
    classDef lead fill:#ffda16,stroke:#121212,stroke-width:3px,color:#121212
    classDef opus fill:#1455cc,stroke:#121212,stroke-width:2px,color:#ffffff
    classDef astra fill:#fffdf6,stroke:#e63225,stroke-width:3px,color:#121212
    classDef paper fill:#fff8e8,stroke:#121212,stroke-width:2px,color:#121212
    classDef ink fill:#121212,stroke:#121212,stroke-width:2px,color:#fff8e8
    class Lead,Features lead
    class A,B,C,D,O opus
    class Review,G astra
    class Scope,Boat,Render paper
    class Gate ink
```

| Phase | What the agents did |
| --- | --- |
| 1. Set the scope | Claude agents and an Astra agent checked the raw data. They found invoices missing job references. A “grilling” interview set the scope. We wrote `SPEC.md` before the build plan. |
| 2. Build in parallel | Opus agents wrote tests first (TDD). Each workstream owned separate files for rules and KPIs, AI and API, screens, or deployment and release checks. |
| 3. Cross-review | GPT agents reviewed Opus code and audited the architecture. A simulated technical judge found that changed invoices could still be approved. A business judge playing a CEO challenged the business case. We fixed every critical bug they found and logged the fixes in `REVUE.md`. |
| 4. Ship features | A council of six set priorities. Three Opus agents covered the demo, cash and field work. Three Astra agents covered business, strategy and engineering. Agents working on separate files delivered **8 features in 20 minutes**. |
| 5. Business case | Fable 5.2 led. Opus agents wrote the pitch and briefs on KPIs, billing and due diligence. Astra challenged their claims. |
| 6. Design | An Astra developer applied the design. An Astra art director reviewed it. A business reviewer checked the copy. |
| 7. Demo video | An agent used Remotion to code the demo from Playwright recordings of the live site. |
| 8. English edition | Six Opus agents worked in parallel on the English version. |

### How we worked together

**Arnaud** led several orchestrators in HERDR. He set up skills and workflows, then ran audits, cross-model reviews and dry runs.

**Samy** used his own agents to research KPIs, build the business case, propose two pricing plans and create a landing page and 12 pop art illustrations. The six executive KPIs were revenue capture, invoice accuracy, parts capture, job-to-invoice time, quote response time and potential leakage flagged for review.

We shared the KPI framework, style guide and illustrations through **Google Drive**. We made the final product decisions together.

### Release gate

- The lead orchestrator checked a frozen copy of the code and pushed only that copy.
- We ran **806 server tests** and **60 end-to-end browser journeys**.
- Before every deployment, we built the Docker image without cache and tested it at **0.1 CPU**.
- We ran the official submission check. Boat (primary) and Render (backup) ran the same commit.
- We kept rollback tags `stable-1530`, `1630`, `1642` and `1650`.

## B. AI understands, rules calculate, a human approves.

```mermaid
---
config:
  flowchart:
    curve: linear
    nodeSpacing: 28
    rankSpacing: 28
    padding: 11
    wrappingWidth: 245
---
flowchart TB
    Report["Dictation or text"] --> AI["Claude Sonnet 5.5<br/>Job glossary"]
    Photo["Photo<br/>AI transcription"] --> AI
    Report -.-> Fallback["AI unavailable<br/>Text parser uses rules"]
    AI --> Ticket["Structured ticket<br/>Catalogue match"]
    Fallback --> Ticket
    Ticket --> Tech["Technician checks<br/>and confirms"]
    Tech --> Rules["Python rules<br/>Price each line"]
    Rules --> Accounts["Accounting<br/>Review or correct"]
    Accounts --> Fingerprint{"Fingerprint<br/>matches?"}
    Fingerprint -->|No, review again| Accounts
    Fingerprint -->|Yes| Invoice["Approved invoice"]
    Tech --> Quote["Quote request<br/>Separate owner"]
    Tech --> Follow["Tracking link<br/>No prices"]
    classDef human fill:#ffda16,stroke:#121212,stroke-width:3px,color:#121212
    classDef ai fill:#1455cc,stroke:#121212,stroke-width:3px,color:#ffffff
    classDef paper fill:#fff8e8,stroke:#121212,stroke-width:2px,color:#121212
    classDef check fill:#fffdf6,stroke:#e63225,stroke-width:3px,color:#121212
    classDef rules fill:#121212,stroke:#121212,stroke-width:2px,color:#fff8e8
    class Tech,Accounts human
    class AI ai
    class Report,Photo,Ticket,Invoice,Quote,Follow paper
    class Fallback,Fingerprint check
    class Rules rules
```

1. **Field report.** Technicians dictate, type or photograph a report. A photo requires AI transcription, which the technician checks.
2. **Claude Sonnet 5.5.** A glossary for each job helps Sonnet extract parts, duration, outcome and quote requests. Checks flag negation and future work and reject invented quantities. If the provider is unavailable, a rule-based parser reads the text.
3. **Ticket review.** The catalogue matches part references. The technician answers open questions and confirms the structured ticket.
4. **Python rules.** The engine applies the contract, rate card and parts catalogue. Each invoice line cites its rule and source. **The language model never sets a price.**
5. **Accounting.** Accounting corrects or approves the invoice. Approval is tied to the fingerprint of the exact invoice on screen. Any change blocks approval until a new review.

**Job outputs.** Accounting can issue the approved invoice. A teammate can claim a quote request while the job keeps its owner. A tracking link shows the customer progress without prices.

### Same job, different words

This contract covers the visit and labour. The pump is extra.

| Technician’s report | Invoice |
| --- | --- |
| “Drain pump replaced.” | Bill the fitted pump. |
| “Drain pump to order.” | Leave it off the invoice. |

### Blind model comparison

A separate agent wrote **20 unseen, typed reports**. We compared Claude Haiku 5.5, Sonnet 5.5 and Opus 5.5.

**20 reports × 3 models × 2 passes = 120 AI readings**

| What the team counted in those readings | Count |
| --- | ---: |
| Wrong part references | **0** |
| Charges for parts that were never fitted | **0** |

We chose **Sonnet 5.5**. It was fastest in this test and made fewer errors than Haiku. Models still misread durations and repair outcomes. The original model responses are absent from the repository.
