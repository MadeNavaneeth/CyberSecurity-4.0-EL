# backend/app/init_data/seed_risk_register.py
"""
Idempotent seed for the Industrial Asset Risk Register module.

Two steps:
1. Seed the global ThreatLibrary (ATT&CK for ICS inspired techniques).
   Idempotent on `technique_id`.
2. For each tenant that has no risk entries yet, create >= 50 RiskEntry rows
   across the existing assets (map asset-type names to classes via the
   substring rules in app.services.risk_register_rules), with a realistic
   mixed distribution of statuses, treatments, owners and scores
   (some critical L>=4 & I>=4, a decent number of closed entries).

Usage:
    python -m app.init_data.seed_risk_register            # apply
    python -m app.init_data.seed_risk_register --dry-run  # report only, writes nothing
"""
import sys
import random
import uuid
from datetime import datetime, timedelta, date

from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.models import Tenant, Asset, User
from app.models.risk_register import ThreatLibrary, RiskEntry
from app.crud import risk_register as crud_risk_register
from app.services.risk_register_rules import suggest_likelihood, suggest_impact

# ---------------------------------------------------------------------------
# Threat library (ATT&CK for ICS inspired). technique_id is the natural key.
# ---------------------------------------------------------------------------

THREATS = [
    {"technique_id": "T0831", "name": "Modbus Write / Modify Controller Tasking", "tactic": "Impair Process Control", "category": "network", "description": "Adversaries write directly to PLCs/RTUs via industrial protocols (e.g. Modbus) to alter control logic or tasking."},
    {"technique_id": "T0855", "name": "Unauthorized Command Message", "tactic": "Impair Process Control", "category": "network", "description": "Sending of command messages to control system devices without authorization, causing unintended process behavior."},
    {"technique_id": "T0836", "name": "Modify Parameter", "tactic": "Impair Process Control", "category": "network", "description": "Unauthorized modification of device parameters, setpoints or configuration to alter physical process behavior."},
    {"technique_id": "T0843", "name": "Program Download", "tactic": "Execution", "category": "firmware", "description": "Downloading modified ladder logic or firmware into controllers to gain persistent control over the process."},
    {"technique_id": "T0859", "name": "Firmware Manipulation", "tactic": "Execution", "category": "firmware", "description": "Manipulation or replacement of device firmware to embed malicious capabilities or maintain persistence."},
    {"technique_id": "T0866", "name": "Credential Theft / Dumping", "tactic": "Credential Access", "category": "unauth_access", "description": "Theft of credentials used by HMIs, engineering workstations or jump hosts to access control systems."},
    {"technique_id": "T0886", "name": "Remote Services (HMI / Jump Host)", "tactic": "Lateral Movement", "category": "unauth_access", "description": "Abuse of remote access services (RDP/VNC/SSH) to move laterally from IT into the OT environment."},
    {"technique_id": "T0816", "name": "Denial of Service", "tactic": "Inhibit Response Function", "category": "network", "description": "Flooding or deliberate disruption of network/control services to prevent monitoring and control of the process."},
    {"technique_id": "T0849", "name": "Masquerading", "tactic": "Evasion", "category": "malware", "description": "Disguising malicious tools or traffic as legitimate industrial software or protocols to evade detection."},
    {"technique_id": "T0846", "name": "Remote System Discovery", "tactic": "Discovery", "category": "network", "description": "Discovery of control system assets (PLCs, HMIs, historians) over the network to map the OT environment."},
    {"technique_id": "T0870", "name": "Network Connection Enumeration", "tactic": "Discovery", "category": "network", "description": "Enumerating network connections and relationships between assets to identify control paths and single points of failure."},
    {"technique_id": "T0842", "name": "Network Sniffing", "tactic": "Collection", "category": "network", "description": "Passive sniffing of industrial protocol traffic to harvest data, credentials or process information."},
    {"technique_id": "T0807", "name": "Command-Line Interface Abuse", "tactic": "Execution", "category": "other", "description": "Abuse of command-line interpreters on engineering workstations and servers to execute unauthorized commands."},
    {"technique_id": "T0853", "name": "Scripting", "tactic": "Execution", "category": "malware", "description": "Use of scripted tooling to automate abuse of control system protocols and applications."},
    {"technique_id": "T0865", "name": "Spearphishing Attachment", "tactic": "Initial Access", "category": "malware", "description": "Targeted phishing emails with malicious attachments aimed at personnel with OT access."},
    {"technique_id": "T1566", "name": "Phishing", "tactic": "Initial Access", "category": "malware", "description": "Generic phishing campaigns used to gain initial access to corporate IT that bridges into OT."},
    {"technique_id": "T1078", "name": "Valid Accounts (Insider Misuse)", "tactic": "Persistence", "category": "insider", "description": "Misuse of legitimate accounts by insiders or contractors to perform unauthorized actions."},
    {"technique_id": "T1200", "name": "Hardware Additions / Unauthorized Physical Access", "tactic": "Initial Access", "category": "other", "description": "Introduction of unauthorized hardware (rogue devices, USB, laptops) into control system zones."},
    {"technique_id": "T0812", "name": "Default Credentials", "tactic": "Initial Access", "category": "unauth_access", "description": "Use of default or weak credentials on HMIs, PLCs, historians and network devices."},
    {"technique_id": "T0862", "name": "Supply Chain Compromise", "tactic": "Initial Access", "category": "supply_chain", "description": "Compromise via vendor software, hardware or services introduced into the control environment."},
    {"technique_id": "SUP-001", "name": "Third-Party Maintenance Compromise", "tactic": "Initial Access", "category": "supply_chain", "description": "Abuse of third-party remote maintenance access (vendor laptops, service VPNs) to reach OT assets."},
    {"technique_id": "HW-001", "name": "Hardware Failure / Aging Component", "tactic": "Impact", "category": "hw_failure", "description": "Failure of aging hardware (PSUs, relays, I/O cards) causing loss of monitoring or control capability."},
]

