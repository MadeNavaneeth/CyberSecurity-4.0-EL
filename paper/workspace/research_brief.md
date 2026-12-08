## §1 · Core Claim and Narrative
_Written by: outline-agent, Step 1_

**Core claim:** A compact, asset-type-aware and fully deterministic likelihood-impact scoring layer, paired with a register record that stores the factor map behind every suggestion, gives OT operators an auditable ranked risk register without machine learning, demonstrated on a seeded industrial dataset of 41 assets and 90 entries covering all 7 required asset classes with median endpoint latency of 8.5-30.8 ms.

**Narrative tension:** IT risk registers flatten heterogeneous OT assets into generic configuration items, while full IEC 62443 compliance suites are heavy and produce compliance artefacts rather than an operational ranking. The missing middle is a lightweight register whose every score can be reconstructed from stored inputs and defended in an audit.

**Key novelty framing:** The paper does not propose a new risk theory or a more accurate predictor. Its contribution is the combination of (i) OT-context factors (Purdue level, safety function, remote-access mode, connectivity, IEC 62443 security-level gap, CVSS and KEV evidence) in a pure deterministic scorer, (ii) verbatim per-entry factor-map storage with override provenance, and (iii) an open containerised implementation. It is framed against one-off OT assessment studies, prescriptive standards that omit a scoring function, and opaque or data-hungry learned risk models.

**Outline decisions:**
- Plotting plan: 4 figures, all sourced from experimental_log.md (inherent-score bands with mean inherent versus residual scores; likelihood and impact distributions; auditability-field coverage; median and p95 endpoint latency). No conceptual architecture diagram was included, so that every figure is numerically grounded in the log.
- Related Work clusters: OT risk assessment methods; ICS compliance frameworks and standards; explainable rule-based scoring versus learned risk models.
- Section structure: Abstract; Introduction; Related Work; Asset and Threat Model; Scoring Methodology; System Architecture and Implementation; Evaluation; Discussion and Limitations; Conclusion and Future Work.
- Reference budget: about 23 unique references against a venue cap of 24, split roughly 6-8 Introduction, 8-10 Related Work and 9 implementation or standards references. If the pool grows, drop optional tool citations (Vue.js, Docker, SQLAlchemy) before any standards, metric or baseline reference.

**Potential weaknesses flagged at outline stage:**
- **No comparative baseline.** experimental_log.md section 1 states that none was run, so the paper can claim system properties (coverage, auditability, latency) but never superiority over IT registers, IEC 62443 tooling or ML models.
- **Synthetic, developer-authored data.** 41 assets and 90 entries come from the application's own seed scripts with no production plant data. Every distribution statement is a property of the seed, not a prevalence estimate.
- **Factor maps exist for only 20 of 90 entries.** The central claim that any reviewer can recompute a score is a schema capability observed on 22.2% of entries; 70 entries came from the demonstration seed extension. This must be stated explicitly, not glossed.
- **Zero recorded overrides.** The override and audit path is implemented but only unit-tested, so there is no empirical evidence of analyst use, agreement or inter-rater reliability.
- **Latency scope is narrow.** Measurements are loopback HTTP on one Windows 11 host, 30 sequential requests per endpoint, 90 entries and no concurrency. The 42.6 ms list p95 is not a scalability result.
- **Weights are uncalibrated.** The +2 KEV term, the +1 indicators and the impact base-score table are expert-set and have not been compared with expert judgement or incident outcomes, so no accuracy claim is available.
- **Coarse banding.** The 15-25 critical band mixes very different profiles such as 3 x 5 and 5 x 5; band counts are ordinal summaries, not interval-scale measurements.
- **Unevaluated features.** Blast-radius propagation over the asset dependency graph and the reassessment endpoint appear in idea.md but have no experimental evidence; they should be described as implemented, not validated.
- **"Open" artefact claim.** The inputs contain no repository URL or licence, so the paper can claim one-compose-file reproducibility but should not assert a public release unless one exists.
- **The register is itself security-sensitive.** It stores asset and vulnerability data, yet no authentication or authorisation model is described; reviewers may ask, and no input supports an answer.
- **Reference-budget conflict.** Generic pipeline guidance suggests 30-50 related-work papers, but the venue requires 12-24 references and limits the paper to 6 pages. The outline resolves this in favour of the venue, so related-work coverage must be selective rather than exhaustive.

