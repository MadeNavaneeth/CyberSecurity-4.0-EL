# backend/app/init_data/seed_demo_expansion.py
"""
Idempotent demo dataset expansion for the Industrial Asset Risk Register module.

Extends the upstream demo dataset (15 assets) with 26 new assets and ~30 new
risk register entries. Only ADDS rows — never modifies or deletes existing data.

Idempotency:
- Assets are keyed by name: an asset whose name already exists in the tenant is
  skipped (its interface is still created if missing).
- Risk entries are keyed by (tenant_id, asset_id, title) where the title is
  "<Threat technique name> — <Asset name>", mirroring seed_risk_register.py.
- Asset dependencies are seeded as a coherent OT topology (DEPENDENCY_EDGES).
  If the tenant already holds >= 15 asset_dependencies the topology is skipped;
  otherwise an edge is skipped when the same (dependent, dependency) pair
  already exists. Edges whose endpoints are missing are reported and skipped.
- New asset types (e.g. "IED Relay") are only created when missing.

Usage:
    python -m app.init_data.seed_demo_expansion            # apply
    python -m app.init_data.seed_demo_expansion --dry-run  # report only, writes nothing
"""
import sys
import uuid
import random
from datetime import datetime, timedelta, date

from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.models import (
    Tenant,
    Asset,
    AssetType,
    AssetInterface,
    AssetStatus,
    AssetDependency,
    Site,
    Area,
    Location,
    Manufacturer,
    User,
)
from app.models.risk_register import ThreatLibrary, RiskEntry
from app.crud import risk_register as crud_risk_register

# ---------------------------------------------------------------------------
# Asset types that may be created if missing (prefer reusing existing types).
# ---------------------------------------------------------------------------

NEW_ASSET_TYPES = {
    "IED Relay": {
        "description": "Intelligent Electronic Device protection relay",
        "purdue_level": 1,
    },
}

# ---------------------------------------------------------------------------
# 26 new assets. type_hint is fuzzy-matched against existing AssetType names.
# manufacturer is assigned only when one of the seeded manufacturers
# (Siemens / Rockwell Automation / Schneider Electric / ABB) is plausible by name.
# ---------------------------------------------------------------------------

