# How we worked with AI agents

```mermaid
flowchart LR
    A["<b>1. Humans</b><br/>and a Claude<br/>pilot session<br/>in Herdr"] --> B["<b>2. Raw exports</b><br/>then counter-check<br/>no invoice found:<br/>1,019 → 333 jobs"]
    B --> C["<b>3. SPEC.md</b><br/>one shared<br/>contract"]
    C --> D["<b>4. Four lots</b><br/>Claude Opus<br/>in parallel:<br/>rules, AI + API,<br/>screens, delivery"]
    D --> E["<b>5. GPT reviews</b><br/>code review,<br/>architecture,<br/>two jurors<br/>then fixes"]
    E --> F["<b>6. Docker</b><br/>one image,<br/>tested locally"]
    F --> G["<b>7. Public URL</b><br/>on Boat,<br/>verified"]
```

The same diagram as an image: [`orchestration-product-only.png`](orchestration-product-only.png). The full two-page chart is [`AI-ARCHITECTURE-FLOW.pdf`](AI-ARCHITECTURE-FLOW.pdf); [`orchestration.png`](orchestration.png) is its first page.

Inside the product, a report follows this path:

```mermaid
flowchart LR
    T["Text<br/>typed or dictated"] --> M["AI model,<br/>or rule-based<br/>fallback"]
    M --> K["Part catalogue<br/>matches references"]
    K --> V["Technician<br/>reviews"]
    V --> R["Python rules<br/>compute amounts"]
    R --> C["Accounting<br/>approves"]
```

## Who did what

Each agent runs in its own terminal session in Herdr, a terminal manager. Agent counts come from our own session history and
**cannot be reproduced from this repository**.

| Step | Who | Output | Why this choice |
|---|---|---|---|
| 1. Pilot | Human team and 1 Claude session | Task split, arbitration, integration, commits | One place where decisions are made |
| 2. Exports | 9 Claude agents in two rounds, one of them a devil's advocate, then 2 for research | One report per angle: cash, field work, interviews, messages, accounts, customers, capacity, dataset quirks | First findings were too flattering. One agent's only job was to prove them wrong |
| 3. Contract | Pilot session | [`SPEC.md`](../SPEC.md) | Agents build against a text, not against each other |
| 4. Build | 4 Claude Opus agents, one lot each | Data and rules, AI and API, screens, delivery | Separate folders, so they can work in parallel |
| 5. Reviews | GPT agents, which wrote none of the code | Code review ([findings](REVUE.md)), architecture audit ([summary](PASSAGE-A-L-ECHELLE.md)), two jurors, one for business and one for engineering | A different model family does not share the same blind spots |
| 6. Image | Delivery lot | One Docker image, tested by `docker/test_image.sh` | What we test is what we ship |
| 7. Public URL | Claude pilot session | [Live on Boat](https://box-node-32ded083df3fbd11-8765.on.boat.dev), backup on Render | Health check, organisers' check, and the 8 browser tests that write nothing pass on both. The other 15 ran against the Docker image only |

## What kept it honest

- **Specification, then tests, then code.** The four lots build from [`SPEC.md`](../SPEC.md). Each lot was told to write
  its tests from that file first. Commits group code and tests together, so git does not prove that order. Departures are logged in [`ECARTS.md`](../ECARTS.md).
- **Real invoices as the yardstick.** The rules are compared with the amounts of invoices Brévane really issued in the exports, not
  against values an agent made up.
- **The devil's advocate changed the product.** In Lyon, over ten months, a join on the work-order reference alone flags 1,019
  jobs as having no invoice. Matching by customer, date and amount leaves 333 (`db/verifier_readme.py`). It also showed that missed billing does not explain Brévane's losses. We dropped the claims
  that did not survive.
- **AI never computes money.** At build time and at run time, amounts come from Python rules with a source.

## What this diagram does not claim

- Agents did not run unattended: the human team chose the product, settled disagreements and submits.
- The research reports (in French) are working notes and are not in this repository.
- Review found defects and will not have found all of them. See "Known limits" in the [README](../README.md).
