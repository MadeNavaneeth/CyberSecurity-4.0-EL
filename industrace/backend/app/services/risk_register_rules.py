# backend/app/services/risk_register_rules.py
"""
Pure, deterministic suggestion rules for the Industrial Asset Risk Register.

These functions take plain dicts (no DB access) and return (score, inputs)
where `inputs` echoes every factor that was used, so the suggestion is fully
explainable and can be stored verbatim in RiskEntry.l_inputs / i_inputs.

Scales:
- Likelihood (1-5): base 1, additive modifiers, clamped to [1, 5].
- Impact (1-5): base from asset-class keyword match on asset_type_name /
  asset_class, plus modifiers, clamped to [1, 5].
- inherent_score = likelihood * impact (computed by the caller/CRUD layer).

The functions NEVER touch the database; the caller is responsible for
building the asset dict. Recognized asset dict keys:

- asset_type_name (str)   e.g. "PLC", "HMI", "Server"
- asset_class (str)       optional generic class hint, e.g. "safety", "network"
- business_criticality (str)  'low' | 'medium' | 'high' | 'critical' (case-insensitive)
- purdue_level (int|float|str|None)  0..5, fractional allowed
- remote_access (bool)
- remote_access_type (str)  'none' | 'attended' | 'unattended'
- connection_count (int)  number of known asset connections/interfaces on the asset
- sl_gap (int)  IEC 62443 SL gap: (security_level_target - security_level_achieved), >= 0
"""

from typing import Any, Dict, Optional, Tuple

MIN_SCORE = 1
MAX_SCORE = 5


def clamp_score(value: int) -> int:
    return max(MIN_SCORE, min(MAX_SCORE, int(value)))


def _as_int(value: Any, default: int = 0) -> int:
    try:
        if value is None:
            return default
        return int(value)
    except (TypeError, ValueError):
        return default


def _as_float(value: Any) -> Optional[float]:
    try:
        if value is None:
            return None
        return float(value)
    except (TypeError, ValueError):
        return None


def suggest_likelihood(
    asset: Dict[str, Any],
    cve_max_cvss: Optional[float],
    kev_hits: int,
) -> Tuple[int, Dict[str, Any]]:
    """
    Suggest likelihood (1-5) for a threat against an asset.

    Rule table (additive on top of base = 1):
        +2  if kev_hits >= 1  (asset has >= 1 actively exploited / CISA KEV vulnerability)
        +1  if cve_max_cvss >= 8.0
        +1  further if cve_max_cvss >= 9.0          (i.e. total +2 at 9.0+)
        +1  if asset.remote_access is truthy
        +1  more if asset.remote_access_type == 'unattended'  (only when remote_access itself is truthy)
        +1  if connection_count >= 5
        +1  if sl_gap >= 1   (IEC 62443 security level gap >= 1 level)
    Result clamped to [1, 5].
    """
    base = 1
    score = base

    kev_hits = _as_int(kev_hits, 0)
    cvss = _as_float(cve_max_cvss)
    remote_access = bool(asset.get("remote_access"))
    remote_access_type = (str(asset.get("remote_access_type") or "none")).strip().lower()
    connections = max(0, _as_int(asset.get("connection_count"), 0))
    sl_gap = max(0, _as_int(asset.get("sl_gap"), 0))

    if kev_hits >= 1:
        score += 2

    cvss_bonus = 0
    if cvss is not None and cvss >= 8.0:
        cvss_bonus += 1
    if cvss is not None and cvss >= 9.0:
        cvss_bonus += 1
    score += cvss_bonus

    if remote_access:
        score += 1
        # The unattended bonus is a refinement of the remote-access bonus;
        # it only applies when remote access is actually enabled.
        if remote_access_type == "unattended":
            score += 1
    if connections >= 5:
        score += 1
    if sl_gap >= 1:
        score += 1

    final = clamp_score(score)
    inputs = {
        "base": base,
        "kev_hits": kev_hits,
        "cvss_max": cvss,
        "cvss_bonus": cvss_bonus,
        "remote_access": remote_access,
        "remote_access_type": remote_access_type,
        "connections": connections,
        "sl_gap": sl_gap,
        "final": final,
    }
    return final, inputs


def suggest_impact(asset: Dict[str, Any]) -> Tuple[int, Dict[str, Any]]:
    """
    Suggest impact (1-5) for a threat against an asset.

    Rule table:
        Base by asset class keyword match on `asset_type_name` / `asset_class`
        (case-insensitive substring, first match wins):
            contains 'sis' or 'safety'                       -> 5
            contains 'plc', 'rtu', 'ied', 'relay'            -> 4
            contains 'hmi', 'engineering', 'scada',
                     'historian', 'server'                   -> 4
            contains 'switch', 'router', 'firewall',
                     'network'                               -> 3
            contains 'sensor'                                 -> 2
            fallback                                          -> 3
        +1  if business_criticality in ('high', 'critical')  (case-insensitive)
        +1  if purdue_level in (0, 1, 2)                     (numeric compare, 0.0/1.0/2.0 match)
    Result clamped to [1, 5].
    """
    base = 1
    matched_class: Optional[str] = None

    haystack = (
        f"{asset.get('asset_type_name') or ''} {asset.get('asset_class') or ''}"
    ).lower()

    if "sis" in haystack or "safety" in haystack:
        base, matched_class = 5, "sis/safety"
    elif any(k in haystack for k in ("plc", "rtu", "ied", "relay")):
        base, matched_class = 4, "controller(plc/rtu/ied/relay)"
    elif any(k in haystack for k in ("hmi", "engineering", "scada", "historian", "server")):
        base, matched_class = 4, "hmi/engineering/scada/historian/server"
    elif any(k in haystack for k in ("switch", "router", "firewall", "network")):
        base, matched_class = 3, "network(switch/router/firewall/network)"
    elif "sensor" in haystack:
        base, matched_class = 2, "sensor"
    else:
        base, matched_class = 3, "fallback"

    score = base

    business_criticality = str(asset.get("business_criticality") or "").strip().lower()
    criticality_bonus = 1 if business_criticality in ("high", "critical") else 0
    score += criticality_bonus

    purdue = _as_float(asset.get("purdue_level"))
    purdue_bonus = 1 if purdue is not None and purdue in (0.0, 1.0, 2.0) else 0
    score += purdue_bonus

    final = clamp_score(score)
    inputs = {
        "base": base,
        "matched_class": matched_class,
        "asset_type_name": asset.get("asset_type_name"),
        "asset_class": asset.get("asset_class"),
        "business_criticality": asset.get("business_criticality"),
        "criticality_bonus": criticality_bonus,
        "purdue_level": purdue,
        "purdue_bonus": purdue_bonus,
        "final": final,
    }
    return final, inputs
