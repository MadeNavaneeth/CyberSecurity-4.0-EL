# Idea Summary (Dense)

## Problem Statement
Operational technology (OT) environments such as water, energy and manufacturing plants contain heterogeneous industrial assets (programmable logic controllers, remote terminal units, human-machine interfaces, intelligent electronic devices, servers, sensors and network devices). Security teams must maintain a risk register that (i) covers every asset class, (ii) prioritises risks by likelihood and impact, and (iii) remains auditable when a figure is challenged. Existing general-purpose IT risk registers treat assets as homogeneous configuration items, so their scores do not reflect OT-specific properties such as Purdue level, safety function, remote-access mode, network connectivity, IEC 62443 security-level gaps, or evidence of active exploitation. Conversely, full IEC 62443 compliance suites are heavy to adopt and produce compliance artefacts rather than an operational, ranked register.

## Core Hypothesis
A compact, asset-type-aware and fully explainable scoring layer can produce a defensible likelihood-by-impact ranking for OT assets without machine learning or opaque composite indices. Each score should be reproducible from a small set of stored input factors, and human analysts must be able to override any suggestion while the original derivation remains visible in an audit trail.

## Proposed Methodology (Detailed Technical Approach)
The system stores risk entries with:
- likelihood L in {1..5} and impact I in {1..5}; inherent score S = L x I in {1..25};
- an optional residual pair (L_r, I_r) and residual score S_r = L_r x I_r;
- treatment in {mitigate, accept, transfer, avoid}; status, due date, owner;
- the exact factor dictionary used to derive each suggestion, stored verbatim as l_inputs and i_inputs (JSONB), plus an overridden_by field.

Likelihood suggestion. Given an asset a and threat context (maximum CVSS of matched CVEs, number of CISA KEV hits):
L(a) = clamp( 1
  + 2 * [kev_hits(a) >= 1]
  + 1 * [cvss_max(a) >= 8.0]
  + 1 * [cvss_max(a) >= 9.0]
  + 1 * [remote_access(a)]
  + 1 * [remote_access(a) and remote_access_type(a) = 'unattended']
  + 1 * [connections(a) >= 5]
  + 1 * [sl_gap(a) >= 1], 1, 5 )

Impact suggestion. With base score b(type(a)) determined by the asset class:
b = 5 for safety instrumented systems; 4 for PLC/RTU/IED/relay; 4 for HMI/engineering workstation/SCADA/historian/server; 3 for switch/router/firewall/network; 2 for sensors; 3 otherwise.
I(a) = clamp( b + 1 * [criticality(a) in {high, critical}] + 1 * [purdue_level(a) in {0,1,2}], 1, 5 )

Both functions are pure and deterministic: they receive plain dictionaries, never touch the database, and return the score together with the factor map that produced it. The caller records the map alongside the entry. A risk-propagation routine additionally estimates blast radius from the asset dependency graph, and a reassessment endpoint refreshes suggestions when an asset changes.

## Expected Contribution
1. A transferable, explainable rule set that maps OT asset context (class, criticality, Purdue level, remote access, connectivity, IEC 62443 gap, CVSS/KEV evidence) to a 5x5 likelihood-impact pair.
2. A register data model that keeps inherent and residual scores, treatment, status and the full derivation of every suggestion in one auditable record.
3. An open, containerised implementation evaluated on a seeded industrial dataset covering all seven required asset classes, with measured response times and rule-level unit tests.
4. A demonstration that machine-learning-free scoring remains transparent and reproducible: any reviewer can recompute a score from stored factors.
