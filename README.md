# Industrial Asset Risk Register

CyberSecurity 4.0 Experiential Learning project for Topic 4. The register links industrial equipment to explainable likelihood and impact assessments and tracks treatment decisions.

[Submission files](#deliverables) · [Repository layout](#repository-layout) · [Run the tests](#run-the-tests)

## Run the local demo

Run the whole app (database + backend + frontend) with one command — no
env file, certificates, or `make` required.

**Prerequisite:** [Docker Desktop](https://www.docker.com/products/docker-desktop/)
installed and running.

```bash
# Clone this repository, then enter the inner app folder:
cd industrace

# Build and start everything (first run builds the images, so allow a few minutes):
docker compose -f docker-compose.simple.yml up --build --wait
```

Once Compose reports the services are ready, open [the local demo](http://localhost:8080). Use the **Northstar Process Works** review account:

- **Email:** `reviewer@northstar.example`
- **Password:** `Northstar-Demo!46`

The reviewer can work with risks and equipment. The local administrator account is `admin@example.com` with `Admin@123456!`. Both are demo credentials. Open **Overview → Plant equipment** to see the pump, conveyor, compressor, and cooling tower drive.

To reset everything (including the local database volume) and start fresh:

```bash
docker compose -f docker-compose.simple.yml down -v
docker compose -f docker-compose.simple.yml up --build --wait
```

> These are local-development default secrets for a throwaway demo stack on
> your own machine only. For other deployment modes, see the
> [Industrace deployment guide](industrace/README.md).

---

## Course brief

**Course:** CyberSecurity 4.0 — EL Project · **Topic:** 4 · **Difficulty:** I
**App:** Vue 3 frontend, FastAPI backend, PostgreSQL 15, and nginx, run with Docker Compose.

> "Industrial Asset Risk Register: Create an automated risk-assessment system for
> PLCs, RTUs, HMIs, IEDs, servers, sensors, and network devices in an industrial
> environment. Prioritize risks based on likelihood and impact."
>
> **Deliverable required:** Risk-register application/dashboard

## What this project is

An open-source, demoable **Industrial Asset Risk Register** for OT/ICS environments,
built as a custom module on top of **Industrace** (open-source OT asset-management
platform, AGPL-3.0). It turns asset inventory + vulnerability intelligence into a
classic, explainable **likelihood × impact (5×5) risk register** with treatment
workflow and a dashboard — the gap between heavyweight academic risk models and
under-powered industrial CMDBs.

## Deliverables

| Deliverable | Files |
| --- | --- |
| Project report | [PDF](docs/report/Industrial-Asset-Risk-Register-Report.pdf), [editable Word document](docs/report/Industrial-Asset-Risk-Register-Report.docx), [LaTeX source ZIP](docs/report/Industrial-Asset-Risk-Register-Report-LaTeX.zip) |
| Presentation | [PowerPoint with current site screenshots](docs/presentation/Industrial-Asset-Risk-Register.pptx) |
| IEEE-style paper | [PDF](paper/Industrial-Asset-Risk-Register-IEEE-Access.pdf), [LaTeX source ZIP](paper/Industrial-Asset-Risk-Register-LaTeX.zip) |

Use the [demo runbook](docs/demo/runbook.md) for the live walkthrough. The [risk-register CSV](docs/img/risk-register.csv) is a sample application export.

## Run the tests

With the demo running, run these commands from `industrace/frontend`:

```sh
npm ci
npm run test:unit
npm run test:e2e
npm run i18n:validate
npm run build
```

The browser tests use the demo on port 8080. Set `CYPRESS_BASE_URL` when using a different port. If you have changed the demo credentials, set `CYPRESS_DEMO_EMAIL` and `CYPRESS_DEMO_PASSWORD` for the test run. Set `CYPRESS_NORTHSTAR_PASSWORD` if you use a different Northstar reviewer password.

From `industrace`, run the backend suite with `docker compose -f docker-compose.simple.yml exec -T backend python -m pytest -q`. For the optional probe suite, install `requirements.probe.txt` and `pytest` in a Python virtual environment, then run `python -m pytest -q` from `industrace/probe`.

## Repository layout

| Directory | Contents |
| --- | --- |
| [`industrace/`](industrace/) | Application, Compose files, tests, and upstream deployment documentation |
| [`docs/`](docs/README.md) | Project report, presentation, demo material, engineering notes, and verification records |
| [`paper/`](paper/README.md) | IEEE-style paper, LaTeX bundle, and evaluation workspace |
| [`remix-interactive-data-dashboard/`](remix-interactive-data-dashboard/) | Standalone UI prototype used as a design reference |

## Ground rules

- **AGPL-3.0 attribution** (Industrace) must be retained in all builds and the report.
- **No black-box ML** for the core scoring; all automated suggestions are explainable
  rule derivations, with mandatory human override (IEC 62443-3-2 / NIST SP 800-30).
- **Citations must be verified** (DOIs resolved, PDFs read) before the report is final.
  The [literature review](docs/research/literature-review.md) was assembled via the OpenAlex API and is a curated
  shortlist, not an exhaustive review.
- **NIST CSF gap-analysis tool is out of scope** for the build; at most one mapping
  slide in the presentation. See `docs/repos.md`.