TARGET_ENTRIES_PER_TENANT = 60

STATUS_POOL = (
    ["open"] * 24 + ["in_progress"] * 12 + ["mitigated"] * 9 + ["accepted"] * 6 + ["closed"] * 9
)
TREATMENT_POOL = (
    ["mitigate"] * 33 + ["accept"] * 12 + ["transfer"] * 9 + ["avoid"] * 6
)
CRITICAL_PAIRS = [
    (4, 4), (4, 5), (5, 4), (5, 5), (3, 5), (5, 3),
    (4, 4), (5, 4), (4, 5), (5, 5), (4, 4), (3, 5),
]
EXISTING_CONTROLS_POOL = [
    "Network segmentation (industrial DMZ)",
    "IEC 62443 zones and conduits",
    "Firewall rule set reviewed quarterly",
    "Antivirus / EDR on HMIs and servers",
    "Patch management program",
    "Backup and restore tested",
    "Unique accounts and access control",
    "Remote access via jump host with MFA",
    "Network intrusion detection (NRS)",
    "Vendor maintenance supervised on-site",
]


def missing_threats(db: Session):
    existing = {
        row.technique_id
        for row in db.query(ThreatLibrary.technique_id).all()
    }
    return [t for t in THREATS if t["technique_id"] not in existing]


