# Relais — Brévane 2.0

> **Revenue protection for field-service businesses: from the technician's report to the right invoice.**
>
> Who checks that the part on the work order is on the invoice? Relais gives each job one owner, and prepares an invoice that
> accounting approves.

| | |
|---|---|
| **Team** | ARN&SAM |
| **Builders** | Arnaud · Samy |
| **Live app** | <https://box-node-32ded083df3fbd11-8765.on.boat.dev> |
| **Demo** | <https://youtu.be/xVmcw0L5aTk> (1 min 58, no audio track: the text is on screen) |
| **Access** | No login, no account. The interface opens in French, because its users are French technicians and office staff. |
| **Pitch deck** | [`pitch/`](pitch/): seven slides, as [PDF](pitch/slides.pdf), a self-contained [HTML page](pitch/slides.html) and images |
| **Languages** | French by default. The interface switches to English from the header (or `?lang=en`): <https://box-node-32ded083df3fbd11-8765.on.boat.dev/?lang=en>. Job data and rule texts stay in French. |
| **AI orchestration chart** | [`docs/AI-ARCHITECTURE-FLOW.pdf`](docs/AI-ARCHITECTURE-FLOW.pdf) (two pages: how we built it, and the AI inside the product), text version in [`docs/AI-ARCHITECTURE-FLOW.md`](docs/AI-ARCHITECTURE-FLOW.md). Summary [below](#how-we-worked-with-ai-agents), details in [`docs/orchestration.md`](docs/orchestration.md) |

All data is synthetic. Brévane Froid & Cuisine, its customers and its staff do not exist.

## How we worked with AI agents

**AI architecture flow** ([PDF](docs/AI-ARCHITECTURE-FLOW.pdf), [text version](docs/AI-ARCHITECTURE-FLOW.md)). Page A: how we built Relais in one day. Page B: the AI inside the product.

![AI architecture flow, page A: how we built Relais in one day with 40+ agent sessions](docs/ai-architecture-flow-1.png)

![AI architecture flow, page B: AI understands, rules calculate, a human approves](docs/ai-architecture-flow-2.png)

The build pipeline, step by step:

```mermaid
flowchart LR
    A["<b>1. Humans</b><br/>and a Claude<br/>pilot session<br/>in Herdr"] --> B["<b>2. Raw exports</b><br/>then counter-check<br/>no invoice found:<br/>1,019 → 333 jobs"]
    B --> C["<b>3. SPEC.md</b><br/>one shared<br/>contract"]
    C --> D["<b>4. Four lots</b><br/>Claude Opus<br/>in parallel:<br/>rules, AI + API,<br/>screens, delivery"]
    D --> E["<b>5. GPT reviews</b><br/>code review,<br/>architecture,<br/>two jurors<br/>then fixes"]
    E --> F["<b>6. Docker</b><br/>one image,<br/>tested locally"]
    F --> G["<b>7. Public URL</b><br/>on Boat,<br/>verified"]
```

- **Tooling.** Each agent runs in its own terminal session in Herdr, a terminal manager. The pilot session splits the work, passes
  messages, integrates and commits. The humans choose the product and submit.
- **Two model families.** Claude explores, specifies and builds. GPT reviews, because a second family does not share the first one's
  blind spots.
- **The counter-check changed our numbers.** In Lyon, over ten months, jobs flagged as having no invoice drop from 1,019 to 333
  once invoices without a reference are matched. Recompute it: `uv run --project backend python db/verifier_readme.py`.

## The problem

Brévane repairs commercial fridges from two sites, Paris and Lyon, with different tools. A technician finishes a job. Then
the work order is typed again, the contract is looked up, the rate is applied, the quote request is forwarded. At each
handover something can drop, and nobody is in charge of noticing.

- **The company sells more and loses more.** Revenue went from €13.1M in 2025 to a forecast €14.2M in 2026, with a
  forecast net loss of €660k ([accounts](data/context-en/documents/comptes_simplifies_2024-2026.md)).
- **What people believe differs from what the files show.** The president says
  ["I'm sure we bill everything we do"](data/context-en/entretiens/01_presidente.md). Work order `LY25-0646` suggests a possible exception:
  the technician wrote that he replaced a compressor, reference `COMP-KAL-100`, listed at €1,158.52. The invoice,
  `LY-F2025-00651`, is for €86.
- **Lyon does not always see the contracts.** The Lyon planner says they
  ["sometimes bill the call-out fee to Confort customers"](data/context-en/entretiens/07_planificatrice_lyon.md), who then
  complain.
- **No hiring without approval, and a promise of no layoffs.** The company is under
  [court safeguard](data/context-en/documents/procedure_sauvegarde_2026-10.md): hiring needs the court-appointed administrator's
  agreement, and the president has committed to no layoffs.
  The same people have to lose less between two desks.

A dashboard would show the gap a month later. Relais flags potential billing gaps as soon as the technician closes the job.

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
6. **Manufacturer warranties, in the Premium plan.** The `/garanties` page lists parts fitted on machines still under warranty, with no claim filed. It
   sorts them by deadline and prepares the claim text. A person checks it and sends it. On the data of 1 December 2026, 18 parts can still be
   claimed, for a **potential** €4,722.50 excl. VAT. Over twelve months, 98 of 138 eligible parts had no claim, a potential €22,538.54, but
   the 60-day deadline has passed for most of them. These are not sums owed. Of the past claims that manufacturers decided, 37 of 51 were
   accepted. That leaves out 11 refused for being late and 22 still waiting.
7. **What to invoice first.** The `/a-facturer` page lists completed jobs with no invoice found, closest deadline first. The deadline is six weeks
   after the visit. On 1 December 2026: 317 jobs, €71,509.20 to check, 10 of them due within seven days. It also lists 36 unpaid invoices,
   €4,922.13 in total, that seem to charge contract customers for work their contract covers.
8. **A photo of a paper work order becomes text.** The technician reviews that text before going on. It needs the AI: without it, they type or dictate.
   Our tests use simulated AI answers, not a measured set of real handwritten slips.

**The AI understands and writes. It never computes an amount.** Amounts come from Python rules. Nothing goes to a customer
without a human approving it.

## Try it

1. Open the [live app](https://box-node-32ded083df3fbd11-8765.on.boat.dev) and search for `LY25-0646`. Relais proposes €1,244.52, with the rule behind each line, and asks
   you to check the quantity. Reveal the original invoice: €86. It was paid long ago, so this only shows the gap.
2. Now a job with no invoice yet: `PLAN-2026-0182`, a dishwasher under contract. On the technician screen, type or dictate a
   made-up visit: *« Une pompe de vidange Vulcane 107 à commander. Une heure sur place. Panne non résolue. Le client veut un devis
   pour une machine neuve. »* Review and confirm: nothing to bill.
3. Dictate the whole text again on the same job, quote request included, this time with *« remplacée »* and *« Ça marche »*. The invoice becomes €126.01: the contract
   covers the visit and the labour, not the part. Use your own words if you prefer.
4. Pick « Comptabilité », then approve or correct the invoice.
5. Open the job in two windows. In one, pick « Service devis » and click « Je prends ». The other updates by itself.
6. Open `/dirigeant`: six indicators, Paris and Lyon side by side.
7. Open `/preuve`, a demonstration of the Premium audit: Lyon, April 2026, replayed from every visit made.

If the AI provider is unreachable, Relais falls back to a rule-based parser and says so on screen (« mode secours »).

## Proof

**One closed month, replayed from the jobs and not from the invoices.** This is what the Premium plan would do with past jobs. Lyon, April 2026, 518 visits: 506 completed and 12 where the customer was absent. These figures
come from `GET /api/preuve?agence=lyon&mois=2026-04`; the `/preuve` page computes them live.

| Verdict | Jobs | € excl. VAT |
|---|---:|---:|
| Invoice agrees with the rules | 260 | 55,300 |
| Potential gaps: no invoice found (27), or a part on the work order but not in the amount (27) | 54 | 9,259 |
| Possibly billed more than the contract allows | 16 | 2,660 |
| Left for a person to review | 73 | 7,248 |
| Excluded: preventive visits, installations, nothing to bill | 115 | |

- **These are gaps to check, not proven losses.** Of the €9,258.87, €3,507.14 does not depend on an assumed quantity and €5,751.73
  (35 jobs) assumes a quantity of one, because the work order gives none. The exports hold invoice totals, not invoice lines, so a missing part is inferred from the amount.
- **False alarms ruled out: 52 jobs, €11,115.** A probable invoice was found, by customer, date and amount, but it carries no work-order reference.
  A plain join would have flagged them. Example: `LY26-5876`, matched to invoice `LY-F2026-01086`.
- **Coverage.** Over ten closed months, the engine can compute 96.8% of Paris jobs and 85.6% of Lyon jobs. In Lyon, some of those
  still carry an alert about an assumed quantity: 77.4% (3,904 of 5,044) raise no alert at all.
- **Agreement with the invoice issued, within €1**, over the same ten months and not April alone, counting only parts that were typed in, on invoices that cite their
  job. Without a contract: 99.4% in Paris, 99.7% in Lyon. Under contract: 100%
  in Paris, but **46.7% in Lyon** (128 of 274). In 144 of those 146 Lyon disagreements, the invoice is within €1 of what a customer with
  no contract would pay. The replay classes 139 of them (95.2%) as billed too much and leaves the others for review. Add the parts we read from the text and Lyon without a contract drops to 89.5%: that difference is the gap Relais looks for.

All measurements, and how the matching was tested by hiding known references: [`db/MESURES.md`](db/MESURES.md). The figures on
alerts, on the 146 disagreements and on absent customers come from `uv run --project backend python db/verifier_readme.py`.

| Claim | File | Test | Route or command that proves it |
|---|---|---|---|
| On real cases such as `LY26-0646`, the prepared invoice matches the invoice Brévane issued, within €1 | `backend/relais/regles/` | `test_regles_cas_reels.py` | `GET /api/dossiers/LY26-0646/facture` |
| On `LY25-0646`, the work order says the compressor was replaced, and the €86 invoice only covers one hour of labour | `backend/relais/regles/facture.py` | `test_regles_cas_reels.py` | `GET /api/dossiers/LY25-0646` |
| Every line carries its rule and its source | `backend/relais/regles/registre.py` | `test_regles.py` | `GET /api/dossiers/LY25-0646/facture` |
| A closed month is replayed from all visits made, customer absent included | `backend/relais/preuve.py` | `test_preuve.py` | `GET /api/preuve?agence=lyon&mois=2026-04` |
| Accounting can download every job of the month as CSV, with its verdict and reason | `backend/relais/export_preuve.py` | `test_preuve_export.py` | `GET /api/preuve/export.csv?agence=lyon&mois=2026-04` |
| Quote requests nobody has taken are listed, oldest first | `backend/relais/memoire.py` | `test_api.py` | `GET /api/devis/en-attente` |
| Parts to order are never billed | `backend/relais/ia.py` | `test_ia.py` | `POST /api/dictee` |
| The AI cannot put an amount on a ticket | `backend/relais/ia.py` | `test_ia.py`, `test_api.py` | `POST /api/dossiers/{id}/ticket` |
| Without an AI key the app still works, and says so | `backend/relais/ia.py` | `test_ia.py` | `GET /api/sante`, field `mode_ia` |
| A correction is dated under the chosen profile's name, and a corrected price is reused on other jobs | `backend/relais/memoire.py` | `test_memoire.py` | `POST /api/dossiers/{id}/facture/corriger` |
| If two people click « Je prends » together, only one gets the quote request | `backend/relais/memoire.py` | `test_api.py` | `POST /api/dossiers/{id}/devis/prendre` |
| Paris and Lyon feed one model through two connectors | `backend/relais/connecteurs/` | `test_modele.py` | `make db` |
| The whole journey works in a browser, with a second window on the same job | `frontend/src/pages/` | `frontend/e2e/parcours.spec.ts` | Steps above |
| Completed jobs with no invoice found are listed by deadline | `backend/relais/a_facturer.py` | `test_a_facturer.py` | `GET /api/a-facturer` |
| A photo of a work order becomes text to review, and is not stored | `backend/relais/photo.py` | `test_photo.py` | `POST /api/photo` |
| Parts under manufacturer warranty with no claim filed are listed by deadline | `backend/relais/garanties.py` | `test_garanties.py` | `GET /api/garanties` |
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
- **Structured invoice.** This is a draft: the XML part of Factur-X, without the PDF. The tests read the XML
  and check its content and totals, not its conformity to the EN 16931 schema. It is not compliant as it stands, and it is not sent to an approved platform. Brévane's own SIREN and VAT number
  are not in the exports. Customers' SIRET numbers are, but Relais does not load them yet. The invoice number is provisional.
- **Payment link.** Stripe test mode only. Without an `sk_test_` key it stays off and answers 503. It has been tested with
  simulated Stripe answers, not with a real test key.

**Blind test of the dictation.** A separate agent wrote 20 free-speech reports with the answers it expected. The agent that
wrote the reader had not seen them. Claude Haiku 5.5, Sonnet 5.5 and Opus 5.5 read each report twice, on revision `9c5b3b9`.
**Over these 120 readings, our team counted no wrong part reference and no unfitted part on the invoice.** We recommend Sonnet 5.5: it
made fewer errors than Haiku and was the fastest in this test.

The original outputs are not in this repository. The reports and a cleaned-up version of the script are, so you can run it with your
own key (20 paid calls per pass; leave out the variables to measure the rule-based fallback for free):

```sh
LLM_PROVIDER=anthropic LLM_API_KEY=... LLM_MODEL=claude-sonnet-5-5 \
  uv run --project backend python db/mesurer_dictee.py --passages 2
```

What this test does not show:

- **It is no longer blind.** We used the mistakes to fix the reader. The header of [`db/mesurer_dictee.py`](db/mesurer_dictee.py)
  explains how to run it on the revision we measured. A model's answers can also change from one run to the next.
- The models did make other mistakes, on durations, on a refrigerant refill and on whether the fault was fixed. That is why
  the technician reviews every ticket. We give no accuracy rate: 20 reports are too few.
- The reports were typed, not recorded. The microphone and real technicians' speech were not tested.
- Six connection failures were retried and left out of the count. In the app, a failed call can end in the rule-based
  fallback. On that revision, the fallback billed a part that was never fitted, on one of these 20 reports.

**Independent review.** A GPT agent tried to break the product and found four blocking defects in the code. We
replayed each one before and after its fix. Findings and status, including what is still open, are in [`docs/REVUE.md`](docs/REVUE.md).

## Business case

**Two plans, after a free 30-day trial.** Prices exclude VAT. They are hypotheses to test with customers, not validated prices.

| Plan | Per branch and month | Two branches, one year | What it covers |
|---|---:|---:|---|
| **Essential** | **€299** | €7,176 | Day-to-day billing: reports read by the AI, contract and price checks, invoices prepared, alerts on missing information, billing indicators |
| **Premium** | **€490** | €11,760 | Essential, plus the audit of past jobs: missed invoices, missing parts, overcharges. Manufacturer warranties, quote follow-up and a view across branches |

**The trial covers new jobs only.** It runs day-to-day billing on them, next to the usual process. It does not search past jobs, correct old
omissions or estimate a recovery: that audit belongs to Premium. Any error seen on a trial job is shown, even when Relais made it. Each branch decides
on its own, and can cancel at the end of any month. The draft agreement is in [`docs/CONTRAT.md`](docs/CONTRAT.md), the trial in
[`docs/ESSAI-30-JOURS.md`](docs/ESSAI-30-JOURS.md), both in French. The live demo does not separate the plans: it shows everything.

**Six indicators for the manager.** The trial measures them on new jobs. The `/dirigeant` page shows where Brévane stands on twelve past months,
December 2025 to November 2026:

| Indicator | What it measures | Paris | Lyon | Target to test |
|---|---|---:|---:|---|
| Revenue capture | Billable visits that have an invoice | 98.4% | 91.3% | 98% or more |
| Invoice accuracy | Invoices equal to what the rules compute, parts written on the work order included | 99.5% | 85.2% | 98% or more |
| Parts capture | Billable parts fitted that the invoice total accounts for | 99.0% | 51.6% | 98% or more |
| Job-to-invoice time | Median from the visit to its invoice | 2 days | 15 days | Same day |
| Quote response | From the request to a named owner | Not measurable | Not measurable | Same day |
| Leakage | Potential gaps flagged, excl. VAT | €43,526 | €145,796 | Tracked monthly |

- **These are starting points, not results of Relais.** The targets are unproven. The trial has to show leakage *prevented*: missing charges corrected
  before invoicing. It reports amounts found, corrected, invoiced and collected separately.
- **Paris already meets the first three targets.** The room for improvement is in Lyon.
- **Limits.** Of Lyon's €145,796, €81,273 assumes one unit per part because the work order gives no quantity. Parts are inferred from invoice totals. Jobs left
  for review are not counted, so these totals differ from the scenarios below. No export dates the pick-up of a quote request. Recompute:
  `uv run db/verifier_indicateurs.py`, detail in [`db/MESURES.md`](db/MESURES.md).

**What Premium's audit would look at: scenarios of €33k to €95k excl. VAT over twelve months of past jobs, before the subscription and
the time spent checking. This is a hypothesis, not a result.** In the cautious case, €4,188 to €65,865 is left after a year of Premium. Old gaps
can be recovered only once, and some can no longer be billed. After that, the subscription has to pay for itself by preventing new ones.

| Potential gaps over twelve months, December 2025 to November 2026 | € thousand |
|---|---:|
| Jobs with no invoice found, leaving out parts with an assumed quantity | +114 |
| Parts written on Lyon work orders, not in the amounts billed, counted as one unit each | +88 |
| Contract customers billed as if they had no contract, to give back | −58 |
| Leak checks, which the draft contract leaves out, removed from the first line | −8 |
| **Net** | **136** |
| **After a 30% discount** | **95** |
| **Same, without counting assumed parts in the positive gaps** | **33** |

With leak checks counted, the range would be €39k to €101k. The gap between the two ends is the weak point of this estimate: Lyon
work orders often name the part without saying how many.

- **The 30% discount also shrinks the money to give back**, which flatters the result. The cautious case does not.
- **Cautious case: €16k to €78k, or €4,188 to €65,865 after a year of Premium.** It assumes 70% of missed billing is collected
  and every overcharge is paid back. At the low end, the customer breaks even only if 66.1% of missed billing is collected.
- **Lyon alone loses money at the low end of the cautious case: −€9.0k before the subscription, −€14.9k after.** Paris keeps €19.1k
  after it. So each branch decides separately. For past jobs, someone
  in Lyon has to confirm how many parts were fitted. For new jobs, Relais asks the technician when the dictation leaves the quantity out.
- **Never deducted:** the time spent checking. The trial has to measure it.

The 30% and 70% rates are our choices, not measurements, and no line proves that the money can be recovered. Recompute the table with
`uv run db/hypothese_annuelle.py`; the detail is in [`db/MESURES.md`](db/MESURES.md). The figures per branch, after the subscription, and
the delays below come from `uv run --project backend python db/verifier_business.py`.

**The real competitor is already in the house.** Paris has a field app, and Lyon does not. Extending it to Lyon would cost €702 a month in
licences (18 × €39), according to a [company note](data/context-en/documents/deploiement_app_terrain_2025-10.md). Between the visit and
the invoice, the median is 2 days in Paris and 15 in Lyon, on invoices already issued. For missed jobs, the app may be the better choice.
The trial has to show what Relais adds, on the same new jobs.

**An approval is needed.** Premium for two branches, €11,760 a year, is above the €10k limit set during the safeguard. Essential, €7,176, is
below it. That limit covers investments, and Relais is
a monthly charge that can be cancelled. But the court-appointed administrator approves large expenses, so her agreement has to be obtained either way.

**It will not save Brévane on its own.** The safeguard plan asks for roughly €1M a year. Missed billing is a symptom; the
accounts show costs growing faster than sales. We start here because these are gaps that accounting can check, and nobody has to
be hired to do it.

**Beyond Brévane.** Lift, heating, plumbing and kitchen maintenance firms share the same chain: a visit, a contract, a rate
card, an invoice. Our architecture audit budgets
15 to 26 person-days for another trade, as a separate pilot, without writing into accounting software
([details](docs/PASSAGE-A-L-ECHELLE.md)).

## Architecture

What happens to a report:

```mermaid
flowchart LR
    T["Text<br/>typed or dictated"] --> M["AI model,<br/>or rule-based<br/>fallback"]
    M --> K["Part catalogue<br/>matches references"]
    K --> V["Technician<br/>reviews"]
    V --> R["Python rules<br/>compute amounts"]
    R --> C["Accounting<br/>approves"]
```

How the code is laid out:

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

A GitHub workflow for ruff, pytest and the frontend build is written, but it is not active on this repository.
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
  in it are lost. Outside demo mode they are kept, but there is no database migration yet: a copy kept from
  an older version lacks the new tables, and the owner, invoicing queue and warranty pages fail on it.
- **The live demo has no accounts, on purpose.** The event rules forbid any login wall, so anyone can write. Entries are
  signed with a role picked on screen, not a verified identity. The server refuses an approval or a correction from anyone
  outside accounting, but it trusts the name it is given. Writes are capped at 60 a minute per address.
  `POST /api/demo/reset` restores the original data, and needs a token when `RELAIS_RESET_JETON` is set, as in `render.yaml`. In production, identity would come from the company's own session.
- **Data leaves for the AI provider** when a key is set. Each dictation sends the dictated text, the name and city of that job's
  customer, the type, brand and model of the machine, the list of part families, and up to 40 part names and references from
  the catalogue. If the machine's brand is unknown, the list of brands in the catalogue goes too. Relais adds no staff or
  contact name, no other customer and no amount. The dictated text itself is not filtered: whatever the technician says is sent.
  **A photo of a work order is sent whole**, with everything written on it: names, phone numbers, signature. Relais keeps no copy of the photo.
- **Not built:** reminders, projects and deposits, leak inspections.

Where we departed from our own specification: [`ECARTS.md`](ECARTS.md).

## Credits

- **Hosting:** Boat, a virtual machine running our Docker image. It is due to stop on 20 December around 02:56 Paris time.
  Backup on Render's free plan, with the same AI: <https://relais-6uz3.onrender.com>. After 15 quiet minutes, its first page can take about a minute.
  Both run the same application code from this repository.
- **AI at run time:** Claude Sonnet 5.5 through the Anthropic API (`LLM_PROVIDER=anthropic`, `LLM_MODEL=claude-sonnet-5-5`).
  Active on the live app: one dictation was read by the real model in 1.3 s. OpenRouter is supported too, tested with simulated answers only.
- **Open source:** FastAPI, Uvicorn, Pydantic, HTTPX, React, React Router, Vite, Tailwind CSS, Playwright, pytest, Ruff, uv.
- **External data:** none. **Sponsor tools:** Boat (cloud sandbox, credits obtained at the event) hosts the live app; Render free tier is the backup. No other sponsor tool.
- **Dataset and starter kit:** [Kaoly Hackathon 2026](https://github.com/abhinxx/kaoly-hackathon-2026). The organisers'
  guides are still in `docs/01` to `docs/06`.