ASSETS = [
    # --- PLCs (4) ---
    {"name": "S7-1500 PLC — Cooling Line 2", "tag": "PLC-CL2", "type_hint": "PLC",
     "description": "Siemens S7-1500 PLC controlling the cooling line 2 process",
     "model": "S7-1500", "manufacturer": "Siemens", "purdue_level": 1,
     "business_criticality": "high", "remote_access": True, "remote_access_type": "attended",
     "physical_access_ease": "internal", "risk_score": 8.5,
     "ip": "10.10.1.21", "protocols": ["OPC UA"]},
    {"name": "ControlLogix 5570 — Line 3", "tag": "PLC-L3", "type_hint": "PLC",
     "description": "Rockwell ControlLogix 5570 PLC for assembly line 3",
     "model": "ControlLogix 5570", "manufacturer": "Rockwell Automation", "purdue_level": 1,
     "business_criticality": "high", "remote_access": True, "remote_access_type": "attended",
     "physical_access_ease": "internal", "risk_score": 8.0,
     "ip": "10.10.1.22", "protocols": ["EtherNet-IP"]},
    {"name": "Modicon M340 — Boiler Feed", "tag": "PLC-BFD", "type_hint": "PLC",
     "description": "Schneider Modicon M340 PLC for boiler feed water control",
     "model": "Modicon M340", "manufacturer": "Schneider Electric", "purdue_level": 1,
     "business_criticality": "critical", "remote_access": False, "remote_access_type": "none",
     "physical_access_ease": "internal", "risk_score": 9.0,
     "ip": "10.10.1.23", "protocols": ["Modbus"]},
    {"name": "MicroLogix 1400 — Packaging", "tag": "PLC-PKG", "type_hint": "PLC",
     "description": "Rockwell MicroLogix 1400 PLC for the packaging line",
     "model": "MicroLogix 1400", "manufacturer": "Rockwell Automation", "purdue_level": 1,
     "business_criticality": "medium", "remote_access": True, "remote_access_type": "attended",
     "physical_access_ease": "internal", "risk_score": 6.5,
     "ip": "10.10.1.24", "protocols": ["EtherNet-IP"]},
    # --- RTUs (3) ---
    {"name": "RTU — Tank Farm Feeder 2", "tag": "RTU-TF2", "type_hint": "RTU",
     "description": "Schneider Modicon RTU for tank farm feeder 2 monitoring",
     "model": "Modicon RTU", "manufacturer": "Schneider Electric", "purdue_level": 1,
     "business_criticality": "high", "remote_access": True, "remote_access_type": "unattended",
     "physical_access_ease": "external", "risk_score": 7.5,
     "ip": "10.10.1.31", "protocols": ["DNP3"]},
    {"name": "RTU — Pump Station 2", "tag": "RTU-PS2", "type_hint": "RTU",
     "description": "ABB RTU560 for pump station 2 remote telemetry",
     "model": "RTU560", "manufacturer": "ABB", "purdue_level": 1,
     "business_criticality": "medium", "remote_access": True, "remote_access_type": "attended",
     "physical_access_ease": "external", "risk_score": 6.0,
     "ip": "10.10.1.32", "protocols": ["DNP3"]},
    {"name": "RTU — Wellhead 3", "tag": "RTU-WH3", "type_hint": "RTU",
     "description": "Schneider Modicon RTU for wellhead 3 flow control",
     "model": "Modicon RTU", "manufacturer": "Schneider Electric", "purdue_level": 1,
     "business_criticality": "high", "remote_access": True, "remote_access_type": "unattended",
     "physical_access_ease": "external", "risk_score": 7.0,
     "ip": "10.10.1.33", "protocols": ["Modbus"]},
    # --- HMIs (3) ---
    {"name": "PanelView Plus — Boiler Area", "tag": "HMI-BLR", "type_hint": "HMI",
     "description": "Rockwell PanelView Plus operator panel for the boiler area",
     "model": "PanelView Plus 7", "manufacturer": "Rockwell Automation", "purdue_level": 2,
     "business_criticality": "high", "remote_access": False, "remote_access_type": "none",
     "physical_access_ease": "internal", "risk_score": 6.5,
     "ip": "10.10.2.21", "protocols": ["EtherNet-IP"]},
    {"name": "HMI — Packaging Line", "tag": "HMI-PKG", "type_hint": "HMI",
     "description": "Siemens KTP700 HMI for packaging line operations",
     "model": "KTP700", "manufacturer": "Siemens", "purdue_level": 2,
     "business_criticality": "medium", "remote_access": True, "remote_access_type": "attended",
     "physical_access_ease": "internal", "risk_score": 5.5,
     "ip": "10.10.2.22", "protocols": ["OPC UA"]},
    {"name": "HMI — Tank Farm", "tag": "HMI-TF", "type_hint": "HMI",
     "description": "Schneider Harmony XBTGT HMI for tank farm visualization",
     "model": "Harmony XBTGT", "manufacturer": "Schneider Electric", "purdue_level": 2,
     "business_criticality": "medium", "remote_access": False, "remote_access_type": "none",
     "physical_access_ease": "external", "risk_score": 6.0,
     "ip": "10.10.2.23", "protocols": ["Modbus"]},
    # --- IEDs (3) ---
    {"name": "Protection Relay — Feeder 12", "tag": "IED-FDR12", "type_hint": "IED Relay",
     "description": "ABB Relion 615 protection relay for feeder 12",
     "model": "Relion 615", "manufacturer": "ABB", "purdue_level": 1,
     "business_criticality": "high", "remote_access": True, "remote_access_type": "attended",
     "physical_access_ease": "internal", "risk_score": 8.0,
     "ip": "10.10.1.41", "protocols": ["DNP3"]},
    {"name": "Protection Relay — Transformer T4", "tag": "IED-T4", "type_hint": "IED Relay",
     "description": "Siemens SIPROTEC 5 protection relay for transformer T4",
     "model": "SIPROTEC 5", "manufacturer": "Siemens", "purdue_level": 1,
     "business_criticality": "critical", "remote_access": True, "remote_access_type": "attended",
     "physical_access_ease": "internal", "risk_score": 9.5,
     "ip": "10.10.1.42", "protocols": ["DNP3"]},
    {"name": "IED — Substation Metering", "tag": "IED-MTR", "type_hint": "IED Relay",
     "description": "ABB Relion 670 metering IED for the substation incomer",
     "model": "Relion 670", "manufacturer": "ABB", "purdue_level": 2,
     "business_criticality": "medium", "remote_access": True, "remote_access_type": "unattended",
     "physical_access_ease": "dmz", "risk_score": 5.0,
     "ip": "10.10.1.43", "protocols": ["DNP3"]},
    # --- Servers / workstation (6) ---
    {"name": "Historian Backup Server", "tag": "SRV-HISTBKP", "type_hint": "Server",
     "description": "Siemens Process Historian backup server for long-term process data",
     "model": "Process Historian", "manufacturer": "Siemens", "purdue_level": 3,
     "business_criticality": "high", "remote_access": True, "remote_access_type": "unattended",
     "physical_access_ease": "internal", "risk_score": 8.5,
     "ip": "10.10.3.21", "protocols": ["HTTPS"]},
    {"name": "OPC UA Gateway", "tag": "GW-OPC", "type_hint": "Gateway",
     "description": "OPC UA gateway bridging control-level OPC servers to supervisory layer",
     "model": "UA Gateway", "manufacturer": None, "purdue_level": 3,
     "business_criticality": "high", "remote_access": True, "remote_access_type": "unattended",
     "physical_access_ease": "internal", "risk_score": 7.0,
     "ip": "10.10.3.24", "protocols": ["OPC UA"]},
    {"name": "OT Engineering Workstation", "tag": "EWS-OT1", "type_hint": "EWS",
     "description": "Engineering workstation for control system configuration and maintenance",
     "model": "Workstation Pro", "manufacturer": None, "purdue_level": 2,
     "business_criticality": "high", "remote_access": True, "remote_access_type": "unattended",
     "physical_access_ease": "internal", "risk_score": 8.0,
     "ip": "10.10.2.25", "protocols": ["OPC UA"]},
    {"name": "OT Domain Controller", "tag": "SRV-OTDC", "type_hint": "Server",
     "description": "Active Directory domain controller for the OT Windows domain",
     "model": "PowerEdge R650", "manufacturer": None, "purdue_level": 4,
     "business_criticality": "high", "remote_access": True, "remote_access_type": "unattended",
     "physical_access_ease": "internal", "risk_score": 7.5,
     "ip": "10.10.4.21", "protocols": ["HTTPS"]},
    {"name": "Security Event Collector", "tag": "SRV-SEC", "type_hint": "Server",
     "description": "SIEM log collector for OT security events and audit trails",
     "model": "Appliance 7100", "manufacturer": None, "purdue_level": 3,
     "business_criticality": "high", "remote_access": True, "remote_access_type": "attended",
     "physical_access_ease": "internal", "risk_score": 7.0,
     "ip": "10.10.3.22", "protocols": ["HTTPS"]},
    {"name": "OT Patch Server", "tag": "SRV-PATCH", "type_hint": "Server",
     "description": "WSUS/SCCM patch distribution server for OT endpoints",
     "model": "Appliance 7200", "manufacturer": None, "purdue_level": 3,
     "business_criticality": "medium", "remote_access": True, "remote_access_type": "attended",
     "physical_access_ease": "internal", "risk_score": 6.0,
     "ip": "10.10.3.23", "protocols": ["HTTPS"]},
    # --- Sensors (4) ---
    {"name": "Pressure Transmitter Rack B", "tag": "SENS-PRB", "type_hint": "Sensor",
     "description": "Pressure transmitter rack B for hydraulic system monitoring",
     "model": "P785", "manufacturer": None, "purdue_level": 0,
     "business_criticality": "medium", "remote_access": False, "remote_access_type": "none",
     "physical_access_ease": "internal", "risk_score": 4.0,
     "ip": "10.10.0.21", "protocols": ["Modbus"]},
    {"name": "Flow Meter — Line 2", "tag": "SENS-FL2", "type_hint": "Sensor",
     "description": "Magnetic flow meter for line 2 throughput measurement",
     "model": "Promag 400", "manufacturer": None, "purdue_level": 0,
     "business_criticality": "medium", "remote_access": False, "remote_access_type": "none",
     "physical_access_ease": "internal", "risk_score": 5.0,
     "ip": "10.10.0.22", "protocols": ["Modbus"]},
    {"name": "Temperature Skid 1", "tag": "SENS-TS1", "type_hint": "Sensor",
     "description": "Temperature transmitter skid 1 for reactor inlet monitoring",
     "model": "T775", "manufacturer": None, "purdue_level": 0,
     "business_criticality": "low", "remote_access": False, "remote_access_type": "none",
     "physical_access_ease": "internal", "risk_score": 3.0,
     "ip": "10.10.0.23", "protocols": ["Modbus"]},
    {"name": "Level Transmitter — Tank 3", "tag": "SENS-LVL3", "type_hint": "Sensor",
     "description": "Radar level transmitter for tank 3 inventory monitoring",
     "model": "Levelflex 1200", "manufacturer": None, "purdue_level": 0,
     "business_criticality": "medium", "remote_access": False, "remote_access_type": "none",
     "physical_access_ease": "external", "risk_score": 5.5,
     "ip": "10.10.0.24", "protocols": ["Modbus"]},
    # --- Network devices (3) ---
    {"name": "Managed Switch — MCC-2", "tag": "SW-MCC2", "type_hint": "Switch",
     "description": "Siemens SCALANCE managed switch for motor control center 2",
     "model": "SCALANCE X204", "manufacturer": "Siemens", "purdue_level": 2,
     "business_criticality": "high", "remote_access": True, "remote_access_type": "attended",
     "physical_access_ease": "internal", "risk_score": 6.5,
     "ip": "10.10.2.24", "protocols": ["HTTPS"]},
    {"name": "OT DMZ Firewall", "tag": "FW-DMZ", "type_hint": "Firewall",
     "description": "Siemens SCALANCE S615 firewall enforcing the OT DMZ boundary",
     "model": "SCALANCE S615", "manufacturer": "Siemens", "purdue_level": 3.5,
     "business_criticality": "critical", "remote_access": True, "remote_access_type": "attended",
     "physical_access_ease": "dmz", "risk_score": 9.0,
     "ip": "10.10.9.21", "protocols": ["HTTPS"]},
    {"name": "Remote Access Gateway", "tag": "GW-RAG", "type_hint": "Gateway",
     "description": "Schneider EcoStruxure secure remote access gateway for vendor VPN access",
     "model": "EcoStruxure Secure Remote Access", "manufacturer": "Schneider Electric", "purdue_level": 3.5,
     "business_criticality": "high", "remote_access": True, "remote_access_type": "unattended",
     "physical_access_ease": "dmz", "risk_score": 7.5,
     "ip": "10.10.9.22", "protocols": ["HTTPS"]},
]