def plan_entries(
    db: Session,
    tenant: Tenant,
    assets,
    users,
    rng: random.Random,
):
    """Build the list of create_risk_entry kwargs for one tenant (no DB writes)."""
    statuses = STATUS_POOL[:]
    treatments = TREATMENT_POOL[:]
    rng.shuffle(statuses)
    rng.shuffle(treatments)

    created_by = users[0].id if users else None
    asset_dicts = {a.id: crud_risk_register.build_asset_dict(db, a) for a in assets}

    now = datetime.utcnow()
    today = date.today()
    planned = []

    for i in range(TARGET_ENTRIES_PER_TENANT):
        asset = assets[(i * 7 + 3) % len(assets)]
        threat = THREATS[(i * 5 + 1) % len(THREATS)]
        link_threat = (i % 5) != 4  # ~80% of entries link the threat library
        threat_id = None
        if link_threat:
            threat_row = (
                db.query(ThreatLibrary)
                .filter(ThreatLibrary.technique_id == threat["technique_id"])
                .first()
            )
            threat_id = threat_row.id if threat_row else None

        status = statuses[i % len(statuses)]
        treatment = treatments[i % len(treatments)]
        suggested = (i % 3 == 2)

        if suggested:
            cve_ctx = crud_risk_register.get_cve_context(db, asset.id, tenant.id)
            likelihood, l_inputs = suggest_likelihood(
                asset_dicts[asset.id], cve_ctx["cve_max_cvss"], cve_ctx["kev_hits"]
            )
            impact, i_inputs = suggest_impact(asset_dicts[asset.id])
        else:
            if i < len(CRITICAL_PAIRS):
                likelihood, impact = CRITICAL_PAIRS[i]
            else:
                likelihood = rng.choice([1, 2, 2, 3, 3, 3, 4, 4, 5])
                impact = rng.choice([1, 2, 2, 3, 3, 4, 4, 5])
            l_inputs, i_inputs = None, None

        if status in ("mitigated", "accepted", "closed"):
            residual_likelihood = max(1, likelihood - rng.choice([1, 2]))
            residual_impact = max(1, impact - rng.choice([0, 1, 1]))
        elif rng.random() < 0.2:
            residual_likelihood = max(1, likelihood - 1)
            residual_impact = impact
        else:
            residual_likelihood, residual_impact = None, None

        if status in ("mitigated", "accepted", "closed"):
            due_date = today - timedelta(days=rng.randint(5, 150))
        else:
            due_date = today + timedelta(days=rng.randint(-20, 180))

        created_at = now - timedelta(days=rng.randint(5, 400), hours=rng.randint(0, 23))
        owner_id = users[i % len(users)].id if users and (i % 5) != 4 else None
        asset_type_name = (asset.asset_type.name if asset.asset_type else "asset")

        controls_count = i % 4
        existing_controls = EXISTING_CONTROLS_POOL[i % 3 : i % 3 + controls_count]

        planned.append(
            {
                "asset_id": asset.id,
                "tenant_id": tenant.id,
                "created_by": created_by,
                "title": f"{threat['name']} — {asset.name}",
                "description": (
                    f"Potential {threat['category'].replace('_', ' ')} scenario: "
                    f"{threat['name']} affecting {asset.name} ({asset_type_name}). "
                    f"Seeded demo risk register entry."
                ),
                "category": threat["category"],
                "likelihood": likelihood,
                "impact": impact,
                "threat_id": threat_id,
                "existing_controls": existing_controls,
                "residual_likelihood": residual_likelihood,
                "residual_impact": residual_impact,
                "treatment": treatment,
                "owner_id": owner_id,
                "status": status,
                "due_date": due_date,
                "l_inputs": l_inputs,
                "i_inputs": i_inputs,
                "created_at": created_at,
            }
        )

    # Final guarantee: at least 5 critical entries (L>=4 and I>=4)
    critical = sum(1 for e in planned if e["likelihood"] >= 4 and e["impact"] >= 4)
    if critical < 5:
        for e in planned:
            if critical >= 5:
                break
            e["likelihood"], e["impact"] = 4, 4
            e["l_inputs"], e["i_inputs"] = None, None
            critical += 1

    return planned


def main():
    dry_run = "--dry-run" in sys.argv
    rng = random.Random(42)

    db = SessionLocal()
    try:
        to_create = missing_threats(db)
        print(f"Threat library: {len(THREATS)} defined, {len(to_create)} to create")

        tenants = db.query(Tenant).all()
        print(f"Tenants found: {len(tenants)}")

        plan = []
        for tenant in tenants:
            existing = (
                db.query(RiskEntry).filter(RiskEntry.tenant_id == tenant.id).count()
            )
            if existing > 0:
                print(
                    f"Tenant {tenant.name} ({tenant.id}): {existing} risk entries already exist — skipping (idempotent)"
                )
                continue

            assets = (
                db.query(Asset)
                .filter(Asset.tenant_id == tenant.id, Asset.deleted_at == None)  # noqa: E711
                .all()
            )
            users = (
                db.query(User)
                .filter(User.tenant_id == tenant.id, User.is_active == True, User.deleted_at == None)  # noqa: E711
                .all()
            )
            if not assets:
                print(f"Tenant {tenant.name} ({tenant.id}): no assets — skipping")
                continue

            entries = plan_entries(db, tenant, assets, users, rng)
            plan.append((tenant, entries))
            critical = sum(1 for e in entries if e["likelihood"] >= 4 and e["impact"] >= 4)
            closed = sum(1 for e in entries if e["status"] == "closed")
            print(
                f"Tenant {tenant.name}: planned {len(entries)} entries "
                f"(assets={len(assets)}, users={len(users)}, critical={critical}, closed={closed})"
            )

        if dry_run:
            print("DRY RUN — nothing written")
            return

        for t in to_create:
            db.add(ThreatLibrary(id=uuid.uuid4(), **t))
        db.flush()
        print(f"Threat library: created {len(to_create)} entries")

        created = 0
        for tenant, entries in plan:
            for e in entries:
                crud_risk_register.create_risk_entry(db, **e)
                created += 1
        print(f"Risk entries created: {created}")
        print("Seed completed")
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    main()
