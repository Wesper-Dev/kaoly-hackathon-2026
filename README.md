# Relais — Brévane 2.0

> **Who checks that the part on the work order is on the invoice? Relais gives each Brévane job one owner and carries it to an
> approved invoice.**

| | |
|---|---|
| **Team** | TODO: team name |
| **Builders** | TODO: teammate 1 · TODO: teammate 2 |
| **Live app** | TODO: hosted URL |
| **Demo** | TODO: demo link |
| **Access** | No login, no account. The interface is in French, because its users are |
| **AI orchestration chart** | [Below](#how-we-worked-with-ai-agents), details in [`docs/orchestration.md`](docs/orchestration.md) |

All data is synthetic. Brévane Froid & Cuisine, its customers and its staff do not exist.

## How we worked with AI agents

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

- **Models and roles.** Claude explores, specifies and builds. GPT reviews, plays the jury and tests, because a second
  model family does not share the first one's blind spots.
- **Parallelism.** Four build agents work at the same time in separate folders, from one written contract:
  [`SPEC.md`](SPEC.md).
- **Verification.** Tests come before code, and we compare each calculation with the amount issued in the exports.
  One agent's only job was to prove our findings wrong.

## The problem

Brévane repairs commercial fridges from two sites, Paris and Lyon, with different tools. A technician finishes a job. Then
the work order is typed again, the contract is looked up, the rate is applied, the quote request is forwarded. At each
handover something can drop, and nobody is in charge of noticing.

- **The company sells more and loses more.** Revenue went from €13.1M in 2025 to a forecast €14.2M in 2026, with a
  forecast net loss of €660k ([accounts](data/context-en/documents/comptes_simplifies_2024-2026.md)).
- **What people believe differs from what the files show.** The president says
  ["I'm sure we bill everything we do"](data/context-en/entretiens/01_presidente.md). Work order `LY25-0646` says otherwise:
  the technician wrote that he replaced a compressor, reference `COMP-KAL-100`, listed at €1,158.52. The invoice,
  `LY-F2025-00651`, is for €86.
- **Lyon does not always see the contracts.** The Lyon planner says they
  ["sometimes bill the call-out fee to Confort customers"](data/context-en/entretiens/07_planificatrice_lyon.md), who then
  complain.
- **No hiring, no layoffs.** The company is under [court safeguard](data/context-en/documents/procedure_sauvegarde_2026-10.md).
  The same people have to lose less between two desks.

A dashboard would show the loss a month later. Relais acts when the technician closes the job.

## The product

1. **One job, one owner.** Everyone opens the same page: customer, machine, contract, timeline, next action, owner. A quote request
   has its own taker: when someone clicks "Je prends", the others see that name without reloading, and the job keeps its owner.
2. **The technician describes the job, reviews and confirms.** Relais turns the French dictation into parts fitted, parts to order and
   duration. Anything uncertain is sent back as a question.
3. **Relais prepares the invoice.** Every line shows its rule and its source: the machine, the dated contract, the rate card.
4. **Accounting approves or corrects.** Each entry is dated, under the name of the profile picked on screen. A corrected price is
   reused on the next jobs; a corrected quantity stays in its own job.
5. **A quote request in the dictation is recorded on the job at once**, ready for the quotes desk to take. The home page
   lists requests nobody has taken, oldest first. Nobody is notified yet.

**The AI understands and writes. It never computes an amount.** Amounts come from Python rules. Nothing goes to a customer
without a human approving it.

## Try it in 60 seconds

1. Open the live app (TODO: URL) and search for `LY25-0646`. Relais proposes €1,244.52, with the rule behind each line, and asks
   you to check the quantity. Reveal the original invoice: €86. It was paid long ago, so this only shows the gap.
2. Now a job with no invoice yet: `PLAN-2026-0182`, a dishwasher under contract. On the technician screen, type or dictate a
   made-up visit: *« Une pompe de vidange Vulcane 107 à commander. Une heure sur place. Panne non résolue. Le client veut un devis
   pour une machine neuve. »* Review and confirm: nothing to bill.
3. Dictate again on the same job, this time with *« remplacée »* and *« Ça marche »*. The invoice becomes €126.01: the contract
   covers the visit and the labour, not the part. Use your own words if you prefer.
4. Pick « Comptabilité », then approve or correct the invoice.
5. Open the job in two windows. In one, pick « Service devis » and click « Je prends ». The other updates by itself.
6. Open `/preuve`: Lyon, April 2026, replayed from every completed job.

If the AI provider is unreachable, Relais falls back to a rule-based parser and says so on screen (« mode secours »).

## Proof

**One closed month, replayed from the jobs and not from the invoices.** Lyon, April 2026, 518 completed jobs. These figures
come from `GET /api/preuve?agence=lyon&mois=2026-04`; the `/preuve` page computes them live.

| Verdict | Jobs | € excl. VAT |
|---|---:|---:|
| Invoice agrees with the rules | 260 | 55,300 |
| Potential gaps: no invoice found (27), or a part on the work order but not in the amount (27) | 54 | 9,259 |
| Billed more than the contract allows | 16 | 2,660 |
| Left for a person to review | 73 | 7,248 |
| Excluded: preventive visits, installations, nothing to bill | 115 | |

- **These are gaps to check, not proven losses.** Of the €9,258.87, €3,507.14 does not depend on an assumed quantity and €5,751.73
  (35 jobs) assumes a quantity of one, because the work order gives none. The exports hold invoice totals, not invoice lines, so a missing part is inferred from the amount.
- **False alarms ruled out: 52 jobs, €11,115.** Their invoice exists but carries no work-order reference. A plain join would
  have flagged them. Example: `LY26-5876`, found on invoice `LY-F2026-01086`.
- **Coverage.** Over ten closed months, the engine computes 96.8% of Paris jobs and 85.6% of Lyon jobs without raising a doubt of
  its own. A few of them still end up in review.
- **Agreement with the invoice issued, within €1**, counting only parts that were typed in, on invoices that cite their
  job. Without a contract: 99.4% in Paris, 99.7% in Lyon. Under contract: 100%
  in Paris, but **46.7% in Lyon**. In 95% of those Lyon disagreements, the invoice is exactly what a customer with no contract
  would pay. Add the parts we read from the text and Lyon without a contract drops to 89.5%: that difference is the gap Relais looks for.

All measurements, and how the matching was tested by hiding known references: [`db/MESURES.md`](db/MESURES.md).

| Claim | File | Test | Route or command that proves it |
|---|---|---|---|
| The prepared invoice matches invoices Brévane really issued, within €1 | `backend/relais/regles/` | `test_regles_cas_reels.py` | `GET /api/dossiers/LY26-0646/facture` |
| On `LY25-0646`, the work order says the compressor was replaced, and the €86 invoice only covers one hour of labour | `backend/relais/regles/facture.py` | `test_regles_cas_reels.py` | `GET /api/dossiers/LY25-0646` |
| Every line carries its rule and its source | `backend/relais/regles/registre.py` | `test_regles.py` | `GET /api/dossiers/LY25-0646/facture` |
| A closed month is replayed from all completed jobs | `backend/relais/preuve.py` | `test_preuve.py` | `GET /api/preuve?agence=lyon&mois=2026-04` |
| Accounting can download every job of the month as CSV, with its verdict and reason | `backend/relais/export_preuve.py` | `test_preuve_export.py` | `GET /api/preuve/export.csv?agence=lyon&mois=2026-04` |
| Quote requests nobody has taken are listed, oldest first | `backend/relais/memoire.py` | `test_api.py` | `GET /api/devis/en-attente` |
| Parts to order are never billed | `backend/relais/ia.py` | `test_ia.py` | `POST /api/dictee` |
| The AI cannot put an amount on a ticket | `backend/relais/ia.py` | `test_ia.py`, `test_api.py` | `POST /api/dossiers/{id}/ticket` |
| Without an AI key the app still works, and says so | `backend/relais/ia.py` | `test_ia.py` | `GET /api/sante`, field `mode_ia` |
| A correction is dated under the chosen profile's name, and a corrected price is reused on other jobs | `backend/relais/memoire.py` | `test_memoire.py` | `POST /api/dossiers/{id}/facture/corriger` |
| If two people click « Je prends » together, only one gets the quote request | `backend/relais/memoire.py` | `test_api.py` | `POST /api/dossiers/{id}/devis/prendre` |
| Paris and Lyon feed one model through two connectors | `backend/relais/connecteurs/` | `test_modele.py` | `make db` |
| The whole journey works in a browser, with a second window on the same job | `frontend/src/pages/` | `frontend/e2e/parcours.spec.ts` | Steps above |
| A customer can follow their job on a signed public page, with no amount on it | `backend/relais/suivi.py` | `test_suivi.py` | `POST /api/dossiers/{id}/suivi/lien`, then `GET /api/suivi/{token}` |
| An approved invoice exports as structured XML with the same totals | `backend/relais/facture_electronique.py` | `test_facture_electronique.py` | `GET /api/dossiers/{id}/facture/export.xml` |
| An approved invoice can get a Stripe test payment link, and a live key is refused | `backend/relais/paiement.py` | `test_paiement.py` | `POST /api/dossiers/{id}/paiement/lien` |
| Outside demo mode, an approved invoice survives a restart and a new container | `docker/entree.sh` | `docker/test_image.sh` | `docker/test_image.sh complet` |
| One image serves the screens and the API | `Dockerfile` | `docker/test_image.sh` | `make image` |

Python tests live in `backend/tests/`.

**Limits of the three additions**

- **Tracking link.** It answers a real need: more than a quarter of identifiable calls ask where a job stands. Method: calls
  tagged `suivi_intervention` among all calls with a reason filled in, in `data/telephonie/appels_aircall.csv`. Nearly a
  third of calls have no reason, so the true share is unknown. Anyone who has the link can open the page, and it does not expire. Without `RELAIS_SECRET`, links are
  signed with a public demo secret, and `GET /api/sante` says so. It protects this page only: the rest of the demo is open.
- **Structured invoice.** This is a draft: the XML part of Factur-X, without the PDF. A sample passed the Factur-X EN 16931
  XML schema. It is not compliant as it stands, and it is not sent to an approved platform. Brévane's own SIREN and VAT number
  are not in the exports. Customers' SIRET numbers are, but Relais does not load them yet. The invoice number is provisional.
- **Payment link.** Stripe test mode only. Without an `sk_test_` key it stays off and answers 503. It has been tested with
  simulated Stripe answers, not with a real test key.

**Blind test of the dictation.** A separate agent wrote 20 free-speech reports with the answers it expected. The agent that
wrote the reader had not seen them. Three models read each report twice, on revision `9c5b3b9`: Claude Haiku 5.5, Sonnet 5.5
and Opus 5.5. **Over these 120 readings, no wrong part reference and no unfitted part on the invoice.** We recommend Sonnet
5.5: it made fewer errors than Haiku and was the fastest of the three in this test.

What this test does not show:

- The models did make other mistakes, on durations, on a refrigerant refill and on whether the fault was fixed. That is why
  the technician reviews every ticket. We give no accuracy rate: 20 reports are too few.
- The reports were typed, not recorded. The microphone and real technicians' speech were not tested.
- Six connection failures were retried and left out of the count. In the app, a failed call can end in the rule-based
  fallback. The fallback did bill a part that was never fitted, on one of these 20 reports.
- We then used these mistakes to fix the reader, so the same 20 reports are no longer a blind test. They are not in this
  repository.

**Independent review.** A GPT agent tried to break the product and found four blocking defects in the code. We
replayed each one before and after its fix. Findings and status, including what is still open, are in [`docs/REVUE.md`](docs/REVUE.md).

## Business case

**Offer.** €490 excl. VAT per month and per branch, after 30 free days, cancellable monthly. Both Brévane branches cost
€11,760 over twelve paid months. The draft agreement is in
[`docs/CONTRAT.md`](docs/CONTRAT.md). What the customer gets after 30 days, and when the trial should stop, is in
[`docs/ESSAI-30-JOURS.md`](docs/ESSAI-30-JOURS.md). Both are in French.

**Expected value: between €33k and €95k a year. This is a hypothesis, not a result.**

| Potential gaps over twelve months, December 2025 to November 2026 | € thousand |
|---|---:|
| Jobs with no invoice found, leaving out parts with an assumed quantity | +114 |
| Parts written on Lyon work orders, not in the amounts billed, counted as one unit each | +88 |
| Contract customers billed as if they had no contract, to give back | −58 |
| Leak checks, which the draft contract leaves out, removed from the first line | −8 |
| **Net** | **136** |
| **After a 30% discount** | **95** |
| **Same, without any part whose quantity we assumed** | **33** |

With leak checks counted, the range would be €39k to €101k. The gap between the two ends is the weak point of this estimate: Lyon
work orders often name the part without saying how many.

- **Cautious case: €16k to €78k.** It assumes 70% of missed billing is collected and every overcharge is paid back.
- **Lyon depends on quantities.** Without assumed quantities, and with leak checks counted, Paris brings €29.6k and Lyon €9.7k. In the
  cautious case, Lyon alone falls to −€7.2k. For past jobs, someone has to confirm how many parts were fitted. For new jobs,
  Relais asks the technician when the dictation leaves the quantity out.
- **Not deducted:** the subscription and the time spent checking.

The 30% and 70% rates are our choices, not measurements, and no line proves that the money can be recovered. Recompute the table with
`uv run db/hypothese_annuelle.py`; the detail is in [`db/MESURES.md`](db/MESURES.md).

**It will not save Brévane on its own.** The safeguard plan asks for roughly €1M a year. Missed billing is a symptom; the
accounts show costs growing faster than sales. We start here because these are gaps that accounting can check, and nobody has to
be hired to do it.

**Beyond Brévane.** Lift, heating, plumbing and kitchen maintenance firms share the same chain: a visit, a contract, a rate
card, an invoice. Our architecture audit budgets
15 to 26 person-days for another trade, as a separate pilot, without writing into accounting software
([details](docs/PASSAGE-A-L-ECHELLE.md)).

## Architecture

```mermaid
flowchart LR
    X["data/<br/>raw Paris and Lyon exports"] --> K["connecteurs/<br/>idf.py, lyon.py"]
    K --> DB[("SQLite<br/>one shared model")]
    DB --> RG["regles/<br/>pure Python rules"]
    V["French dictation"] --> IA["ia.py<br/>LLM, or rule-based fallback"]
    IA -->|ticket, confirmed by the technician| RG
    RG --> API["FastAPI"]
    API --> UI["React screens<br/>technician, job, proof"]
    UI -->|approval, signed correction| API
    API --> DB
```

One container serves the screens and the API on one port. What holds at 300, 500 and 1,500 employees, and what breaks first:
[`docs/PASSAGE-A-L-ECHELLE.md`](docs/PASSAGE-A-L-ECHELLE.md), from an independent architecture audit.

Patterns, where they are used:

| Pattern | Where | Why |
|---|---|---|
| Adapter | `backend/relais/connecteurs/` | One file per source system, one common model |
| Strategy | `backend/relais/ia.py` | Swap the AI provider, or fall back to rules, without touching the rest |
| Repository | `backend/relais/modele.py`, `memoire.py` | Routes never write SQL for jobs, tickets or corrections; the business functions do |
| Composable rules | `backend/relais/regles/` | Each billing rule is a pure function with a code, a text and a source |

## Database

- Schema: [`db/schema.sql`](db/schema.sql).
- A copy is in this repository: [`db/relais.sqlite`](db/relais.sqlite), built from `data/`, with no visitor input.
- Rebuild it: `uv run db/build_db.py` (or `make db`).
- The app works on a copy of it. In demo mode (`RELAIS_DEMO=1`), every start makes a fresh copy and `POST /api/demo/reset`
  restores it. Otherwise the copy is kept across restarts.

## Check it yourself

The live app needs no setup. To inspect the code ([uv](https://docs.astral.sh/uv/), Node 24 and Docker):

```sh
make db       # rebuild the database from the raw exports
make test     # backend tests
make dev      # API and screens, with reload
make image    # build the container, run it, check it over HTTP
```

Every push runs ruff, pytest and the frontend build: [`.github/workflows/ci.yml`](.github/workflows/ci.yml).
Hosting steps, in French: [`docs/DEPLOIEMENT.md`](docs/DEPLOIEMENT.md).

## Known limits

- **Relais prepares, it does not send.** Nothing is written to Sellsy, Sage or EBP.
- **The data is a synthetic export.** A rule that holds here still has to be checked against a real company's books.
- **20% of Lyon's job invoices carry no work-order reference** (1,721). We match them by customer, date and amount before
  calling a job unbilled. Tested on hidden known references, this finds the exact job about 98% of the time, not always.
- **Matching a past invoice does not make it right.** Agreement with history can reproduce a historical mistake, which is
  why the replay starts from jobs and lists the cases to review separately.
- **Quantities are often missing from Lyon work orders.** Relais then counts one part and flags it for review.
- **The live demo starts from scratch every time the service restarts.** Tickets, approvals, corrections and payments entered
  in it are lost. Outside demo mode they are kept, but there is no database migration yet.
- **The live demo has no accounts, on purpose.** The event rules forbid any login wall, so anyone can write. Entries are
  signed with a role picked on screen, not a verified identity. The server refuses an approval or a correction from anyone
  outside accounting, but it trusts the name it is given. Writes are capped at 60 a minute per address.
  `POST /api/demo/reset` restores the original data. In production, identity would come from the company's own session.
- **Data leaves for the AI provider** when a key is set. Each dictation sends the dictated text, the name and city of that job's
  customer, the type, brand and model of the machine, the list of part families, and up to 40 part names and references from
  the catalogue. If the machine's brand is unknown, the list of brands in the catalogue goes too. Relais adds no staff or
  contact name, no other customer and no amount. The dictated text itself is not filtered: whatever the technician says is sent.
- **Not built:** reminders, projects and deposits, leak inspections, photos of paper work orders.

Where we departed from our own specification: [`ECARTS.md`](ECARTS.md).

## Credits

- **Hosting:** Render (Docker). TODO: confirm once deployed.
- **AI at run time:** Claude Sonnet 5.5 through the Anthropic API (`LLM_PROVIDER=anthropic`, `LLM_MODEL=claude-sonnet-5-5`).
  TODO: confirm once the key is set on the live app. OpenRouter is supported too, tested with simulated answers only.
- **Open source:** FastAPI, Uvicorn, Pydantic, HTTPX, React, React Router, Vite, Tailwind CSS, Playwright, pytest, Ruff, uv.
- **External data:** none. **Sponsor tools:** TODO: list or "none".
- **Dataset and starter kit:** [Kaoly Hackathon 2026](https://github.com/abhinxx/kaoly-hackathon-2026). The organisers'
  guides are still in `docs/01` to `docs/06`.
