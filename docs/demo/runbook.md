# Industrial Asset Risk Register demo

## Start from a clone

Start Docker Desktop. From the repository root, run:

```sh
cd industrace
docker compose -f docker-compose.simple.yml up --build --wait
```

Open [the local demo](http://localhost:8080). The [README](../../README.md) lists the seeded credentials. The first startup applies database migrations and seeds 45 assets and 94 risks, including four machinery records. The database persists across restarts.

To run a separate copy, use a new Compose project name and set `INDUSTRACE_DEMO_PORT` to a free port. For example, in PowerShell:

```powershell
$env:INDUSTRACE_DEMO_PORT = '8081'
docker compose -p industrace-review -f docker-compose.simple.yml up --build --wait
```

Open [the separate demo](http://localhost:8081). This project has its own database and is suitable for rehearsing changes to risk entries.

## Walk through the demo

1. Sign in. The **Risk register** opens with the highest scores first. Point out the open, critical, and overdue counts.
2. Open **Risk matrix**. Select a cell in **Before controls** to filter the list. Open the matrix again and switch to **After controls** to see remaining risk.
3. Open a risk title. Review the score, linked asset, owner, and due date. Expand **Technical details** and **Change history**. Use **Reassess score** to see a fresh suggestion.
4. In the separate demo, choose **Add risk**. Select an asset and choose **Suggest scores**. Enter a title and category, then save. Search for the new risk, open it, and use **Edit risk**.
5. Under **More actions**, choose **Export CSV** to download the current results or **Print** for the print view.
6. Open **Assets**, select an asset, and follow its **Risk register** link to view only that asset's risks. Return to **Overview** for the overall metrics.

## Troubleshoot

From `industrace`, run:

```sh
docker compose -f docker-compose.simple.yml ps
docker compose -f docker-compose.simple.yml logs --tail 100 backend frontend
```

The [health endpoint](http://localhost:8080/api/health) reports database connectivity. If Docker is unavailable during the presentation, open the [offline slides](../archive/presentation/index.html). The [sample CSV](../img/risk-register.csv) shows the exported fields.

Stop the demo with `docker compose -f docker-compose.simple.yml down`. Use the same Compose project name when stopping a separate copy.