# ---------------------------------------------------------------------------
# ~30 risk entries bound to the NEW assets above.
# threats are linked from the ThreatLibrary by technique_id (seeded 22).
# (asset_name, technique_id, likelihood, impact, status, treatment)
# ---------------------------------------------------------------------------

RISK_PLAN = [
    ("S7-1500 PLC — Cooling Line 2",        "T0831",   4, 5, "open",        "mitigate"),
    ("S7-1500 PLC — Cooling Line 2",        "T0843",   3, 4, "in_progress", "mitigate"),
    ("ControlLogix 5570 — Line 3",          "T0855",   4, 4, "open",        "mitigate"),
    ("Modicon M340 — Boiler Feed",          "T0836",   3, 5, "in_progress", "mitigate"),
    ("MicroLogix 1400 — Packaging",         "T0812",   4, 3, "open",        "mitigate"),
    ("RTU — Tank Farm Feeder 2",            "T0846",   4, 3, "open",        "mitigate"),
    ("RTU — Tank Farm Feeder 2",            "T0816",   3, 4, "in_progress", "mitigate"),
    ("RTU — Pump Station 2",                "SUP-001", 4, 4, "open",        "mitigate"),
    ("RTU — Wellhead 3",                    "T0866",   3, 4, "mitigated",   "mitigate"),
    ("PanelView Plus — Boiler Area",        "T0866",   3, 3, "closed",      "mitigate"),
    ("HMI — Packaging Line",                "T0812",   4, 3, "open",        "mitigate"),
    ("HMI — Tank Farm",                     "T0842",   2, 3, "closed",      "accept"),
    ("Protection Relay — Feeder 12",        "T0859",   2, 5, "open",        "mitigate"),
    ("Protection Relay — Transformer T4",   "T0855",   4, 5, "open",        "mitigate"),
    ("IED — Substation Metering",           "T0846",   3, 2, "in_progress", "mitigate"),
    ("Historian Backup Server",             "T0862",   2, 4, "mitigated",   "transfer"),
    ("Historian Backup Server",             "T1566",   3, 3, "closed",      "mitigate"),
    ("OPC UA Gateway",                      "T0886",   4, 4, "open",        "mitigate"),
    ("OT Engineering Workstation",          "T0807",   4, 4, "in_progress", "mitigate"),
    ("OT Engineering Workstation",          "T0865",   4, 3, "open",        "mitigate"),
    ("OT Domain Controller",                "T1078",   3, 4, "in_progress", "mitigate"),
    ("Security Event Collector",            "T0816",   3, 3, "open",        "mitigate"),
    ("OT Patch Server",                     "T0862",   2, 3, "accepted",    "avoid"),
    ("Pressure Transmitter Rack B",         "HW-001",  2, 2, "closed",      "accept"),
    ("Flow Meter — Line 2",                 "HW-001",  2, 3, "closed",      "transfer"),
    ("Level Transmitter — Tank 3",          "T0836",   2, 3, "mitigated",   "mitigate"),
    ("Managed Switch — MCC-2",              "T0870",   3, 3, "open",        "mitigate"),
    ("OT DMZ Firewall",                     "T0886",   4, 5, "open",        "mitigate"),
    ("Remote Access Gateway",               "SUP-001", 5, 4, "open",        "mitigate"),
    ("Managed Switch — MCC-2",              "T0849",   2, 2, "accepted",    "accept"),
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

# ---------------------------------------------------------------------------
# OT dependency topology (26 edges). Endpoints are seeded asset names
# (upstream demo + expansion above). Edges whose endpoints are missing are
# skipped with a printed note.
#
# (dependent_asset_name, dependency_asset_name, dependency_type, criticality,
#  confidence, description)
#
# Notes on adaptation vs the spec:
# - The upstream demo has no "HMI — Main"/"HMI — Local"; its HMI assets are
#   "HMI Display A1" / "HMI Display B1" and are used instead.
# - The historian is "Data Historian" (upstream); "Historian Server" does not
#   exist, so historian edges point from "Data Historian".
# - "HMI — Tank Farm" depends on "RTU — Tank Farm Feeder 2" (the tank-farm
#   telemetry device); no tank-farm PLC is seeded, so this is an RTU edge.
# ---------------------------------------------------------------------------

DEPENDENCY_EDGES = [
    # --- HMIs → nearest control asset (functional, high, template) ----------
    ("HMI Display A1", "PLC Controller A1", "functional", "high", "high",
     "Operator HMI for line A reads process data from PLC Controller A1"),
    ("HMI Display B1", "PLC Controller B1", "functional", "high", "high",
     "Operator HMI for line B reads process data from PLC Controller B1"),
    ("PanelView Plus — Boiler Area", "Modicon M340 — Boiler Feed", "functional", "high", "high",
     "Boiler area HMI depends on the boiler feed PLC"),
    ("HMI — Packaging Line", "MicroLogix 1400 — Packaging", "functional", "high", "high",
     "Packaging line HMI depends on the packaging line PLC"),
    ("HMI — Tank Farm", "RTU — Tank Farm Feeder 2", "functional", "high", "high",
     "Tank farm HMI depends on the tank farm feeder RTU (telemetry via DNP3)"),
    # --- Data Historian → PLC/RTU process data sources (data_flow, high) ----
    ("Data Historian", "S7-1500 PLC — Cooling Line 2", "data_flow", "high", "high",
     "Historian collects OPC UA process data from the cooling line PLC"),
    ("Data Historian", "ControlLogix 5570 — Line 3", "data_flow", "high", "high",
     "Historian collects EtherNet/IP process data from the Line 3 PLC"),
    ("Data Historian", "Modicon M340 — Boiler Feed", "data_flow", "high", "high",
     "Historian collects Modbus process data from the boiler feed PLC"),
    ("Data Historian", "MicroLogix 1400 — Packaging", "data_flow", "high", "high",
     "Historian collects EtherNet/IP process data from the packaging PLC"),
    ("Data Historian", "RTU — Tank Farm Feeder 2", "data_flow", "high", "high",
     "Historian collects DNP3 telemetry from the tank farm RTU"),
    ("Data Historian", "RTU — Pump Station 2", "data_flow", "high", "high",
     "Historian collects DNP3 telemetry from the pump station RTU"),
    ("Data Historian", "RTU — Wellhead 3", "data_flow", "high", "high",
     "Historian collects Modbus telemetry from the wellhead RTU"),
    # --- SCADA Server → controllers (functional, critical) ------------------
    ("SCADA Server", "S7-1500 PLC — Cooling Line 2", "functional", "critical", "high",
     "SCADA supervisory control and monitoring of the cooling line PLC"),
    ("SCADA Server", "ControlLogix 5570 — Line 3", "functional", "critical", "high",
     "SCADA supervisory control and monitoring of the Line 3 PLC"),
    # --- OPC UA Gateway → control layer (functional, high) ------------------
    ("OPC UA Gateway", "S7-1500 PLC — Cooling Line 2", "functional", "high", "high",
     "OPC UA gateway brokers OPC UA traffic from the cooling line PLC"),
    ("OPC UA Gateway", "ControlLogix 5570 — Line 3", "functional", "high", "high",
     "OPC UA gateway brokers OPC UA traffic from the Line 3 PLC"),
    ("OPC UA Gateway", "Modicon M340 — Boiler Feed", "functional", "high", "high",
     "OPC UA gateway brokers OPC UA traffic from the boiler feed PLC"),
    # --- OT Engineering Workstation → OT DMZ Firewall (control_flow, high) --
    ("OT Engineering Workstation", "OT DMZ Firewall", "control_flow", "high", "high",
     "Engineering workstation reaches control assets through the OT DMZ firewall"),
    # --- OT Domain Controller → Managed Switch — MCC-2 (functional, critical)
    ("OT Domain Controller", "Managed Switch — MCC-2", "functional", "critical", "high",
     "OT domain controller depends on the MCC-2 managed switch for control-network connectivity"),
    # --- Remote Access Gateway → OT DMZ Firewall (control_flow, critical) ---
    ("Remote Access Gateway", "OT DMZ Firewall", "control_flow", "critical", "high",
     "Vendor remote access sessions terminate at the OT DMZ firewall"),
    # --- OT Patch Server → OT DMZ Firewall (functional, medium) -------------
    ("OT Patch Server", "OT DMZ Firewall", "functional", "medium", "high",
     "OT patch distribution traverses the OT DMZ firewall"),
    # --- IED relays → Managed Switch — MCC-2 (data_flow, high) --------------
    ("Protection Relay — Feeder 12", "Managed Switch — MCC-2", "data_flow", "high", "high",
     "Feeder 12 protection relay publishes GOOSE/telemetry via the MCC-2 switch"),
    ("Protection Relay — Transformer T4", "Managed Switch — MCC-2", "data_flow", "high", "high",
     "Transformer T4 protection relay publishes GOOSE/telemetry via the MCC-2 switch"),
    ("IED — Substation Metering", "Managed Switch — MCC-2", "data_flow", "high", "high",
     "Substation metering IED publishes telemetry via the MCC-2 switch"),
    # --- Historian backup → primary historian (functional, medium) ----------
    ("Historian Backup Server", "Data Historian", "functional", "medium", "high",
     "Backup historian replicates data from the primary (data) historian"),
    # --- Protection Relay — Feeder 12 → OT DMZ Firewall (logical, low) ------
    ("Protection Relay — Feeder 12", "OT DMZ Firewall", "logical", "low", "high",
     "Protection relay configuration management passes through the OT DMZ firewall"),
]

# Tenant-level idempotency threshold: when the tenant already holds at least
# this many asset_dependencies, the topology is considered present and skipped.
DEPENDENCY_SKIP_THRESHOLD = 15


def norm(s):
    return "".join(ch for ch in (s or "").lower() if ch.isalnum() or ch.isspace()).strip()


def seed_dependencies(db, tenant, name_to_id, admin_user_id, dry_run=False):
    """Seed the demo OT dependency topology for a tenant. Idempotent.

    name_to_id maps asset name -> asset UUID (or the sentinel "planned" for
    assets that will be created in the same run). Two guards make it
    idempotent:
      - tenant-level: if the tenant already holds >= DEPENDENCY_SKIP_THRESHOLD
        asset_dependencies, the whole topology is skipped;
      - edge-level: an edge is skipped when a dependency with the same
        (tenant, dependent_asset_id, dependency_asset_id) pair already exists.
    Logs created/skipped/missing counts.
    """
    existing_count = (
        db.query(AssetDependency)
        .filter(AssetDependency.tenant_id == tenant.id)
        .count()
    )
    print(f"Asset dependencies already in tenant: {existing_count} "
          f"(skip threshold: {DEPENDENCY_SKIP_THRESHOLD})")
    tenant_skip = existing_count >= DEPENDENCY_SKIP_THRESHOLD
    if tenant_skip:
        print(f"⏭️  Dependency topology skipped: tenant already has "
              f">= {DEPENDENCY_SKIP_THRESHOLD} asset_dependencies")

    created = 0
    skipped = 0
    missing = 0
    for dep_name, on_name, dtype, crit, conf, desc in DEPENDENCY_EDGES:
        dep_id, on_id = name_to_id.get(dep_name), name_to_id.get(on_name)
        if dep_id is None or on_id is None:
            missing += 1
            missing_names = [
                n for n, i in ((dep_name, dep_id), (on_name, on_id)) if i is None
            ]
            print(f"   ⚠️  [missing] {dep_name} -> {on_name} — asset(s) not found: "
                  f"{', '.join(missing_names)}")
            continue
        if tenant_skip:
            skipped += 1
            print(f"   [skip] {dep_name} -> {on_name} (tenant already has "
                  f">= {DEPENDENCY_SKIP_THRESHOLD} dependencies)")
            continue
        exists = False
        if dep_id != "planned" and on_id != "planned":
            exists = (
                db.query(AssetDependency)
                .filter(
                    AssetDependency.tenant_id == tenant.id,
                    AssetDependency.dependent_asset_id == dep_id,
                    AssetDependency.dependency_asset_id == on_id,
                )
                .first()
                is not None
            )
        if exists:
            skipped += 1
            print(f"   [skip] {dep_name} -> {on_name} "
                  f"(dependent+dependency pair already exists)")
            continue
        if dry_run or dep_id == "planned" or on_id == "planned":
            if dry_run:
                print(f"   [add]  {dep_name} -> {on_name} | {dtype} | "
                      f"criticality={crit} | confidence={conf} | source=template")
                created += 1
                continue
            print(f"   ⚠️  [unresolved] {dep_name} -> {on_name} — endpoint not yet "
                  f"in DB, skipping")
            missing += 1
            continue
        db.add(AssetDependency(
            id=uuid.uuid4(),
            tenant_id=tenant.id,
            dependent_asset_id=dep_id,
            dependency_asset_id=on_id,
            dependency_type=dtype,
            criticality=crit,
            confidence=conf,
            source="template",
            is_bidirectional="false",
            created_by=admin_user_id,
            description=desc,
            notes="Seeded demo OT dependency topology (seed_demo_expansion.py).",
        ))
        created += 1
        print(f"   ✅ [add] {dep_name} -> {on_name} ({dtype}, criticality={crit})")

    if dry_run:
        print(f"Dependency topology (dry run): planned {created} edge(s), "
              f"skipped {skipped}, missing {missing}")
        return created, skipped, missing

    db.commit()
    print(f"Dependency topology: created {created}, skipped {skipped}, "
          f"missing {missing} (tenant had {existing_count} before this run)")
    return created, skipped, missing


def find_asset_type(db: Session, tenant_id, hint):
    """Fuzzy-match an asset type for the tenant (exact → substring → token overlap)."""
    types = (
        db.query(AssetType)
        .filter((AssetType.tenant_id == tenant_id) | (AssetType.tenant_id.is_(None)))
        .all()
    )
    h = norm(hint)
    for t in types:  # exact (case-insensitive, normalized)
        if norm(t.name) == h:
            return t, "exact"
    best, best_score = None, 0
    h_tokens = set(h.split())
    for t in types:
        n = norm(t.name)
        score = 0
        if h in n or n in h:
            score = 50 + min(len(n), len(h))  # substring wins
        else:
            overlap = len(h_tokens & set(n.split()))
            score = overlap * 10
        if score > best_score:
            best, best_score = t, score
    if best and best_score >= 10:
        return best, f"fuzzy({best_score})"
    return None, None


def find_manufacturer(db: Session, tenant_id, name):
    if not name:
        return None
    mf = (
        db.query(Manufacturer)
        .filter(Manufacturer.tenant_id == tenant_id, Manufacturer.name.ilike(f"%{name}%"))
        .first()
    )
    return mf


def mac_for(ip, seq, used_macs):
    p = [int(x) for x in ip.split(".")]
    base = f"02:0A:0A:{p[2]:02X}:{p[3]:02X}"
    candidate = f"{base}:{seq:02X}"
    n = seq
    while candidate in used_macs:
        n = (n + 37) % 256
        candidate = f"{base}:{n:02X}"
    used_macs.add(candidate)
    return candidate


def free_ip(ip, used_ips):
    p = [int(x) for x in ip.split(".")]
    while ip in used_ips:
        p[3] += 1
        if p[3] > 254:
            p[2] += 1
            p[3] = 1
        ip = ".".join(str(x) for x in p)
    used_ips.add(ip)
    return ip


SITE_PREFERENCE = ["Main Production Plant"]
CLASS_LOCATION_HINTS = {
    "PLC": ["Control Panel A1", "Assembly Line A"],
    "RTU": ["Control Panel B1", "Assembly Line B"],
    "IED Relay": ["Control Panel B1", "Assembly Line B"],
    "IED": ["Control Panel B1", "Assembly Line B"],
    "HMI": ["Control Room Console", "Control Room"],
    "Server": ["Control Room Console", "Control Room"],
    "EWS": ["Control Room Console", "Control Room"],
    "Gateway": ["Control Room Console", "Control Room"],
    "Firewall": ["Control Room Console", "Control Room"],
    "Sensor": ["Control Panel A2", "Assembly Line A"],
    "Switch": ["Control Room Display", "Control Room"],
}


def resolve_location(db: Session, tenant_id, type_hint=None):
    """Pick the best location for an asset class within the preferred site.

    Ranking (highest wins):
      +1000 per SITE_PREFERENCE match (any Main Production Plant location beats a
            name-hinted location elsewhere)
      +100..+1 per CLASS_LOCATION_HINTS match against "<location> <area>"
    Deterministic tie-break: creation order. Falls back gracefully to any
    tenant location (e.g. different demo topology).
    """
    locs = (
        db.query(Location)
        .filter(Location.tenant_id == tenant_id, Location.deleted_at.is_(None))
        .all()
    )
    if not locs:
        return None
    sites = {s.id: s.name for s in db.query(Site).filter(Site.tenant_id == tenant_id).all()}
    areas = {a.id: a for a in db.query(Area).filter(Area.tenant_id == tenant_id).all()}
    hints = CLASS_LOCATION_HINTS.get((type_hint or "").strip(), [])

    def rank(l):
        area = areas.get(l.area_id)
        site_name = sites.get(area.site_id) if area else None
        score = 0
        if (site_name or "") in SITE_PREFERENCE:
            score += 1000
        text = f"{l.name or ''} {area.name if area else ''}".lower()
        for i, h in enumerate(hints):
            if h.lower() in text:
                score += 100 - i
        return score

    locs.sort(key=lambda l: (-rank(l), l.created_at))
    return locs[0]


def main():
    dry_run = "--dry-run" in sys.argv
    rng = random.Random(4242)

    db = SessionLocal()
    try:
        tenants = db.query(Tenant).all()
        print(f"Tenants found: {len(tenants)}")
        if not tenants:
            print("No tenants — nothing to do")
            return

        now = datetime.utcnow()
        today = date.today()

        totals = {"assets": 0, "risk_entries": 0, "asset_types": 0, "interfaces": 0,
                  "asset_dependencies": 0}

        for tenant in tenants:
            print(f"\n=== Tenant {tenant.name} ({tenant.id}) ===")

            fallback_loc = resolve_location(db, tenant.id, None)
            if fallback_loc is None:
                print(f"Tenant {tenant.name}: no location available — skipping")
                continue
            fallback_area = db.query(Area).filter(Area.id == fallback_loc.area_id).first()
            print(f"Location policy: prefer site={SITE_PREFERENCE}; default area="
                  f"{fallback_area.name if fallback_area else None} location={fallback_loc.name}")
            loc_cache = {}

            def loc_for(hint):
                if hint not in loc_cache:
                    loc_cache[hint] = resolve_location(db, tenant.id, hint) or fallback_loc
                return loc_cache[hint]

            # ---- read-only reference data ------------------------------
            asset_name_to_id = {
                a.name: a.id
                for a in db.query(Asset.id, Asset.name)
                .filter(Asset.tenant_id == tenant.id)
                .all()
            }
            existing_asset_names = set(asset_name_to_id)
            used_ips = {
                row[0]
                for row in db.query(AssetInterface.ip_address)
                .filter(AssetInterface.tenant_id == tenant.id)
                .all()
                if row[0]
            }
            used_macs = {
                row[0]
                for row in db.query(AssetInterface.mac_address)
                .filter(AssetInterface.tenant_id == tenant.id)
                .all()
                if row[0]
            }
            threat_by_tid = {
                t.technique_id: t
                for t in db.query(ThreatLibrary).all()
            }
            users = (
                db.query(User)
                .filter(User.tenant_id == tenant.id, User.is_active == True, User.deleted_at.is_(None))  # noqa: E711
                .all()
            )
            tenant_admin = next(
                (u for u in users if getattr(getattr(u, "role", None), "name", None) == "admin"),
                None,
            )
            admin_user_id = tenant_admin.id if tenant_admin else None
            if admin_user_id is None:
                print("⚠️  No active admin user in tenant — asset_dependencies.created_by will be NULL")
            active_status = db.query(AssetStatus).filter(AssetStatus.name == "Active").first()
            if not active_status:
                active_status = db.query(AssetStatus).first()
            if not active_status:
                print(f"Tenant {tenant.name}: no asset statuses — skipping")
                continue

            # ---- plan asset types (create IED Relay if missing) ---------
            asset_types_added = []
            for hint in {a["type_hint"] for a in ASSETS}:
                at, _ = find_asset_type(db, tenant.id, hint)
                if at is None:
                    spec = NEW_ASSET_TYPES.get(hint)
                    if spec:
                        asset_types_added.append((hint, spec))
                    else:
                        print(f"⚠️  No asset type found for hint '{hint}' and no creation spec — aborting")
                        if not dry_run:
                            db.rollback()
                        return

            # ---- plan assets ---------------------------------------------
            plan = []
            seq = 0
            for a in ASSETS:
                seq += 1
                exists = a["name"] in existing_asset_names
                ip = free_ip(a["ip"], used_ips) if not exists else None
                mac = mac_for(a["ip"] if exists else ip, seq, used_macs) if not exists else None
                if exists:
                    # interface may still be missing — plan it if so
                    existing_asset = (
                        db.query(Asset)
                        .filter(Asset.tenant_id == tenant.id, Asset.name == a["name"])
                        .first()
                    )
                    has_iface = (
                        db.query(AssetInterface)
                        .filter(AssetInterface.asset_id == existing_asset.id)
                        .count()
                        > 0
                    )
                    action = "skip" if has_iface else "add-interface"
                    if not has_iface:
                        ip = free_ip(a["ip"], used_ips)
                        mac = mac_for(ip, seq, used_macs)
                    plan.append((a, "skip" if has_iface else "add-interface", ip, mac, exists))
                else:
                    plan.append((a, "add", ip, mac, exists))

            n_add_assets = sum(1 for p in plan if p[1] == "add")
            n_skip_assets = sum(1 for p in plan if p[1] == "skip")
            n_iface = sum(1 for p in plan if p[1] in ("add", "add-interface"))
            print(
                f"Assets planned: {len(plan)} total — {n_add_assets} to create, "
                f"{n_skip_assets} skipped (name exists), {n_iface} interface(s) to create"
            )
            if dry_run:
                for a, action, ip, mac, _ in plan:
                    at, mt = find_asset_type(db, tenant.id, a["type_hint"])
                    at_name = at.name if at else a["type_hint"] + " (NEW, to create)"
                    print(
                        f"  [{action:13s}] {a['name']} | type={at_name} | ip={ip or 'n/a (exists)'} "
                        f"| purdue={a['purdue_level']} | crit={a['business_criticality']}"
                    )

            # ---- plan risk entries ---------------------------------------
            planned_entries = []
            # resolve target asset ids (existing ones; new ones get ids at create time)
            asset_ids = {
                a.name: a.id
                for a in db.query(Asset)
                .filter(Asset.tenant_id == tenant.id, Asset.name.in_([p[0]["name"] for p in plan]))
                .all()
            }
            existing_titles = set()
            if asset_ids:
                existing_titles = {
                    (row[0], row[1])
                    for row in db.query(RiskEntry.asset_id, RiskEntry.title)
                    .filter(RiskEntry.tenant_id == tenant.id)
                    .all()
                }
            for i, (asset_name, tid, likelihood, impact, status, treatment) in enumerate(RISK_PLAN):
                threat = threat_by_tid.get(tid)
                threat_name = threat.name if threat else f"(missing threat {tid})"
                title = f"{threat_name} — {asset_name}"
                aid = asset_ids.get(asset_name)
                skip = aid is not None and (aid, title) in existing_titles
                owner_id = users[i % len(users)].id if users and (i % 5) != 4 else None
                planned_entries.append(
                    {
                        "asset_name": asset_name,
                        "title": title,
                        "threat_id": threat.id if threat else None,
                        "technique_id": tid,
                        "category": threat.category if threat else "other",
                        "likelihood": likelihood,
                        "impact": impact,
                        "status": status,
                        "treatment": treatment,
                        "owner_id": owner_id,
                        "skip": skip,
                        "index": i,
                    }
                )

            n_add_entries = sum(1 for e in planned_entries if not e["skip"])
            critical = sum(1 for e in planned_entries if e["likelihood"] >= 4 and e["impact"] >= 4)
            closed = sum(1 for e in planned_entries if e["status"] == "closed")
            print(
                f"Risk entries planned: {len(planned_entries)} total — {n_add_entries} to create, "
                f"{len(planned_entries) - n_add_entries} skipped (exists) | critical={critical}, closed={closed}"
            )
            if dry_run:
                for e in planned_entries:
                    marker = "[skip]" if e["skip"] else "[add] "
                    print(
                        f"  {marker} {e['title']} | L={e['likelihood']} I={e['impact']} "
                        f"score={e['likelihood'] * e['impact']} | {e['status']} | {e['treatment']}"
                    )

            # ---- plan dependency topology (read-only in dry run) ----------
            if dry_run:
                dry_map = dict(asset_name_to_id)
                for (a, _action, *_rest) in plan:
                    dry_map.setdefault(a["name"], "planned")
                print("\nPlanned dependency topology:")
                seed_dependencies(db, tenant, dry_map, admin_user_id, dry_run=True)
                print("DRY RUN — nothing written")
                continue

            # ---- create asset types --------------------------------------
            created_type_by_name = {}
            for hint, spec in asset_types_added:
                new_type = AssetType(
                    id=uuid.uuid4(),
                    tenant_id=tenant.id,
                    name=hint,
                    description=spec["description"],
                    purdue_level=spec["purdue_level"],
                )
                db.add(new_type)
                db.flush()
                created_type_by_name[hint] = new_type
                totals["asset_types"] += 1
                print(f"✅ Created asset type: {hint}")

            # ---- create assets + interfaces -------------------------------
            created_assets = {}
            seq = 0
            for a, action, ip, mac, _ in plan:
                seq += 1
                at, _mt = find_asset_type(db, tenant.id, a["type_hint"])
                if at is None:
                    at = created_type_by_name.get(a["type_hint"])
                if at is None:
                    print(f"⚠️  Asset type '{a['type_hint']}' unresolved for '{a['name']}' — skipping asset")
                    continue

                asset = (
                    db.query(Asset)
                    .filter(Asset.tenant_id == tenant.id, Asset.name == a["name"])
                    .first()
                )
                if asset is None:
                    loc = loc_for(a["type_hint"])
                    asset_site_id, asset_area_id, asset_location_id = (
                        loc.site_id, loc.area_id, loc.id
                    )
                    manufacturer = find_manufacturer(db, tenant.id, a["manufacturer"])
                    asset = Asset(
                        id=uuid.uuid4(),
                        tenant_id=tenant.id,
                        site_id=asset_site_id,
                        area_id=asset_area_id,
                        location_id=asset_location_id,
                        name=a["name"],
                        tag=a["tag"],
                        description=a["description"],
                        asset_type_id=at.id,
                        manufacturer_id=manufacturer.id if manufacturer else None,
                        model=a["model"],
                        serial_number=f"SN-EXP-{seq:03d}",
                        status_id=active_status.id,
                        risk_score=a["risk_score"],
                        business_criticality=a["business_criticality"],
                        remote_access=a["remote_access"],
                        remote_access_type=a["remote_access_type"],
                        physical_access_ease=a["physical_access_ease"],
                        purdue_level=a["purdue_level"],
                        installation_date=today - timedelta(days=rng.randint(60, 1200)),
                    )
                    db.add(asset)
                    db.flush()
                    totals["assets"] += 1
                    print(f"✅ Created asset: {asset.name}")
                else:
                    print(f"⏭️  Asset skipped (exists): {asset.name}")
                created_assets[a["name"]] = asset

                if action in ("add", "add-interface"):
                    existing_iface = (
                        db.query(AssetInterface)
                        .filter(AssetInterface.asset_id == asset.id)
                        .count()
                    )
                    if existing_iface == 0:
                        iface = AssetInterface(
                            id=uuid.uuid4(),
                            tenant_id=tenant.id,
                            asset_id=asset.id,
                            name="Ethernet Port 1",
                            type="Ethernet",
                            ip_address=ip,
                            mac_address=mac,
                            subnet_mask="255.255.255.0",
                            default_gateway=f"{ip.rsplit('.', 1)[0]}.1",
                            protocols=a["protocols"],
                        )
                        db.add(iface)
                        totals["interfaces"] += 1
                        print(f"   ✅ Interface: {ip} ({', '.join(a['protocols'])})")

            db.commit()

            # ---- seed dependency topology (after assets) -------------------
            full_asset_map = {
                a.name: a.id
                for a in db.query(Asset.id, Asset.name)
                .filter(Asset.tenant_id == tenant.id)
                .all()
            }
            dep_created, _dep_skipped, _dep_missing = seed_dependencies(
                db, tenant, full_asset_map, admin_user_id, dry_run=False
            )
            totals["asset_dependencies"] += dep_created

            # ---- create risk entries --------------------------------------
            created_entries = 0
            skipped_entries = 0
            for e in planned_entries:
                asset = created_assets.get(e["asset_name"])
                if asset is None:
                    skipped_entries += 1
                    continue
                if e["skip"]:
                    skipped_entries += 1
                    print(f"⏭️  Risk entry skipped (exists): {e['title']}")
                    continue
                residual_likelihood = residual_impact = None
                if e["status"] in ("mitigated", "accepted", "closed"):
                    residual_likelihood = max(1, e["likelihood"] - rng.choice([1, 2]))
                    residual_impact = max(1, e["impact"] - rng.choice([0, 1, 1]))
                due_date = (
                    today - timedelta(days=rng.randint(5, 150))
                    if e["status"] in ("mitigated", "accepted", "closed")
                    else today + timedelta(days=rng.randint(-20, 180))
                )
                controls_count = (e["index"] % 4) + 1
                existing_controls = EXISTING_CONTROLS_POOL[e["index"] % 3: e["index"] % 3 + controls_count]
                crud_risk_register.create_risk_entry(
                    db,
                    asset_id=asset.id,
                    tenant_id=tenant.id,
                    created_by=users[0].id if users else None,
                    title=e["title"],
                    description=(
                        f"Potential {e['category'].replace('_', ' ')} scenario: "
                        f"{e['title'].split(' — ')[0]} affecting {e['asset_name']} "
                        f"({created_assets[e['asset_name']].asset_type.name if created_assets[e['asset_name']].asset_type else 'asset'}). "
                        f"Seeded demo risk register entry (expansion)."
                    ),
                    category=e["category"],
                    likelihood=e["likelihood"],
                    impact=e["impact"],
                    threat_id=e["threat_id"],
                    existing_controls=existing_controls,
                    residual_likelihood=residual_likelihood,
                    residual_impact=residual_impact,
                    treatment=e["treatment"],
                    owner_id=e["owner_id"],
                    status=e["status"],
                    due_date=due_date,
                    created_at=now - timedelta(days=rng.randint(5, 400), hours=rng.randint(0, 23)),
                )
                created_entries += 1
                totals["risk_entries"] += 1
            print(f"Risk entries created: {created_entries}, skipped: {skipped_entries}")

            # ---- final counts ----------------------------------------------
            total_assets = (
                db.query(Asset)
                .filter(Asset.tenant_id == tenant.id, Asset.deleted_at.is_(None))
                .count()
            )
            total_entries = db.query(RiskEntry).filter(RiskEntry.tenant_id == tenant.id).count()
            print(f"📊 Totals for tenant {tenant.name}: {total_assets} assets, {total_entries} risk entries")

        print(
            f"\nAdded (this run): {totals['assets']} assets, {totals['interfaces']} interfaces, "
            f"{totals['risk_entries']} risk entries, {totals['asset_types']} asset types, "
            f"{totals['asset_dependencies']} asset dependencies"
        )
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    main()