## §2 · Literature Landscape
_Written by: literature-review-agent, Step 3_

**What the literature says about the core claim:** The literature supports the *problem framing* strongly and the *solution shape* only indirectly. OT risk practice is dominated by plant-specific assessments (matrix-based, bow-tie/HAZOP, attack-graph) and by programme-level standards (IEC 62443, NIST SP 800-82, NIST CSF, ISO/IEC 27005, ISO 31000). Transparent metrics such as CVSS and EPSS score vulnerabilities, not assets, and learned models predict from labelled data with explanations added after the fact. No retrieved source defines a compact, reusable per-asset likelihood-impact function over OT context attributes that also stores, per entry, the inputs that produced the value. That is the gap the paper occupies.

**Strongest prior work (must address in the paper):**
- `brancati2025cybersecurity`: closest methodological comparator — operationalises the IEC 62443-3-2 zone-and-conduit risk assessment (ZCR 5) for an industrial automation system; the paper must distinguish its plant-specific assessment from a maintained register.
- `khalil2024threat`: ICS threat-modelling SLR; supports the claim that methods are plentiful but validation is weak.
- `abdo2018safety`: strongest structured-hazard comparator — combines bow-tie analysis with attack trees for joint safety/security scenarios.
- `liu2023seag`: strongest graph-based comparator — dynamic attack-graph risk assessment that includes social engineering.
- `cox2008whats` and `hubbard2010problems`: the auditability argument's foundation — risk matrices and ordinal scoring have resolution and validity limits.
- `iec2009ts62443` and `nist2023sp80082`: the two governance anchors the paper consumes rather than replaces.
- `mell2007common`, `jacobs2021exploit`, `cheng2012aggregating`: transparent metric lineage and the aggregation problem.
- `bilgin2020vulnerability`, `capuano2022explainable`: the learned-model / explainability contrast.

**Gaps confirmed by the literature:**
- No reusable per-asset scoring function over OT context attributes (Purdue level, safety function, remote-access mode, connectivity, IEC 62443 SL gap, CVSS/KEV evidence).
- No per-entry derivation record: prior methods produce a study report, an expert ranking, or an attack graph, not a register row that explains itself.
- Standards prescribe what to assess and how to organise a programme, but not a compact operational scoring function; adoption is costly and artefact-oriented.
- Rule-based/expert systems document rules but often leave membership functions, weights, and asset context implicit; learned models need representative labelled data and reconstruct explanations post hoc.
- Threat catalogues (ATT&CK for ICS, CISA KEV) supply evidence but are not scoring functions.

**Baseline comparisons — verification status:**
| Baseline | In citation_pool? | Confidence tier |
|---|---|---|
| Comparative baseline (none run in experimental_log.md) | No — not applicable | n/a |
| IEC 62443 programme / ZCR 5 assessment | Yes — `iec2009ts62443`, `brancati2025cybersecurity` | high |
| NIST SP 800-82 OT guidance | Yes — `nist2023sp80082` | high |
| CVSS severity and aggregation | Yes — `mell2007common`, `cheng2012aggregating` | high |
| EPSS exploitation probability | Yes — `jacobs2021exploit` | high |
| Learned vulnerability prediction | Yes — `bilgin2020vulnerability` | high |
| XAI in cybersecurity | Yes — `capuano2022explainable` | high |

**Related Work cluster coverage:**
| Cluster | Papers found | Notes |
|---|---|---|
| 2.1 OT Risk Assessment Methods | 4 (`brancati2025cybersecurity`, `abdo2018safety`, `liu2023seag`, `khalil2024threat`) | Covers matrix-based, structured-hazard, and graph-based families plus a review; all four are cited in §2.1. |
| 2.2 ICS Compliance Frameworks and Standards | 9 shared (`iec2009ts62443`, `nist2023sp80082`, `nist2024csf`, `iso2022iso27005`, `iso2018iso31000`, `nist2012sp80030`, `brancati2025cybersecurity`, `leander2019applicability`, `cindric2025mapping`) | Standards plus two adoption/applicability studies; all cited in §2.2, several also in the Introduction. |
| 2.3 Explainable Rule-Based Scoring vs Learned Risk Models | 8 (`mell2007common`, `jacobs2021exploit`, `cheng2012aggregating`, `abdymanapov2021fuzzy`, `bilgin2020vulnerability`, `capuano2022explainable`, `mitre2020attackics`, `cisa2021kev`) | Covers transparent metrics, a fuzzy expert system, ML prediction, an XAI survey, and two threat-evidence catalogues. |

**Citation pool and verification statistics:**
- 23 verified references; venue cap is 24. `min_cite_paper_count` = 20 (floor of 0.9 × 23); the draft cites 23/23 (100%).
- Batch A: 15 records verified via Semantic Scholar DOI lookup + Crossref DOI + OpenAlex DOI, all with 100% title match against S2 and Crossref and no year/DOI conflicts.
- Batch B: 3 records verified via Crossref + OpenAlex only (`liu2023seag` and `capuano2022explainable` hit HTTP 429 on the S2 DOI endpoint; `nist2024csf` has no S2 record at the NIST CSWP 29 DOI).
- Batch C: 5 normative/web documents verified against official publisher or catalogue pages (ISO 31000:2018, ISO/IEC 27005:2022, IEC TS 62443-1-1:2009, MITRE ATT&CK for ICS, CISA KEV).
- 5 candidates dropped: the non-DOI CVSS v2 guide (replaced by NISTIR 7435), the arXiv XAI survey (replaced by Capuano et al.), OCTAVE (budget), Unger et al. 2026 attack-graph paper (recency), and Rjoub et al. 2023 XAI survey (alternative).
- No DOI conflicts, no year conflicts, no unverifiable entries retained.

**Weak citations / caveats:**
- `knowles2015survey` and `abdo2018safety`: abstracts are publisher-elided in S2, Crossref, and OpenAlex; bibliographic metadata is verified in all three indices and the prose stays generic.
- `liu2023seag` and `capuano2022explainable`: S2 rate-limited during this run; both are corroborated by Crossref and OpenAlex.
- ISO/IEC/ATT&CK/KEV: no DOI; verified on official pages. These are normative or living documents, so the paper cites them for stable concepts, not for page-specific claims.
- `nist2023sp80082`: OpenAlex carries an older/alternate title; S2 and Crossref agree with the cited title.
- `mitre2020attackics`: the web page title is a generic matrix header; the URL and page body confirm the ICS matrix.

**Anything the section-writing agent should know:**
- Do not add references: the pool is 23 against a hard cap of 24. There is no room for framework/tool citations (FastAPI, PostgreSQL, Vue, Docker, SQLAlchemy); describe them without citations.
- Reuse these keys in §3–§5 where needed: `iec2009ts62443`, `nist2023sp80082`, `mell2007common`, `mitre2020attackics`, `cisa2021kev`, `nist2012sp80030`.
- Never claim accuracy, superiority, or head-to-head wins: `experimental_log.md` states that no comparative baseline was run.
- When claiming recomputability, pair it with the 20/90 factor-map coverage caveat from `experimental_log.md`; the schema supports maps for every entry, but the seeded data carries them on 20.
- Introduction = 618 words; Related Work = 640 words (both within the 500–650 target). The draft compiles against `refs.bib` with IEEEtran (23 bibitems, no undefined citations).