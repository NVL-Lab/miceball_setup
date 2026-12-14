# Open Architectural Questions

**December 14, 2026 bounded CaBMI software closure:** Decision 467's framework
software at `c376013` is CLOSED after independent validation and focused re-audit
PASS, with timing attribution INCONCLUSIVE. Reliable timely distributed reward
delivery, external CaBMI/SlideBook integration and physical qualification remain
outstanding; see the [canonical scope, evidence and limitations](validated_workflows.md#decision-467---bounded-framework-software-closure).
General Analysis, scientific visualization and full warning integration remain
deferred. No question or milestone is closed and no new question record is needed;
the 30-record/19-active inventory below is unchanged.

**December 10, 2026 authorized closure:** D461/D464/D466 and the current
D443/D456-D457 checkpoint scope are CLOSED within their validated software scopes.
See the [canonical evidence, audit provenance and limitations](validated_workflows.md#december-10-2026---consolidated-bounded-closure).
The dated current statuses below supersede earlier open/pending discussion without
removing historical question records or enlarging any validation scope.

**Inventory:** 30 question records retained; 27 previously active minus one full
resolution (Q033), six bounded closures (Q006/Q009/Q016/Q018/Q020/Q031) and one
superseded resolution (Q023) = **19 active**. Q013/Q019/Q025 were already closed
or resolved, not newly counted. Active: Q001, Q002, Q007, Q008, Q010, Q011, Q014,
Q015, Q021, Q022, Q024, Q026, Q027, Q028, Q029, Q030, Q032, Q034 and Q035.
Physical qualification formerly noted under Q006/Q009/Q018 remains Q022 work;
general recovery remains Q024 and complete GUI Unit 2 remains Unit 2/Q030 work.
M015 remains incomplete; bounded G5 closure does not close Q022 or Q034.

**Historical consolidation checkpoints (superseded only where closed above):**

**December 8, 2026 consolidation:** The [current status matrix](framework_milestones.md#december-8-2026---consolidated-status-and-next-work)
and [evidence record](validated_workflows.md#december-8-2026---consolidated-icc-and-physical-deployment-evidence)
qualify older pending labels. D464 principal ICC software validation and D466
corrected 232/232 validation are complete; their independent audit is outstanding.
M011's bounded physical retrieval prerequisite is complete, not broad Q022/Q034/G5
closure. G2 and Phase 16 remain CLOSED. No new architectural decision is recorded.

**Current-status qualification (November 23, 2026):** Phase 16 operational
software scope is CLOSED; Q022, Q024, M015 and broader G5 remain OPEN. The Q025
update and roadmap below reflect this status; older slice-closure statements retain
their historical meaning. No architectural question is closed by the deployment report.

This document tracks unresolved architectural questions.

A question remains open until an explicit architectural decision has been accepted and recorded in `architecture_decisions.md`.

Resolved question records are retained here for traceability, with their accepted
decision references and explicitly bounded current status.

---

# Priority Levels

**Critical**

* Blocks implementation.
* Should be resolved before major development begins.

**Important**

* Affects interfaces, validation, or future extensibility.
* Can be resolved after core architecture is stable.

**Future**

* Important for future versions but not required for Phase 1.

---

# Critical Questions

## Q002: What is the Final Session Record Structure?

**Subsequent architectural qualification (Decision 456):** Any archive layout or
historical requirement below containing `ingest_audit.jsonl` no longer requires
that permanent product or complete intake-audit coverage. Session Records remain
separate from scientific Evidence Archives. The bounded Decisions 456-457 software
implementation, independent validation and audit are now CLOSED at
`6d304ba7ab3efa8f5df9d23d5e6aad623dc92318`; see
[scope and limitations](validated_workflows.md#decisions-456-457-software-scope).
Q002 remains OPEN for its remaining schema and representation obligations below;
the historical layout is retained as history, not a current intake-audit requirement.

Current Direction

The architecture has accepted:

raw/
    session_<session_id>/

nwb/
    session_<session_id>/

Raw acquisition records and NWB exports have separate lifecycles.

Decision 073 defines the minimum evidence categories that belong in the persistent Session Record.

Decisions 178-218 separate AcquisitionNode-local scientific persistence and local
completion from global Session Record completion. StorageManager already writes
the Phase 13 persistence products and implements the accepted artifact retrieval,
light verification, and collection-evidence slices. These capabilities do not
transfer ownership of original local records or settle the broader global
integration schema and diagnostic compilation.

Decisions 219-231 separate the Session Record from the Evidence Archive, assign persistent runtime-evidence compilation to Ingestor, assign persistent writing to StorageManager, and accept the v1 conceptual layout:

```text
session_<session_id>/
    session_record_initial.json
    session_record_final.json
    evidence/
        runtime_evidence.jsonl
        ingest_audit.jsonl
        compilation_summary.json
```

The remaining work is defining schema evolution,
mandatory and optional record contents, manifests, file-tracking records,
validation outputs, and representation details for each evidence category.

Additional questions:

* How should the accepted v1 layout evolve as archive requirements mature?
* What fields are mandatory within each accepted Session Record and Evidence Archive file?
* What fields are optional?
* What manifest format identifies the included evidence?
* How are file-tracking records represented?
* What validation outputs are required?
* How should accepted configuration, lifecycle evidence, readiness evidence, acquisition evidence, ingest audit records, final status, failures, and cleanup evidence be represented within the accepted Session Record and Evidence Archive concepts?
* What retention and deletion policy applies to Evidence Archive contents?

---


# Important Questions

## Q006: What is the detailed drift and timing-uncertainty representation?

**Status:** CLOSED within current drift/uncertainty, adaptive-estimation and offline software/model scope; physical qualification remains Q022 and hardware anchors Q001
(December 10, 2026). See [closure evidence and limitations](validated_workflows.md#december-10-2026---consolidated-bounded-closure).
Earlier open/pending wording below is retained as historical discussion, not a
current requirement to repeat completed software verification.

**Historical assessment (before this closure):**
Decision 464 adds accepted activity-scoped periodic synchronization; its bounded
implementation and principal ICC validation are present, with separate audit
pending. The December 8 valid-measurement rejection is explained by inconsistent
historical fit and an expired applied mapping, not established demand-retirement
failure; see the code-map investigation and exact-replay limitations. This does not reopen
completed adaptive estimation or offline reconstruction, or close broader Q006.
Its accepted minimal-demand clarification prohibits activity-discovery polling.
The accepted final-in-flight clarification permits retirement at conservative
local-deadline crossing without bounding acquisition completion latency. Decision
395 operation-initiation enforcement and truthful late-observation timing remain
separate pending implementation/verification scopes; broader Q006 remains OPEN.

**Status:** OPEN - minimum distributed synchronization contracts are resolved by
Decisions 379-381. Decision 379's bounded adaptive-estimation and independent-quality
software scope is CLOSED after independent validation and final audit PASS of
`321009d64043cf9e14d7400341197f22c970fb57`. Decision 379's remaining-software
clarification settles reconstructable uncertainty and versioned offline results;
their software implementation is now CLOSED after independent validation and audit
PASS of `e192ebf454b40276381365f6c3e37218eadbd321`. Deployment validation remains
outstanding. Hardware-assisted
synchronization is explicitly DEFERRED. See the
[software closure and limits](validated_workflows.md#q006-q018---adaptive-synchronization-software).

### Why this matters

Decisions 154-176 establish synchronization ownership and minimum plain-data
schemas while requiring drift, correction, mapping-update, timestamp-status,
and timing-quality evidence while preserving runtime timestamps.
SynchronizationManager owns runtime drift estimation and remapping decisions.
Decisions 379-381 now require measured cross-clock exchanges accounting for
network delay, variability and uncertainty, authorize explicit conservatively
bounded initial clock-rate assumptions, and specify local affine application:
`session_time = session_anchor + scale * (node_local_time - local_anchor)`.
Mapping history and node-local activation boundaries remain reconstructable
without per-observation mapping IDs. Readiness and periodic quality assessment
requirements are accepted, with configurable cadence/thresholds and existing
TimingQualityPolicy/Controller consequences for degradation.

### Accepted behavior and implementation boundary

Decision 379's user-accepted Q006/Q018 clarification settles that relative drift
may change during a Session. Accumulated bounded observations must support
confidence from consistent history, resistance to isolated anomalies, greater
responsiveness with limited history, and eventual adaptation to sustained drift
changes without unjustified uncertainty reduction or assumed symmetric network
delays. Mapping refinement and current quality assessment are distinct: rejected
or downweighted observations cannot silently hide degradation. Existing quality
policies and Controller consequences remain unchanged.

Decisions 154-175 and 380 already preserve mapping/activation history and immutable
runtime timestamps. Decision 379 reaffirms prospective correction without slewing
and complete evidence for offline refinement, not replacement of real-time
estimation. W056 validated only the minimum distributed method, not this advanced
behavior; its historical results are unchanged.

The numerical method is implemented within the existing assessment owner using
bounded affine offset/rate constraints; consistent history narrows feasible rates,
and two mutually consistent observations outside the historical fit can establish
a new segment. Applied quality still uses the latest raw bounds, and future
validity retains the configured rate envelope. No new estimator configuration or
evidence pipeline is introduced. Independent validation and audit are complete for
this bounded scope; algorithm, weights and thresholds are not unresolved
architectural decisions. Offline software has the separate completed scope below.

### Accepted offline software (CLOSED within validated software scope)

* Reconstruct per-observation timing uncertainty from original timestamps, mapping
  history and synchronization evidence; mandatory per-frame uncertainty fields
  are not required.
* Produce separate, versioned offline reconstructed timestamps and uncertainty,
  linked to original observations, runtime mappings and supporting evidence.
* Report reconstruction quality while preserving every original scientific and
  runtime timing record, using existing representations where sufficient.

These requirements are accepted under Decisions 029, 154-175 and 379-381, not
unresolved requests for another schema or algorithm decision. Offline numerical
methods remain implementation choices. Hardware-assisted synchronization, including
PTP, external clocks and hardware triggers, is deferred and is not part of this
software implementation scope. The subsequent ICC-authorized implementation is
documented under `reconstruction.py` in `code_map.md`; developer tests do not replace
independent IPython validation or audit. Both stages have now passed; see the
[offline software closure, evidence and limits](validated_workflows.md#q006-q018---offline-timing-software-closure).
Q006/Q018 remain OPEN for deployment validation, not missing software architecture.

### Blocks

* Remaining deployment validation

---

## Q007: What Must Be Tested Before Accepting a New Device?

### Why this matters

The OpenCV camera slice demonstrates basic lifecycle, readiness, metadata-only
record collection, Session Time attachment, persistence, and clean shutdown.
General acceptance requirements for new devices are not yet defined.

### Questions

* What failure behavior must be tested?
* What timing quality and precision must be demonstrated?
* What record and capability schemas must a device declare?
* What automated and manual hardware checks make a device Phase-1 compliant?

### Blocks

* Device validation architecture
* Testing requirements

---

## Q008: What is the Configuration Model?

Decision 465 resolves the accepted Parameters ownership correction: Protocols and
reusable Steps own structure; Session Templates save per-occurrence execution
values; one current editable procedure/Free Mode configuration is independent of
immutable Session/Experiment captures. Contextual editable owners and intermediate
loading are superseded. Existing compatible persistence remains; obsolete development
catalogs may be explicitly recreated without migration infrastructure. Unsaved edits
need not survive complete GUI closure. Developer implementation and focused checks
are present; independent validation/audit and Q008 closure remain pending.

**Decision 461 developer implementation; independent verification pending:** Remove the Session-level error
evidence destination requirement, retaining installed AcquisitionNode failure
destinations and mandatory availability/writability checks. Existing framework
publication and preservation retain Session-associated failures without GUI
availability. Historical Session Records remain unchanged; no replacement Session
destination or additional installation default is authorized. Q008 remains OPEN.

Decision 449 settles durable GUI application catalogs per backend installation,
shared browser access, independent installations and project ownership of protocols
and Session Templates. It preserves stable identities, immutable saved Steps,
lab/personal template editing rules and accepted execution/history isolation.
Catalog path, persistence format and configuration interfaces remain implementation
choices; the accepted durability requirement is no longer an unresolved design
question. The Parameters workspace, as qualified by Decision 465, must reuse supported
definitions/validation/defaults without inventing unavailable interfaces. These
additions remain pending implementation, independent validation and audit; Q008
remains OPEN. See the
[deployment contract](installation_and_deployment.md#gui-catalogs-and-backend-services-presentation-decision-449).

**Accepted GUI/application direction:** Decisions 397-399 require per-animal
Session identity, reusable editable templates, and preservation of actual executed
configuration independently of its template. Decisions 409-411 additionally
settle editable application catalog ownership, historical Session metadata,
lab/personal template editing rules and immutable historical configuration.
Decision 424 records the accepted Session metadata and launch-time durability
clarification below. Decision 427 settles protocol name association, template
defaults and capability matching without a snapshot requirement. Decision 430
settles Protocol Mode/Free Mode and the fixed active procedure as described below.
Decision 425
records the completed bounded implementation
and independent audit PASS at `5da9b35`. Q008 remains OPEN pending deployment
validation, closure and remaining configuration-model scope.

The application catalog contains experimenters, projects, project-local animals
and templates. A project has one primary experimenter, but records the actual
Session experimenter separately when different. Cross-project animal copies are
independent. Selected context enters authoritative Session history at creation;
later catalog edits cannot change it. GUI catalog ownership does not transfer
scientific-record ownership to GUI or Controller.

Lab templates are shared immutable references; personal templates are owner-
editable and overwritable. Copies of another experimenter's configuration are
independent by default. Working edits may be saved as new personal templates,
overwrite an owned personal template, or remain unsaved before or after an
Experiment. Templates may cover Sessions or selected Experiment types; some
Experiments need none. Reusable templates, working configuration, accepted
execution configuration and immutable history are distinct. Different Experiments
may use different configurations; whole-Session template reconstruction is not
required. No project-sharing or permissions infrastructure is authorized.

### Accepted protocol, capability and input boundaries (Decision 427)

Experimenters create, edit, reorder, copy and save protocols using application
operations via the existing Setup tab. Protocol Mode preparation selects a
protocol and adjusts permitted optional steps/capabilities; Free Mode selects no
protocol under Decision 430. Scientific coherence belongs
to the experimenter; no generic protocol engine/dependency validator is required.
Session templates supply reusable defaults such as protocol selection, optional
functionality, Session settings and preferred devices, not execution authority.

The owner explicitly supersedes the earlier fixed-protocol-snapshot requirement.
Retain the selected protocol name (Protocol Mode) or `None` (Free Mode) in
immutable accepted Session configuration under Decision 430;
do not copy complete protocol definitions into every Session or interpret
`protocol_plan` as requiring them. Protocol stability during a project is expected,
not enforced. No protocol snapshot, version-management system or new template service is
required. Decisions 291/424 still govern accepted-value immutability, readback and
durable launch confirmation; actual Session/Experiment configurations and execution
evidence preserve what was configured/performed without new provenance obligations.

Use installation-time `DeviceDeclaration.declared_capabilities` and exact matching,
not inferred device types. A device may supply several capabilities; several
devices may jointly satisfy step requirements, respecting distinct-device
requirements. Reuse devices across sequential steps; hardware-free steps need no
capabilities. No GUI capability catalog, automatic allocation or scheduler.
Actual Session-selected identities are fixed; any replacement requires a new
Session. Node reservations and Experiment participation remain distinct.

Required-device readiness is checked before each Experiment. An unavailable
device blocks dependent Experiments, not unrelated ones, without necessarily
terminating the Session or bypassing existing health/safety consequences. Decision
427 Slice 1 implements explicit participation through preparation, activation,
collection, expiry and finalization, correcting the all-adapter/all-node mismatch.
Independent validation and audit remain pending; this does not close Q008.

Decision 428 resolves the zero-device admission boundary: an Experiment acquires
scientific data using at least one participating data-acquisition device.
Hardware-free protocol steps remain permitted as Analysis, Validation or operator
interaction, not zero-device Experiments. Analysis processes existing scientific
data; Validation and operator interaction remain distinct operations under their
existing contracts. Zero recorded outputs as an execution outcome do not mean
zero configured participants. Existing autonomous AcquisitionNode deadline
ownership is unchanged; participation/admission enforcement remains pending.

Supported recorded inputs may come from the current Session, another Session or
another project. Processing existing data alone is Analysis, not an Experiment,
under Decision 428's qualification of Decision 427. Scientific
suitability belongs to the experimenter, not GUI. Existing access, identity,
provenance and historical integrity remain; there is no universal input validator.
The general recorded-input execution contract remains missing and is not invented
here. Protocol/template authoring and matching implementation also remain pending.
These settled boundaries do not close Q008 or repeat Decision 424 implementation.

### Accepted Session modes and fixed active procedure (Decision 430)

The mode is fixed at launch using the accepted protocol name or `None`; no
separate mode identifier is required, and `None` is not a fictitious protocol
name. Decision 424's immutability, readback and authoritative durable launch
preservation remain unchanged.

In Protocol Mode, the application fixes the ordered steps at launch. Replacing
the active protocol, adding/removing/reordering defined steps, or changing their
required/optional status or declared capability requirements is not permitted.
Reusable protocols remain editable for future Sessions, independently of the
active procedure. Permitted skipping, repetition, recorded inputs and
pre-execution Experiment configuration remain available. Controller keeps only
the name; no mandatory persistent snapshot, versioning or new authority is added.

**Subsequent qualification (Decision 460):** The preceding name-only retention
wording is historical. Accepted `protocol_plan` must retain the minimum fixed
active procedure, independently of reusable catalog changes. Existing descriptor
information retains Experiment-to-occurrence associations. Existing Session
information/Session Records must retain explicit skips and satisfaction using
previous recordings with applicable input identity/provenance, without mutating
accepted configuration or duplicating execution history. Reconstruction after
browser/backend reconnection must not execute or advance operations automatically.
Implementation was initially blocked on the contracts clarified below; independent
verification remains pending. The accepted ownership
clarification assigns active standalone progression retention to Ingestor and
permanent Session Record preservation to StorageManager. Controller mediates
submission/readback without retaining a second application-history copy. Retain
only currently applicable decisions and history needed for scientific provenance,
not all intermediate choices; active readback must not await final preservation.
The bounded assessment found reusable durable evidence intake and preservation,
but no existing standalone submission/selective active readback contract or
replacement semantics. LLC clarification of those specific contracts is required
before the coherent implementation proceeds; ownership is settled.
The final accepted Decision 460 clarification resolves this specific contract gap:
narrow Controller-mediated submission/selective retrieval, durable Ingestor
acceptance, identical/conflicting decision protection, replacement/clearing without
stale restoration and verified Session Record inclusion are authorized. Changes
are restricted to running Sessions between operations and frozen at termination.
The contracts are settled, not blocked on the earlier missing requirements;
implementation status follows below and independent verification remains pending.
The bounded implementation now retains the minimal accepted procedure and
descriptor associations, adds Ingestor-owned durable progression submission and
selective retrieval, fences intake at coordinated termination and includes current
decisions in Session Record preservation. Developer verification does not close
Q008 or establish independent validation/audit of Decision 460.
This does not close Q008 or authorize a new persistence subsystem or Protocol engine.

In Free Mode, the experimenter selects application-supplied scientific operations
during the Session, including order and repetition. Expose compatible operations
using the fixed Session device pool and applicable capability/execution
requirements, not operations inferred from device capabilities alone. No adding
or replacing Session devices is permitted in either mode; Experiment subsets,
sequential reuse and Experiment-specific settings remain available. Technical
readiness, whole-node reservations and all existing safety contracts still apply.

Progression distinguishes Executed, Satisfied using previous recording, and
Skipped. Satisfaction may count as completed without new acquisition; skipping
does not claim execution or outputs. Preserve actual input provenance. Existing
data processing alone is Analysis; Validation and operator interactions remain
distinct, and Experiments still require acquisition participants. Accepted
Experiment execution configuration becomes immutable at execution start.

These architectural semantics are resolved; GUI/application representation and
functional integration remain implementation work under existing contracts, not
a new Free Mode lifecycle. Q008 remains OPEN for its remaining configuration,
implementation and deployment-validation scope. No validation status is changed.

### Accepted reusable scientific steps (Decision 429)

Applications own reusable saved step definitions with name, description,
configured scientific operation, required/optional status and applicable
capabilities. Display names and scientific operation identities are distinct.
Every saved definition is immutable, including laboratory/application and personal
definitions. Customize only by copying and editing the copy; originals remain
unchanged. Blank steps and unsaved copies are editable working steps.

Explicit reusable saving requires a unique name across the entire application
saved-step collection, including other experimenters' definitions. Prepared-step
selection includes shared laboratory/application definitions and the current
experimenter's saved personal definitions; personal steps are not automatically
shared. A saved definition supports repeated, independently ordered/removable
occurrences within and across protocols. Saving a protocol does not automatically
persist working steps as reusable definitions. Creating/copying saved steps cannot
silently change previously saved protocols or historical scientific evidence.

These accepted rules remain unimplemented; authoring, persistence, selection and
name-uniqueness enforcement remain pending. Decision 410's editable personal
templates are a different object and remain unchanged. Decisions 427/428's
name-only Session association and operation distinctions remain authoritative;
no snapshot/version system, new provenance mechanism or protocol engine is added.
This resolves the reusable-step semantics, not Q008's remaining implementation,
configuration or deployment-validation scope. Existing validation status and
related GUI questions remain unchanged and OPEN.

### Accepted Session metadata and launch boundary (Decision 424)

Templates prefill editable fields, and experimenters may change them before
submission. Only final accepted values matter; no template identity, provenance
or comparison with defaults is required. Controller accepts Session-level
metadata and configuration at launch; those values remain fixed throughout the
Session. Subsequent GUI catalog edits cannot change historical Session records.
Experiment-specific configuration remains separate and may be prepared during
the active Session within existing constraints and validation contracts.

Successful launch requires Controller to obtain authoritative confirmation that
the complete accepted Session metadata and configuration have been durably
preserved through the existing Ingestor/StorageManager architecture. A Controller
crash after launch success must not erase them. Failed or uncertain preservation
does not authorize successful launch reporting. This qualifies Decision 228's
historical initial-record timing, without replacing Decisions 226-229's record,
archive or final-preservation responsibilities.

An initial-record confirmation establishes neither scientific finalization,
Stage A or terminal preservation, collection nor release. Decision 420's
failed-launch resource cleanup and Decision 342's authorized persistent-write
recovery remain unchanged. No failed-Session reconstruction, metadata database,
automatic recovery or additional failed-launch record repair/deletion policy is
introduced.

**Bounded implementation and independent audit complete; deployment validation pending:** Existing
`SessionConfig.session_parameters` and configuration transfer are reused. Session
now retains fixed accepted values with detached readback, the external interface
adds `read_session_configuration` for a matching bound Session, and launch waits
for exact durable initial Session Record confirmation from the existing paired
Ingestor/StorageManager owner. Initial preservation is not Stage A or terminal
preservation. Failure/cancellation uses existing cleanup; uncertain writes retain
Decision 342 recovery requirements, without automatic failed-Session recovery.
The accepted ICC evidence records separate independent Codex audit PASS with no
confirmed P0-P3 findings. This is not deployment validation or Q008 closure. Do
not restart the completed work. See [implementation interfaces](code_map.md#q008-session-metadata-decision-424-implemented-audit-pass-deployment-validation-pending).
Detailed catalog/template representation beyond this accepted boundary remains
within Q008; GUI takeover and broader state/result delivery remain under Q029/Q030.

### Why this matters

The framework now has explicit `SessionConfig` buckets, separate
`DeviceDeclaration` participation intent, and concrete adapter configuration
objects such as `OpenCVCameraConfig`. The final external representation and
propagation policy remain unresolved.

Decision 234 settles local storage root precedence: each AcquisitionNode has
an explicitly resolved persistent default and a Session may override it without
mutating that default or affecting later Sessions in the historical local path.
Decision 298 qualifies distributed initialization: the node uses deployment-local
roots/configuration and Controller cannot select/override remote roots through
SessionConfig.local_storage_roots. Decisions 368-369 now settle initial file-based
deployment-local provisioning; broader configuration representation/propagation
remains open, and root authority is unchanged.

Deployment-local retrieval configuration and installation are tracked separately
in Q022: Decisions 367-374 are accepted and synchronized, with implementation
and independent verification pending.

Decisions 281-301 settle Slice 28's ownership and ordering: AcquisitionNode owns
pre-Session inventory, Controller resolves selections/readiness/reservations,
and SessionConfig is the final accepted configuration. Reuse existing device
and product declarations without SessionLaunchIntent or product requiredness.
Broader configuration representation and propagation remain open outside Q022-A;
these settled selection and launch semantics are not Q008 schema questions.

### Questions

* What external configuration representation is needed beyond Q022-A's accepted
  file-based installation scope? Its exact initial file format is an implementation choice.
* What broader default declaration/application policy is needed beyond Decision
  427's settled Session-template defaults and Decision 424's accepted-value boundary?
* How are accepted configuration values propagated to runtime owners?
* Which concrete capability identifiers/representations implement Decision 427's
  exact matching, collective capability coverage and distinct-device requirements?
  Installation declarations and no GUI capability catalog are already settled.
* Which concrete catalog identities and metadata fields are represented and
  transferred within Decision 424's accepted ownership and preservation contract?
* How are lab/personal templates persisted and transferred under their accepted
  editing rules? Decision 424 requires no retained template identity, provenance
  or default comparison in accepted execution/history.
* Which detailed settings representations implement Session-template defaults
  versus separate Experiment configuration under Decisions 424/427?
* How is accepted configuration propagated to the relevant runtime owners?

Remaining low-level metadata/configuration contracts require accepted design. They do not
reopen accepted installation settings or Session/device configuration boundaries.

### Blocks

* API design
* Session manifest structure
* Device schema structure


---

## Q026: What is the lightweight Analysis execution contract?

Decision 467's minimum CaBMI Experiment does not require connected Analysis,
integrated Suite2p, calibration execution or Q026 completion. Manual external
preparation is permitted without fabricated framework Analysis execution records.
Q026 remains OPEN for its broader accepted invocation/cleanup scope.

**Status:** OPEN - Decisions 401, 403 and 425 settle ownership, interruption and
admission requirements; implementation and detailed invocation remain outstanding.

**Decision 462 accepted local-input clarification:** Inputs must be locally
accessible to the designated execution computer in the current scope. Explicit
Controller-mediated node browsing may select framework or external files without
moving scientific contents through NATS or staging/copying inputs. This does not
authorize deferred Analysis algorithms, a scheduler or a new execution owner.

**Historical source assessment, resolved for current browsing by Decision 462's
final clarification:** The bounded assessment at `17248bad29882f2275e7d45464b81cdbc243f49a`
found node/device participation for acquisition, but no authoritative designated
node field for non-acquisition operation preparation/execution. Connected Analysis
remains unavailable. The assessment requested clarification of
how the designated existing execution node would be identified before selection: for
example, explicit per-operation experimenter choice or application-declared
assignment. These are alternatives for clarification, not accepted new contracts.
Do not select the first participant or GUI host. Existing NATS identity/routing,
Controller grants and Session-context enforcement remain reusable once that
designation exists. Q028 tracks the distinct filesystem access boundary.

The final accepted clarification requires no runtime execution-node assignment.
Acquisition browsing follows existing device/node associations; future Analysis
follows its installation on the data-acquisition node. The experimenter develops
and deploys Analysis and its dependencies beforehand. Connected Analysis execution
and consumption remain deferred; current acquisition recording satisfaction does
not require implementing them. This settles the browsing designation blocker, not
the broader Analysis invocation/cleanup work in Q026.

The prior Decision 460 inventory correction and its developer verification are
preserved; its focused independent ICC validation and broader closure remain
pending. No source/test changes or new runtime verification were performed for
this Decision 462 assessment.

Analysis is Session-scoped with a unique `analysis_id`, distinct from Experiment
and Validation. It must not inherit full Experiment lifecycle/readiness/Stop/Kill
machinery merely to produce products. Controller authorization and local execution
ownership are accepted. Decision 425 settles the former Session-closeout question:
Normal Session Stop cancels active Analysis, discards incomplete results and
confirms cleanup before closeout. It stops Validation with cleanup, and stops an
active Experiment under existing acquired-data preservation. Kill is unchanged.
Only one Analysis may be active per Session, and cleanup must finish before
readmission. Analysis cannot interfere with acquisition/closed-loop work;
Validation cannot activate a device in incompatible work. Compatible use may be
permitted under existing ownership/isolation guarantees. No separate lifecycle or
cleanup authority is introduced.

Validation is an in-Session selected-device function check acquiring into memory,
not an Experiment or required persistent test recording. It supports manual Stop,
a Setup-configurable duration limit and applicable preview, preserving installation
and reservation ownership. Applicable operational evidence remains required.

Remaining technical work includes:

- How does an existing AcquisitionNode invoke installed Analysis capabilities?
- What minimum request, outcome, and failure evidence is required?
- How do existing Controller/node commands implement accepted interruption,
  cleanup and compatible-resource admission without competing ownership?
- How does execution stay simpler than Experiment execution?
- What concrete installed-software interfaces support Suite2p or CaBMI?

Reuse Controller-authorized NATS and existing node execution/persistence owners.
Concrete invocation/schema and installed-software integration remain implementation
design work; no general scheduler, job platform or recovery subsystem is authorized.

## Q027: How do Analysis products use existing scientific persistence and collection?

Decision 467 accepts native microscope/CaBMI **Experiment** file registration under
existing owners, not general Analysis-originated artifact support. This integration
neither requires nor closes Q027; manually prepared files may be local inputs.

**Status:** OPEN - Decisions 402 and 425 settle common ownership, output provenance
and absence of required result timing; compatible implementation remains pending.

The application configures expected outputs. Reuse `analysis_id`, artifact
identities/manifests and existing LocalStorageManager/Ingestor/StorageManager
preservation/collection. Results identify actual input data and Analysis parameters.
They require no acquisition/execution timestamps or fabricated Experiment identity
or timing fields. Existing acquisition-artifact timing requirements are unchanged.
Preserve completed valid results even when not selected; discard incomplete
failed/cancelled temporary outputs without altering inputs or earlier valid results.

- How do Experiment-specific stream creation, declarations and
  ArtifactManifests accommodate `analysis_id` without a fabricated `experiment_id`?
- How are calculation parameters, source-product identities, and outputs represented?
- How do Analysis products participate in existing artifact collection without
  another scientific persistence system?

Technical schema representation may be chosen during implementation under Decision
425; no particular new field or storage mechanism is mandated. Preserve Decisions
185-186/191 ownership
and immutability, existing artifact-plane responsibilities, and scientific versus
operational evidence separation. Q002 retains broader Session Record evolution.

## Q028: How are scientific result acceptance and dependency provenance represented?

Decision 467 requires actual local scientific input/configuration provenance and
original-frame/decision/execution relationships for its Experiment products. It does
not implement general Analysis result review/acceptance or close Q028.

**Status:** OPEN - Decisions 400 and 425 settle traceability, valid-result retention,
input/parameter provenance and invalid temporary-output disposal; representation
and implementation remain outstanding.

**Decision 462:** Prospective local input selection, explicit non-execution
satisfaction and actual scientific execution are distinct. External/unregistered
files are permitted within authorized local access; replacement or clearing cannot
rewrite completed-operation provenance. Existing Decision 460 satisfaction accepts
`reference`/`provenance`, and descriptors retain applicable execution details, but
neither constitutes a general input-consumption interface or prospective-selection
authority. Do not persist a prospective selection as a satisfaction decision merely
to reuse its storage.

**Historical access-scope assessment, resolved by the final Decision 462 clarification:**
The assessment found only framework-root-confined historical artifact
readback, not an authorized arbitrary-directory browser. It requested clarification of the
allowed local browsing/access scope for external inputs: whether existing service
account permissions suffice, or an explicit scope in existing deployment
configuration is required. Do not silently widen historical storage boundaries or
invent a new access-control subsystem. Q026 separately tracks designated execution
node identity. The local-only/no-staging and experimenter-suitability decisions are
settled; these specific missing boundaries do not reopen them.

The accepted browsing scope is now service-account OS permissions, initially the
applicable node's scientific storage directory with parent/other accessible location
navigation. No additional permitted-directory configuration or permission subsystem
is required. Confirmation of Load existing recording explicitly submits satisfaction
with generated node/file reference and provenance; browsing/cancellation do not.
Change/Clear use existing decision supersession/clearing without deleting inputs or
rewriting completed execution provenance. This resolves the current browsing
blocker; broader scientific consumption/provenance implementation remains open.

Successful Analysis execution is distinct from experimenter acceptance/selection.
Preserve completed valid unselected results; failures/cancellations produce no
accepted result and can be rerun with the same inputs and different parameters
after cleanup. This is not permission to discard partial Experiment recordings.

- How are successful Analysis execution and experimenter acceptance represented separately?
- How are selected results referenced by later Analyses or Experiments?
- What is persisted about repeated attempts, superseded selections, and actual inputs?
- Where is the boundary between application-owned dependency interpretation and
  framework-preserved provenance?

Concrete input/output structures, selected-result identifiers, and application
dependency/invalidation representations remain proposals. Later selections cannot
rewrite earlier products or recorded inputs of completed operations.
Decision 427 settles input scope: supported recordings may originate in this
Session, another Session or another project. Scientific suitability remains the
experimenter's responsibility, not a GUI validator. Existing identity/access and
provenance apply; the missing general recorded-input execution contract is an
implementation gap, not authority to reopen historical Sessions or alter evidence.

## Q029: What contracts deliver authorized scientific results to the GUI?

Decision 467's bounded **scientific actuation** communication is accepted separately
from GUI result/visualization delivery. Live cursor, neuronal activity, ROI/baseline
views and integrated selection/calibration remain deferred; Q029 stays OPEN and is
not an initial execution prerequisite. Do not use display telemetry as an actuator
contract or interpret this exception as general inter-node streaming authorization.

**Status:** OPEN - Decisions 404, 412-413 and 425 settle command/result direction,
selected NATS visualization, browser control identity, takeover and authoritative
reconnection requirements. GUI Integration Unit 1 implements the bounded backend,
Controller-enforced browser grants and authoritative Session/operation readback;
the presentation-preservation correction reconnects the original shared workspaces
and controls while isolating demonstration execution and unavailable integrations;
Unit 1 is CLOSED within the accepted software scope after prior manual GUI checks
and independent full Codex audit PASS at
`83ee000f885744e0486b5873acde5625a0d5b0d6`. See the
[closure evidence and deployment limitations](validated_workflows.md#gui-integration-unit-1---software-scope-closure)
and [implementation interfaces](code_map.md#gui-integration-unit-1).
Scientific visualization/result delivery, Q031/Q032 and other GUI units remain
outside this implementation; Q029 is not closed. The earlier reports below retain
their historical validation status rather than overriding this bounded update.
Decision 422 resolves the initial G5 external lifecycle boundary. Following launch-boundary validation,
the authorized bounded extension implements Session start, Experiment start/stop
and expiry readback, Normal Stop, saved collection and release through the same
Controller. Independent deployment validation and separate audit remain pending;
no CLI or combined orchestration command is added. See
[code map](code_map.md#decision-422-external-controller-lifecycle-implementation-independent-validation-pending).

The initial collection-before-release blocker was reproduced as an overly broad
Ingestor archive/intake comparison. The bounded correction applies existing
origin-scoped acquisition coverage and exact audit equality to release and
maintenance, preserving StorageManager confirmation and other release guards.
Acquisition-only archives without provenance retain exact whole-archive equality.
Focused tests cover both operation orders and fail-closed damaged/interrupted
preservation. Independent validation and audit of this correction remain pending;
no lifecycle ordering or recovery policy change is introduced.

Decision 422 accepts Controller-targeted pre-Session launch requests through a
minimal external envelope using existing Controller identity and NATS routing,
without distorting participant runtime commands. The running Controller remains
the sole lifecycle authority and delegates to existing lifecycle methods.
Client-generated request IDs prevent duplicate execution during that Controller
service lifetime: identical requests return the recorded result or pending
status; conflicting parameters are rejected. Timeout is not failure or
cancellation. No persistent request journal or cross-restart outcome guarantee
is required, and uncertain operations must not be automatically replayed after
Controller restart.

One designated G5 testing client uses minimum existing access restrictions; a
thin CLI and the future GUI share the reusable external interface, not separate
lifecycle implementations. The historical launch-only foundation and extension
do not implement GUI takeover or broad state/result readback. Decision 425 now
settles the browser-control direction, not broader authentication or multi-Controller
coordination. G5 remains incomplete.

GUI connectivity loss cannot establish operation success/failure or trigger
automatic repetition. Reopening retrieves authoritative Session/operation state;
backend restart must permit reconnection without operational service restarts.
One GUI connection controls at a time; others may observe. A new connection offers
Take Over or View Only, and takeover makes the previous controller read-only
without its cooperation. Distinct browser identities pass through the shared
Python backend's existing authorized NATS client. Controller owns grants, observer
permissions and enforcement; backend prevents browser identity impersonation.
No per-browser NATS credentials/clients or general authentication infrastructure
are required. Exact identity mechanism and takeover ordering are implementation
details subject to existing correlation, Session binding, broker authorization
and deduplication. Operations continue during disconnect/takeover; reconnect alone
cannot restore superseded authority. Independent deployments remain independent.

Reconnect reads authoritative accepted configuration, lifecycle/operation state,
control ownership, relevant device/service status and unacknowledged notifications.
Decision 424 configuration readback/durability is implemented and audited PASS;
reuse it while extending other bounded state reads, without replaying operations.

- How are Controller-authorized requests correlated with direct AcquisitionNode-to-GUI results?
- How are intended recipients identified and authorized?
- What happens when the GUI disconnects before receiving a result?
- Which existing NATS contracts can be reused, and what limited extensions are needed?
- How is current authoritative state retrieved after browser/backend recovery?
- How are accepted distinct browser identities and Controller grants implemented
  through the shared backend without impersonation or stale control?

Decision 425 selects AcquisitionNode -> NATS -> backend -> browser visualization;
Controller coordinates/authorizes, not payload relay, and Ingestor is not a relay.
Backend forwards without scientific calculations. Only selected streams transmit:
initially one image and up to two scientific streams (multiple traces may share
one plot/stream), targeting about 1-2 fps and 5-10 scientific updates/s as applicable.
These are initial targets, not guarantees/permanent limits. Optional traffic and
buffering are bounded; degrade/drop visualization without compromising acquisition,
storage, synchronization or closed-loop work. No additional transport is authorized.
Concrete schemas, recipient authorization, buffering/backpressure and readback
interfaces remain implementation work; large artifact transfer is not visualization.

## Q030: What GUI presentation and deployment design implements the accepted functional areas?

### Decision 467 deferred closed-loop communication-loss warning

**Architecture accepted; implementation/validation/audit deferred.** Warn when
expected CaBMI-to-Jetson communication is absent longer than Administrator-configurable
timeout X; **no numerical default for X is accepted**. The warning applies only
when communication is expected, not to legitimate periods without rewards or other
updates. Reuse existing warnings/notifications, resolve or update the underlying
condition when communication returns, retain applicable historical evidence and
acknowledgment semantics, and do not automatically terminate the Experiment.

The initial integration retains sufficient expectations, valid-update receipt,
interruption/restoration and scientific interpretation information, reusing existing
connection/event information where sufficient. Do not add a monitoring service,
comprehensive notification subsystem or unconditional heartbeat. Full warning and
Administrator GUI controls are not prerequisites for initial CaBMI execution.
The bounded audit correction now records known recipient SDK connection changes
in existing scientific streams, alongside channel expectations and receipt/execution
records. This establishes only observed broker-connection state, not peer
reachability or a failure inferred from reward absence. Independent correction
validation and focused re-audit now support bounded software closure, not the
deferred warning or broader Q030 scope; see the
[canonical verification record](validated_workflows.md#decision-467---bounded-framework-software-closure).
This is deferred accepted work under Q030, not a new unresolved architecture
question or a closure of the broader GUI scope. See
[Decision 467](architecture_decisions.md#decision-467-minimum-distributed-cabmi-execution-preserves-independent-devices-bounded-closed-loop-communication-and-native-scientific-files).

### Broader GUI scope (unchanged)

Decision 465 accepts the complete Parameters procedure workspace, adjacent Step
name/duration, compact device columns, responsive whole-Step packing and explicit
complete Session Template saving. Current values remain editable during acquisition
under existing authority; execution captures/history remain immutable. See
[approved presentation](gui_design_notes.md#decision-465-approved-parameters-workspace-developer-implementation).
Developer implementation is present; independent verification remains pending. No sidebar/unrelated
tab redesign or connected scientific-operation expansion is authorized. Decision
464 synchronization and the unresolved preservation-response failure stay separate.

Decision 463 settles ordered Protocol fulfillment and mandatory downstream
reassessment with application-owned enforcement and existing Ingestor/Session
Record persistence. Developer implementation is present; independent validation,
audit and closure remain pending. This does not close Q030, Q026/Q028, Q013 or Q022,
nor authorize connected Analysis or new progression persistence infrastructure.

Decision 425's accepted Device Validation maximum clarification (2026-11-23)
settles Parameters placement, GUI-owned nonpersistent working value initialized
to 5 seconds, authorized editing during Sessions, and per-Validation admission
capture without changing a running limit or accepted scientific configuration.
Bounded GUI/demonstration implementation is present; independent validation and
audit remain pending and connected Device Validation remains deferred. No new
architectural question or Q030 closure is
implied. See [accepted contract](architecture_decisions.md#accepted-device-validation-maximum-clarification-2026-11-23).

Decision 451's initial synchronization values and automatic initialization are
now explicitly accepted; the former initial-values prerequisite is resolved.
Functional implementation and independent verification retain separate status.

Decision 452 settles catalog name scopes, individual/project removal and recorded
identity independence without tombstones, reassignment or scientific deletion.
Its developer correction remains subject to independent validation and audit;
Q030 remains OPEN. Legacy ownerless protocols are not assigned inferred owners.

Decision 448 resolves the Activity History boundary: one informative Services
history uses existing in-memory outcomes, browser-local observation time and
non-executing reconciliation; navigation retains it, while reload/closure may
clear it. No persistent history or Controller-wide historical retrieval is
required. Local preparation and submitted requests remain distinct from confirmed
accepted Session state. Bounded implementation, independent validation and audit
are separate from this architectural acceptance; Q030 remains OPEN.

**Status:** OPEN - Decision 425 settles web/Python deployment; Decision 431 adds
Storage as the seventh permanent tab, qualifying the historical six-tab layout
and supplementing Decisions 396-405 and 409-418. Decision 426 settles repository
placement and separate packaging under top-level `gui/`. GUI implementation and
remaining library/widget choices are outstanding; these accepted choices are not
reopened.

The UI must distinguish immutable lab references, editable personal templates,
working edits and immutable execution history, and offer Take Over or View Only.
Other browsers may observe; simultaneous control is not permitted. The GUI is
not the sole holder of execution history/provenance. A separate Python backend
uses external NATS even when hosted by default on the Controller computer.
The browser UI operates on the laboratory network without cloud dependence;
GUI implementation resides in this repository's separately packaged top-level
`gui/` project and remains outside the existing `lab-sync-acquisition` distribution.
Q008 tracks configuration, Q029 communication/control; web frameworks/libraries
remain implementation choices.

Decision 449 sets the permanent order to Setup, Session, Experiment, Analysis,
Storage, Parameters and Services, superseding only Decision 431's conflicting
navigation order. Parameters remains permanently accessible through one workspace
with contextual Edit Parameters access from Setup, Step creation and Experiment;
the duplicate Experiment drawer is removed. Selected-device settings are visible
when configuring a Step, including supported advanced parameters. Decision 431
continues to govern whole-Session collection,
recording management and history in Storage, distinct from Services operations;
Q034 tracks remaining readback, authorization, deletion and evidence contracts.
Decision 449 also requires backend-sourced GUI service status/host/configuration
and available catalog location in Services, without Controller participant
registration or unsupported GUI lifecycle controls. Backend-local durable catalogs
and normal framework backup/deployment guidance remain implementation work; they
do not extend Decision 448's page-local Activity History retention. Implementation,
independent validation and audit of Decision 449 remain pending; Q030 stays OPEN.
Accepted interactions include application protocol checklist/selected-step
controls, read-only accepted Setup after launch, participant-specific Parameters
read-only during execution, navigation without interruption, and final Experiment
results remaining visible until the next Experiment. Analysis is application-specific;
no mandatory historical scientific browser or core workflow engine is introduced.
Decision 427 adds Setup-accessible creation/editing/reordering/copying/saving of
application protocols, name-only Session association and reusable template defaults.
Decision 430 fixes the application's active Protocol Mode procedure at launch and
adds Free Mode operation selection with accepted protocol `None`. Both retain the
fixed Session device pool and existing execution/preservation contracts; no
separate lifecycle or persistent protocol snapshot is required. These mode
interactions await implementation and do not change Q008 or Q030 closure status.
This accepted editor direction is not implemented by presentation placeholders;
no protocol snapshot/versioning or automatic scientific dependency validator is
required. Functional implementation remains under the normal ICC workflow.

Decisions 414-418 now require a permanently accessible Services tab, automatic
status refresh (configurable default 10 seconds), trust-based administrator mode,
inspectable obligations and persistent operational warnings/history. Administrator
mode hides administrative controls from ordinary experimenter mode but is not a
security boundary or operation authorization. Existing normal scientific controls
remain available; service maintenance is distinct from Session Kill. Detailed
control details and confirmation presentation remain implementation work. Decision
425 fixes the bottom-left unacknowledged warning/error indicator and operator
acknowledgment, not condition-resolution-based removal. See Q031-Q033 for remaining
technical work and the deferred non-initial Experiment Kill scope; no GUI feature
is implemented or validated by this documentation.

Detailed Services presentation, status-refresh mechanisms, maintenance interaction,
internal frontend/backend packaging details, frameworks and widgets require
implementation design within the accepted web/Python/seven-tab and Decision 426
project boundary. See
[GUI design notes](gui_design_notes.md) for accepted requirements versus unapproved
presentation proposals. Existing readiness, service lifecycle, and
shutdown contracts remain authoritative; no GUI implementation is claimed.

General historical Analysis, broad online processing, inter-node scientific
streaming, and a generic workflow engine remain outside the initial accepted scope.

---

## Q031: How is GUI service-status freshness established?

**Status:** CLOSED within D441/D461 freshness and live passive observation; full Unit 2 diagnostics/current-instance readback and maintenance/recovery verification remain Unit 2/Q030
(December 10, 2026). See [closure evidence and limitations](validated_workflows.md#december-10-2026---consolidated-bounded-closure).
Earlier open/pending wording below is retained as historical discussion, not a
current requirement to repeat completed software verification.

**Historical assessment (before this closure):**
**December 8 disposition:** ICC idle/readiness/takeover and one-hour software
evidence are recorded. The two-browser reproduction locates stale View Only state
at connected.js's controlling-only notice readback guard; autonomous Controller
completion does notify after mutation. Recorded D461 explicitly suppresses that
readback, whereas the newly requested live observer behavior requires it. The
explicitly accepted Decision 461 December 9 clarification now qualifies that clause;
ICC subsequently authorized the bounded frontend correction, now developer
implemented. Independent validation and audit remain pending. Do not add polling.
Q031/D461 remain open for this boundary and remaining independent verification,
not for redoing successful idle measurements.

**Accepted qualification (Decision 461; developer implementation, independent verification pending):** Configurable
readiness defaults to 60 seconds. View Only retrieves authoritative Controller
state at connection, displays it as last known and permits explicit reads and,
under the December 9 clarification, bounded relevant-notice-triggered reads,
but performs no automatic Controller polling, periodic readiness checks or
scientific/lifecycle operations. Successful takeover obtains fresh state/readiness;
control loss stops controlling-GUI periodic communication. Existing safety and
immediate operational checks remain authoritative. No shared monitoring cache or
multi-client polling coordination is authorized. The final accepted Decision 461
clarification authorizes transient Core NATS Controller invalidations, existing
WebSocket delivery and selective authoritative readback. The same readiness cycle
recovers missed notifications for the controlling GUI only. Observers may remain
stale after missed notices until another relevant notice, reconnect or explicit
refresh. Event-triggered outcome readback is independent of control; scheduled
reconciliation/continuations remain control-only. Bounded reconciliation is not a
general monitoring timer. Q031/Q032 and broader verification obligations remain open.

**Status:** OPEN for remaining integration/verification; the existing service-
freshness architecture is RESOLVED by
[Decision 441](architecture_decisions.md#decision-441-gui-service-status-freshness-reuses-authoritative-readiness-evidence-without-new-monitoring-authority),
supplementing Decisions 284, 328, 414 and 425. Unit 1 remains CLOSED within its
accepted software scope; Unit 2 is implemented but not independently closed here.

Installed membership remains visible even offline, using node-owned declarations
without a GUI registry. Controller confirms launch readiness independently;
missing communication means unknown availability, not proven hardware failure.
Controller reserves whole nodes; device selection/Experiment participation does
not authorize device-level cross-Session reservation. See Decision 425.

Unit 2 implements bounded service-owned readiness/dependency and configured-member
readback through the existing Controller receiver and GUI Services controls;
independent validation and audit remain pending. See the
[implementation boundary](code_map.md#gui-integration-unit-2-implementation-independent-validationaudit-pending).
Decision 441 defines current confirmation,
unknown availability after failed/timed-out/invalid checks, historical last-known
reports and protection against older responses replacing newer observations.
Independently validate these contracts without a new monitoring
mechanism; Q030 retains presentation choices. No guaranteed disappearance-detection
latency or automatic recovery is introduced.

## Q032: How are GUI operational warnings delivered, associated and retrieved?

Decision 461's final accepted clarification settles bounded Controller-originated
Core NATS invalidations and existing WebSocket delivery, without persistent
notification history or new JetStream obligations. Authoritative readback remains
distinct from raw evidence and requester outcomes. Independent verification of
initial-readback races, control loss and missed updates remains pending; broader
warning presentation obligations are not closed by this implementation.

**Status:** OPEN - Decision 425 replaces automatic notification-resolution behavior
with operator acknowledgment, qualifying Decisions 417-418. Implementation and
complete notification/history readback interfaces remain pending.

Both warnings and errors contain severity, source, description and occurrence
timestamp. They remain visible until acknowledged. Controller owns notification
and acknowledgment state across reconnect; acknowledgment removes a notification
from the bottom-left unacknowledged indicator, not historical Services evidence.
Acknowledgment establishes neither condition resolution, service recovery,
historical deletion nor permission to resume unsafe work. Existing health,
readiness, safety and operational restrictions remain authoritative. Do not build
an automatic resolution subsystem or a GUI warning database.

- How are health/readiness/operational evidence and decisions correlated to the
  affected Session/Experiment, including historical and resolved conditions?
- How are notifications and authoritative acknowledgments delivered/reconciled
  after disconnect, retry or takeover without duplicate scientific actions?
- Which existing authoritative persistent records can be queried for complete
  Session-associated warning/error history, and what retrieval contract is missing?
- How are acknowledgment and historical readback implemented using existing
  Controller/service evidence and persistence, without discharging obligations?

GUI cannot classify scientific lifecycle failure independently or terminate
operations. Persistent evidence is not assumed to be an implemented queryable
warning-history API. No GUI scientific log, duplicate archive or general
event-history subsystem is authorized. Q029 retains transport/authority details;
Q030 retains presentation and Q024 service-owned recovery work.

## Q033: Is independent Experiment Kill required, and what would it mean?

**Status:** RESOLVED (December 10, 2026). Decision 425 settles the initial
requirement: independent Experiment Kill is not required. Any future addition
requires separately accepted scope; it is not a current outstanding requirement.
See [closure evidence and limitations](validated_workflows.md#december-10-2026---consolidated-bounded-closure).

Decision 415 preserves existing Session Kill under Decisions 360/365 and ordinary
Experiment Stop, which preserves available data and allows another Experiment
within the Session; it does not establish independent Experiment Kill. Any future
requirement beyond the accepted initial scope, its distinction from Session Kill,
command authority,
authorization, lifecycle consequence, scientific finalization and cleanup behavior
require explicit accepted architecture. Do not implement or infer those semantics
from GUI controls or service-level Kill.

---

## Q034: What low-level contracts implement Storage readback and Experiment/Session original-artifact deletion?

**Integrated correction under developer implementation:** Reuse the closed backend
for one-page collection and independent whole-Session deletion, exact archived
outcome reconciliation and communication-responsive scientific transfer. No new
progress protocol or retention authority is introduced. Existing readback provides
pending status and recorded per-artifact outcomes, not live bytes, speed or ETA.
The December 1 deployment's first collection is reported successfully verified,
not a failed transfer merely because its requester response was unavailable.
The second collection and the physical incident's exact timing remain unconfirmed
by this source work. No live deployment data are changed.

Temporary Session journal retirement remains the explicit Ingestor operation
documented in W050: released binding, permanent finality/preservation, intact
matching journal and no outstanding recovery need. Collection does not authorize
automatic journal deletion. Actual eligibility of the deployed retained journals
is not established from their presence alone; pending preservation retains them.

Separate deployment observations remain outside this correction: first-frame
delay, frame-index continuation, missing acquisition-rate estimates, thousands
separators, failure timestamp/Services presentation, synchronization quality,
CaBMI benchmarks and formal Decision 460 independent validation. The Session error
destination correction is already implemented separately under Decision 461.

**Status:** OPEN - Decisions 431-434 settle the Storage direction, cooperative
ownership/access and Experiment/Session original-file deletion contracts.
Decision 434 supersedes the earlier recording-level deletion scope and resolves
the recording-membership blocker; Decision 433 resolves the identity blocker.
The durable local operation, interruption/retry and framework evidence contracts
remain authoritative. Slice 1 is CLOSED within its validated
read-only owner-inventory scope. Slice 2 is CLOSED within its independently
validated software scope at `502686f726e6e13553e93ba01fb3173cab819175`, as recorded
below. Storage GUI integration and remaining deployment validation are outstanding;
Decisions 431-434 are not fully implemented. Q019/W050 and other historical
validated scopes are not reopened or closed by this question.

### Operator-identity architectural blocker: RESOLVED (Decision 433)

The accepted clarification uses cooperative access separation, not authenticated
human access control. The experimenter name supplied at launch establishes the
Session owner and remains in immutable accepted metadata under Decision 424.
Ordinary Storage requests require matching recorded ownership. Administrator
mode is selected in the GUI and conveyed to Controller, which enforces both
functional modes. Administrator mode may access Sessions with missing or ambiguous
ownership, subject to unchanged scientific-data safety requirements; ownership
is never inferred or fabricated. Shared GUI/backend clients convey the selected
name and mode; NATS `client_id` remains routing data, not human identity.

Impersonation is possible and explicitly accepted. No user accounts, passwords,
login screens, authentication tokens, administrator credentials, privileged
deployment identities or new authentication services are required or authorized
by this clarification. An authenticated-human identity binding is no longer a
blocker. Decision 433 synchronization did not implement or authorize Slice 2;
the implementation and closure records below confirm that request context and
access checks are implemented, independently validated and audited within Slice 2's
software scope. Q034 remains OPEN; Slices 1 and 2 are CLOSED.

### Recording-membership architectural blocker: RESOLVED (Decision 434)

Deletion selects one or more Experiments or an entire Session. Existing Session
-> Experiment -> ArtifactManifest relationships establish scope and exact original
scientific files, including applicable timing/index artifacts. No new logical
recording identifier or membership mechanism is needed. The earlier question of
how to declare logical-recording membership is removed from deletion admission,
not answered by guessing associations. One manifest remains one artifact file.

Manual deletion may occur before or after collection without requiring collection
or verification success. Whole-Session collection remains unchanged. Collected
global copies, historical metadata and preserved evidence are not deletion
targets. All existing safety, confirmation, durable operation, reconciliation,
duplicate/retry and evidence requirements and Decision 433 access rules remain.
Do not maintain a separate list of undeleted Sessions; use authoritative artifact
information and deletion outcomes. Decision 434 synchronization did not implement
deletion or GUI integration; the subsequent Slice 2 status is recorded below.

### Closed Slice 2: Storage backend

**Status:** CLOSED within independently validated software scope under Decisions
431-434. ICC accepted the separate independent adversarial audit PASS with no
confirmed P0-P3 findings and authorized documentation-only closure of audited
commit `502686f726e6e13553e93ba01fb3173cab819175`.

Accepted evidence: final-correction developer verification **11 passing regression
methods**; user-run independent IPython validation **23 PASS, 0 FAIL** across two
runs (12 earlier deletion checks and 11 cross-platform selection checks); separate
Codex independent audit **86 passing assertions across eight workflows**. These
counts are not interchangeable or additive. All four findings are resolved within
the exercised scope: incomplete persisted outcomes causing false success,
incorrect multi-Experiment node dispatch, replacement-file misclassification and
Controller-local remote-path interpretation. See the
[Slice 2 validation, correction history and limits](validated_workflows.md#q034-slice-2---storage-backend).

The audit used actual isolated NATS/JetStream and disk-backed owners. Cross-platform
behavior was emulated, not validated on an actual Linux Controller communicating
with Windows nodes. No hardware or cross-machine deployment validation is claimed.
Collection used simulated SSH transport and a constructed historical Stage A
baseline. Owner/connection reconstruction is not actual process-crash or power-loss
recovery; no exhaustive concurrency or unrelated lifecycle regression claim is
made. Earlier skipped/blocked checks remain unconfirmed. Q034 remains OPEN for
Storage GUI integration and remaining deployment validation. The historical reports
below retain their evidence and pending status **at the time of each handoff**;
they do not override this accepted Slice 2 closure.

### Historical Slice 2 implementation handoff (verification pending at that time)

The Decisions 431-434 backend now implements cooperative Controller-enforced
ownership, historical Session/Experiment/artifact and collection/deletion history,
capacity readback, authorized whole-Session collection, and exact original-file
deletion by Experiment list or entire Session. The existing external client and
receiver expose these operations on the original Controller through scoped NATS
commands. Session ownership uses the accepted `session_parameters["experimenter"]`
name, not `client_id`; uncertain historical ownership is administrator-only.

LocalStorageManager records intent before unlink and durable per-file outcomes;
AcquisitionNode uses existing node admission/reservation coordination and retains
framework evidence obligations. Duplicate IDs cannot repeat physical deletion.
Cancellation and restart leave explicit outcomes; absent files without completed
deletion evidence remain unconfirmed. A new linked retry requires renewed
admission and cannot expand original targets. Controller serializes collection
and deletion using its existing operation lock. Active participation and retained
cleanup/preservation obligations remain protected. No old Session is reconstructed.

Manual deletion does not require collection. Optional post-collection deletion is
absent by default and requires current exact-original verified preservation proof.
The existing HDF5 verification contract is reused; `copied_unverified` outcomes
cannot authorize conditional deletion. This is not a new universal file validator.
Scientific global copies, metadata, Session archives and evidence are not deleted.
Deletion evidence follows the existing framework intake/monthly archive path,
including after Session archive closure. Historical queries retain unavailable
candidates and uncertainty; progress uses existing pending requests and durable
per-file outcomes, not estimated live transfer percentages.

See [the code map](code_map.md#q034-slice-2-storage-backend-closed-software-scope)
for interfaces and boundaries. At this handoff, Q034 and Slice 2 remained OPEN.
Codex implementation checks alone do not establish independent validation/audit
or deployment readiness.
Storage GUI integration and its 30-day successful-collection presentation filter
remain deferred, without limiting evidence retention.

**Historical post-implementation audit correction (verification pending then):** The
independent audit of `1ee6d948bb18f5144bf53ca41c6937a955f83429` returned FAIL with
two P2 findings (omitted failed outcomes could falsely confirm duplicate deletion;
global Experiment selection was incorrectly required on every node) and one P3
(a pending original's replacement was reported as not deleted). The bounded
correction retains each node's exact admitted manifests within the existing
request/operation record, cross-checks complete outcomes against authoritative
inventory and Controller scope, and validates deletion evidence at existing
intake/archive boundaries. Linked retries retain earlier confirmed outcomes
without repeating unlink. Pending readback compares recorded file identity and
reports replacements as unconfirmed. No new lifecycle, registry or recovery API
is introduced. Records without sufficient admitted-target proof remain
unconfirmed; no automatic migration, repair or additional deletion is attempted.

Developer verification passed 42 distinct Storage backend methods and six selected
existing lifecycle/framework-archive regressions (48 distinct methods; no skips).
The original findings were reproduced before production edits. Real isolated
NATS/JetStream, actual SDK and disk-backed owners exercised disjoint/overlapping
two-node scope, duplicate proof and partial-retry evidence preservation; other
cases reused controlled transport. These are implementation checks, not the
subsequent independent IPython validation or independent audit. No hardware,
cross-machine, process-crash or power-loss validation is claimed. Initial hard-link
promotion and previously blocked integration checks remain unconfirmed. Slice 2
and Q034 remained OPEN at that handoff; no documentation closure was performed
by it. Subsequent accepted closure and its evidence are recorded above.

**Historical cross-platform selection correction (verification pending then):** The
subsequent re-audit of `e0b71a51f7a43180b7cfdc08c80973259d047b38` confirmed the
three earlier corrections within its exercised scope but found a remaining P2:
Controller used local filesystem conventions to derive Experiment identity from
a remote manifest path. The bounded correction selects by the authoritative
manifest `experiment_id` and moves the existing unconfirmed-identity rejection
before filtering, so inconsistent scope cannot be hidden by selection. Exact
node-local dispatch, global selection, ownership and evidence requirements are
unchanged. Two regression methods cover both remote path conventions under the
opposite Controller semantics, single/multiple/whole-Session selection and six
missing/malformed/inconsistent identity cases. Regression-first execution
reproduced the Windows-path/POSIX-Controller failures. Post-fix developer
verification passed 11 selected methods with no skips: both new methods (six
cross-platform selection cases and six invalid-identity cases) plus nine existing
scope, prior-defect, retry, incomplete-evidence and optional-collection regressions.
The new methods use actual isolated NATS and disk-backed owners, with controlled
Controller path semantics and diagnostic remote paths; they do not establish an
actual cross-machine Windows/Linux deployment. Syntax and diff checks passed.
Separate independent validation and audit remained pending at that handoff;
Q034 and Slice 2 were then OPEN. Their subsequent evidence and Slice 2 closure
are recorded above; broader Q034 remains OPEN.

**Earlier Codex implementation verification (historical):** 79 distinct selected
methods passed and one filesystem-alias method was skipped across the final focused runs (79-method
regression run: 78 passed, one skipped; final 31-method directly affected rerun:
31 passed, including one added parameter-admission method). No full-suite run was
performed. Selection and results:

| Area | Result | Reason for selection |
| --- | --- | --- |
| New Storage backend workflows/models | 30 passed | Ownership, exact scope, local intent/outcomes, conditional proof, cancellation/retry, history and maintenance |
| Existing historical inventory | 21 passed, one skipped | Reused source/alias trust boundary and administrative-record exclusion |
| Existing remote saved-Session collection | 21 passed | Changed admission context, collection delegation and scoped reply behavior |
| Selected external Controller lifecycle workflows | Six passed | Original Controller, cooperative context, broker restrictions, pending requests, closeout/release and Session reuse |
| Selected distributed Kill workflow | One passed | Unchanged partial-cleanup/evidence obligations |

The skipped symlink case reports Windows error 1314 (missing creation privilege),
not a pass. Hard-link and Windows junction checks executed. Initial sandboxed
asyncio attempts stalled during local socket-pair creation; completed runs used
the existing conda environment outside the sandbox, without a custom scheduler.
Core NATS external requests and two separate-process saved-collection workflows
used isolated local brokers/actual SDK; most participant transport and scientific
devices/SFTP were simulated with actual disk-backed service owners. No physical
hardware, multi-machine, power-loss or OS-crash guarantee is established. Object
reconstruction and explicit process restart do not constitute crash validation.

Independent IPython validation remained a separate next step at that handoff.
Its retained manual instructions follow: use only disposable originals;
exercise ordinary-owner/mismatched-owner/admin requests through the existing
external client, inspect actual files plus local operation records and framework
archive products, repeat an identical operation after a lost reply, and use a new
linked operation for a partial-outcome retry. Verify collected copies and Session
metadata/evidence bytes remain unchanged. Readback uses a new external request ID
for a fresh observation; reusing an ID returns the original pending/completed
outcome. Tear down service tasks before removing temporary fixture directories.
Neither these instructions nor Codex tests alone establish independent
validation/audit completion. The accepted subsequent evidence is recorded in the
closure above; Q034 remains OPEN.

### Existing mechanisms and fixed boundaries

Decision 364 already assigns saved-Session enumeration to StorageManager using
existing persistent directories/records, with independently checked eligibility
and availability and independent multi-Session collection. Existing Session
metadata, ArtifactManifests, durable handoffs and collection evidence supply
identities and outcomes, not automatically a complete GUI query interface.
Controller coordinates requests over existing NATS boundaries. LocalStorageManager
retains original artifact ownership; StorageManager establishes preservation,
and Ingestor retains acquisition intake/compilation responsibilities.

### Accepted deletion contracts (Decisions 432-434)

Select Experiments or an entire Session and resolve their original scientific
artifact files through existing identities, including separate timing/index
manifests. Only positively identified originals may be targeted; incomplete,
damaged, missing or uncertain information is reported without guessing targets.
Logical-recording selection and membership are no longer prerequisites.

Decision 433 clarifies that Session ownership derives from the experimenter name
accepted at launch. Experimenters see/manage matching Sessions; GUI-selected
administrator mode permits access to all Sessions, including missing/ambiguous
owners, subject to all existing safety requirements. Controller independently
enforces these cooperative rules. Ordinary experimenters cannot use unknown or
ambiguous ownership to establish a match. Client routing labels are not owners;
no authenticated human or new user-management system is required.

Both deletion policies use one exact-target LocalStorageManager mechanism.
Conditional post-collection deletion requires successful applicable collection,
verification, durable preservation, exact-original coverage and local safety
admission. Manual deletion requires authorized selection, warning, confirmation
and local safety, but not collection/verification. Unsafe active/recovery-dependent
targets remain protected. Permanent archive closure is not a prerequisite.

Before any original file is deleted, LocalStorageManager durably retains the
stable operation identity, authorization, original Session/Experiment/artifact identities,
exact targets, policy and eligibility confirmation. Actual per-file outcomes are
durably recorded for restart reconciliation. Preserve confirmed partial outcomes;
a missing file without confirmed deletion evidence is **Missing — deletion
unconfirmed**. Duplicate delivery cannot initiate a second destructive operation,
lost replies cannot prove success, and cancellation cannot undo completed deletion.
There is no automatic retry after restart. Explicit retry requires a new linked
operation identity, renewed authorization/safety admission and only exact originals
confirmed to remain; previously confirmed deletions are not repeated.

Deletion evidence follows LocalStorageManager -> AcquisitionNode -> NATS ->
Ingestor -> existing framework evidence preservation -> StorageManager monthly
archive. Its envelope uses `session_id=None`; its payload retains original
Session, Experiment, artifact, operator, operation and outcome relationships.
Reuse journal-before-ACK, deduplication and preservation confirmation. Identical
redelivery retains evidence identity; later observations and explicit retries are
distinguished by their evidence identities. Do not reopen finalized acquisition
intake or closed Session archives, or introduce a separate StorageManager
deletion-history database. Decision 362's separate closure authorization remains.

### Closed Slice 1: Read-only historical scientific-artifact inventory

**Status:** CLOSED within validated software scope; ICC accepted the final
independent Codex re-audit PASS with no confirmed P0-P3 findings and authorized
documentation-only closure.

`LocalStorageManager.read_historical_artifacts(root_path, acquisition_node_id,
*, session_id=None)` and `AcquisitionNode.read_historical_artifacts(*,
session_id=None)` read persisted manifest/metadata pairs after reservation release
or while another Session is active, without rebinding old Sessions or changing
current reservations. They distinguish exact scientific source fields from
auxiliary managed paths and report missing, malformed, inconsistent, duplicate
and aliased information. Separate timing/index manifests remain individual
artifacts; logical recording associations are explicitly unresolved rather than
inferred from Experiment IDs or directories.

The initial independent audit of `539e7a5` found a P2: damaged competing metadata
could hide an original-file alias. The first correction registered claims before
sidecar validation, but a subsequent independent re-audit found a second P2:
earlier auxiliary-manifest validation could still hide those conflicts. The
second correction separates minimal owner/directory/source-path claim extraction
from complete artifact validation. Both P2 findings are resolved in the accepted
final re-audit. The validated implementation includes the uncommitted corrections
based on `539e7a5`, not that original commit alone.

Accepted evidence: implementation regression suite **21 passed, 1 skipped**;
independent manual IPython validation **38 PASS, 0 FAIL** (20 initial, 5 Round 1,
13 Round 2); final independent Codex re-audit **PASS**, including **26 additional
adversarial scenarios passed**. See the
[Slice 1 validation and correction history](validated_workflows.md#q034-slice-1---historical-scientific-artifact-inventory).

Readback is a point-in-time inventory, not an atomic filesystem snapshot,
scientific-content validation, durable preservation proof or deletion admission.
Sources outside the configured root and relocated/aliased paths remain
unconfirmed. Direct-symlink testing remains skipped; permission failures were
injected, while Windows junctions and hard links were exercised. No live NATS,
hardware, power-loss or crash-recovery validation is established. No
Controller/NATS/GUI exposure, authorization, collection or deletion is added by
this owner slice.

### Completed backend boundary and remaining GUI work

Slice 1 closure established the backend boundary below without authorizing it.
ICC subsequently authorized Slice 2, whose implementation, independent validation,
audit and software-scope closure are recorded above. The backend items below
retain the scope baseline, now completed within those validated boundaries; they
are not pending implementation or a new authorization. GUI work remains
unimplemented and outside Slice 2. Deployment/failure-recovery limitations remain
as stated in the closure record. Q034 remains OPEN.

- **Readback and ownership enforcement (Slice 2 CLOSED):** Authoritative Session,
  Experiment, artifact, collection, capacity and deletion-history queries through
  Controller-mediated interfaces, carrying selected experimenter name and
  administrator mode under Decision 433 and checking recorded launch ownership
  independently of GUI visibility. Existing request models/dispatch and
  correlation/deduplication are reused without treating `client_id` as human
  identity or introducing authentication infrastructure.
- **Exact Experiment/Session targets (Slice 2 CLOSED):** Selected Experiments or
  an entire Session resolve through existing artifact identities, including
  scientific timing/index files, preserving explicit missing/uncertain information
  without guessed paths,
  logical-recording membership, a registry or a separate undeleted-Session list.
  Delete no collected global copies, historical metadata or preserved evidence.
- **Local record and safety admission (Slice 2 CLOSED):** Durable operation/per-file
  records and their serialization with existing active-write, reservation and
  recovery protections. Preserve exact scope across historical Sessions and
  replacement bindings. The Slice 2 implementation uses local operation files,
  not a separate registry or scientific archive.
- **Policy checks and routing (Slice 2 CLOSED):** Controller authorization,
  StorageManager conditional preservation proof and the shared LocalStorageManager
  deletion mechanism use existing NATS boundaries and retain both distinct policies.
- **Interruption and explicit retry (Slice 2 CLOSED, software scope):** Restart
  reconciliation, duplicate suppression, partial/uncertain readback and linked retry operations with
  renewed authorization/safety checks, including cancellation and lost replies.
- **Framework preservation and history (Slice 2 CLOSED):** Deletion-specific evidence
  payloads/correlation, publication, exact journal/archival confirmation and
  ownership-filtered historical readback using existing framework infrastructure,
  independently of immutable Session archives. Local durability, physical outcome,
  transport publication and permanent preservation remain separate confirmations.
- **GUI integration and verification (OPEN/deferred):** Implement Storage selection,
  warnings, confirmation and truthful outcomes; reuse confirmed collection history for the
  default 30-day display window and older-history search. The filter is not a
  retention rule. Add focused GUI integration coverage of failure/restart/retry
  and cooperative access, followed by separate independent validation and audit
  under the normal workflow. Backend closure does not establish that GUI coverage.

### Historical investigation context

The pre-Decision-432 readiness/evidence investigations identified incomplete
ownership/readback interfaces, recording grouping, destructive-operation crash
windows and deletion history after Session closure. They found reusable framework
evidence infrastructure, not an implemented deletion workflow. Decision 432 now
settles the associated policies, including the required durable local operation
record and framework-scoped outcomes. Preserve the earlier findings as historical
evidence; this synchronization performs no implementation audit or validation.
Decision 434 subsequently replaces logical-recording deletion with Experiment/
Session selection and removes the membership blocker. Earlier grouping findings
remain historical, not a requirement to invent a recording-membership mechanism.

No recording-level collection, new user-management system, registry, permanent
GUI database, transfer/cleanup service, automatic retention policy or lifecycle
authority is authorized. Manual original deletion without collection remains
distinct from verified-collection-dependent deletion and from deletion of
permanent archives under Decision 355. Decision 432's local deletion-operation
record is accepted, not a new scientific archive or general-purpose database.
Q020/Q021/Q024/Q030 retain broader scope; Q034 remains OPEN.

---

# Future Questions

## Q035: Framework factory reset and clean deployment reinitialization

**Status:** OPEN - future architectural discussion only; no reset mechanism is
accepted or implemented. Consider alongside Q022 and the deferred Decision 453
graphical installer/installation-administration work, not necessarily the ordinary
experimenter-facing operational GUI.

The objective is a supported way to return an installed framework to a clean
operational state without necessarily uninstalling/reinstalling software. The
[November 24, 2026 destructive test reset](deployment_test_reset.md) motivates this
question; its manual commands and installation-specific paths are historical
evidence, not a permanently hard-coded design or complete persistent-state inventory.

Architectural discussion must address:

- Reset scopes: experimental history only with installation configuration retained,
  versus complete factory reset; authoritative state that must be reset together.
- Discovery of actual configured storage across distributed computers and safe
  handling of NATS streams, consumers and Controller authority infrastructure.
- Preservation, when requested, of software, credentials, network settings and
  hardware configuration; protection of scientific data and unrelated shared state.
- Explicit destructive authorization, confirmation that affected services are
  stopped, interrupted/incomplete reset handling and infrastructure reinitialization.
- How future components identify their persistent state and participate as the
  framework evolves; whether the mechanism belongs in an administrative CLI,
  installer maintenance interface or another dedicated interface.

Historical delivery/temporary-recovery accumulation is qualified by implemented,
independently validated and audited D456-D457; it is not an unresolved prerequisite
for inventing a reset mechanism. December 8 adds a continuous one-hour Windows
idle observation, not physical long-duration certification. Q022 and broader
recovery/deployment work remain OPEN; Decision 453 remains intentionally deferred.
G2 and Phase 16 remain CLOSED. Q035's destructive reset semantics still require
their own architectural discussion and acceptance.

---

## Q001: What is the future hardware Synchronization Anchor schema?

### Why this matters

Decisions 150-166 establish Session Time ownership, synchronization updates,
runtime timing evidence, and prospective local-to-Session mappings. A future
hardware Synchronization Anchor format has not yet been defined.

### Questions

* What qualifies as a synchronization anchor?
* What information must be stored if hardware synchronization is added later?
* How are synchronization anchors used during reconstruction?
* How does a hardware anchor relate to the accepted synchronization-update and timing-mapping evidence?

### Blocks

* Future hardware timing support
* Hardware-anchor reconstruction validation rules

---

## Q009: Multi-Node Acquisition

**Status:** CLOSED within current multi-node mapping distribution, timing provenance and participant software/model scope; wider physical topology qualification remains Q022
(December 10, 2026). See [closure evidence and limitations](validated_workflows.md#december-10-2026---consolidated-bounded-closure).
Earlier open/pending wording below is retained as historical discussion, not a
current requirement to repeat completed software verification.

### Why this matters

Future Sessions may involve multiple acquisition systems participating in the same Session.

Examples:

* Jetson + microscope PC
* Jetson + DAQ PC
* Jetson + behavioral PC

### Questions

* How are active SynchronizationManager-owned mappings distributed to each AcquisitionNode?
* What exact mapping/update schema is shared across nodes?
* How are timing-quality observations from multiple nodes correlated for reconstruction?
* What deployment and failure behavior is required beyond the accepted ownership model?

### Current Direction

Multi-node acquisition is architecturally supported. SynchronizationManager
owns one Session Time and all active SynchronizationMappings; each
AcquisitionNode applies its received active mapping without resetting its local
monotonic clock. Decisions 379-381 resolve measured cross-clock validity, local
affine application/provenance, readiness and degraded timing for Q022 Slice 2;
process-crossing communication uses existing NATS contracts. Advanced multi-node
timing, hardware synchronization and reconstruction questions remain open.

---

## Q010: NWB Export Mapping

### Why this matters

The framework intends to support NWB export.

### Questions

* What metadata must always be captured?
* Which internal concepts map directly to NWB?
* Which concepts require translation?
* Which devices require special handling during export?

### Current Direction

Design internal records so that NWB export is straightforward, but do not let NWB drive the Phase 1 architecture.

---

## Q011: What is the recovery model for unpublished durable messages?

**Status:** OPEN. Decision 423 resolves automatic transport reconnection, not the
remaining unpublished-message recovery scope. Its bounded implementation arms
SDK reconnection after initial handshake and makes intentional closure stop it;
independent validation and audit remain pending. No publication-replay or lifecycle
recovery policy is added.

### Why this matters

Decision 143 keeps durable-message ownership with the producer until successful
JetStream publication. Decisions 124 and 142 require communication-failure
evidence. Decision 423 now resolves their deferred transport-reconnection policy;
it does not establish successful publication or resolve buffering, publication
retry/replay, or recovery of uncertain and unpublished messages.

### Questions

* What future recovery mechanism, if any, is accepted after an explicit `DurablePublicationError`?
* What publication retry, replay, or reconciliation policy, if any, applies to uncertain or unpublished messages after Decision 423 transport reconnection?
* May newer durable messages publish after an earlier publication failure?
* How are successful recovery and permanently unpublished messages recorded?
* If future local preservation is accepted, what ownership and storage limits apply?

### Accepted acquisition-independence and retention clarifications

Decision 395's [accepted clarification](architecture_decisions.md#accepted-clarification-scientific-acquisition-does-not-await-evidence-publication)
requires admitted scientific acquisition, timestamping and local storage to
progress without awaiting NATS evidence publication. The bounded software scope is
CLOSED after ICC independent validation and separate audit PASS at
`c182587cebee3e62d93659db7dd0ed8fc9c3cfa1`; see
[the evidence and limitations](validated_workflows.md#decision-395---publication-independent-acquisition-software-closure).
Distributed physical outage verification remains pending. Existing G2/G3 and
Phase 16 closures are unchanged. The implementation
uses existing RAM retention for finite Experiments and temporary interruptions,
without indefinite-outage guarantees, new queues or configurable limits. Existing
resource-exhaustion failure, including crash, is accepted without monitoring or
preventive Stop. Acknowledged producer copies retire only after existing identity,
retry, reconciliation and preservation obligations permit; publication must avoid
unnecessary full-history copying. These bounded questions are resolved, not a new
durable outbox or restart-durable recovery contract. Q011 remains OPEN.

### Current direction

Do not infer recovery behavior from JetStream durability. Beyond the bounded
Decision 395 software scope above, remaining publication-recovery policy is a
separate architectural question; Q011 remains OPEN.

Decision 423 specifies automatic nats-py reconnection for running services, using
bounded backoff with no fixed overall retry-count or elapsed-time limit.
Intentional service closure stops reconnection. Reuse SDK-managed subscription
restoration and inspect existing JetStream readiness/evidence-delivery mechanisms
before proposing additions. No custom coordinator, unnecessary configuration,
new command journal or persistence mechanism is authorized. Ingestor and
StorageManager reconnect independently while retaining their shared process
lifetime under Decision 376.

Transport restoration does not automatically replay Session, Experiment, Stop,
Kill, Cancel or release operations. It does not resolve uncertain publication,
establish preservation, or waive maintenance and shutdown obligations. Existing
durable-evidence and safety contracts remain authoritative. This specifies the
transport part of Decisions 320-321 without claiming automatic recovery of
interrupted Sessions or transfers. The remaining publication-recovery questions
above stay OPEN.

Slice 27's accepted Ingestor journal recovery (Decisions 276-280) concerns evidence
after transport publication and normal JetStream redelivery, not unpublished
producer messages. It does not resolve this publication-recovery question.

---

## Q013: What further framework behavior follows ControllerActionDecision execution?

**Accepted clarification, developer implementation (Decision 466):** Valid successful
completion of authorized acquisition also establishes execution when activation
confirmation was missing. Missing confirmation alone is not scientific failure.
The bounded Controller authorization-retention/reconciliation correction now reuses
existing deadline/proof and scoped diagnostic mechanisms; preserve confirmed failure,
participant completion, cleanup uncertainty, durable evidence and Release checks.
This does not expand or reopen Q013's prior G4 software closure or change Decision
458's completed software scope; Decision 466 passed corrected ICC validation
232/232 and awaits separate audit, not another full ICC validation round.

**Accepted final clarification (Decision 466):** The cleanup-only question is now
settled. Unconfirmed execution with confirmed cleanup of all affected participants
uses `experiment_fail`, explicitly describing a framework failure to establish the
outcome, not scientific acquisition failure or invalid observations. If cleanup is
also unconfirmed, retain unresolved context and safety restrictions. Valid completion
can resolve uncertainty before termination; later valid evidence remains processable
and acknowledgeable against original authorization without reversing a terminal
outcome or affecting subsequent Experiments. Existing readiness, preservation,
closeout and Release requirements remain. Documentation synchronization and scope
review did not validate these paths; the subsequent bounded developer implementation
does not establish independent validation or closure. No new open question is introduced.

**Later bounded software correction CLOSED (2026-11-28):**
[Decision 458](architecture_decisions.md#decision-458-confirmed-acquisition-and-recording-failures-follow-actual-experiment-participation)
requires automatic actual-participant mandatory/optional consequences for confirmed
acquisition/recording failures, without configured health mappings. Implementation,
independent validation and independent Codex re-audit PASS close that software slice
at `b8c4e1e1d608a0d43741654bf0334ece0b572898`, after correction of the policy-name
P2 and equivalent Controller predicate. See
[evidence and limitations](validated_workflows.md#decision-458-software-scope).
Earlier bounded Q013/G4 closures and remaining deployment limitations are preserved,
not expanded. Physical hardware, deployed interruptions, abrupt remote crashes and
fault-removal recovery are not established by this closure. Q022 remains OPEN;
Decision 459 is unchanged. G2 and Phase 16 remain CLOSED. No remote crash detector or new
publication/restart-recovery scope is introduced.

**Status:** CLOSED within the accepted G4 software scope. G4-A, G4-B and G4-C are
CLOSED; deployment validation remains separate. See
[G4-A closure](validated_workflows.md#g4-a---deployed-lifecycle-isolation-and-fatal-health-accounting)
at `2672879`, [G4-B closure](validated_workflows.md#g4-b---historical-controller-completion-retirement-and-release-retry)
and [G4-C closure](validated_workflows.md#g4-c---scoped-startup-and-failed-launch-resource-cleanup)
following the accepted independent audit at `9f6f73b`. Historical OPEN/pending
statements below describe their respective implementation stages, not current status.

### Accepted G4-A Simplification (Decision 407)

The user-accepted HLC simplification and reconciled LLC handoff are synchronized
in Decision 407. Session lifecycle records how a Session ended; health evidence
records what happened. Already-admitted Normal Stop may produce COMPLETED despite
fatal health decisions only when all existing completion guarantees are satisfied.
Decision 407 partially supersedes Decision 406's mandatory FAILED consequence in
that case, retaining original-context, durable-accounting and sole-cleanup-owner
protections. It clarifies Decisions 113-114 so multiple applicable fatal decisions
are independently accounted for without repeated Experiment termination or
physical cleanup. Individual decisions do not own competing physical cleanup;
one logical Controller-owned Session closeout coordinator governs it, with
independent service-owned obligations unchanged.

Asynchronous outcomes, including failures and diagnostics, must remain scoped to
their originating Session and operation and cannot modify a replacement Session.
Scientific finalization, complete Normal Stop intake/Stage A preservation,
Controller decision archival, independent binding release, authorized Kill,
interrupted cleanup and safe retry remain required under Decisions 313, 322,
360, 365 and 382. No new infrastructure or lifecycle states are accepted.

The Decision 407/408 restructuring and final deployed-lifecycle isolation
correction are implemented, independently validated and audited PASS within
G4-A's closed software scope. The historical Alternative B reports below
describe the earlier mandatory-FAILED contract; their passing results do not
establish Decision 407/408 compliance. The previous independent audit returned
FAIL as recorded below, not an audit result for the new restructuring.
The completed pre-implementation impact/invariant review identified the three
architectural blockers resolved by Decision 408 below. ICC implementation scope
authorization was granted for this coherent implementation. Implementation results
remain distinct from the subsequent independent validation, audit and closure.
Other notification/escalation questions below remain open.

### Accepted Admission And Applicability Clarifications (Decision 408)

The explicitly user-accepted LLC handoff resolves the three blockers below:

- **Closeout admission:** The first Session closeout formally admitted through
  authoritative Controller/Session coordination owns physical closeout. Fatal
  receipt or acceptance alone is not closeout admission. Normal Stop admitted
  first retains ownership even if an earlier accepted fatal decision awaits
  execution; independent accounting does not automatically force FAILED. Fatal
  closeout admitted first retains FAILED and cannot be displaced by Normal Stop.
- **Applicability:** Authoritative acceptance establishes applicability against
  original Session/Experiment context. Decisions accepted while the Experiment
  was active remain independently applicable after termination, without repeated
  termination or cleanup. New decisions about terminated Experiments are not
  automatically applicable. Verified redelivery retains original identity and
  applicability; all asynchronous outcomes remain attributed to the original
  Session/operation, never a replacement Session.
- **Admission cutoff:** Controller authoritatively orders acceptance and closure
  of new Session-associated health-decision admission before committing Decision
  382 intake finalization, without an admission gap. Thereafter new decisions are
  rejected, accepted decisions still require accounting, and verified redelivery
  is permitted without new admission. Rejected late deliveries are not successful
  processing. Finalized evidence, audit and Session Records stay immutable.

Cutoff alone proves neither durability, preservation nor completion eligibility.
All applicable accepted decisions require accounting and preservation before
successful completion; Decisions 313, 322, 365 and 382 remain authoritative.
These architectural requirements are implemented in the bounded restructuring
and final correction closed below. G4-B and G4-C are also CLOSED as recorded below;
Q013 is CLOSED within that accepted software scope.

### G4-A Closure (Validated Software Scope)

**Status: CLOSED at implementation commit `2672879`.** ICC independent IPython
validation passed **3/3** single-node checks. The separate independent Codex audit
returned **PASS, no confirmed P0-P3 findings**, including five additional two-node
adversarial workflows. ICC accepted the audit and authorized documentation-only
closure. See the [validated-workflow record](validated_workflows.md#g4-a---deployed-lifecycle-isolation-and-fatal-health-accounting)
for the exact evidence and limits; this closes neither G4 nor Q013.

**Final deployed lifecycle isolation:** Controller is the sole deployed Session
launcher and uses NATS for all deployed service communication, irrespective of
computer placement. The architecture-to-code reconciliation distinguished accepted
Decision 375/376 deployment from historical direct-object development. A Controller
with direct service collaborators cannot launch a NATS Session; rejection precedes
reservation and canonical mutation. Once launched, synchronous development
lifecycle/health execution, legacy finalization and direct-owner preservation/
collection cannot operate on that binding. Existing launched owner commands handle
scientific finalization for every reserved node, Normal Stop, Kill and release.
Optional object references no longer choose a competing deployed closeout path.

The duplicate Controller-side direct-owner Normal Stop/Kill pipeline, partial-Kill
archive helper, marker-specific local completion helper and unreachable local
release branches were removed. Pure in-process constructors, lifecycle APIs and
manual demonstrations remain supported development tools, not another deployment
architecture. No new finalization cache, mode registry or lifecycle authority was
added. Existing Decision 407/408 admission, independent durable fatal accounting,
cutoff/redelivery, scoped confirmations, cancellation/retry and original-Session
attribution remain required. Previous hybrid test expectations below are historical,
not current support guarantees. G4-A is CLOSED; G4/Q013 remain OPEN, while
G4-B/G4-C and broader Q022 deployment adaptations remain outside this closure.

**Implementation verification:** 142 distinct selected test methods passed under
controlled asyncio execution (116 ownership/accounting/owner-startup methods,
17 capacity/expiry/acquisition/correlation/publication controls, two failure
controls, six additional Normal Stop/Kill readback controls and one stopped-Session
finalization-boundary check). The seven new
deployment-boundary methods cover pre-admission rejection, historical API
isolation, every-node scientific finalization and retained pure in-process use.
Regression-first checks reproduced hybrid launch acceptance before the correction;
the development workflow control already passed. Hybrid borrowed-lock tests were
removed rather than treated as a second deployment contract; existing launched
finalized-intake, current-proof and release/readback tests cover owner boundaries.

Public constructor/method signatures are unchanged, changed Python files parse,
and documentation/diff checks passed. Successful archival checks use actual
preservation/readback with existing-identical handoff fixtures; they do not
establish initial hard-link promotion. An unmodified initial-promotion control
was attempted and blocked by Windows `os.link()` permission denial (`WinError 5`),
not counted as a pass. An interim fixture-migration run was interrupted and rerun
after removing an invalid queued-call test deadlock; it is not validation evidence.
No live NATS, physical hardware, OS signals, power-loss or normal Windows asyncio
scheduling validation is claimed. Initial hard-link promotion was not independently
validated; broader cancellation/replacement and G2/G3 behavior were not exhaustively
revalidated by the final audit. ICC validation and separate audit subsequently
passed as recorded above. No implementation tests or audit were rerun for closure.

### Historical Decision 407/408 Implementation Reports

The reports below preserve their original implementation and audit-stage status,
including earlier FAIL findings and pending-validation statements. Current G4-A
closure is recorded above; these historical statements do not reopen the slice
or close the separately deferred G4-B/G4-C work.

The existing Controller coordination now orders health acceptance against a
mandatory cutoff before completion-marker publication and final acquisition
intake. Accepted evidence retains applicability and original context; multiple
decisions survive Experiment termination without matching an earlier termination
payload. Verified redelivery reuses the accepted decision. New post-cutoff inputs
are rejected, not marked successfully processed or added to immutable evidence.
Accepted but unaccounted fatal decisions block the marker until explicit processing
and retry establish the required proof.

The first formally admitted Session closeout owns coordination through the
existing retained cleanup progress. Decision receipt/acceptance does not select
that owner. Normal Stop can complete despite accounted fatal evidence only with
all existing scientific finalization, producer, intake, Stage A, terminal-record
and release guarantees. Standalone fatal closeout retains FAILED, bindings and
its distinct cleanup/preservation obligations. Experiment-only failure and
authorized Kill retain their existing boundaries.

Positive health acknowledgment requires exact retained decision evidence,
authoritative durable Ingestor acceptance and the applicable admitted-closeout
or lifecycle consequence. It does not await full Normal Stop archival or equate
publication with preservation. Pending/cancelled processing cannot authorize ACK.
Accounting proof is derived from retained command results, not a second cache.
Original asynchronous command context is retained at the shared result-recording
boundary; late success, error or cancellation cannot alter a replacement Session.

Superseded exact-payload termination matching, FAILED-only acknowledgment,
per-decision failure during Normal Stop and the redundant retained Normal Stop
Experiment-context field were removed. Existing cleanup command identities,
scoped producer proof, independent trust-boundary checks and genuine operational
failure/retry handling remain. Public constructors and method signatures are
unchanged. See the [code map](code_map.md)
for entry-point coverage and reusable mechanisms.

**Implementation verification:** 110 distinct selected methods passed under
controlled asyncio execution: nine new decision-accounting methods, twelve shared
coordination methods, 46 local/distributed ownership methods, six Controller action
methods, sixteen remote health methods, eleven Normal Stop/fatal overlap methods,
four scoped-correlation controls and six selected G2/G3 controls. The permanent
independent-decision and late-diagnostic regressions also reproduced the previous
P2/P3 against the committed pre-change Controller/communication code and passed
with the restructuring. This is implementation verification, not an independent
audit. AST parsing, unchanged-public-signature checks and `git diff --check` passed.

Two initial-handoff archival-success methods in `test_fatal_health_normal_stop`
were attempted but blocked by Windows hard-link promotion (`WinError 5`); they
are not counted among the 110 passes. Successful disk-backed closeout controls
reuse the existing identical-handoff fixture and production preservation/readback,
not successful initial hard-link promotion. The controlled loop omits socket-pair
initialization and uses simulated transport; no normal Windows asynchronous
scheduling campaign, live NATS, hardware, OS signals or physical power-loss
verification is claimed. Independent ICC IPython validation and a separate audit
remain required; G4-A/Q013 remain OPEN.

### Decision 407/408 Post-Audit Proof And Identity Correction (Pending ICC Validation)

The separate post-restructuring audit returned FAIL with two confirmed P2 findings:

- **P2-A:** Local `experiment_fail` could record its canonical terminal event and
  then fail scientific finalization. Replay or a second applicable decision could
  report confirmed processing while the actual scientific manifest remained open.
- **P2-B:** Partial health provenance matching could map a new envelope with changed
  diagnostic content or timestamps to an earlier decision after completed Normal
  Stop, ACK it and mark it processed despite the health admission cutoff.

Both failures were reproduced with permanent regressions before production edits.
The bounded correction reuses scientific-owner finalization at the shared decision
accounting boundary. Local terminal evidence is not finalization proof: unfinished
streams must resume successfully before Experiment-only processing is confirmed.
Already-finalized streams are verified through the owner's idempotent finalizer
without repeated flush/write work or duplicate canonical events. Launched-only
termination retains its existing scoped finalization-before-event contract; mixed
local/launched retries cannot bypass local owner proof. Normal Stop remains sole
cleanup owner and independently requires scientific preservation and safe release.

Health and timing input replay now share locked evidence acceptance and cutoff
enforcement. Retained health decisions include the complete original interpretation
or RuntimeEvidenceMessage in `details.interpretation`, including diagnostics,
timestamps and envelope provenance. Transport inputs have stable decision-evidence
identities. Changed content or a new envelope cannot impersonate accepted input;
exact replay preserves original decision time and applicability without requiring
a new clock read. No parallel replay registry or finalization cache was added.
Receiver identity/pending/ACK checks remain separate trust/concurrency boundaries.

**Public interface:** `Controller.process_health_interpretation(evidence)` now
accepts either HealthInterpretationEvidence or its complete RuntimeEvidenceMessage.
The receiver supplies the latter. Payload-only direct calls remain valid, but
cannot prove a subsequently presented transport envelope's identity. To allow
verified transport redelivery after cutoff, direct callers must originally supply
that same envelope. The delayed-delivery regression now does so explicitly.
Controller constructors and all other public signatures remain unchanged.

**Implementation verification:** 74 distinct selected test methods passed under
controlled asyncio execution: fourteen new proof/identity methods, nine prior
decision-accounting methods, six Controller-action methods, sixteen remote-health
methods, twelve shared-coordination methods and seventeen selected ownership,
Kill, correlation, G2/G3 and retirement controls. The new regressions cover actual
disk-backed stream state, failed/cancelled finalization and retries, no duplicate
terminal events, incomplete Stop/release, health/timing replay and rejection,
concurrent acceptance, and unchanged completed archives. This is implementation
verification, not independent validation or audit PASS.
AST parsing of the four changed Python files, public-signature comparison and
`git diff --check` also passed; only the accepted input-type annotation above
changed among Controller's public signatures.

Successful archival controls use the existing identical-handoff fixture and
production preservation/readback, not initial hard-link promotion. Previously
Windows-blocked archival-success tests were not rerun or counted as passing.
No live NATS, hardware, OS-signal, power-loss or normal Windows asynchronous
scheduling validation is claimed. ICC independent validation and a separate audit
remain required. G4-A/Q013 remain OPEN; G4-B/G4-C remain deferred.

### Remote Scientific-Finalization Proof Correction (Pending ICC Validation)

ICC independently validated the preceding proof/identity correction with 2/2
IPython checks. The subsequent independent audit nevertheless returned FAIL with
one confirmed P2: remote-only accounting still substituted canonical Experiment
termination for scientific-owner confirmation. Accepted Session-failure cleanup
could remain unconfirmed while a separately preaccepted Experiment-failure
decision was processed and ACKed with an open remote stream. A second manifestation
used synchronous local termination on a remote-only Controller, mutating canonical
state before failing for lack of local ownership. These share the same incomplete
proof/admission boundary; they do not reopen Decisions 407/408.

Permanent regressions reproduced the failures before production edits. The bounded
correction consolidates the existing launched finalization loop into
`_finalize_launched_experiment_outputs(session, experiment_id)`, reused by initial
termination and subsequent decision accounting. Explicit local scientific ownership
uses existing direct owner verification; remaining reserved owners require bounded,
participant/operation-scoped NATS finalization responses with matching Experiment
identity. Missing, failed, cancelled, lost or wrong-operation confirmation prevents
affirmative Experiment processing and ACK. The original Session is checked across
asynchronous boundaries. The shared local-transition guard now rejects absent
local ownership before canonical or resource mutation.

No finalization cache, new public API, coordinator or lifecycle state was added.
Existing owner finalizers verify already-closed streams without repeated disk
flush/write work. Independent decisions retain their original acceptance and each
requires proof; retries do not append duplicate terminal events or alter a later
Experiment. FAILED Session outcome, incomplete runtime cleanup, retained binding
and preservation obligations remain truthful even after scientific finalization
recovers. Normal Stop retains its separate admitted-owner accounting semantics and
independent producer, intake, archival and release requirements. See the code-map
coverage matrix for local, remote-only and mixed callers.

**Implementation verification:** 80 distinct selected methods passed under
controlled asyncio execution: six new remote-proof methods, fourteen earlier
proof/identity methods, nine decision-accounting methods, six Controller-action
methods, sixteen remote-health methods, twelve coordination methods and seventeen
selected ownership, correlation, Kill, G2/G3 and retirement controls. The new tests
exercise actual disk manifests and real owner responses, unavailable/stalled/
cancelled/lost finalization, wrong-operation rejection, retry and no repeated disk
finalization, independent decisions, local-only rejection, later-Experiment isolation
and empty-product finalization. An initial compatibility run found one mixed-owner
failure caused by an unnecessary NATS round trip under a 10 ms fixture window;
the correction reuses the explicit local owner instead. These are implementation
checks, not independent validation or audit PASS for this correction.

No live NATS, hardware, OS-signal, power-loss or normal Windows asynchronous
scheduling validation is claimed. Successful archival controls use the existing
identical-handoff fixture; Windows-blocked initial hard-link promotion checks are
not counted as passing. Independent ICC validation and a separate audit remain
required. G4-A/Q013 remain OPEN; G4-B/G4-C remain deferred.

### Historical Integration Blockers (Resolved By Decision 408)

The following questions preserve the completed review's pre-408 context. Decision
408 supplies the accepted boundaries above; they are not outstanding blockers.

- **Evidence first arriving after finalized intake:** Decision 382 rejects or
  discards later acquisition deliveries without changing finalized evidence,
  audit or Session Record, while Decision 322 requires archival of every
  Session-associated ControllerActionDecision before binding release. If a newly
  received fatal input is still applicable after that immutable boundary, what
  accepted path establishes its required durable accounting without reopening
  those products? Decision 407 does not select rejection, deferral, another
  archival path or retrospective outcome change as the answer.
- **Delayed execution and first admission:** Where fatal evidence is received or
  recorded before Normal Stop but its execution is delayed, which existing
  authoritative admission establishes closeout ordering? The accepted direction
  does not specify whether receipt, decision acceptance, execution admission or
  cleanup admission determines the order. Scheduler order or execution-time
  observation must not silently become a new architectural rule.
- **Applicability after Experiment termination:** Independent accounting of
  multiple already-applicable fatal decisions is accepted and does not require
  matching a previous decision's complete payload or repeating termination.
  The remaining question is how applicability is established for a newly
  received decision about an already-terminated Experiment, distinguishing its
  original context from genuinely stale or unrelated input. This synchronization
  does not authorize accepting arbitrary historical Experiment identities.

### Completion Entry-Point Coverage

**G4-B / Decision 419: CLOSED within validated software scope.**
Removed historical Controller completion and its finalizer-dependent local release,
record-writing helper and archival snapshot cache. Unsupported local release
retains lifecycle, resource ownership and binding. Existing NATS closeout/release,
owner record construction and standalone Session lifecycle remain unchanged.
Maintenance reuses exact current Controller-owned evidence readback and existing
handoff verification rather than the deleted snapshot cache; unconfirmed final
persistence continues to block maintenance. Tests migrate shared owner guarantees
to archival APIs and launched closeout fixtures, not another completion pipeline.
ICC accepted independent validation and the separate Codex re-audit PASS, with
no confirmed remaining P0-P3 findings, and authorized documentation closure.
At G4-B closure, G4/Q013 and G4-C remained OPEN; their subsequent software closure
is recorded below. G5 was not started by that closure. See [G4-B closure](validated_workflows.md#g4-b---historical-controller-completion-retirement-and-release-retry).

**G4-B subscription teardown correction and independent re-audit:** Actual nats-py
2.15.0 can close local subscription interest before UNSUB transport drain fails;
repeating `unsubscribe()` then raises `BadSubscriptionError`. Controller retains
the existing pending handle until connected transport reconciliation and local
task cleanup succeed. A retry resends UNSUB rather than treating local closure,
transport failure or an invalid-subscription exception as release confirmation.
Cancellation, disconnected transport and preservation uncertainty retain the
binding. No new completion path or release authority is introduced. Focused
actual-SDK tests use simulated transport and real disk-backed owner closeout;
eight focused release methods passed under controlled asyncio execution,
including three SDK regressions, existing cancellation, corruption and failed
preservation checks. Existing-identical handoff fixtures do not validate initial
hard-link promotion. No live NATS, real sockets, hardware, OS-signal, power-loss
or normal Windows asyncio scheduling validation is claimed. The initial
independent audit returned FAIL for this inherited P2, also reproduced against
pre-G4-B `770113f`; no evidence loss or false release was observed. ICC focused
validation then passed 4/4 checks. The independent Codex re-audit passed 14
distinct checks (eight release regressions and six independent adversarial
workflows), confirming the P2 resolved with no remaining confirmed P0-P3 findings.
These stages are not additive validation totals.

Implementation verification: 45 distinct focused methods passed (34 affected
methods, 10 selected owner/finalization regressions and one standalone Session
completion control; overlapping reruns are not additional passes). Eighteen
synchronous checks passed without event-loop substitution. Asynchronous checks
used controlled scheduling, including the existing-identical-handoff fixture;
normal Windows asyncio scheduling and initial hard-link promotion are not
validated. Nine further integration checks remain unconfirmed in the restricted
environment; hard-link permission failures were observed and are not passes.
No live NATS, hardware, OS-signal or power-loss validation is claimed.

**Accepted G4-B direction (Decision 419):** Retire the historical in-process
Controller Session completion workflow instead of adding a second proof pipeline.
Assess removal of `Controller.finalize_session()` and exclusively supporting
code/tests; preserve legitimate standalone Session primitives and shared owner
mechanisms. Supported deployed completion remains NATS-only regardless of service
co-location. This paragraph records the original architectural authorization;
implementation and closure are recorded above. At that authorization, Q013 remained
OPEN and G4-C/G5 were outside its scope. Earlier G4-B proof-gap reports below are
historical motivation, not authorization to strengthen the retired workflow.

**Historical pre-removal scope assessment (resolved by Decision 419 removal):**
The requirement that every completion guarantee be satisfied is unchanged; no
legacy or alternate completion entry point receives an exemption. The impact
review must trace `normal_stop_session()`, `finalize_session()` and their local,
remote and internal completion/preservation consumers. The known legacy proof
gap remains G4-B, not a newly resolved policy question or an authorized scope
expansion. ICC must review implementation coverage/scope; return any genuine
contract conflict found there to LLC/HLC rather than weakening proof requirements.

### G4-C Failed-Launch Cleanup Clarification (Decision 420)

**Status: CLOSED within validated software scope under Decision 420.** The final
independent validation and audit evidence follows the preserved stage history below.
The user-accepted simplified direction resolves the pre-Session cleanup-entry-point
question: a failed launch is not recovered as a Session. Only minimum original
reservation/Session identity, affected participant scope and necessary cleanup
progress carry forward. Failed/cancelled launches attempt participant-owned
cleanup; incomplete or uncertain cleanup leaves affected resources unavailable.

The next `launch_session()` first attempts leftover cleanup through existing
scoped NATS commands and authoritative participant state, under existing Controller
serialization. It proceeds with an entirely new Session only after cleanup and
availability are confirmed; otherwise it rejects the new launch before acquiring
new reservations and identifies unresolved resources. Original-attempt scoping
must protect unrelated/replacement Sessions. Cancellation cannot discard cleanup
obligations or imply successful release.

No failed-Session continuation, scientific-initialization retry, new public
recovery API, parallel lifecycle or persistent failed-launch journal is authorized.
Decision 352 continues to govern participant reservations after Controller failure.
The earlier pre-Session rollback recommendation was not synchronized as a
decision; Decision 420 records cleanup-only semantics and qualifies the historical
no-retry wording in Decisions 293/294/300 without changing their accepted bodies.

**G4-C implementation (now independently validated and closed):** Launch and
runtime-start reserve/initialize/start/abort/release requests use existing scoped
NATS requests; pre-Session readiness/inventory retain `session_id=None`. The
existing operation lock serializes launch, cleanup and runtime transitions. One
existing cleanup-progress envelope retains original-attempt participant scope,
command identities, uncertain side effects and subscription teardown. Failed
launches discard their Session object, not unresolved resources. A later launch
first resolves old cleanup and current participant-owned availability, then
creates a new Session with a new ID. Readiness alone is insufficient. A Session
that successfully launched but later failed runtime startup retains its separate
lifecycle, preservation and release obligations.

Shared abort/release sequencing replaces the duplicate rollback loops. Cached
service responses echo the current attempt nonce; existing diagnostics report
resource bindings through NATS. Unconfirmed cleanup remains a Controller
maintenance blocker. No new recovery API, lifecycle, lock, registry or journal
is introduced. Implementation verification passed 40 distinct focused methods
under controlled asyncio execution, including 13 new methods. Four initial
regressions reproduced the original defects before production edits. A broader
initial test-discovery attempt also exposed pre-existing test failures; those
are not claimed as passes or resolved by this slice.

The final checks cover correlation, cancellation, competing admission, missing
availability proof, lost replies, original-owner protection, new Session identity,
scientific/evidence retention, and selected G4-A/B Normal Stop/Kill/release paths.
No live NATS, hardware, OS-signal, power-loss or normal Windows asyncio scheduling
validation is claimed. Existing-identical-handoff fixtures do not establish
initial hard-link promotion; the nine previously Windows-blocked checks remain
unconfirmed. At that implementation stage G4-C and G4/Q013 remained OPEN pending
ICC independent validation and separate audit; their final closure is recorded below.

**G4-C P2 audit corrections (implementation only):** ICC's initial five behavioral
scenarios passed 5/5, but the independent source/behavior audit at `4e6c383`
returned FAIL with two P2 findings. An invalid affirmative optional-node
reservation reply could omit the node and discard acquired ownership; Ingestor
initialization-abort teardown could become stuck after SDK-local subscription
closure followed by transport failure. These remain historical audit findings,
not an independent PASS for the corrections.

The bounded corrections route every unresolved affirmative reservation outcome
through the existing release/retention branch, while preserving genuine optional
reservation rejection. Ingestor abort now reuses existing SDK-aware teardown and
removes its owned subscription only after that cleanup completes. No new cleanup
state, mechanism, public API or architectural decision is introduced. Completing
subscription teardown does not discharge retained Ingestor evidence obligations.

Five permanent regression methods were added; the four initial methods reproduced
both findings before production changes. Corrected verification passed 31 distinct
focused methods under controlled asyncio execution, including missing/false/string
optional confirmations with successful or blocked cleanup, genuine rejection,
actual nats-py 2.15.0 teardown failure/recovery/cancellation and healthy teardown,
unchanged journal bytes, retained evidence, and selected ownership/cancellation,
Normal Stop/Kill/release regressions. This count overlaps earlier runs and is not
an additive validation total. The existing live-infrastructure, hardware,
OS-signal, power-loss, Windows scheduling and hard-link limitations above remain.
At the correction handoff, renewed ICC validation and independent re-audit were
pending; the following accepted evidence completes those requirements.

**G4-C / Q013 final software closure:** ICC independently passed 7/7 correction
scenarios, following the earlier 5/5: **12/12 PASS**. Separate Codex independent
re-audit at `9f6f73b` returned **PASS, no confirmed P0-P3 findings**, with **16/16
scenarios plus four selected regression checks PASS**. Independent probes covered
optional reservation retention/recovery, actual SDK teardown/task cancellation,
source/requester attribution and abort reply integrity; existing regressions
covered preservation/corruption blockers and stable closeout retries. Both P2
findings above were confirmed resolved. ICC accepted the audit and authorized
documentation-only closure. G4-A/B/C and G4/Q013 are CLOSED within the accepted
software scope; Decision 420 and prior decisions/history remain unchanged.

This is not deployment certification. Live NATS, hardware, OS-signal, power-loss,
normal Windows asyncio, initial hard-link promotion and the nine previously blocked
integration checks remain unverified. Q022, Q024, M015 and Phase 16 remain open;
G5 is not started here. See [G4-C closure](validated_workflows.md#g4-c---scoped-startup-and-failed-launch-resource-cleanup).

### Historical Implementation And Validation Reports

The following reports retain their original implementation/architecture context,
including Decision 406's former FAILED requirement. They are historical evidence,
not claims that the newly accepted Decision 407 is already implemented.

**G4 implementation update (not validated/closed):** Launched Controller Sessions
now subscribe to health/timing interpretations and invoke
`execute_launched_controller_action_decision()` without a local AcquisitionNode.
Non-mutating actions remain non-mutating. Experiment failure reuses remote
scientific finalization and canonical lifecycle ownership; Session failure attempts
each remote runtime stop and retains the failed Session binding and archival
obligations. Missing/failed confirmations remain explicit rather than successful
cleanup or preservation. Independent validation and audit remain pending. This
adds no notification, escalation, maintenance Kill, or recovery policy.

### Why this matters

Decisions 103-114 establish the runtime health evidence chain and normalized local Controller decision execution. `record_only`, `record_warning`, `record_recoverable_failure`, and `operator_required` succeed without lifecycle mutation; `experiment_fail` and `session_fail` use their accepted lifecycle owners. Remaining architecture concerns any future behavior beyond these local semantics.

### Questions

* Should warning, recoverable-failure, or operator-required decisions later trigger external notification or acknowledgement behavior?
* What explicit future decision would authorize escalation beyond their current no-mutation semantics?
* How does Controller execute repeated or conflicting decisions?

Decision 406 resolves the G4 Normal Stop/fatal-health precedence question:
Normal Stop retains cleanup ownership, but an applicable authoritative fatal
decision requires durable evidence and canonical failure accounting before it
may be marked processed. It cannot merely be rejected as competing cleanup.
Existing final-intake and preservation contracts remain unchanged; G4 remains OPEN.

The consolidated G4 ownership correction is implemented but awaits ICC independent
validation and a separate audit. Experiment admission cannot overlap admitted
closeout; AcquisitionNode serializes preparation and cleanup and rejects
preparation after runtime closure. Controller retains one per-participant
Stop/release progress record across Normal Stop, health cleanup and Kill, while
current scoped producer proof independently gates completed Normal Stop retries,
binding release and maintenance eligibility. Uncertain owner operations retain
their command identity; definitive failures permit a new explicit attempt.
Known historical Stop contradictions and identifiable malformed results remain
invalid across supersession, temporary-request filtering and exact replay without
invalidating an independent fresh attempt. Cleanup retries use existing adapter
and scientific-stream states to resume unfinished obligations, not repeat
completed device transitions. Preserved partial Kill archives remain immutable;
later cleanup does not imply newly confirmed preservation. This changes neither
accepted architecture nor G4's OPEN status.

Implementation verification for this consolidated correction passed 166 distinct
test methods across focused controlled-asyncio runs (19 new lifecycle-integrity
methods plus directly affected confirmation, health, binding-release and G2/G3
regressions; repeated runs are not added). This is not independent validation or
an audit. Disk-backed checks exercise existing identical handoff readback, not
initial hard-link promotion; previously Windows-permission-blocked archival tests
are not claimed as passing. Live NATS, hardware, real OS signals, power loss,
Controller restart recovery and normal Windows asynchronous scheduling remain
outside this verification.

**G4-A local ownership remediation (implemented; pending ICC validation/audit):**
Local Session initialization/start, bounded iteration and Experiment transitions
now respect the existing admitted/interrupted closeout association and runtime
transition lock. Invalid requests are rejected before resource side effects.
Local fatal-health execution shares Decision 406 context validation and canonical
failure accounting with the launched executor; exact durable local Ingestor
acceptance is required before confirming health processing. Retained decisions
can retry acceptance after failure without competing cleanup. Canonical failure
no longer invokes a second scientific finalization after runtime-owner cleanup.
No additional lifecycle state, ownership cache or cleanup service was added.
The entry-point/test matrix is in `docs/code_map.md`, with permanent regressions
in `tests/test_local_closeout_ownership.py`.

G4-A verification passed 75 distinct focused methods, including 14 new methods;
the two new synchronous methods also passed without event-loop modifications
using a workspace-permitted temporary directory. Async checks used controlled
SelectorEventLoop scheduling, not normal Windows scheduling. Two older Controller
tests failed identically against unmodified HEAD because they omit the mandatory
Experiment configuration; they were not changed or counted as passes. Two existing
archival-success tests remain blocked by Windows hard-link permission failures
and are not counted as passing. Live NATS, hardware, OS signals and physical
power-loss behavior remain unverified. G4-A awaits ICC validation and independent
audit. G4-B (legacy completion proof) and G4-C (startup/rollback correlation) remain
outstanding; G4 and Q013 remain OPEN.

**G4-A timing/failure-accounting P2 correction (implemented; pending renewed ICC
validation and independent audit):** The shared `_mark_session_failed()` now
contains failure of optional Session Time acquisition only. Canonical
`experiment_fail`, active-context clearing and existing FAILED transitions still
run with `None` and explicit timing uncertainty; evidence-recording and lifecycle
exceptions are not suppressed. The original failure reason/details and available
timing are retained. No second Node Stop or scientific finalization is introduced.
All nine reviewed callers retain the same shared accounting mechanism; Normal
Stop ownership, durable acceptance, cleanup and preservation guards are unchanged.

Regression-first execution reproduced four affected paths (local acquisition,
local fatal action, local Stop and launched Stop), with two controls passing.
Post-correction verification passed all ten new methods. The impact-based set
produced 51 distinct passes: 22 synchronous methods without event-loop changes
and 29 methods under controlled SelectorEventLoop scheduling. Counts overlap
the earlier implementation verification and must not be added to it. One existing
`test_failed_runtime_start_protects_unconfirmed_cleanup` assertion failed because
the reservation was released; the identical assertion failed with HEAD's original
failure-accounting method restored in memory (the only production change).
That baseline failure is not counted as a pass or corrected in this slice.
A bounded normal Windows async attempt stalled before test setup in socket-pair
initialization and is not a pass. The previously blocked hard-link archival
success checks were not rerun or counted. Live NATS, hardware, OS signals,
power loss and normal Windows async scheduling remain unverified. This is
implementation verification only; G4-A/G4/Q013 remain OPEN, and G4-B/G4-C are
unchanged and out of scope.

**G4-A admission-context and interrupted-resource-work correction (implemented;
pending ICC validation and independent audit):** Local Normal Stop retains the
Experiment snapshot established with its first valid Session association; remote
Normal Stop captures it when creating the validated closeout attempt. A valid
original `None` is retained across cancellation, canonical Experiment termination
and repeated retries. Existing remote owner/mode validation now precedes admission
mutation, so rejected retries cannot replace the snapshot. An admitted local Kill
cannot be mistaken for Normal Stop merely because it has a marker association.
Launched Experiment start and shared manual/fatal termination now respect the
retained closeout fence as well as the active task/lock. No new field, cache,
helper or lifecycle authority was introduced. Failure association, exact fatal
context validation, durable acceptance, cleanup/progress, preservation and
verified retirement remain separate; the earlier optional-timing correction is
unchanged. G4-B/G4-C are not modified.

All six required regression-first methods failed before production changes:
local/remote context loss, rejected-owner retry mutation, and interrupted
launched start/manual end/experiment_fail admission. After correction, all 15
new methods passed. Impact-based verification passed 64 distinct methods: 10
synchronous methods without event-loop changes and 54 methods under controlled
SelectorEventLoop scheduling, including the 15 new methods. Repeated runs and
overlap with previous verification are not additive. Coverage includes the three
cancellation windows, fatal decisions before/after cancellation and during retry,
originally empty context, mismatched identity, missing acceptance confirmation,
preservation failure/retry, permitted Kill conversion, verified retirement and
fresh context in a subsequent Session, plus selected existing G2/G3 workflows.
Successful disk-backed controls verified normal completion and failed-terminal
preservation/readback without duplicate cleanup. They reuse the existing
identical-handoff fixture, not initial hard-link promotion. Two test setup issues
were corrected: local setup uses native local Experiment termination, and the
successive-Session receipt double delivers only its current subject filter.
No production scope expansion was needed. A normal Windows async attempt stalled
before setup in socket-pair initialization and is not counted as passing.
Previously blocked hard-link checks and the previously reported baseline
launched-start assertion were not rerun or counted. No live NATS, hardware,
OS-signal, power-loss or normal Windows async scheduling validation is claimed.
This is implementation verification only; G4-A, G4 and Q013 remain OPEN pending
the separate ICC validation and independent audit stages.

**G4-A symmetric admission correction (implemented; pending ICC validation and
independent audit):** Following the consolidated ownership review and ICC scope
authorization, local-owner Normal Stop now checks the existing Experiment-operation
lock before mutating retained admission/context. This aligns its admission with
remote Normal Stop and Kill. No additional production method, helper, lock, field,
cache, public signature or architectural contract changed. Retained original
context (including None), post-cancellation fencing, remote owner/mode validation,
canonical-only fatal accounting, optional timing uncertainty and independent
cleanup/preservation confirmation remain unchanged. Rejection cannot reserve
closeout ownership while an Experiment transition is still executing.

Regression-first verification reproduced nine local-owner admission failures
across preparation, activation, time readback, manual/failure finalization, queued
fatal execution and cancellation. Remote-owner and Kill controls passed. After
the correction, seven new methods covering 31 parametrized workflows passed.
The directly affected selection passed 63 distinct methods: 53 under controlled
SelectorEventLoop scheduling and ten synchronous methods without event-loop
changes. Counts include the new methods; reruns and earlier records are not
additive. Coverage includes both ownership orderings, rejected-admission
immutability, single physical cleanup, one actual scientific finalization per
product, applicable durable fatal acceptance, preserved FAILED outcomes,
unconfirmed archival failure, retry, Kill conversion, verified retirement and
fresh subsequent Session context. The entry-point and ordering matrices are in
`code_map.md`.

Test-harness corrections distinguished idempotent finalization readback from
actual stream finalization, used launched activation before launched termination,
and supplied an explicit one-second fixture result window rather than the reused
local fixture's 0.01-second window. Fatal-before-Experiment-end tests pause Node
Stop, not the later synchronization Stop. These changes do not weaken production
contracts or alter existing tests. Existing successful-preservation controls use
the identical-handoff path, not initial hard-link promotion. Previously
Windows-hard-link-blocked archival checks and the reported baseline startup
failure were not rerun or counted. No ordinary Windows async, live NATS, hardware,
OS-signal or power-loss validation is claimed. No additional production correction
was established by this matrix. G4-A/G4/Q013 remain OPEN; G4-B and G4-C remain
deferred. Independent ICC validation and a separate audit still follow.

**G4-A Alternative B shared coordination (implemented; pending ICC validation
and independent audit):** Following ICC scope authorization, launched Normal Stop
and standalone fatal Session failure now share the existing Controller participant
cleanup traversal, command identities and scoped proof. Synchronous local Stop and
failure callers share Node-status-aware cleanup. Fatal canonical accounting is
independent of physical cleanup: an applicable consequence is retained before
cancellable Experiment-lock waiting, and current ownership is re-evaluated after
handover. If Normal Stop owns cleanup, fatal processing accounts for evidence and
FAILED without competing resource work. Standalone fatal failure retains bindings,
reservations and unconfirmed preservation; it does not invoke Normal Stop's full
archival/release procedure. Its existing bounded owner wait is retained without
changing Normal Stop's execution-task ownership.

The health receiver now requires affirmative Session/evidence-scoped durable
acceptance and canonical FAILED proof before ACK/processed status. Missing,
incomplete or cancelled accounting is not success. Identical pending duplicates
remain unprocessed; confirmed redelivery reuses accounting and cleanup. A confirmed
fatal consequence is distinct from a missing cleanup result or archival failure.
The existing health-publication barrier continues to prevent completion while
required inputs remain unprocessed.

The separate fatal participant loop and duplicate canonical transition branch
were consolidated into existing cleanup and failure-accounting mechanisms; the
Normal-Stop-only accounting helpers were generalized rather than retained as
parallel wrappers. Existing admission guards, retained original context, producer
confirmation, cancellation/progress, binding-retention and preservation checks
remain at their independent boundaries. No stored flag, lock, Session state,
service or public signature was added. Kill and Experiment-only termination were
not refactored; G4-B and G4-C remain out of scope.

Regression-first execution produced eight failing assertions/subcases in the
start/end handover and missing-proof workflows, while standalone/cancellation
controls passed. An additional local-context regression reproduced cleanup before
rejection of an unrelated fatal request; shared validation/canonical accounting
now precedes local physical cleanup as well. Available canonical timing is retained
before cleanup rather than discarded when the clock later becomes unavailable.
Final impact-based verification passed 82 distinct methods:
68 under controlled SelectorEventLoop scheduling and 14 synchronous checks without
event-loop modifications, including twelve new coordination methods. Reruns and
earlier verification are not additive. Actual owners and disk-backed products
cover fatal/Normal Stop orderings, cancellation, partial/lost/stalled cleanup,
fresh acceptance readback, positive processing/replay, preservation failure and
successful FAILED terminal readback. Existing selected tests cover ordinary
completion, verified retirement and Session replacement, Kill, G2 and G3.
The pre-canonical-start control queues fatal execution and makes Normal Stop
runnable at the actual Experiment-lock release, verifying the post-wait ownership
handover separately from immediate canonical failure during activation/termination.

A legacy local fatal-action fixture was corrected to start the named Experiment
and prepare an explicit durable Ingestor journal; evidence-only/non-mutating
controls still pass. The timing fixture now distinguishes a valid timestamp
captured before cleanup from timing unavailable during later failure accounting.
Applying the fatal timeout to Normal Stop initially changed
its task/suspension behavior and failed ownership regressions; the final shared
traversal preserves that bound only for standalone fatal execution. The default
sandbox temporary directory denied synchronous fixture setup; reruns used a
permitted workspace temporary location. Successful archival controls use the
existing-identical-handoff path, not initial hard-link promotion. Previously
Windows-hard-link-blocked success checks are not counted. No normal Windows async,
live NATS, hardware, OS-signal or power-loss validation is claimed. These are
implementation results, not independent validation or audit. G4-A/G4/Q013 remain
OPEN pending ICC review and the separate validation/audit stages.

### Latest Alternative B Independent Audit (FAIL; Before Decision 407)

The separate post-implementation audit reported one confirmed P2 and one P3.
Its observations and required corrective work are not removed or declared resolved
by the subsequent architectural simplification:

- **P2, lost context for distinct accepted fatal decisions:** Two decisions were
  accepted and durably preserved while the same Experiment was active. After the
  first established FAILED and cleared active context, the second was rejected
  repeatedly because the prior canonical event required exact decision-payload
  matching. Both local- and remote-owner compositions reproduced this, with one
  physical Stop, no second acknowledgment and retained unprocessed input.
- **P3, replacement-Session diagnostic contamination:** A delayed public launched
  fatal-action readback completed after verified FAILED preservation, original
  binding release and creation of a replacement Session. The stale failure was
  rejected but then recorded in the replacement's command history/last result.
  Remote reproduction verified the original archive, finalized products and one
  physical Stop; the local variant was blocked by Windows hard-link permissions.

The audit's acknowledgment-loss/redelivery and cancellation-before-readback
controls passed, along with five selected existing regression methods. It used
actual owners, temporary disk persistence, simulated transport and controlled
asyncio scheduling; no ordinary Windows async, live NATS, hardware, OS-signal or
power-loss validation was established. Earlier reported 82-method implementation
verification and ICC's fatal-processing/redelivery PASS remain separate historical
stages, not proof that these findings or Decision 407 implementation are complete.
G4-A, G4 and Q013 remain OPEN.

### Blocks

* Fatal/warning health behavior
* Operator notification

## Q014: What is the receiver-side Ingestor validation model?

**Resolved/superseded sub-scope:** Decisions 456-457 remove permanent intake
auditing and historical broker verification; their bounded software scope is
closed. Earlier ingest-audit questions below are historical, not authorization
to recreate an audit subsystem. Broader domain validation and schema obligations
remain open independently of those retired mechanisms.

### Why this matters

Sender-side robustness now preserves evidence before handoff, while Decisions 219-231 assign Ingestor runtime evidence intake, intake validation, ingest audit, temporary runtime retention, and persistent runtime-evidence compilation. The detailed receiver-side validation model remains separate. The Ingestor may eventually need to detect malformed envelopes or messages, missing timing, duplicated evidence presentation, or incomplete sessions.

Decisions 276-280 settle accepted RuntimeEvidenceMessage crash durability and
evidence_id duplicate/conflict handling in completed Slice 27 (M014, W034),
independently software-validated with corrected targeted re-audit PASS.
General envelope/domain validation remains open; it must not reopen that settled
runtime-message acceptance identity or imply journaled nonpersistent evidence
becomes permanently persistent.

### Questions

* What envelope validation does Ingestor perform?
* Does Ingestor reject malformed records or preserve them with audit evidence?
* What fields are mandatory for accepted envelopes?
* How does Ingestor represent rejected envelopes?
* Does Ingestor detect missing expected sources, or is that only AcquisitionNode health?
* How are receiver-side failures represented in the Session Record?
* What validation rules apply before persistent runtime evidence is included in the compiled Evidence Archive handoff?
* How are finalized local manifests, completion summaries, and local storage evidence represented across the Session Record and Evidence Archive?

### Blocks

* Ingestor hardening
* Session Record failure schema
* Reconstruction validation

---

## Q015: What orchestration remains beyond accepted Session launch?

### Why this matters

Controller v1 implements sequential orchestration for one bounded Session,
canonical Experiment evidence, and explicit runtime health mappings on
AcquisitionNode. Phase 5 completed that narrow lifecycle/health-scope architecture.
Slice 28 now accepts pre-Session distributed launch ownership; Validation, abort
commands, and broader multi-Session scheduling/supervision remain deferred.

Decisions 095–102 establish canonical Experiment lifecycle ownership, distinguish Readiness and Validation from Experiment, define expected participants as plain-data declarations, define an immutable live-source-keyed runtime health mapping, and scope AcquisitionNode Experiment health evaluation exclusively to that active mapping. Acquisition-health consequences remain tracked separately in Q013.

The architectural scientific-output declaration and selection portion of Q015
is resolved by Decisions 208-210 and 235-237. Devices declare available products
and their storage requirements; Experiment configuration selects products by
existing source device, AcquisitionNode, and product identities without
overriding storage format. Controller coordinates preparation through existing
readiness, AcquisitionNode requests streams, and LocalStorageManager creates
them before scientific acquisition. Slice 20.3 implements this path and
terminal identity enforcement; Slice 20 is complete as recorded in W029.
External configuration
representation and propagation remain under Q008.

Decision 239 settles pre-start preparation failure ownership: Controller must
confirm required preparation before canonical start, records persistent
`experiment_start_rejected` runtime evidence on rejection, and does not record
`experiment_fail` for an execution that never started. Optional failures do not
block required success, and missing required results remain unresolved. These
are accepted Slice 21 requirements now implemented, manually validated, and
independently audited; Slice 21 is complete as recorded in W030 and M009,
not an open ownership question. They do not change
required scientific-output selection or introduce
a Session rejection history. Representation/propagation work remains under
Q008; the remaining orchestration questions below remain open.

Decisions 281-301 now settle Controller-owned pre-Session launch/runtime
assembly, node-owned inventory and atomic reservation, service-only node
readiness, selected-device criticality, resolved SessionConfig, and failed-launch
rollback. Controller may exist before Session and uses existing communication
boundaries with participants already available to it. The existing Slice 28 launch
path and sequential reuse have automated broker-double tests; M015 remains open
pending independent validation and audit of the correction and is not validated
by earlier workflows.
Those ownership/ordering questions are no longer open. Unknown is absence of a
valid current report, not a new readiness enum; no product-level criticality or
device-level reservation is introduced.

Decision 302 resolves the sequential device-reuse lifecycle ambiguity: successful
shutdown and required cleanup return retained adapters to DECLARED, while failed
or unconfirmed cleanup prohibits reuse. Safely reusable declared adapters must
participate in existing pre-Session readiness, and each Session supplies its own
configuration. This is accepted architecture, not another open lifecycle question;
implementation has automated regression coverage, with independent validation
and audit pending under M015. It does not resolve
concurrent sharing or multi-Session scheduling. Decision 313 subsequently settles
normal binding release after each service's confirmed cleanup/evidence obligations;
the narrow Phase 16 Session-binding release slice, including the Controller-specific
decision archival/release contract in Decision 322, is now complete, manually
software-validated, and independently audited PASS (W035).
Evidence-bearing Ingestor/SynchronizationManager release has narrow paths for
exact persistent-message/runtime-audit archival coverage and durable synchronization
handoff respectively. This does not resolve Session-wide consumption or application
recovery. W035 also validates asynchronous overlapping release and preservation
of a subsequent Session binding; it does not fulfill M015's separate remaining
validation criteria or claim real hardware/external NATS deployment validation.

Decisions 295-301 resolve the distributed initialization handoff: pre-Session
participant commands use existing NATS conventions without fabricated Session
IDs; nodes own binding/local initialization; Session authorizes node-process
LocalStorageManager creation; all mandatory participants confirm preparation.
Controller coordinates participant-local cleanup on failed/unconfirmed launch,
but unconfirmed node cleanup prevents reservation release. These accepted
responsibilities are implemented, not open ownership questions.

Decision 238 resolves terminal Experiment identity reuse: each identity is one
execution, including without scientific outputs. Repeating a configuration
requires a new Experiment identity and independent lifecycle, streams,
manifests, and acquisition/timing evidence. Device restart within an active
Experiment remains distinct. The Slice 20.3 implementation dependency concerning
same-identity restart is therefore resolved; abort-command implementation and
the other orchestration questions below remain deferred.

### Questions

* How is Validation requested and recorded without creating an Experiment?
* What semantics distinguish a future abort command from framework failure and intentional stop?
* What future client/GUI/CLI interfaces request Controller-owned launch?
* What central scheduling, device-level sharing, or shared multi-Session Ingestor/StorageManager scheduling, if any, is accepted beyond Slice 28?
* What daemon/service supervision and coordination between multiple Controllers, if any, is needed without changing deployment-independent ownership?
* What future startup automation replaces temporary manual-shell development startup without making Controller a process supervisor?
* What future durable pre-Session launch auditing is accepted beyond operational results, without forcing failed attempts through Ingestor?

### Blocks

* Validation orchestration
* Abort semantics
* Future shared multi-Session scheduling and service supervision beyond accepted launch/initialization

---

## Q016: How is distributed Health Interpretation Evidence consumption recovered and deduplicated?

**Status:** CLOSED within native responsibility-scoped health delivery, acknowledgment, deduplication and action correlation; general Controller/Session restoration remains Q024/D391
(December 10, 2026). See [closure evidence and limitations](validated_workflows.md#december-10-2026---consolidated-bounded-closure).
Earlier open/pending wording below is retained as historical discussion, not a
current requirement to repeat completed software verification.

**Historical assessment (before this closure):**
**Accepted qualification (Decision 457):** Required service delivery interests are
durable and responsibility-scoped; temporary disconnection is not consumer
retirement. Native delivery with safe ACK boundaries replaces historical Controller
scans of acknowledged health/timing messages; no replacement permanent delivery
audit is authorized. Preserve scoped action correlation, duplicate protection and
Controller authority without restart-authorized replay of scientific execution.
These principles are settled, not new open questions. Concrete implementation and
any specific insufficiency of authoritative owner outcomes remain for separately
coordinated assessment; Q016 is not closed by documentation synchronization.

### Why this matters

Decisions 115-149 settle the communication boundary, and the implemented Controller consumer now independently receives Session-scoped `HealthInterpretationEvidence` through JetStream. Operational recovery and duplicate-presentation behavior remain unresolved.

Decisions 276-280 settle only Ingestor acceptance/reconstruction deduplication.
They do not decide Controller restart or repeated-action execution, so Q016 remains open.

### Questions

* How are consumer acknowledgement, restart, and duplicate presentation handled without repeating Controller actions?
* How are missing or delayed evidence-consumption outcomes surfaced operationally?

### Blocks

* Distributed health consequence handling
* Multi-node Controller integration

---

## Q018: Synchronization observation, drift estimation, and mapping refinement model

**Status:** CLOSED within current synchronization observation, drift, uncertainty, refinement and offline software/model scope; physical qualification remains Q022
(December 10, 2026). See [closure evidence and limitations](validated_workflows.md#december-10-2026---consolidated-bounded-closure).
Earlier open/pending wording below is retained as historical discussion, not a
current requirement to repeat completed software verification.

**Historical assessment (before this closure):**
Decision 464 qualifies Session-wide periodic assessment with activity-scoped
measurement and idle-expiry/readiness separation. Bounded implementation and
principal ICC validation are present; separate audit remains pending. Existing software closure
evidence and broader Q018 deployment obligations are unchanged.
The accepted simplified demand contract supersedes the earlier elaborate
completion-notification proposal. The accepted final-in-flight clarification
resolves the earlier scope blocker: conservative local-deadline crossing suffices
for periodic measurement retirement, independently of acquisition completion and
downstream obligations. Decision 395 separately requires operation-initiation
deadline enforcement and preservation of valid late observations with truthful
timestamps. Decision 395 operation-level implementation and verification remain
pending; Decision 464 awaits separate audit after the recorded ICC validation;
no grace periods, activity polling or completion acknowledgments are authorized.

**Status:** OPEN - Decisions 379-381 resolve the minimum distributed scientific
synchronization gate for Q022 Slice 2. Decision 379's Q006/Q018 clarification
accepts adaptive-estimation behavior and independent quality assessment, now CLOSED
within bounded software scope after independent ICC validation and final Codex
audit PASS of `321009d64043cf9e14d7400341197f22c970fb57`. The accepted remaining
uncertainty-reconstruction and offline software is now CLOSED within validated
software scope at `e192ebf454b40276381365f6c3e37218eadbd321`; deployment validation
remains outstanding. See the
[offline software closure](validated_workflows.md#q006-q018---offline-timing-software-closure);
hardware-assisted synchronization is explicitly DEFERRED.

Phase 11's historical mapping-ownership scope is now supplemented by measured
cross-clock exchanges, the accepted local affine formula, and synchronization
readiness at Session acquisition and before each Experiment. Configurable
periodic quality assessment is distinct from complete resynchronization.
SynchronizationManager alone determines validity, refinement and replacement.
Initial mappings may use an explicit, conservatively bounded clock-rate assumption
without prior drift estimation. Temporary degradation retains timing/provenance
and degraded status; existing policy and Controller authority govern consequences.

### Completed bounded adaptive runtime software

Decision 379's accepted clarification and Q006 distinguish robust adaptive
estimation from independent current-quality assessment. Historical confidence
must resist isolated anomalies without preventing adaptation to sustained drift
changes or hiding degraded quality. Limited history requires greater
responsiveness; uncertainty remains justified by bounded measurements.

Whether to refine a mapping and whether current quality is acceptable are distinct
questions. Relevant rejected/downweighted observations must still inform quality
assessment; retaining a mapping must not conceal deterioration. Existing
TimingQualityPolicy, configuration and Controller authority remain unchanged.

The implementation extends the existing bounded cross-clock assessment, mapping
lifecycle and timing-evidence path rather than adding a separate estimator owner.
It retains rejected/partial measurements, suppresses replay-driven confidence
growth and keeps assessment-only mappings unchanged. Developer tests cover known
drift, changes, anomalies, asymmetric delay, uncertainty, retirement and isolated
local NATS cancellation/publication retries with disk-backed intake. The bounded
software scope is now complete and independently validated: developer verification
24/24 PASS, independent ICC IPython validation 14/14 PASS and separate Codex audit
PASS with no confirmed P0-P3 findings. Both P2 findings below are resolved. See the
[authoritative closure, evidence and limitations](validated_workflows.md#q006-q018---adaptive-synchronization-software).
W056's historical results are unchanged. No physical timing accuracy, cross-machine
deployment or physical crash validation is claimed. Numerical methods remain
implementation choices; see Decision 379 and `code_map.md` for contracts/interfaces.

### Historical implementation and correction reports

The following earlier reports preserve the failed audits and their correction
sequence. Their then-pending validation statements do not override the completed
bounded-software closure above; evidence counts overlap and are not additive.

Developer verification: 25 focused methods passed (14 adaptive/publication,
four measurement-bound, five immutable-mapping and two isolated real-NATS
workflows). Earlier selected historical fixtures failed at existing Controller
authority/Experiment-configuration prerequisites; representative failures were
reproduced with unchanged HEAD synchronization sources and were not repaired in
this scope. These results are not independent validation or audit evidence.

**Audit P2 and bounded correction:** ICC's independent validation reported 21/21
PASS for the initial implementation. The separate audit of `597de41` returned FAIL:
a rejected future-timestamp anomaly advanced trusted measurement ordering and
blocked subsequent genuine assessments. The correction advances the existing
ordering cursors only on accepted refinement, retains rejected evidence, and
requires ordered, non-overlapping pending observations to support a changed fit.
AcquisitionNode's corresponding ordering check derives trusted observations from
its existing quality history while preserving assessment-sequence and identity
checks. No new authority, configuration, tracking subsystem or lifecycle is added.

Correction developer verification: 24 focused methods passed, including three
isolated real-NATS workflows with disk-backed evidence and successful Controller
Experiment admission after anomaly recovery. A further assertion expansion of
the pending-change test passed for intervening partial failure and replay. The
regression-first owner and NATS checks reproduced the defect; an owner-only fix
also reproduced the node-side obstruction. One subsequent test attempt timed out
during startup before reaching this boundary; rerun and the final selection
passed. At that handoff, independent ICC correction validation and separate Codex
re-audit remained pending. Q006/Q018 stayed OPEN without a closure or deployment claim.

**Pending-boundary P2 correction:** Subsequent ICC validation passed 15/15
SynchronizationManager and 7/7 AcquisitionNode checks. The independent re-audit
of `c6b2529` nevertheless returned FAIL: midpoint ordering allowed overlapping
node-local candidate windows to confirm a changed fit. The bounded correction
retains the final node-local send time in the existing pending tuple and requires
the next candidate to start at or after both previous clock endpoints before
combination. Rejected candidates still cannot advance trusted admission cursors.
No public API, configuration, AcquisitionNode or NATS consumer changes are needed.
Developer correction verification passed 24 focused methods: 18 adaptive/timing
publication, four measurement-bound and two isolated real-NATS workflows. The
new regression reproduced the audited false confirmation before correction and
now covers ten boundary/interruption combinations, including recovery and replay.
At that implementation handoff, independent validation and re-audit remained
pending. Their subsequent completion is recorded in the closure linked above;
Q006/Q018 remain OPEN for broader work, not for either corrected P2.

### Completed offline software and deferred scope

- reconstructable per-observation uncertainty using original timestamps, mapping
  history and retained synchronization evidence, without mandatory per-frame
  uncertainty fields
- offline timing refinement producing separate, versioned reconstructed timestamps
  and uncertainty, with exact links to original observations, runtime mappings and
  supporting evidence
- reconstruction-quality reporting and preservation of all original scientific
  records and immutable runtime timing

Decision 379 records these accepted requirements; Q006 tracks the same software
now independently validated and audited PASS. The ICC-authorized implementation reads
preserved evidence and supported scientific files, reconstructs acquisition-time
uncertainty and bounded offline timing, and publishes separate immutable versions
through StorageManager. See `code_map.md` for interfaces and developer test results.
Existing representations are reused where sufficient. This scope
does not require a new observation schema, service or evidence pipeline.
Hardware-assisted synchronization (PTP, external clocks, hardware triggers or
other hardware synchronization implementation) is DEFERRED, not authorized work.

Cadence and quality thresholds are configurable, not newly chosen constants;
their accepted configurability is no longer an unresolved architectural question.

The completed implementation preserves the accepted Phase 11 principles:

- SynchronizationManager remains the owner of Session Time.
- SynchronizationManager owns synchronization evidence creation and mapping lifecycle.
- AcquisitionNode reports local timing information and applies accepted mappings.
- Runtime Timing remains immutable.
- Any reconstructed or refined timing remains distinguishable from Runtime Timing.

Decisions 154-175 and 380 already govern preserved evidence and immutable
mapping/activation history. Decision 379 reaffirms explicit prospective boundaries,
traceable discontinuities and no slewing or runtime timestamp rewriting. Complete
evidence remains available for offline refinement, which cannot replace real-time
closed-loop estimation. Offline requirements are accepted, but implementation
authorization and independent validation/audit remain separate workflow stages.
The separate independent validation/audit and bounded software closure are recorded
in the workflow reference above. Q018 remains OPEN for deployment validation;
deferred hardware work is not implicitly authorized by software completion.

This question does not block the accepted minimum Q022 Slice 2 synchronization
implementation. It does not authorize deferring valid cross-clock measurement,
assuming shared clocks, or substituting transport time for scientific time.


Q019: How is Session-wide evidence consumption coordinated before processing finalization?
**Status:** CLOSED - W041-W049 implementation and independent validation/audits,
overall independent manual integration validation 2/2 PASS, and final independent
integration audit PASS with no confirmed P0-P3 production defects (W050).
The successful sequential Normal Stop probe is retained as a permanent regression;
new developer integration tests 3/3 PASS. The detailed contracts and historical
slice evidence below are preserved; Q022, Q024, Phase 16, and M015 remain OPEN.
High-level contracts accepted in Decisions 356-360 and low-level
contracts resolved/accepted in Decisions 361-365. Decision 361's receiving foundation
and routing prerequisite are complete with automated testing, independent manual
IPython validation, and final independent re-audit PASS after correction (W041).
Eligible-Session selection and overall software integration validation are complete
in W049/W050. Decision 362's bounded Stage A slice is complete
with automated testing, independent manual validation, and independent audit PASS
(W043); bounded Stage B collection/Decision 363 persistence is complete with
independent manual validation and final targeted independent re-audit PASS after
correction (W045); W046 explicit closure is complete with independent manual
validation and targeted re-audit PASS after correction. Decision 365's bounded
Normal Stop integration is complete with independent validation and targeted
re-audit PASS after correction (W047); W048 Kill is complete with independent validation and final re-audit PASS after corrections.
Decision 364's bounded
durable handoff is complete with automated testing, independent manual validation,
and independent audit PASS (W044).
Q019 is complete within its supported software integration scope (W050).

Decision 366 resolves the producer-confirmation scope ambiguity architecturally:
every AcquisitionNode actually participating in Session acquisition completes
applicable evidence generation and durable publication before its existing
successful completion response, regardless of selected-device optionality. Unused
optional devices add no obligation. Controller and SynchronizationManager finish
their applicable closing-Session evidence publication before the single marker;
Ingestor-owned locally journaled evidence needs no JetStream round trip and remains
part of compilation/persistence. The supported publication prerequisite is complete
with developer automated coverage, independent manual validation, and targeted
independent re-audit PASS after correction (W042);
Bounded Kill integration is complete in W048; eligible-Session selection is complete in W049 without a new registry. Bounded Normal Stop is complete in W047.

Accepted architecture

- Required acquisition-stage producers finish evidence production and confirm
  durable publication. Controller then publishes one Session-scoped acquisition-
  evidence-completion marker using existing JetStream evidence. Ingestor must
  independently prove earlier required durable acceptance using verified contiguous
  JetStream acknowledgment progress across the full relevant publication interval.
  Session-specific receiving position must survive restarts; gaps, missing history,
  unknown position, or missing confirmations prevent completeness confirmation.
  Receipt of the marker or isolated ACKs are insufficient (Decision 361).
- Stage A preserves Ingestor-compiled persistent acquisition evidence, intake
  audit, compilation summary, and the final Session Record. Confirmed preservation
  satisfies acquisition-side completion and applicable binding-release obligations;
  successful Session completion need not wait for global scientific collection.
- Stage B follows operator-requested collection. StorageManager directly appends
  its own persistent RuntimeEvidenceMessages to the same Session runtime evidence
  file, distinguishes direct persistence from Ingestor acceptance in the summary,
  and confirms durability. Permanent closure requires a separate explicit operator
  request, all applicable collection outcomes durably recorded, no unresolved
  evidence writes, and StorageManager verification of archive consistency and
  durable preservation. It is not automatic after collection and does not require
  every scientific artifact to have been retrieved or verified. A permanently closed
  archive is immutable, including after restart. No fabricated Ingestor
  audit, acquisition-evidence rewrite, final Session Record change, or retroactive
  acquisition outcome change is permitted. The existing compilation summary records
  Stage A completion versus permanent Stage B closure; status alone proves neither
  consistent nor durable preservation (Decision 362).
- StorageManager temporarily durably retains actual collection outcomes and their
  unique evidence IDs before direct archival. Verified archival permits safe
  temporary retirement; duplicate IDs cannot duplicate archive records. Authorized
  evidence-write recovery may use a durable outcome without repeating file transfer.
  Interrupted writes or outcomes lacking temporary durability remain unconfirmed
  (Decision 363); no specific temporary filename/schema is accepted.
- Ingestor compiles the existing ArtifactManifest handoff at acquisition closeout;
  StorageManager durably preserves it for later operator-selected collection of
  one or multiple stopped Sessions without restoring original Session bindings.
  Decision 364 specifies a small Session-associated JSON file in the existing
  Session directory, separate from artifacts and the Evidence Archive. Verify its
  durability, validate saved information, use deployment-local endpoints and
  existing persistent Session information for selection, and report missing or
  inconsistent information rather than inventing it. No exact filename/API is set.
- Separately authorized Kill Session preserves accessible evidence, available
  files, a partial Session Record, unresolved conditions, and resource safety where
  possible. It does not automatically collect artifacts or permanently close the
  partial archive. Killed Sessions remain eligible for later collection; confirmed
  Stage B closure makes the archive immutable. Decision 365 requires complete
  producer/acceptance/Stage A confirmation for Normal Stop, but permits explicitly
  identified partial preservation for Kill when completeness cannot be established.
  Partial preservation does not prove acquisition success, retrieval, cleanup, or
  safe hardware release. Existing device/resource safety remains required; unknown
  is neither confirmed success nor confirmed failure. No killed state is added.
  The W048 clarification in Decisions 113, 362, and 365 specifies `experiment_abort`
  for the active Experiment, separates unconfirmed cleanup from that termination,
  and permits later collection from available verified artifact information while
  explicitly retaining partial preservation and missing/uncertain information.
  Normal Stop completeness requirements are unchanged. W048 now has a bounded
  completed implementation with independent validation and final re-audit PASS after corrections (W048). This is not a new unresolved Experiment
  event-mapping question.
  Decisions 034/365 also permit Session transition to `aborted` when participant
  cleanup remains unconfirmed. `cleanup_occurred=True` records local Session
  cleanup, not confirmed cleanup of all participants. Participant cleanup, hardware
  safety, and resource-release obligations remain separately represented, with
  existing safety and authorized recovery protections mandatory. The Session
  lifecycle clarification is resolved; W048 independent validation and final re-audit PASS are complete, without changing Normal Stop guarantees or closing Q019.
  Decision 364 now permits StorageManager to refresh a partial handoff from
  additional verified manifests obtained through authorized recovery, following
  existing Ingestor compilation rules and confirmed durability while preserving
  existing evidence. Only pre-Stage-B refresh is permitted: the first collection
  attempt, even if failed or incomplete, makes the handoff immutable. Historical
  evidence, collection outcomes, and permanent archive closure cannot be rewritten.
  This resolves the partial-handoff evolution question; W048 implementation and validation are complete; Normal Stop guarantees and broader open work remain unchanged.

Decisions 356-360 qualify historical Decisions 223-225, 228-229, 240, 243, and
274-275. They reuse existing owners, evidence infrastructure, and Decisions
276-280's journal-backed guarantees, not terminal markers per producer, count
registries, arbitrary sleeps, polling, a new transport, or a new manifest registry.

Why this matters

Phase 12 established LocalStorageManager ownership of local scientific persistence.
Decisions 219-231 establish Ingestor compilation and StorageManager writing of the
Evidence Archive and final Session Record. Q019's accepted contracts now specify
acquisition completeness, two-stage archival, and durable later collection handoff
without transferring ownership of local scientific records. W041-W043 validate
the bounded receiving, publication, and Stage A archival slices; remaining
implementation and technical guarantees still require verification.

Historical implementation and validation

Decisions 271-275 historically settled the narrow global collection evidence model: StorageManager
produces one compiled persistent record per completed pass through the existing
durable evidence boundary. Scientific acquisition end is not Session processing
finalization, and the Evidence Archive must not be treated as finally complete
before legitimate post-session evidence has an opportunity to be produced.
That historical model is implemented through explicit awaited publication before
finalization; it does not resolve the broader
Session-wide consumption guarantee below.

Decision 322 settles Controller-specific persistence and binding-release
obligations: every ControllerActionDecision is persistent, and Controller must
confirm durable archival of all its decisions for that Session before releasing
the binding. Publication alone is insufficient. The narrow Phase 16 Slice 1
follow-up implements packaging, attached-Ingestor submission, and confirmation of
exact Controller decision messages against current confirmed archival held stable
through release commitment. This narrow implementation is manually software-validated
and independently audited PASS (W035), not an open persistence-selection question.
This does not establish that all participants' published evidence has been consumed,
change global finalization semantics, or resolve the Session-wide questions below.

Decisions 240-244 settle the Slice 22 handoff: Ingestor groups Session-scoped
manifest evidence by artifact_manifest_id, selects the complete finalized
manifest or initial manifest with missing finalization reported, and makes the
handoff available to Controller. Controller coordinates delivery to StorageManager.
Compilation is implemented, manually validated, and independently audited with
verdict PASS; Slice 22 is complete (W031, M010). Diagnostic association remains
outside Slice 22, as do its historical restart-recovery and Artifact Plane
retrieval exclusions. Decisions 276-280 now accept known-Session Ingestor journal
recovery in completed Slice 27 (M014, W034), independently software-validated
with corrected re-audit PASS, using the unchanged handoff compiler.

Known-Session reconstruction of the normal Ingestor evidence/handoff view is
settled by Decisions 276-280 and completed under M014 after independent manual
software validation and corrected targeted re-audit PASS (W034). Recovery-journal
cleanup and application-level Session discovery/resumption remain deferred in Q024.
W033's manual Scenario 4 deliberately accepted publication without delivery:
Ingestor retained zero collection records and finalization produced an archive
without that undelivered evidence. This demonstrates the open consumption gap,
not a Slice 25 implementation failure. The corrected active-operation guard
prevents overtaking publication, but does not resolve post-publication consumption.
W033/M013, W035, W039, and W040 remain historically complete for their validated
scopes; none establishes the new complete Decisions 356-365 closeout contracts.
W041 separately validates Decision 361's receiving foundation and routing prerequisite
after both audit corrections, not a full acquisition-closeout guarantee.

Remaining implementation and technical-verification work

- **Producer/receipt integration:** Integrate W042's validated producer-confirmation
  and marker prerequisite with W041 receipt proof into complete acquisition
  closeout. The supported implementation publishes node
  evidence before existing successful completion responses, confirms synchronization
  publication, and explicitly publishes Controller-owned evidence before one stable
  marker. It refuses unfinished Controller health processing without replay or polling.
  No complete Normal Stop/archival integration is claimed. Receipt alone does not prove these
  obligations, successful Normal Stop, Session completion, or archive preservation.
  The current proof requires intact global stream history from sequence 1 and has
  linear broker-history read cost; losing unrelated older history can block proof.
  Missing history or gaps cannot be waived.
- **Stage information and interrupted writes:** W043 completes independent validation
  and audit of the bounded Stage A slice: W041 receipt of the W042 marker, current complete
  persistent evidence/all runtime audit plus final Session Record, exact readback,
  and an open archive. The Session remains stopping and bound; no durable handoff
  is substituted. W045 separately completes bounded Stage B collection/direct-storage
  origins, temporary outcome durability, duplicate protection, and authorized
  evidence-write recovery. W046 separately validates explicit permanent closure;
  full integration remains pending.
- **Stage B trusted baseline (accepted LLC clarification for W045):** The prior
  preservation-baseline blocker is resolved architecturally. For a known Session,
  StorageManager may validate persisted runtime evidence, intake audit, compilation
  summary, final Session Record, and applicable durable handoff independently of
  cached state or original Controller/Ingestor bindings. Existing identities,
  counts, provenance, completion information, and persistence guarantees establish
  internal consistency and Session association; a Stage A flag alone is insufficient.
  No preservation registry, database, additional snapshot record, or new evidence
  infrastructure is required. Acquisition evidence must not be rebuilt from a new
  Ingestor compilation to establish the baseline. Stage B preserves acquisition
  evidence, intake audit, and final Session Record, recognizes confirmed direct
  evidence without duplication, and respects confirmed permanent closure.
  Restarted evidence-write recovery retains durable temporary outcomes/IDs and
  existing authorization constraints, without automatic artifact refetch or repair.
  Missing/conflicting/incomplete/untrustworthy evidence remains unconfirmed.
  Scientific-artifact preservation is primary; operational-evidence uncertainty
  does not automatically mean scientific-data loss or corruption, and mandatory
  evidence guarantees still apply. Bounded W045 collection/direct persistence is
  complete with existing authorized evidence-only recovery, independent manual
  validation, and final targeted independent re-audit PASS after correction.
  W045 records 32 initial developer tests passed, 9/9 initial independent manual
  checks passed, initial audit FAIL with two P2 defects, 14 correction tests passed,
  3/3 independent correction checks passed, and final re-audit PASS with no remaining
  confirmed P0-P3 defects. Corrected guards reject missing/inconsistent provenance,
  cross-Session acquisition envelopes, and incomplete intake audit before unsafe
  replacement or baseline confirmation. Eligible-Session selection and overall
  software integration validation are complete; Q019 is CLOSED in W050.
- **Durable handoff and selection:** The bounded Decision 364 handoff slice is
  complete with automated testing, independent manual validation, and independent audit PASS (W044):
  explicit protected post-Stage-A compilation, separate durable JSON, known-Session
  readback after restart, and applicable binding-release protection. Missing
  finalization stays explicit; corrupt/conflicting contents are not implicitly
  repaired. Eligible-Session selection is complete with independent validation and
  final independent audit PASS after correction (W049); overall Q019 software integration validation is complete in W050.
  No new registry or restoration mechanism is introduced.
- **Eligible-Session selection complete, independently validated/audited (W049):** Decision 364's
  accepted clarification requires durably confirmed `completed`, `failed`, or
  `aborted` for ordinary operator-selected collection. Persisted `stopping` is
  ineligible until termination status is resolved through existing recovery.
  Incomplete, missing, or corrupted scientific files and unconfirmed participant
  cleanup do not disqualify an otherwise eligible Session; eligibility does not
  authorize hardware or resource release. Existing persisted information is reused.
  StorageManager enumerates saved Sessions from existing persistent Session
  directories and records without a registry; Controller coordinates operator
  selection of one or multiple Sessions. Each candidate is independently validated
  using existing persisted information. A durably confirmed terminal Session remains
  eligible despite incomplete or corrupted saved collection information. Collection
  availability is separate: StorageManager must verify the persisted information
  required for safe retrieval and evidence persistence. Scientific-file defects
  alone do not block attempts; missing, inconsistent, corrupted, or interrupted
  preservation information blocks collection until existing authorized recovery
  resolves it. Permanently closed archives cannot accept further collection.
  Eligibility, availability, and blockage reasons are reported separately.
  Operators may select only confirmed eligible and available Sessions. Unavailable
  Sessions remain listed, cannot be selected, and report an unavailability reason.
  Controller processes selected Sessions independently; one collection failure
  does not prevent the others. Results include each Session's collection outcome
  and an overall summary of complete success, partial success, or failure. No
  all-or-nothing transaction, special ordering, or automatic retries are required.
  The additional multi-Session selection semantics are resolved, preserving
  per-Session collection, recovery, and closure protections. Q019 is CLOSED after
  overall integration validation (W050). W049 completes StorageManager enumeration,
  independent lifecycle/availability readback, and Controller single/multi-Session
  collection using existing mechanisms. Initial developer tests 14/14 and manual
  validation 6/6 PASS preceded audit FAIL with P2 eligibility bypass and P3 nested
  fixture cleanup failure. Corrections passed 24/24 developer tests and 6/6
  independent checks; final audit PASS found both resolved and no new P0-P3 findings.
  Q019 is CLOSED following W050; W041-W048 and all other
  open statuses are unchanged. The full history and limitations are recorded in W049.
- **Closeout integration:** Decision 365's bounded Normal Stop confirmations are
  complete with independent validation and targeted re-audit PASS after correction
  (W047). Explicit partial Kill preservation is complete with independent validation and final re-audit PASS after corrections (W048),
  retaining safety, uncertainty, and binding-release obligations.
- **Permanent archive closure:** The accepted Decision 362 clarification resolves
  the separate-request and closure-eligibility contract above. W046 explicit closure
  is complete with initial developer tests 27/27 and manual validation 8/8 PASS;
  initial audit FAIL with one P2 path-alias defect; correction tests 6/6 and
  independent correction validation 2/2 PASS; targeted independent re-audit PASS
  with no remaining confirmed P0-P3 findings. Complete target/root normalization
  prevents final-record immutability bypass after restart and preserves valid
  pre-closure writes. These are prior results, not new validation during closure;
  W045's completed collection/evidence persistence never automatically closes the
  archive or changes Session lifecycle. W046 does not close Q019.

These are accepted low-level contracts with bounded W041-W049 implementation and
validation complete, not four unresolved architectural choices. Overall integration
validation remains pending. Any inability to satisfy them returns
for architectural review; this task chooses no speculative broker configuration.

Closure
All supported Q019 implementation and overall software integration requirements
are complete in W041-W050. No Q019 implementation blocker remains. Broader
deployment validation and Q022/Q024/Phase 16/M015 work are not closed here.

Q019 is CLOSED following overall software integration validation (W050). Decisions 356-365 and clarification 366 settle the high-level
and low-level contracts above. W041-W046 complete only the receiving,
publication, bounded Stage A archival, durable handoff, and bounded Stage B
collection/evidence-persistence and explicit permanent closure slices. W047-W049
complete bounded Normal Stop, Kill, and selection; overall integration validation
remains pending.
The bounded W047 Normal Stop path is complete with independent manual validation
and targeted re-audit PASS after correction. Initial developer tests 19/19 and
manual checks 6/6 PASS preceded an initial audit FAIL with two P2 findings:
pre-marker cancellation permitting legacy completion, and late intake omitted
from the final record. Corrections passed 12/12 developer tests and 3/3 independent
checks; final targeted re-audit PASS found no remaining confirmed P0-P3 findings.
It composes W041-W044 prerequisites before
normal completion without automatically invoking Stage B or permanent closure.
Eligible-Session selection is complete in W049; overall integration validation
remains open. W047-W049 close their bounded workflows, not Q019.
The original
Slice 25 exclusions remain historical; they do not prohibit the newly accepted
verified acknowledgment proof.
Do not implement that proof through assumptions, polling, sleeps, count registries,
or another transport. Q024, Q022, Phase 16, and M015 retain their open statuses;
Consolidated Q019 completion is recorded in W050 without closing broader milestones.


Q020: What is the global finalized scientific-data collection model?

**Status:** CLOSED within v1 finalized-product handoff, direct retrieval, light verification and collection-evidence ownership; Analysis persistence remains Q027 and integrated Storage GUI remains Q034
(December 10, 2026). See [closure evidence and limitations](validated_workflows.md#december-10-2026---consolidated-bounded-closure).
Earlier open/pending wording below is retained as historical discussion, not a
current requirement to repeat completed software verification.

**Historical assessment (before this closure):**
Why this matters

After local scientific records are finalized, the framework must define how finalized artifacts become globally managed copies while preserving the ownership boundaries established for LocalStorageManager.

Questions
Controller initiation and StorageManager retrieval ownership are settled by
Decision 240; Slice 22 implements information handoff only, not byte collection.
Decisions 248-260 define the single-file global copy, manifest-identity destination,
successful transfer/closure/promotion, and unchanged local ownership. Implementation
has software validation/audit coverage in W032/W058 and Q034 Slice 2; the December 8
physical Jetson-to-Ubuntu collection and matching SHA-256 complete M011's bounded
success-path prerequisite. These ownership and v1 success questions are no longer
open; extended formats, deeper verification and broader policies below remain.
Decisions 261-270 settle StorageManager light-verification ownership and the first
contract for the current LocalStorageManager HDF5 layout. This architecture is
implemented and software-validated (M012 complete, W032); it does not redefine
Slice 23 retrieval success, require nonempty scientific records, or redesign
manifests. Decision 303 resolves the former Q017: later global processing failure
does not retroactively change a completed Session's lifecycle. Source reachability
remains distinct under Q023, and evidence-consumption coordination remains Q019.
What future format/layout contracts should cover JSONL, additional HDF5 layouts, binary electrophysiology, and other scientific products?
What future checksum or deeper verification policy, if any, extends the bounded Slice 24 contract?
How should a future broader ScientificProduct structural contract describe arbitrary products and instantiated expectations, relate device/component capabilities to Experiment selections, and relate persisted layouts to verification contracts without assuming a universal HDF5 schema?
Decisions 431 and 434 accept explicit deletion of original AcquisitionNode
scientific artifacts selected by Experiment or entire Session,
with LocalStorageManager execution and separate conditional post-collection versus
manual paths. StorageManager still cannot delete transfer sources. Exact identity,
authorization, local safety and durable-outcome architecture is settled in Decisions
432-434, with Q034 Slices 1/2 software CLOSED; remaining GUI/integration verification
stays in Q034. This does
not authorize deletion of global copies or permanent archives, or automatic cleanup.
What further retention or deletion policies separate local and global copies?
What future cleanup policy applies to local and global copies?
Blocks
Global scientific storage
Reconstruction
Export


Q021: What is the runtime artifact-transfer orchestration model?
Why this matters

The framework intentionally separates runtime acquisition from large-artifact movement. Future versions require an orchestration model that determines when transfers occur without interfering with acquisition.

Questions
What later runtime scheduling policy complements accepted Controller-initiated post-session collection?
How is AcquisitionNode availability monitored?
When may transfers begin?
How are interrupted transfers resumed or retried?
How is transfer progress represented?
Decisions 287-288 settle that acquisition reservations end after local artifact
finalization and do not cover global collection. Later retrieval needs no
original reservation, even after the node participates in another Session.
Monitoring and global collection scheduling remain future work, not authority
to retain/reacquire acquisition reservations or delete source artifacts.
Decisions 271-274 settle post-session collection-pass evidence: one StorageManager-owned
compiled persistent global_artifact_collection_evidence record containing actual
per-artifact collection and verification outcomes through the existing evidence
path. This is completed Slice 25 behavior (M013, W033), not an open
ownership/granularity question. Session-wide archive-finalization coordination
remains Q019.
What additional operational progress evidence, if any, is required during future
scheduled or resumable transfer beyond the accepted completed-pass evidence?
Decision 431 accepts Storage presentation of existing whole-Session collection,
explicit Store, independent multi-Session outcomes and searchable history; Q034
tracks the missing query/progress and separate deletion contracts. This adds no
scheduling policy, resumable transfer engine, individual-recording collection or
automatic source cleanup. Stage B routing/closure remains under Decisions 358/362.
Blocks
Online deployment
Large-artifact movement
Distributed operation

---

## Q022: What is the deployment-local configuration and initialization model?

Decision 466 records the accepted unconfirmed-activation clarification exposed by
Decision 464 independent validation. The bounded developer correction retains
authorization before dispatch, shares proof/cleanup terminal classification and
accepts valid delayed evidence without changing established outcomes. Developer
implementation and regression checks do not independently validate it. Decision 464 remains
unclosed; synchronization-demand behavior and the separate preservation-response
failure are not reclassified as the cause of this Controller limitation.
Decision 466's accepted final clarification resolves cleanup-only termination and
post-terminal evidence handling. The Controller correction passed ICC corrected
232/232 checks and awaits separate audit; Decision 464 is not closed.

Decision 464's accepted activity-scoped synchronization correction has implementation
and principal independent software validation covering idle-to-Experiment admission,
participant scope, autonomous completion and closeout; audit remains pending.
The after-idle estimator rejection is separately documented. It changes no
synchronization defaults or installer configuration. Q022 remains OPEN; G2 and
Phase 16 remain CLOSED within their existing validated scopes.
The minimal-demand clarification retains initial/fresh admission and pending
publication, forbids activity polling and permits bounded exceptional extra
measurements. The accepted final-in-flight clarification resolves the former
completion-latency blocker: retirement uses conservative deadline crossing, not
completion of acquisition, storage or preservation. Decision 395 operation-level
enforcement remains separate and is not implemented by this correction;
Decision 465's separately coordinated GUI work is unchanged.

**Accepted mounted-storage clarification (2026-11-28):**
[Decision 459](architecture_decisions.md#decision-459-explicit-acquisitionnode-mounted-storage-uses-standard-startup-mounting)
permits optional explicitly configured AcquisitionNode filesystem mounting through
standard OS installation authorization and startup mechanisms. It requires exact
filesystem verification before scientific/failure-evidence directory access,
Not Ready on absence/wrong identity, and manual readiness restoration without
restart. Decision 459 is CLOSED within validated software scope at
`6dba3af1e79857cbd2cb0bbdad1276742702e183` after independent validation and re-audit
PASS; see the [scope, correction history and limitations](validated_workflows.md#decision-459-software-scope).
Actual Linux/Jetson inspection, mounting and ordinary-user authorization, distributed
deployment and complete Controller-routed deletion regression coverage remain
outstanding. This does not close Q022, Q034 or broader storage/deployment work.
Configuration placement/standard OS integration are
implementation choices. Decision 453 graphical installer remains deferred; Q022
remains OPEN and no Q035 reset behavior is authorized.

**November 24, 2026 accepted retention amendment:**
[Decision 456](architecture_decisions.md#decision-456-communication-retention-scientific-preservation-and-operational-recovery-have-distinct-lifetimes)
separates reliable communication, scientific preservation and temporary recovery.
NATS retains messages only for outstanding required delivery/ACK obligations, not
historical archival. Permanent Ingestor intake auditing is eliminated; relevant
acceptance, integrity and outstanding-work protections remain.
[Decision 457](architecture_decisions.md#decision-457-native-delivery-interests-and-selective-evidence-retention-bound-operational-recovery)
settles all 20 assignments (14 persistent/six nonpersistent), native InterestPolicy,
required durable service interests, non-durable GUI consumers, recipient-addressed
results, lifecycle-based retirement and transient Core reads. Historical delivery
comparisons are removed; authoritative owner records replace broker result history.
The accepted Decision 457 Section 7 clarification requires lifetime-scoped
protection, not durable historical reconstruction, for side-effect-free
pre-admission collection rejections. Old attempts remain fenced to their original
StorageManager instance; admitted/uncertain outcomes retain recovery obligations.
The completed software slice enables native InterestPolicy for new compatible streams,
with durable required interests, recipient-specific results and current owner outcomes.
Qualified checkpoints compact completed journal detail while retaining current
authority, unconfirmed producer evidence and unresolved obligations; explicit archive
integrity readback remains separate from ordinary startup. Independent software
validation and audit PASS at `6d304ba7ab3efa8f5df9d23d5e6aad623dc92318` close this
bounded slice; [evidence and limitations](validated_workflows.md#decisions-456-457-software-scope)
include the corrected P2 retention-limit finding. Existing-installation transition
is neither implemented nor authorized, and older-server compatibility and actual
distributed deployment remain unverified. Earlier validation retains its historical
scope. Q022 remains OPEN for outstanding deployment work; no deployment reset or
migration is authorized. Decision 453 remains deferred and Q035 remains unresolved.

**Status:** OPEN - Q022-A installation/deployment design is accepted and synchronized
in Decisions 367-378; the bounded Ingestor-StorageManager NATS persistence slice is
complete with independent validation and final re-audit PASS after correction
(W051). The local correlated persistence adaptation is also complete with
independent validation and audit PASS (W052). Product-based node acquisition and
operational-evidence preservation are complete with independent manual validation
and final re-audit PASS after correction (W053, bounded Slice 3A). Owner-level
replacement/closeout reconciliation is complete after independent validation and
corrective re-audit PASS (W054, bounded Slice 3B). The combined Decision 377-378
replacement is implemented and accepted in W055 after functional audit PASS and
targeted correction of its sole clean-replacement P3. The user and ICC accepted
verification without another independent re-audit for this test-only cleanup.
Remaining deployment work is pending.
Q022 as a whole is not closed. Q019 remains CLOSED in W050.

**Self-contained graphical installer (Decision 453): architecture remains accepted;
functionality implementation intentionally deferred.** Technical investigation,
implementation design review and preliminary Windows packaging feasibility
assessment are complete. GI-A/C, GI-B, GI-D, GI-E and GI-F functionality, further
packaging feasibility tests and initialization-default selection are deferred while
the scientific framework and operational GUI are completed and validated. The
existing CLI installer remains the deployment mechanism. Resume through ICC once
relevant service, configuration, storage, GUI and deployment contracts are
sufficiently stable and operationally validated; this is a development-priority
change, not architectural revision or closure. Retain the
[design and feasibility findings](installation_and_deployment.md#retained-graphical-installer-design-and-preliminary-feasibility)
so subsequent work need not repeat the completed investigation.
The seven-step Tkinter/ttk experience and retained CLI share installation operations,
with managed Python/dependencies, GUI-only/NATS-only/multiple-function selection,
one non-secret laboratory connection file and explicit incomplete-configuration
completion. Bounded local NATS provisioning/startup qualifies Decision 440, not
Controller authority or scientific service/GUI startup. Preserve Decisions 450-452
and their validation baselines, including saved synchronization settings and GUI
catalogs. Intended Windows/Linux/ARM64/Jetson support is not verified compatibility.
See [Decision 453](architecture_decisions.md#decision-453-self-contained-graphical-installation-shares-cli-operations-and-permits-bounded-local-nats-provisioning).
Q022 remains OPEN; historical installer closures and evidence are unchanged.

**Generic installer (Decision 421): implemented; Decision 446 closes only the
bounded guided-installer software scope below, not broader deployment work.**

**Session scientific artifact destinations (Decision 450): Package A framework
implementation present; independent validation/audit and Package B GUI integration
pending.** StorageManager owns
the persistent approved-destination registry, validation and durable immutable
Session binding. The installation artifact root remains the default; administrators
may add destinations after installation. Controller/NATS admission must confirm
the approved `SessionConfig.storage_location` identity before launch success.
Collection, recovery, verification, capacity and authorized original deletion must
honor that binding, including historical Sessions and disabled destinations.
Setup selection and Storage Administrator management are pending, not functionality
established by Decision 447's installer work or Decision 449's GUI catalogs.
See [Decision 450](architecture_decisions.md#decision-450-storagemanager-owns-approved-session-scientific-artifact-destinations)
for the authoritative contract and exclusions. Q022 remains OPEN.

Bounded developer correction: `Controller._artifact_destination_request()` now
retains correctly correlated StorageManager rejection reasons, distinguishing
missing or invalid confirmation. Connected Experiment-template initialization and
explicit destination Refresh feedback are also corrected; independent validation
and audit remain pending. The live destination-discovery failure cause remains
unresolved; these corrections do not establish deployment readiness.

Separate Package A acquisition corrections implement bounded exact-marker
acceptance before full Normal Stop receipt proof and SynchronizationManager-owned
periodic mapping renewal using existing candidate and activation safeguards.
Independent validation/audit remain pending. The original persistent live Stop
failure is not conclusively explained; defaults, Session immutability and
Experiment timing admission remain unchanged. See the implementation boundaries
in `code_map.md`; no deployment reset or recovery is established here.

Package B deployment corrections are developer-implemented: the original connected
Launch Session action sequences existing launch/start only after definitive
completion and matching fresh ownership/Session readback; uncertain outcomes or
reconnection do not resume that sequence. Existing inventory adds filtered,
scoped requested settings for the shared Parameters editor without changing
override resolution or saved/executed configurations. Free Mode differentiates
preparation blockers, and the header identifies connected versus demonstration
mode. Independent validation/audit remain pending; the reported Free Mode reset
remains unconfirmed. Decision 370/W069 establishes the generic adapter contract,
not a specific accepted classification for `frames_per_collect`; its existing
behavior is preserved and its new inherited-value projection was deferred to ICC.
Decision 454 now settles the classification as device-specific Administrator-only
technical configuration. Decision 455 now settles AcquisitionNode-owned durable
modification of the existing hardware file through Controller/NATS, unreserved
and outside an active Session, with separate saved/loaded readback and normal
restart application. Package C is developer-implemented and independently unverified.

Decision 451 accepts global client Administrator mode and backend-owned global
synchronization defaults. The user-approved initialization clarification resolves
the former initial-value checkpoint; Decision 451 lists all eight approved
software defaults without claiming experimentally validated tolerances. Backend
persistence, installer initialization and subsequent Session handoff are bounded
developer implementation, pending independent verification and audit.
Decision 454 resolves the formerly deferred `frames_per_collect` category:
Administrator-only technical batching configuration, distinct from experimenter
width/height/FPS overrides. Initial installation plus optional Advanced Settings,
authoritative readback and persistent per-device changes for subsequent Sessions
are accepted; active and accepted execution configurations must remain unchanged.
Package C rejects ordinary administrative overrides and implements owner-side
administrative mutation. Decision 455 resolves the previously missing update
contract: retain the startup file path, preserve unrelated fields, prevent silent
lost updates, confirm only durable publication, and reconcile saved readback after
uncertain outcomes before another write. Loaded values govern until normal node
restart; no live reload, automatic restart or GUI-owned device store. Newly
configured OpenCV cameras initialize `frames_per_collect=1`, with optional Advanced
Settings and preservation of valid retained values. The generic mechanism remains
adapter-driven. Q022 and Package A/B validation/audit remain OPEN/pending; Package C
developer implementation is present; independent validation/audit remain pending,
not closure. No live deployment or hardware application is established.

**Scientific storage and optional GUI setup (Decision 447): accepted; Slice 447-A
storage implemented with developer verification, independent validation/audit
pending; Slice 447-B GUI implemented with developer verification, independent
validation/audit pending.** Future guided installations must discover
configured roots and local storage candidates/capacity, distinguish configuration
from scientific storage, and offer a primary operator-selected destination with
owner-appropriate subordinate paths. Existing valid paths and required separate
destinations remain protected; no disk provisioning or evidence migration is allowed.
The same installer must offer the separately packaged GUI, discover its availability/
installation state, reuse appropriate connection settings, confirm client identity,
and explain explicitly approved Controller GUI-access changes, any required restart,
launch commands and browser address. GUI-free service installation remains supported;
no automatic service restart, Controller authority or scientific operation is granted.
See [Decision 447](architecture_decisions.md#decision-447-guided-installation-selects-scientific-storage-and-optionally-prepares-the-separate-gui-package)
for the complete accepted contract. These additions do not change the current Ubuntu/
Jetson deployment or reopen Decision 446's closed scope. Q022 remains OPEN.
The storage implementation uses read-only local volume metadata and explicit
primary/fallback choices, preserves existing roots and checks backing identity
before installation writes. Capacity is not future Experiment admission. Optional
GUI setup now detects and installs/reuses the separate package, validates confirmed
connection settings and publishes only explicitly approved local Controller access
changes. Remote access setup remains pending on its owner; no independent/deployment
completion is claimed.

**Discovery-first guided installation (Decision 446): CLOSED within validated
and independently audited software scope.** The existing planner follows Discover -> Present findings ->
Confirm or choose -> Validate -> Configure, considering trustworthy existing
information first. The accepted scope includes NATS candidate confirmation or
selection, understandable new-system/join-existing choices and appropriate shared
configuration import without unrelated computer-specific settings or credentials.
For a new deployment, actual authenticated account discovery when possible and
operator-confirmed conventional bucket/key proposals are accepted; fabricated
accounts, silent server selection and broker provisioning are not. Offline
installation, exact authentication, confidentiality and existing safety contracts
remain unchanged. See [Decision 446](architecture_decisions.md#decision-446-guided-installation-discovers-configuration-before-requesting-operator-choices).
Discovery is bounded to recognized local configuration, explicitly selected
deployment files and fixed local hardware/SSH file candidates. New-system account
readback uses only selected endpoints and credentials; denied/offline discovery
remains unverified and requires supplied valid settings. No broker resources are
created. Independent Ubuntu existing-laboratory installation and Windows re-audit
PASS after the preservation-window P2 correction are separately attributed in the
[closure evidence](validated_workflows.md#decision-446---guided-installer-software-scope).
The audit included four uncommitted files; live Ubuntu validation of the corrected
scenario is explicitly deferred, not passed. The earlier NATS warning remains
unexplained and authenticated connectivity for that installer run is unverified.

Q022 remains OPEN beyond Decision 446: applicable real deployment/startup,
SSH/retrieval and Controller-node installation checks remain separate; the
Decision 442/444 reliability/startup and related verification entries below are
not closed here. Undetectable catastrophic registration-history loss and the
retained retirement-delivery interface remain explicitly unresolved below.
This closure neither invents their solutions nor certifies operational readiness.

**NATS authentication compatibility (Decision 445): CLOSED within validated
authentication scope.** Optional `nats_username` and `nats_password` provide
exact explicit credentials through the SDK's existing authentication arguments.
Omitting both preserves legacy URL-only behavior. Partial/empty explicit pairs or
explicit pairs combined with embedded URL credentials are rejected before
connection; no implicit precedence, fallback or explicit-password transformation
is authorized. The same contract and credential-confidentiality requirements apply
across installer, service, GUI backend and relevant launcher/maintenance paths.
See [Decision 445](architecture_decisions.md#decision-445-explicit-nats-username-and-password-preserve-authentication-compatibility)
for the authoritative contract and the [closure evidence](validated_workflows.md#decision-445---nats-authentication-compatibility)
for independent Ubuntu manual validation, Windows audit PASS and limitations.
Complete end-to-end deployment is not certified. Decision 446's separate
[bounded closure](validated_workflows.md#decision-446---guided-installer-software-scope)
retains its deferred live-validation exception; Q022 remains OPEN.

**Current accepted clarification (Decision 440): bounded implementation complete;
independent validation and audit pending.**
Framework software installation must not require an operational NATS broker.
Compatible Python and required local prerequisites, including the nats-py import,
remain mandatory. Required deployment configuration, including NATS URLs, is
collected and validated without requiring an online broker. Attempt connectivity
verification when possible and report unavailable/unverified results as PENDING /
NOT VERIFIED, not readiness success. Such results must not prevent environment
preparation, dependency installation or valid configuration publication. Print
existing launch commands with outstanding operational prerequisites; they do not
certify service readiness. This supersedes only Decision 439's broker gate;
editable defaults, cancellation, confirmation and preservation remain applicable.
Decision 436 still gates Controller operation and NATS management stays external.
The authorized correction now reuses the installer's existing deferred-prerequisite
report and exit `2`: failed or unverified connection/cleanup is explicitly PENDING /
NOT VERIFIED, while installation and valid configuration publication proceed after
confirmation. Verified success alone produces a connectivity-success report.
Local import/schema checks, cancellation, preservation and the single paired-service
launch command remain unchanged. Developer tests use disposable files, actual
loader/import children and SDK mocks; no live broker, actual Ubuntu installation,
independent validation or audit is claimed. Software completion and operational
readiness remain distinct. Independent validation and audit are subsequent stages.
Developer verification passed 41 installer methods and six directly affected
configuration/launcher regressions (47 total). Regression-first checks reproduced
the former broker gate before correction. Broker/package operations were simulated;
these results do not establish real Ubuntu deployment or independent validation.
Q022 remains OPEN. See
[Decision 440](architecture_decisions.md#decision-440-software-installation-proceeds-without-an-operational-nats-broker).

**Previous Decision 439 implementation and developer evidence (gate superseded):**
Decision 439 records the accepted prerequisite-first correction: require nats-py
in the selected verification interpreter and confirm minimal broker connection and
cleanup before installation confirmation or changes. It resolves the bootstrap
and verification-scope questions without comprehensive permission probes or
broker/authority mutation. Editable identifier defaults and ordinary Ctrl+C
reporting are accepted. The correction is now implemented with developer tests;
independent validation/audit remain pending. The installer deterministically uses
an existing compatible checkout `.venv`, otherwise the invoking interpreter,
and blocks immediately if nats-py cannot be imported there. It does not install
verification dependencies or create another environment. Minimal SDK connection
and cleanup precede the plan/confirmation and all installation changes; account,
JetStream, full permission and authority guarantees are not inferred from that
check. Existing loader validation, post-install validation, exclusive publication,
paired-service launching and preservation remain intact. Ctrl+C reports ordinary
cancellation and whether installation changes began. Earlier implementation and
test records below remain historical; this correction does not establish real
Ubuntu/Windows installation, independent validation, audit or closure.
Developer verification passed 39 installer methods and five directly reused
configuration/launcher regressions (44 total), including real isolated import and
loader children and SDK-mocked handshake/cleanup execution. Package/Git/network
operations and Windows/Linux path variants remain simulated; no live broker,
physical Ubuntu deployment or independent validation result is claimed.
The reviewed LLC-to-ICC design adds a small shared Python installation-time
bootstrap utility, invoked from an existing checkout with compatible Python.
It prepares/updates the environment and existing-schema service configuration,
preserves valid configuration and durable scientific data, checks applicable
configuration/connectivity, reports completed/deferred/blocked work, prints the
existing launch commands and exits. Runtime loaders and the common service CLI
remain authoritative. Missing valid node hardware declarations leave AcquisitionNode
setup incomplete; NATS stays external and is not installed or managed. No new
Controller, operator interface, runtime lifecycle, scientific hardware installer,
OS/Python provisioning or migration framework is authorized. The accepted design
is now implemented in the bounded slice below, not independently validated or
closed. See
[Decision 421](architecture_decisions.md#decision-421-generic-installation-time-bootstrap-reuses-framework-configuration-and-service-launching).

`scripts/install_framework.py` is a standard-library bootstrap invoked with
compatible Python from an existing checkout. It reuses or creates `.venv`, installs
that checkout through its isolated interpreter, validates ordinary role JSON with
existing loaders, preserves existing files, normalizes shared storage selection,
checks local identity/dependency relationships, and prints the existing service
commands. Updates require explicit operator confirmation of resolved retirement;
missing network replies are never retirement proof. Configuration publication is
exclusive, with handled incomplete writes removed. A later failure can leave
complete new files/directories or a partially changed environment; no transactional
package rollback or physical power-loss guarantee is claimed. Missing hardware
and unconfirmed NATS checks remain deferred, not readiness success. The installer
neither starts services nor provisions Python, hardware or the broker. Focused
implementation checks use real loaders/files with simulated package, Git and network
operations. Implementation verification passed 20 installer methods and two
directly reused configuration-loader regressions (22 total), plus the script's
help entry point; sandbox temporary-directory permissions required approved
execution outside the sandbox. These are not real installation or live-network
passes. Real fresh installation/update and Windows/Linux/Jetson deployment
still require ICC/user validation and separate audit. Workflow closure is deferred.
Q022 and G5 remain OPEN/incomplete.

The Decision 421 compatibility repair now generates the three explicit shared
Controller authority fields and positive `result_window_s` for every role,
including both shared-storage dependency modes. It preserves valid existing
configuration/data and rejects conflicting local authority settings. Generated
and existing files use the selected checkout's authoritative loader before
avoidable venv/pip changes; missing import dependencies explicitly defer preflight,
never final validation before publication. No service-launch or runtime contracts
change. Developer verification: 30 installer methods plus five directly affected
configuration/CLI regressions passed (35 total), including real isolated loader
children with disposable files. Package installation, Git and network operations
remain simulated; this is not Ubuntu deployment validation, independent manual
validation, audit or closure. Guided Ubuntu shared-storage instructions are in
[the canonical guide](installation_and_deployment.md#guided-setup-from-an-existing-checkout-decision-421).

**G2 CLOSED within validated software scope (Decisions 394-395):** Every Experiment
has a configured duration before start, governing automatic termination and the
capacity-estimation horizon. Selected device operating configuration, scientific
storage representation and declared characteristics determine estimates; an
explicit authoritative byte budget is permitted when estimation is not defensible.
Existing size/rate fields are not reinterpreted. Each Experiment must pass capacity
readiness for its recording and required preservation destinations, accounting for
shared filesystems; insufficient or indeterminate capacity blocks readiness for
GUI and headless operation alike. The accepted future GUI warning is recorded in
gui_design_notes.md, not implemented here.

Decision 394's [accepted Expected size clarification](architecture_decisions.md#accepted-expected-size-and-adjustable-budget-clarification-2026-11-23)
adds conservative empirically justified estimation, automatic installation metadata,
read-only preparation estimates, StorageManager-owned preservation requirements,
and working-Experiment budget overrides that cannot reduce automatic requirements.
This new scope has developer implementation present, with independent
validation/audit and physical deployment verification pending; it is not a
reopening of G2 or Phase 16 or Q022 closure.

The initial inspection found no existing automatic duration expiry mechanism.
Accepted Decision 395 resolves execution/delegation: nodes translate the common
Experiment deadline through authorized synchronization mappings and enforce it
locally, including during Controller disconnection or subsequent synchronization
communication loss. Nodes finalize products and preserve expiry evidence;
Controller reconciles the canonical Experiment end without ending the Session.
The bounded implementation under Decisions 394-395 now carries explicit
ExperimentConfiguration, per-destination capacity readiness, mapped local expiry
and Controller reconciliation. Unsupported estimation requires explicit budgets;
unconfirmed filesystem capacity/identity fails readiness. Failed preparation
preserves the Session baseline; post-start activation failure resolves canonical
lifecycle and reports scientific cleanup uncertainty separately. ICC independent
adversarial validation and final separate Codex read-only audit passed with no
remaining confirmed P0-P3 findings, after the documented P2 corrections. See
[G2 closure](validated_workflows.md#g2---experiment-capacity-preflight-and-autonomous-duration-expiry)
for evidence and limitations and installation_and_deployment.md for APIs.
Runtime duration extension remains deferred. No live deployment/hardware,
OS-signal, power-loss or normal Windows asynchronous scheduling validation is
claimed. Q022 remains OPEN; this does not close Q024, M015 or Phase 16.

**G3 CLOSED within validated software scope:** The AcquisitionNode
service launcher now enables one adapter-owned sustained execution task. Active
Experiments with selected scientific outputs repeatedly use the existing bounded
iteration, local scientific storage, timestamping and operational evidence paths
without per-iteration Controller requests. Experiment finalization/runtime stop
quiesces the task; service cleanup disables and joins it. Controller disappearance
is not a stop trigger. Bounded callers remain supported without automatic
scheduling. This does not implement G2 capacity preflight, G4 remote health-action
execution, G5 hardware deployment validation, or close Q022/M015/Phase 16. See
the G3 section in installation_and_deployment.md and the focused
tests in tests/test_sustained_acquisition.py. Implementation verification passed
26 checks; independent ICC IPython validation passed 5/5; separate independent
Codex audit PASS found no confirmed P0-P3 findings, with 15 automated checks and
two adversarial workflows passed. These stages are not additive totals. Three
distributed closeout checks remain unverified because Windows hard-link
permissions blocked promotion; a minimal os.link() control reproduced the failure.
Live PC-Jetson/NATS integration, camera hardware/performance, OS-signal, power-loss
and normal Windows asynchronous scheduling validation are not established. See
[G3 closure](validated_workflows.md#g3---sustained-acquisition-execution) for evidence
and limitations. Q022 remains OPEN; this does not close Q024, M015 or Phase 16.

Decisions 379-381 resolve Slice 2's distributed scientific synchronization
architecture gate: measured cross-clock validity, local affine application and
provenance, readiness and degraded timing. This bounded implementation is complete
with independent validation and final audit PASS (W056); advanced Q006/Q018 scope
stays OPEN. Q022 remains OPEN for remaining deployment integration and verification.

AcquisitionNode-to-Ingestor durable operational evidence over NATS is complete
with independent IPython validation and audit PASS in W057 (Slice 3). Exact
journal-backed acceptance readback remains distinct from publication, W041
complete receipt, archival preservation and artifact-release authorization.
Remaining Controller orchestration, recovery and deployment integration are not
closed by W057; Q022 remains OPEN.

Bounded Slice 4 remote single saved-Session collection is CLOSED in W058 after
independent IPython validation and final audit PASS of d788d2e. All three P2
replay/result-correlation defects are resolved, including same-nonce identity
conflicts. Controller uses NATS without local owner references; StorageManager
revalidates eligibility/preservation and reuses durable outcomes without refetch.
Full cross-process Normal Stop/Kill, Stage A receipt/handoff, completion/release,
saved-Session enumeration/batch coordination, broader authorized
recovery, configuration/role launching and installation verification remain open.
This closes only the implemented Slice 4 boundary, not Q022.

Explicit Controller-driven remote permanent closure of one saved Evidence Archive
is CLOSED in W059 after initial audit FAIL, cached-success history-validation P2
correction, independent IPython correction validation 3/3 PASS and final focused
audit PASS of 31b2c7e. Owner consistency/durability checks, complete scoped history
and current archive readback remain required; closure does not terminate the
Session, release resources or alter scientific products. Corrective automated
runtime attempts stalled inside the sandbox without results. Full cross-process
enumeration/batch, broader recovery and bootstrap remain open; distributed
closeout/release and Stage A are closed separately in W060;
Q022 is not closed.

### Distributed completion and release clarification (Decision 382)

**Architecture resolved; bounded implementation CLOSED in W060.** The Normal Stop completion
marker is last-call after required producer-publication confirmations. Ingestor
must independently prove the full publication interval, contiguous durable receipt
and journal consistency before finalizing acquisition intake. Subsequent
acquisition deliveries, including duplicates, cannot modify finalized Stage A
evidence, audit or final Session Record. Finalized intake plus StorageManager's
verified complete Stage A/handoff establishes acquisition-preservation eligibility;
an earlier mutable snapshot or the marker alone does not.

Controller alone transitions Session lifecycle after all existing cleanup and
safety obligations. Correctly correlated owner preservation results and existing
durable readback/recovery must support restart and fail closed on missing or
superseded confirmation without rewriting finalized evidence or unnecessarily
repeating confirmed Stage A. Each service still independently satisfies Decision
313 before releasing its binding; preservation does not establish hardware safety
or resource-release eligibility. Partial Kill, later collection and explicit
permanent closure remain distinct.

Decision 382's distributed closeout implementation is independently validated and
audited in W060: finalized intake, durable Stage A, Normal Stop/Kill, restart
reconciliation and independent release. Audits confirmed corrections to framework
routing, pre-marker health, current Controller evidence coverage and subscription
release retry bookkeeping. The final nats-py 2.16.0 cancellation investigation
found no reproducible defect; controlled probes passed, while Windows asyncio
startup blocked live task-level verification. No application restoration,
multi-host/hardware or power-loss validation is claimed. Q022 remains OPEN for
its remaining deployment, remote enumeration/batch and broader maintenance/recovery
obligations; Q006/Q018, Q024, Phase 16 and M015 remain OPEN. W001-W059 are unchanged.

### Manual service entry points resolved (Decisions 383-388)

**Historical implementation scope:** The following W061-W063 behavior and evidence
are retained. Decision 442 subsequently accepts different blocked local Stop and
unavailable-input behavior; its implementation and validation remain pending.

The accepted CLI boundary reuses one common package and existing service
initialization/readiness/maintenance. It preserves the shared Ingestor/StorageManager
process and other independent roles. Local Ctrl+C requests maintenance Stop;
blocked Stop automatically Cancels and keeps running. Separate terminals directly
address existing NATS Stop/authorized Kill/Cancel without Controller; Kill continues
the same blocked attempt. Exit waits for confirmed maintenance and required final
result handling. Existing identities, temporary per-invocation requesters, local OS
username and explicit remote administrator identities are not new authentication.
Terminal feedback separates existing outcomes and reserves exit code 0 for
confirmed success. No forced repeated-Ctrl+C exit or interactive Kill is accepted.

This resolves manual CLI behavior, not configuration provisioning or Q024 recovery.
Bounded common launching/local graceful shutdown is CLOSED in W061 after
independent IPython validation (22/22) and focused re-audit PASS following two P2
corrections. W063 closes the remaining Controller, AcquisitionNode and
SynchronizationManager launch paths using service-specific remote evidence
preservation after independent IPython validation (60/60, zero failures/errors/
skips) and independent architectural audit PASS with no confirmed P0-P3 findings. The LLC
confirmed existing architecture is sufficient: unrelated producers may continue
after a retiring service establishes its own stable evidence boundary. General
configuration provisioning remains outstanding. Addressed remote Stop/Kill/Cancel
issuance is CLOSED in W062 after independent IPython validation (41/41 initially,
42/42 after correction; overlapping sets) and focused independent re-audit PASS.
The initial audit's interrupted-Kill feedback P3 is resolved without changing
authorization or maintenance semantics. This adds no service launch paths or
Controller dependency. W063 is CLOSED; general configuration/provisioning,
installation verification, remote enumeration/batch integration and broader
maintenance/recovery and deployment integration remain outside this slice.
Q022 remains OPEN. Q019 and W001-W066 remain CLOSED. Existing Q006/Q018, Q024,
Phase 16 and M015 statuses are unchanged. See installation_and_deployment.md for
the supported entry points and validated_workflows.md for verification limitations.

### Independent startup and returning registration (Decision 444; independent verification pending)

ICC-approved follow-up corrections are implemented, pending independent validation and audit:
default terminal diagnostic filtering with opt-in DEBUG detail, and Controller-only
operational dependency classification so unused configured AcquisitionNodes do not
automatically block global readiness. Individual node observations, reconciliation,
selected Session participant admission, authority and outstanding obligations remain
unchanged. These corrections implement existing contracts, do not amend Decision
444 and do not close Q022. See the correction note in
[deployment guidance](installation_and_deployment.md) and `service_maintenance.py`
in [the code map](code_map.md).

Decision 444 settles automatic registration through existing readiness announcements
and explicit dependency checks, with one serialized initial/returning registration
path and no service restart or polling subsystem. Unconfirmed dependencies block
affected work, not service lifetime. Current-instance confirmation, Controller
authority and shutdown/retirement admission remain mandatory. Its dedicated
configurable 180-second overall registration budget is separate from preservation,
release and result deadlines.

Following ICC authorization, the working-tree implementation installs readiness
observation before registration, resumes through announcements/explicit checks,
and enforces the dedicated overall budget and current-instance/shutdown gates.
Independent validation and audit remain pending; Q022 remains OPEN. Decision 443 checkpoints remain
a separate committed implementation awaiting independent verification, not a
registration recovery mechanism or evidence of deployed startup performance.

### Accepted reliability amendments (Decision 442; independent verification pending)

[Decision 442](architecture_decisions.md#decision-442-operational-dependency-evidence-and-explicit-terminal-maintenance-choices-preserve-retirement-safety)
resolves the configured-versus-operational AcquisitionNode dependency and terminal
K/C/EOF architectural clarifications. Configuration alone is not an operational
blocker; authoritative complete negative registration history can establish that
no dependency was created, while actual unresolved dependents and unverified
history remain blocking. Terminal blocked Stop requires explicit K/C, and
unavailable input retains the exact attempt without automatic Kill or Cancel.
The ICC-authorized working-tree implementation now covers these amendments,
retained startup maintenance bootstrap/subscriptions and distinct completion
diagnostics. Independent manual validation and audit remain pending; developer
testing does not establish deployment readiness. Q022 remains OPEN.

Developer verification: 44 focused methods PASS (launcher, real-NATS dependent
delivery/startup, history, authority and GUI backend), plus the production Edge/
Playwright feedback fixture PASS using controlled transport. Two targeted startup/
authority methods were rerun and passed after extending partial-installation
coverage to SynchronizationManager. These reruns overlap the 44-method set and
are not additional independent evidence. Interactive Windows terminal use, Linux,
hardware, cross-machine, physical crash/power-loss and exhaustive concurrency
validation are not established; independent manual validation and audit are next.

**A/B/C developer correction (independent verification pending):** The bounded
working-tree correction preserves a verified first-initialization empty dependency
assessment through unrelated accepted-but-unarchived startup evidence. Registration,
pending publication and detected integrity/restart uncertainty still override it;
general archive-continuation requirements are unchanged. Framework callbacks retain
subscription and failed/cancelled delivery ownership through communication cleanup.
After retirement only complete-content duplicates verified against the physical
framework journal may be ACKed; unknown, conflicting or unverified deliveries remain
unacknowledged and prevent successful close. No automatic disposition or recovery
of these obligations is introduced. The blocked-Stop K/C prompt is multiline only;
attempt identity, authorization, EOF and paired-preparation behavior are unchanged.
These changes are developer implementation, not independent validation, audit or
closure. The earlier developer evidence above remains historical.

Correction developer verification: 41 focused methods PASS (23 launcher methods,
eight isolated real-NATS transport methods, ten disk-backed dependency-history
methods). The queued-callback method includes duplicate, unknown, conflicting,
damaged-journal, callback-cancellation and close-cancellation cases. This does not
verify retained Windows deployment history, interactive terminal use, cross-machine
operation, physical crashes/power loss or exhaustive concurrency. Independent
Windows validation and a separate audit remain required.

**Registration-performance correction (developer verification; independent stages
pending):** Exact-envelope validation is reused only within each physical-journal
scan. Nested synchronous guards share unchanged verification under existing intake
locks; appends and event-loop yields invalidate reuse, and shared scopes retain
final physical verification. Historical authority and continuation reuse the same
protected boundary without a persistent cache or changed public/NATS contracts.
Before/after developer benchmarks used identical disposable copies of 622 evidence
records and 8,575 audit records (15.86 MB journal), isolated real NATS and separate
requester/responder event loops. Publication-to-correlated-receipt time improved
from 18.379 s to 10.059 s (19.941 s below the unchanged 30 s deadline). Handler
wall/CPU improved from 12.077/11.641 s to 6.849/6.516 s; full journal scans fell
from 16 to 10. This does not reproduce or certify the running Windows deployment's
earlier 60.250 s latency. Production state and retained SynchronizationManager
obligations were not changed. Independent validation, audit and closure remain
pending; Q022 remains OPEN.

Focused correction verification: 45/45 developer methods PASS, including four new
journal/guard regressions, eight real-NATS transport methods and selected history,
restart, cancellation, monthly-write, alias and paired-retirement regressions.
The relevant historical Controller fixture now acquires its existing required
test authority rather than bypassing production admission. Two unrelated legacy
configuration tests still omit mandatory authority settings; their fixture errors
were reproduced on unchanged HEAD and are outside this correction's passing set.

**Registration-evidence criterion resolved (Decision 442 supplement):** Existing
applicable startup, reconstruction, integrity, historical verification and
preservation checks establish authority of retained registration/release history.
Genuine first initialization permits an initially empty history under the existing
initialization contract. Configuration alone does not create a dependency; an
unused configured AcquisitionNode does not block retirement. Registered unresolved
nodes remain blocking, including offline; authoritatively resolved and preserved
obligations do not remain blocking. A newly empty journal or successful preservation
alone cannot override detected recovery or historical verification problems.

**Undetectable catastrophic-history-loss limitation (unresolved):**
The earlier investigation established that
`InMemoryIngestor._initialize_recovery_journal()` creates a new empty journal when
the configured journal is absent. Missing registration history may therefore be
replaced by an empty journal. Existing physical-journal verification and exact
journal/archive preservation checks establish consistency of retained evidence;
they do not necessarily distinguish genuine first initialization from catastrophic
disappearance of all earlier registration history. An empty journal alone is not
authoritative complete negative registration history. Publishing and preserving
new records does not by itself resolve that historical-completeness question.

The broader undetectable catastrophic-history-loss contract remains unresolved and
explicitly outside the current reliability implementation scope; the accepted
normal initialization/restart criterion above does not require solving it. No new
continuity markers, history stores, deployment identities, recovery managers or
substitute persistence mechanisms are authorized merely to distinguish those
cases. This neither revokes Decision 442 nor relaxes Decisions 389-390: detectable
missing, corrupt, incomplete, conflicting or unverified evidence, and actually
registered unresolved dependencies, must remain protected. Absence of a process,
readiness report or in-memory instance is not a negative-history proof.

The original configuration-only AcquisitionNode shutdown blocker remains an active
correction target pending independent verification. Its bounded architectural
criterion is resolved, and the authorized working-tree correction reuses existing
history assessment without a new persistence mechanism. This records implementation
status, not independent validation or closure. Controller partial-startup/readback
availability, partial subscription ownership, terminal K/C/EOF, paired retirement/
diagnostics and reuse of GUI Kill/Cancel remain within the authorized correction;
this limitation does not reopen their settled scope. Q022 remains OPEN.

**Still unresolved:** The external interface for completing retained retirement
delivery is separate from these amendments. Existing local launcher continuation
does not establish a GUI or separate-terminal completion operation. No new
interface is accepted here; return that question through ICC to LLC/HLC. Existing
Unit 2 implementation and validation status are unchanged.

### Shared-storage external-dependent maintenance (W068 CLOSED)

Decision 389 records the accepted LLC External-Dependent Retirement Confirmation
clarification and resolves W068's architectural blocker. Ingestor removes a
dependent blocker only on confirmed retirement for the identified operational
instance/maintenance attempt, or Controller's specifically authorized dependency
release at the coordinated final archival checkpoint. Confirmation must be
delivered and available to Ingestor before the dependent launcher exits; missing,
stale, contradictory or incorrectly correlated confirmation retains the blocker.
Preparation, disappearance and publication acknowledgment alone are insufficient.

Controller's release confirms preserved Ingestor-dependent obligations and no
further such work; it is not Controller retirement. Existing Stop/Kill/Cancel,
Decision 324 final-confirmation authority and Decision 326 ordering remain intact.
Minimal representation/correlation extensions are implementation choices, not a
new lifecycle authority or retirement-evidence subsystem.

W068 now implements explicit external-dependent participants in storage service
files/CLI, service-owned instance IDs and startup admission registration, scoped
NATS confirmation/readback and existing-framework-journal/archive-backed callback
state. Deployed owners retain their process until Ingestor confirms their exact
retirement result; explicit retry does not repeat cleanup. New dependent instances
reestablish blockers before unrelated operational admission. Prepared Controller
releases only its dependency at the coordinated final archival checkpoint and
cannot create further Ingestor-dependent work. It remains able to coordinate
subsequent retirement commands and retires last.

The truthful isolated path remains supported; no false no-dependents declaration
is needed or permitted for external mode. Decision 390 resolves ordinary
shared-owner restart: an intact archive must be verified as an internally
consistent exact historical prefix of recovered authoritative evidence and
applicable intake audit before additional accepted recovery evidence is archived.
Complete current confirmation precedes reconsideration of Decision 389 releases.
This startup integration is implemented and validated. Unavailable or
invalid history/confirmation retains blockers; actual interrupted-write repair
remains under Decisions 339/342/347, not silent continuation. No new recovery
mechanism or authority is introduced. W068 is CLOSED after the P2 ordinary
maintenance-write bypass correction, independent manual IPython validation (3/3
scenarios PASS across two executions, after a harness correction), and final audit
PASS with no remaining confirmed P0-P3 findings. Implementation verification: 83
focused tests PASS; final audit: 41 targeted tests and two independent probe
workflows PASS. Earlier Decision 390 disk validation: 5/5 PASS. Runs overlap and
are not additive; see W068 in validated_workflows.md for the complete history.
Q022 remains OPEN for remaining accepted deployment work. W001-W067 and
Q019 remain CLOSED. No live networking, hardware, OS signals or full physical
deployment verification is claimed.

### Manual installation integration (W067 CLOSED)

W067 integrates the existing W061-W066 interfaces into the installation guide's
operator runbook and typed placeholder examples, without provisioning software or
new configuration fields. It covers machine preparation, separate service/hardware
files, SSH trust/permissions and independent dummy-byte comparison, manual startup,
fresh registered-node communication checks, recommended device tests and planned
node additions/replacements. W067 is CLOSED after independent user-run validation
(4/4 tests PASS, zero failures/errors) and independent architectural audit PASS,
with no confirmed P0-P3 findings. The five examples and documented CLI procedure
match existing interfaces within their explicitly bounded scope.

At W067 closure the shared CLI's isolated-only restriction prevented complete
file-driven deployment. W067 documented rather than bypassed that gap; W068 above
now closes callback composition under Decisions 389/390 after separate validation
and audit. Do not use an empty callback map or false declaration to proceed.
W067's historical validation does not validate W068's new implementation.
Real network/SSH, hardware/backend/permissions, OS signals and complete deployment
remain operator verification. W069's parameter-exposure validation/audit is CLOSED;
remaining accepted deployment integration obligations remain OPEN under Q022.
Q022 remains OPEN for remaining accepted
deployment obligations. Q019 and W001-W067 remain CLOSED; unrelated
question/milestone statuses are unchanged. See W067 in validated_workflows.md.

### DeviceAdapter adjustable-parameter exposure (W069 CLOSED)

Decision 370's bounded implementation now exposes adapter-owned Session parameter
definitions in existing AcquisitionNode/NATS `get_inventory` responses under
`session_parameter_definitions`, keyed by installed device identity. Controller
`get_node_inventory(...)` retrieves fresh correlated definitions without creating
a Session or initializing devices. `SessionConfig.device_configurations` remains
the operator-selection path; node preparation validates partial overrides against
adapter definitions and resolves them against unchanged installation defaults.
The OpenCV adapter exposes acquisition settings, not camera source/backend
connection overrides. Successful cleanup and later initialization preserve
Decision 302's Session isolation. This does not implement a GUI, discovery or a
new configuration authority. W069 is CLOSED after independent IPython validation
(Part 1: 6/6 PASS; Part 2: 9/9 PASS) and independent architectural audit PASS with
no confirmed P0-P3 findings. A separate probe confirmed selected/unselected adapter
isolation but subsequently failed on unrelated missing local-storage configuration;
it does not prove full Session initialization. Q022 remains OPEN for remaining
accepted deployment work. No live NATS, camera hardware or normal Windows
asynchronous scheduling validation is claimed. See W069 in validated_workflows.md.

### Q022-A accepted scope

W066 implements an explicit `verify-node` installation communication check through
the existing Controller deployment file and NATS `check_readiness` contract, with
fresh node/operation-scoped replies and complete request correlation. It constructs
no Controller owner and performs no reconciliation or scientific lifecycle work.
Current hardware-unready reports may confirm communication without establishing
scientific readiness. W066 is CLOSED after independent IPython validation (17/17
communication tests and 11/11 connection regressions, separate runs) and final
focused re-audit PASS with no remaining confirmed P0-P3 findings. Initial audits
found partial client ownership (P2-A), then interrupted cleanup (P2-B); both are
resolved. Cleanup retains the owned client/task until completion despite repeated
caller cancellation. A controlled concurrency probe passed using actual asyncio
tasks/shield and nats-py/TcpTransport with simulated I/O. Controlled execution is
not normal Windows scheduling validation; no live NATS, real sockets, hardware or
OS-signal validation is claimed. Q022 remains OPEN for applicable manual
provisioning/installation integration and remaining accepted deployment requirements.

W065 implements explicit installation-time SSH/SFTP dummy-file retrieval and exact
comparison through the common CLI and StorageManager's existing endpoint/transport
interfaces. The expected file is independently established; bounded temporary
downloads are cleaned without scientific/Session writes. Reading retrieval inputs
does not waive the paired operational launcher's external-dependent callbacks.
W065 is CLOSED after independent IPython validation (11/11 PASS) and independent
audit PASS with no confirmed P0-P3 findings or architectural blockers. The audit
passed 12 focused tests and two additional probes; overlapping counts are not
additive. This is not live installation verification, a certification system or
a runtime gate. Controller-to-node installation communication verification is
separately closed in W066; applicable manual provisioning/installation integration
and remaining accepted deployment requirements remain open under Q022.

W064 implements deployment-local general-service JSON loading, validation and
integration with all existing launch paths, separate from the node hardware file.
Explicit file mode does not merge with constructor flags or alter existing flag
launching. Local retrieval settings are passed to StorageManager without checking
remote connectivity. W064 retained the paired CLI's explicit no-external-dependents
limitation; W068 now implements configured external composition without claiming
it was covered by W064 validation. W064 is CLOSED after independent IPython validation (9/9 configuration tests
and shared-storage startup integration PASS) and independent architectural audit
PASS with no confirmed P0-P3 findings or unresolved architectural blockers.
Q022 remains OPEN for applicable installation provisioning, installation
verification, Controller-to-node communication verification, SSH/SFTP dummy-file
retrieval/content comparison and remaining deployment integration. No broader
question or milestone is closed here; see W064 for verification limitations.

One installed package is launched with an explicit service role. Installation uses
local files outside Git, derived from committed templates, with general service
settings distinct from AcquisitionNode hardware configuration. Node configuration
identifies persistent node/device identities, explicit adapter choices, physical
connections, and node-owned scientific storage. Installation changes require
service restart; node startup supports a default configuration location and an
explicit path. File format, exact path, and final CLI syntax are implementation
choices, not unresolved architecture.

Adapters define exposed operator parameters and constraints; inventory exposes
them to Controller for future GUI clients. Session overrides use existing config
mechanisms and adapter validation without retaining prior-Session overrides.
Startup configuration validity and actual hardware readiness are separate.

Decision 376 revises Decision 375: Ingestor and StorageManager share one computer,
process and startup/shutdown/restart lifetime, retaining distinct components and
permitted local Python calls. Controller, SynchronizationManager, and nodes remain
independently deployed; all process-crossing access, including Controller access
to both components, uses NATS. Every receiving component
retains its own operations, state, locks, evidence, and persistence authority.
Local collaborators within the pair are permitted; process-crossing direct
collaborators still require adaptation. Duplicate authoritative owners are not a
deployment solution. Requests require trustworthy confirmations; missing results,
timeouts, and failures are not success. Existing identity, durability, idempotency,
and recovery guarantees remain mandatory.

Controller's local known-node list supplies existing startup/restart reconciliation;
list changes require Controller restart. Duplicate node identities are conflicts
and cannot be used ambiguously for launch. No registry, discovery, polling, or
automatic stopping/recovery is introduced. General non-node identity policy is
not expanded by this AcquisitionNode-specific clarification.

Required installation checks cover key-based SSH/SFTP setup, verified dummy-file
retrieval, node NATS connectivity, and Controller-to-node readiness communication.
An offline node does not block StorageManager startup, and NATS connectivity is
not evidence acceptance. Capability-appropriate device acquisition tests are
strongly recommended but are not certification fields or runtime gates. The initial
installation workflow was manual; Decision 421 subsequently accepts a generic
interactive command-line bootstrap using the same files and loaders, now
implemented and closed within Decision 446's bounded software scope above, with
the explicit live-validation exception and separate deployment obligations. No GUI installer
or runtime service manager is introduced. See
[installation_and_deployment.md](installation_and_deployment.md) for the accepted
procedure, current reuse/gaps, and validation boundaries. W051 closes only the
NATS persistence/receipt/compilation foundation, not full independent-service
deployment, Controller closeout/release, acquisition/timing adaptation,
cross-process maintenance/recovery, configuration/launching, or installation
verification; broader Q022/Q024/Phase 16/M015 remain open.

### Why this matters

Decision 076 establishes public-repository configuration boundaries: deployment
values belong in untracked local configuration derived from committed templates,
not hard-coded or committed machine-specific values. Decision 247 settles
endpoint ownership: StorageManager consumes deployment-local configuration that
resolves logical `acquisition_node_id` to a retrieval endpoint; portable manifests
and handoffs do not carry endpoint or authentication information.

Slice 23 may consume an already-provided retrieval configuration/resolver. It
does not define creation, loading, initialization-time validation, or propagation
through startup/Controller/Session initialization. Q008 retains the broader
configuration-model questions; this entry isolates deployment initialization.

Slice 28 (Decisions 281-301) uses existing communication mechanisms and
participants already available to Controller. RuntimeParticipant contains only
component_type/component_id; AcquisitionNode inventory membership supplies device
placement without another node ID in DeviceDeclaration. Decisions 367-374 now
settle explicit node registration, adapter installation configuration, and local
retrieval mapping without discovery. Session launch ownership remains distinct;
the accepted deployment contracts still require implementation and verification.

Decision 298 settles root authority: remote AcquisitionNodes use their own
deployment-defined local storage roots/configuration. Controller does not choose
those roots or artifact paths, and the current SessionConfig.local_storage_roots
override path is historical, not remote launch authority. This resolves ownership,
not the file format; Decisions 368-369 settle file-based local provisioning while
leaving exact formats as implementation choices.
Manual independent-process startup is development infrastructure; intended
long-lived service deployment/supervision remains future work (Decision 295).
Decision 304 explicitly settles the Session-independent and GUI-independent
lifetime of the five principal operational services, without requiring one
process per service. Decision 376 requires a combined Ingestor-StorageManager
process and NATS for communication crossing process boundaries. Deployment automation
and supervision remain unresolved; Decisions 367-374 settle the initial manual
file-based configuration scope.
Decisions 313-321 settle maintenance,
independent startup/readiness, and service-owned Session-binding release without
choosing deployment formats, a discovery/registration system, or supervision.
Q025 is resolved architecturally. Session-binding release (W035) and individual-service
maintenance (W036) are complete and software-validated. Progressive two-phase
coordinated shutdown is also complete, manually software-validated, and
independently re-audited PASS (W037); independent startup/returning-service
integration under Decisions 327-331 is complete, independently manually
software-validated, and independently re-audited PASS after correction of the two
P2 readiness findings (W038). Configured dependencies
receive startup/return announcements directly; Decisions 367-374 supply their
deployment-local configuration without authorizing discovery or a registry.

Decision 302 additionally settles retained adapter reuse without process or adapter
recreation: AcquisitionNode retains deployment configuration, but subsequent
Session-specific settings come from that Session's resolved SessionConfig and
must not be silently inherited. The generic return-to-DECLARED/readiness contract
is implemented with automated coverage; independent validation and audit remain
pending under M015. Initial file-based provisioning is now accepted under Q022-A;
exact formats remain implementation choices. No lifecycle API is introduced.

### Remaining boundaries and implementation work

* Implement the accepted role launcher, file loading/validation, parameter inventory,
  explicit known-node configuration, and installation checks without new infrastructure.
* Independently validate and audit supported installation workflows, keeping actual
  deployment/device tests separate from framework software checks.
* Broader configuration-model questions remain in Q008. Service supervision and
  deployment automation beyond manual explicit startup are not settled by Q022-A.
* The composition/access question is resolved by Decision 376. Reconcile local
  Ingestor-StorageManager interfaces with W051 guarantees and shared lifetime;
  local correlated persistence is complete in W052, while bootstrap/lifetime
  enforcement remains deferred. Decision 377 supersedes scientific-envelope
  delivery/intake-journal work: routine observations and metadata remain in
  LocalStorageManager products regardless of size. Preserve operational lifecycle,
  health/failure, timing and manifest evidence through existing mechanisms and
  RuntimeEvidenceMessage journal-before-ACK/deduplication/reconstruction guarantees.
  W053 closes bounded node product acquisition/operational preservation after the
  P2 observation-loss correction, independent validation and final re-audit PASS.
  Active node scientific-envelope production/forwarding is removed. W054 closes
  Slice 3B removal/reconciliation of obsolete owner-level intake/audits,
  persistence/recovery, transport/compatibility APIs, Session Records, Normal Stop/Kill, release
  blockers, compilation and archival closeout after correction, independent
  validation and corrective re-audit PASS. Historical products and required
  interpretation remain preserved; superseded APIs are removed, not retained as
  compatibility shims. Implement service-owned NATS requests/results for currently
  direct receipt, compilation,
  persistence, readback, timing, collection, release, and recovery interactions
  before enabling dependent role launch paths. Local owner guards cannot be
  replaced by cached confirmations or assumed shared/distributed locks. The
  dependency map in installation_and_deployment.md records current gaps, not
  implemented remote APIs or new architectural contracts.
* No automatic discovery, live reload/registration, GUI installer, configuration
  database, or mandatory device commissioning gate is required by this scope.
* Future real-time scientific streaming remains architecturally OPEN; Decision
  377 selects neither its transport nor additional infrastructure. No extension
  of the Ingestor journal to routine scientific envelopes is required by Q022.
* Decision 378 resolves the adapter meaning/legacy-compatibility gate: installation
  declares supported products, Experiments explicitly select them, and adapters
  must support those products and distinguish scientific observations/metadata
  from operational evidence. Do not infer meaning from content, size or old names.
  Bounded product-based acquisition is complete in W053 and owner-level replacement
  in W054. W055 closes the combined implementation after independent functional
  integration PASS and removal of its sole remaining obsolete fixture setting,
  with nine targeted tests PASS. No further independent re-audit was required by
  the user and ICC for that test-only correction. Cross-process deployment,
  configuration/bootstrap and installation verification remain separate Q022 work.
* AcquisitionNode duplicate-ID policy is accepted; do not infer a new general
  policy for all RuntimeParticipant kinds or a global identity registry.

### Blocks

* Q022-A implementation and independent installation/startup verification.
* Combined-pair and independent-role launching depend on the remaining Decision 376
  NATS service interfaces, not another choice of composition or transport.
* Broader Q022 completion, including any remaining accepted-scope questions.

---

## Q023: When, where, and by whom should artifact source existence be verified?

**Status:** RESOLVED / superseded for current direct-retrieval source checks
(December 10, 2026). Optional future pre-probes are not an active requirement.
See [closure evidence and limitations](validated_workflows.md#december-10-2026---consolidated-bounded-closure).

### Why this matters

Local finalization evidence, manifest/handoff evidence, current source
existence/reachability, and global-copy verification answer different questions
and are not equivalent statuses:

* Local finalization evidence: did LocalStorageManager report the artifact finalized?
* Manifest/handoff evidence: did Ingestor receive evidence describing the artifact?
* Source existence/reachability: can the source still be found and opened or reached when collection is attempted?
* Global-copy verification: was the retrieved copy successfully stored and checked under the accepted retrieval contract?

LocalStorageManager knows about local creation/finalization; Ingestor retains
manifest/completion evidence; StorageManager encounters remote reachability
through retrieval. None of these alone proves the other statuses.

Decision 251 remains accepted: Slice 23 attempts retrieval directly, without a
separate `exists(source)` pre-probe. Its minimal retrieval checks and reported
outcomes do not settle a broader source-verification or readiness-time policy.
This question introduces no new required check and does not amend Decision 251.
Decision 256 does not require checksum verification. Decisions 261-270 accept
separate post-copy light verification for the current HDF5 layout, not source
existence checks. Extended layout contracts and deeper global-copy verification
remain separate in Q020. Decision 303 keeps later global processing failures
separate from a completed Session's lifecycle; Q019 is CLOSED following overall software integration validation (W050).

### Questions

* Should future source-existence checks occur before acquisition, after local finalization, during handoff compilation, at retrieval, or at multiple stages?
* Who owns each check, distinguishing LocalStorageManager local-file knowledge, Ingestor evidence intake, and StorageManager remote reachability?
* How should local existence differ from remote reachability, and when, if ever, should existence checks also inspect size or metadata?
* How should a missing local artifact, manifest with absent file, unreachable node, missing endpoint, permission denial, or invalid path be represented?
* How should future source-verification failures be reported while preserving authoritative local finalization evidence and separate global collection outcomes? Decision 303 prevents retroactive changes to a completed Session's lifecycle.
* How should future checks preserve the independence of local completion and global collection?
* How can checks avoid deep verification or large-file reads solely to answer existence, and avoid embedding network-reachability assumptions in portable manifests or handoffs?

### Blocks

* Future source-verification and readiness-time checking architecture
* Future source-verification failure representation, without changing Slice 23

## Q024: What is the application restart and recovery-journal lifecycle?

**November 24, 2026 accepted recovery amendment (Decision 456):** Recovery state
must be proportional to outstanding scientific preservation, operational work and
correctness needs, not lifetime operation count. Obsolete completed-operation
detail must be eligible for retirement from journals, checkpoints and working
state once applicable obligations are resolved. Permanent intake auditing and
full historical intake-audit coverage are no longer required. Decision 443
checkpoints represent necessary current recovery state; Decision 437 does not
mandate indefinite temporary-state retention. Scientific records, applicable
duplicate/resource protection, durable acceptance and unresolved obligations remain.

Q024 remains OPEN. The source inventory and subsequent LLC discussion now inform
accepted Decision 457: the exact evidence classifications and native delivery
policy are settled. Preserve current authority, minimum closed-Session protection,
unresolved obligations and necessary duplicate/resource safety while retiring
obsolete Experiment/Session/framework-operation recovery detail. Reuse authoritative
owner outcomes instead of acknowledged broker-result history. Existing checkpoint
creation boundaries support actual crash-safe journal compaction, not only faster
historical replay. No permanent intake-audit replacement or universal result store
is authorized. Qualified crash-safe journal compaction and outstanding-responsibility
retention are implemented and independently validated/audited in the bounded
[Decisions 456-457 software closure](validated_workflows.md#decisions-456-457-software-scope)
at `6d304ba7ab3efa8f5df9d23d5e6aad623dc92318`. Existing-data transition remains
outside that closure; no migration is authorized. Q024 remains OPEN for its separate
deferred recovery and memory-retirement obligations, not reopened completed slices.
Historical implementations, deferrals (including Decision 435) and validation
records below retain their original scope. G2 and Phase 16 remain CLOSED
within their previously validated scope.

**Status:** OPEN - narrow low-level contracts accepted in Decisions 332-338;
narrow reporting/abandonment/producer-memory implementation slice complete with
automated coverage, independent manual IPython validation PASS (10 scenarios), and
independent read-only source audit PASS with no blocking findings, as reported for
documentation closure. Decision 336 remains partially implemented. Decisions
349-355 now accept additional journal retirement, informed terminal deletion,
startup reconciliation, reservation protection, service-owned memory retirement,
monthly framework archives, and deletion-safety boundaries. Supported Decisions
351-352 startup reconciliation is complete with independent manual validation and
final independent re-audit PASS after correction in W040. Bounded Decision 349/393
journal retirement is CLOSED in W070B after independent ICC validation and source
audit PASS. Decision 354's bounded monthly implementation is CLOSED in W071 after
independent ICC IPython validation (6/6 PASS) and implementation/source review PASS,
with no confirmed P0-P3 findings. Package 2's supported Decision 350 disposal,
redundant working-copy cleanup and Decision 438 monthly recovery are now CLOSED
at `509eab34248227eb565f9346c4c8cf12d9140ca1`, as recorded below.
Accepted deferred Decision 435 maintenance-history retirement and broader
Decision 353 temporary-memory retirement beyond guarded redundant copies remain
unimplemented, so Q024 itself remains OPEN. Decision 437 qualifies historical
deletion-safety requirements; that certification is not an outstanding obligation.
Decision 435 now specifies the accepted safety and recoverability contract for
retiring detailed maintenance-command, result and attempt history from temporary
memory. This resolves that bounded architectural clarification, not its
implementation or validation. This optimization remains deferred. Decisions
436-437 record accepted Controller exclusivity and operator-managed historical
monthly retention; their synchronization does not close Q024. Historical Decision
355 deletion-safety requirements below are qualified by Decision 437. Broader
memory-retirement questions remain below.
Earlier slice/milestone status statements are historical, not evidence that
Package 2 remains pending or that all broader retirement work is complete.
Q024-B service-specific operator-authorized execution architecture
is accepted in Decisions 339-348; supported cases have automated implementation
coverage and are complete with independent manual validation and final independent
re-audit PASS after correction, documented in W039. Q024 remains OPEN.

### Verified recovery checkpoints: CLOSED within the D456-D457-qualified scope

Decision 443 is aligned with the existing independently validated/audited D456-D457
checkpoint closure; see the [canonical closure record](validated_workflows.md#december-10-2026---consolidated-bounded-closure).
No new standalone verification or physical power-loss qualification is asserted.
The original checkpoint description below is qualified by the current accepted
bounded-recovery contract, not a reason to reopen closed verification.

Decision 443 accepts Ingestor-owned operational recovery checkpoints after
successful authoritative archival or successful Session completion with applicable
finalization and preservation confirmed. A valid checkpoint establishes its exact
journal prefix for ordinary startup and Decision 390 archival continuation;
restore its complete recovery state and verify the suffix and unfinished work
without repeating full-prefix reconstruction or physical verification. Invalid or
untrustworthy checkpoints require existing safe recovery or fail-closed behavior.
Deduplication, audit continuity, outstanding obligations and explicitly required
integrity checks remain mandatory. Permanent archives remain historical evidence,
not checkpoint state; no historical deletion or periodic checkpointing is added.

The previously identified checkpoint/prefix-verification architectural question is
RESOLVED by Decision 443. The working-tree implementation adds atomic operational
snapshots, verified-boundary suffix recovery and ordinary archival-prefix reuse.
Its D456-D457-qualified implementation is independently validated/audited and
CLOSED as recorded above. No additional deployment result is claimed. This does not
reopen completed Packages 1/2, close broader Q024, or resolve Q022's separate
catastrophic-history-loss limitation.

### Package 2 CLOSED; broader Q024 remains OPEN

The final independent re-audit of
`509eab34248227eb565f9346c4c8cf12d9140ca1` passed with no confirmed P0-P3
findings and confirmed the original filesystem-alias P2 resolved. Package 2
implements exactly scoped corrupt temporary-journal disposal with permanent-loss
acknowledgment and durable pre-action/outcome audit; redundant archive working-copy
cleanup preserving deduplication, pending publication and recovery obligations;
and authorized journal-proven monthly-write recovery with reconstruction,
exact-target safeguards and historical immutability. See the
[closure record](validated_workflows.md#q024-package-2---service-owned-disposition-and-monthly-recovery).

Earlier ICC validation passed **64 local assertions**. Additional ICC validation
after the alias correction was **SKIPPED, not PASSED, by explicit user
authorization**. The separate final re-audit passed **51 assertions plus four
W071 regression methods**; no substitute ICC PASS is inferred. Filesystem TOCTOU
exposure remains, direct Windows symlink probes lacked privilege (error 1314),
and Linux deployment, hardware, physical crash/power loss and exhaustive
concurrency remain unvalidated. Isolated actual NATS and owner reconstruction
were exercised, not those broader deployment guarantees.

Packages 1 and 2 are CLOSED, but this does not complete accepted, deferred
Decision 435 or broader Decision 353 retirement. Those are the outstanding
retirement obligations keeping Q024 OPEN, not newly invented requirements or
authorization to implement them. Decision 391 operational reconnection and broader
discovery/restoration remain deferred, not delivered by these packages.

### Accepted Controller restart and bounded reconnection policy

**Subsequent accepted architecture (Decision 436):** Controller may run on any
suitable host, but startup requires the installation's one atomic, persistent,
non-expiring JetStream KV claim identifying its operational instance. Occupied,
missing, unavailable or unverifiable authority storage denies startup; no TTL,
election, automatic failover or timed takeover is authorized. Normal Stop/Kill
releases only after irreversible operational retirement, conditional on the owner
and expected revision. Preparation, dependency release, acknowledgments and
disconnection do not prove retirement. Crash recovery requires authorized manual
intervention, verified prior-Controller termination and conditional clearing of the
exact inspected claim. Retired Controllers cannot resume work. Services require
instance-based registration/admission acknowledgments before dependent operations
and recover/reconfirm authority on restart. GUI uses framework-owned authority and
does not infer termination from disconnection. Existing delayed-command, Session,
cleanup and scientific-evidence contracts remain intact.

Slice 1 implements claim acquisition, Controller admission and conditional
post-retirement release and is CLOSED within bounded software scope after focused
developer checks, independent ICC manual validation and separate Codex audit PASS
with no confirmed P0-P3 findings at
`acdf7a02613fea63df730da52ddf8aa12b1cf3a3`. The corrected coordinator-quiescence
and conditional-deletion reconciliation boundaries and distinct evidence sources
are recorded in [Q024 Slice 1](validated_workflows.md#q024-slice-1---controller-exclusivity-claim-and-operational-admission).
This does not certify fully deployed installation-wide exclusivity. Retained KV
history must support the required reconciliation interval: depth two covers one
replacement acquisition; missing/overwritten proof fails closed and does not
become evidence of successful release. Slice 1 does not enforce a history-depth
minimum or automatically resize buckets. Q024 remains OPEN; Decision 435 remains
deferred.
Package 1 Controller replacement authority is CLOSED at
`994119f6ece36172c28456c51b4b6cd7565c9d8e` after developer testing, independent ICC
live-JetStream validation and independent Codex re-audit PASS; see the
[validation record](validated_workflows.md#q024-package-1---controller-replacement-authority).
Package 2 is now CLOSED as recorded above; Q024 remains OPEN for the accepted
deferred retirement obligations, not pending Package 2 verification.
Deployment must establish a shared authoritative JetStream account,
persistent KV storage and verified durability configuration; concrete broker and
provisioning settings are not selected by this synchronization.

Decision 391 supplements Decisions 345, 346, 351 and 352. Recovery is best-effort:
scientific integrity, operational safety and simplicity take priority over
recovering an interrupted Session. Restart uses existing participant status,
readiness, reservations and durable evidence; safely recording AcquisitionNodes
must not be stopped automatically.

Experimenter-requested reconnection to the original Session is permitted only
when Controller can automatically establish safety and scientific validity. The
experimenter may decline but cannot override failed safety requirements. Partial
reconnection is limited to operations proven safe without unreachable participants;
their identities and obligations remain unresolved. Preserve original Session
identity, recordings and timestamps, documenting supervision gaps and timing
uncertainty. Complete historical replay/event-by-event Controller reconstruction
is not required.

If safe reconnection cannot be established simply, prefer existing safe
termination/abort and partial-data preservation under existing authority and
safety guards, not automatic interruption of safely recording nodes. Abandonment
does not delete recordings or release unconfirmed resources. No elaborate recovery
subsystem, registry, extensive replay or substantial new infrastructure is
authorized solely for rare reconnection cases.

**ICC preliminary implementation assessment (not an architectural decision):**
ICC recommends deferring operational reconnection because a small, safe
implementation boundary has not been established. This is implementation planning,
not a new architectural restriction or evidence of implementation. Operational
reconnection is not implemented, tested or validated. Q024 remains OPEN; W039/W040
and all other historical validation outcomes are unchanged.

### Why this matters

**W070A / Decision 392 (CLOSED):** Ingestor now
persists closed Session identities before releasing terminal, exactly preserved
intake. Deployment-local closed-Session records are independent of temporary
journals and reject construction, preparation and late/redelivered intake across
restart. Missing/corrupt/unreadable closure information fails closed. Empty
initialization-binding release is not terminal Session closure. StorageManager
still confirms preservation, not admission. W070A is independently validated and
audited PASS; Q024 remains OPEN. W070B / Decision 349 conditional journal retirement
implementation is tracked under Decision 393 below. No terminal deletion, Decision 353-355 cleanup or Controller
reconnection is implemented here.

The initial W070A implementation passed 6/6 independent manual scenarios, but
source audit identified P2 W070A-A1: publication exclusion did not span actual
admission across root-sharing Ingestor instances. The bounded correction holds
the existing root-local exclusion through admission/recovery/acceptance and
release validation/publication, retaining stale-lock uncertainty and independent
framework routing. Post-correction Codex verification passed 60 distinct checks
(54 synchronous and six controlled asynchronous), including seven new deterministic
concurrency/interruption regressions. Final independent manual IPython validation
passed 16/16 checks and final source audit passed with no remaining confirmed
P0-P3 findings. These runs are not additive to the initial manual count. No live
NATS, independent-process deployment, hardware, real OS-signal, physical crash,
power-loss or normal Windows asyncio scheduling validation is claimed. See W070A
in validated_workflows.md. Remaining Q024 recovery work and deferred Decision 391
operational reconnection are unchanged.

**W070B / Decision 393 (CLOSED):** The accepted LLC clarification makes post-release
closeout verifiable from existing permanent Session products rather than requiring
the temporary journal. The implementation retains the verified finalization
receipt in the existing compilation summary, derives marker/audit response fields
from permanent products and preserves normal versus partial-Kill semantics.
Gate A passed before enabling `InMemoryIngestor.retire_recovery_journal(session_id)`.
That explicit operation requires durable closed admission and completed binding
release, current paired-StorageManager preservation, valid terminal/finality proof,
and intact matching journal contents before deletion under shared root exclusion.
Unconfirmed or interrupted outcomes never substitute for success; retries verify
permanent proof again. Historical normal archives without the necessary receipt
provenance retain their journal; no archive backfill or new closeout store is added.
Independent ICC manual IPython validation passed 9/9 probes, and independent
source audit passed with no confirmed P0-P3 findings. Implementation verification
passed 69 distinct checks; three hard-link integration checks were sandbox-blocked,
not passed. No live NATS, physical power-loss or normal Windows asynchronous
scheduling campaign is claimed. W070A/W070B are CLOSED; Q024 remains OPEN for
Decision 350, Decisions 353-355 and the remaining operational contracts below.
Historical workflow records are preserved; see W070B in validated_workflows.md.

Decisions 276-280 accept Ingestor crash recovery for an already-known Session;
Decision 349 now settles conditional journal retirement ownership without
changing their journal-before-ACK or deduplication guarantees. Q020's scientific
artifact retention is distinct from temporary Ingestor recovery-state lifecycle;
Q019 still owns evidence-consumption/finalization coordination. Q022 retains
deployment-local configuration responsibilities.

Decision 330 accepts recording explicit administrator resume/drop decisions
through existing framework evidence, not execution of recovery, deletion, or
cleanup. Decision 329 permits safe service reuse under existing protections,
not automatic resumption. Decisions 332-338 now accept service-specific reporting,
classification, administrative abandonment, and conditional bounded-memory cleanup.
Their original scope does not implement the newly accepted Decisions 349-355.
W038 remains complete for its existing startup/return scope; the earlier Q024
contracts have a completed, independently validated and audited narrow implementation
slice, not closure of Q024 as a whole. Existing readiness paths report owner-specific
obligations and explicit abandonment. Guarded release is limited to redundant
interface-owned producer evidence copies after complete current archival and
safety/closeout confirmation;
Decision 336 therefore remains partially implemented.
Administrative markers, command/result correctness, unsafe resources, service
bindings, and journals remain protected. Resource-specific administrative cleanup
now has the accepted narrow Q024-B execution boundaries and supported implementation
below, not authority inferred from a drop decision. Decision 353 accepts wider
service-owned memory retirement, retaining safety/idempotency obligations.
Decision 435 supplies the maintenance-history contract: retirement requires
confirmed durable preservation, no active-operation or unresolved safety/resource
dependency, continuing duplicate/conflict protection, independent restart/history
support and protection against concurrent invalidation. Services retain or reliably
recover sufficient operational information; missing temporary memory never proves
nonexecution, and historical evidence alone is not operational duplicate safety
or restart reconstruction. Missing, stale, incomplete, contradictory or unconfirmed
preservation requires retention. Reuse existing synchronization/serialization and
authoritative mechanisms without selecting a new store or concrete implementation.
This bounded retirement remains unimplemented and unvalidated. Broader
accepted-evidence/deduplication retirement and operational limits remain separate.

**Decision 435 investigation and deferral:** Controller, AcquisitionNode, Ingestor,
StorageManager and SynchronizationManager share maintenance-command, result and
attempt-history retention through `ServiceMaintenanceInterface`. The principal
`_commands`, `_results` and authorization evidence collections remain necessary for
exact duplicate replay, conflict rejection, authorization and recovery obligations.
Controlled Windows CPython 3.12.13 object-graph measurements estimated only 728
bytes saved per eligible Controller cancelled pre-cleanup attempt by compacting its
redundant `_attempts` detail while retaining those other collections. This is not
a deployment or process-RSS measurement. The candidate was deferred because its
benefit does not justify additional preservation and concurrency machinery.
No general maintenance-history retirement or bounded-memory guarantee has been
implemented. Decision 435 remains accepted and Q024 remains OPEN. Substantial
command/result eviction must first establish a safe operational duplicate/recovery
boundary; historical archival availability alone is insufficient. Decision 437's
historical-file retention policy remains separate. See the
[maintenance implementation map](code_map.md#srclab_sync_acquisitionservice_maintenancepy).

Q019 is CLOSED in W050; Q022, Phase 16, and M015 remain OPEN. No new validation was executed during
this documentation closure.

### Accepted narrow contracts

* Decision 332: Report unresolved previous work through existing readiness, service-owned diagnostics, `check_readiness`, administrative interfaces, and framework evidence; no universal model, registry, or new report command.
* Decision 333: Distinguish obligation outcome, recovery possibility, and operational impact independently; recoverable does not mean recovered and abandoned does not mean completed.
* Decision 334: Reuse existing affected-scope identities and restrict narrowly only when sufficient protection can be established; uncertain containment cannot prove other resources safe.
* Decision 335: Explicit administrator drop closes an obligation as abandoned/not recovered, not completed or safe; preserve administrator, service/obligation, decision, and available justification through the existing evidence pathway.
* Decision 336: Release unnecessary temporary memory only after recorded abandonment and applicable preservation, resource-safety, and closeout conditions; retain required safety information and do not automatically delete durable records or journals.
* Decision 337: Existing service-specific owners establish completion from trustworthy records and confirmed state, not intent, transport acknowledgment, missing responses, or incomplete evidence.
* Decision 338: Preserve reports, assessments, classifications, choices, and confirmed outcomes through existing producer persistence intent, Ingestor acceptance, and StorageManager framework archival; avoid redundant unchanged evidence.

### Q024-B: Service-specific operator-authorized recovery execution

**Status:** Architecture accepted in Decisions 339-348; supported cases implemented
and complete with automated coverage, independent manual IPython validation, and
final independent read-only re-audit PASS after correction (W039).
Accepted addendum Decisions 347-348 resolve pre-repair preservation admission and
the lost active Session Time boundary; their supported cases have automated coverage.
This extends previously deferred execution boundaries without changing the
completed Decisions 332-338 validation/audit record or Decision 336's partial scope.

W039 preserves the initial 22-check manual validation PASS, initial source audit
FAIL on one P2 Controller reconciliation defect, its correction, 16-check focused
manual revalidation PASS, and final focused re-audit PASS with 20 independently
passing automated tests. Final implementation testing ran 656 tests: 649 passed,
7 optional skips, zero failures. This closes only the supported Q024-B slice,
not broader Q024; no validation was executed during documentation closure.

Implemented cases are obligation-scoped archive/retained Session Record rewrites,
fresh artifact transfer using the original handoff, independent supported local
artifact finalization/device cleanup, Controller informational reconciliation, and
journal-backed historical timing/continuity reporting. Authorization and attempts
require durable intake before action; actual success and outcome archival remain
separate. Informational evidence does not implicitly repair an unconfirmed archive.
Lost inputs, uncertain partial artifacts, unowned temporary-copy cleanup, active-
Session clock restoration, and application restoration remain unsupported.

* Decisions 339-340: New recovery attempts require explicit human administrator
  authorization for a specific obligation and immediate owner validation of
  identity, scope, prerequisites, and safety. Owners distinguish no established
  recovery action, a potentially safe procedure, and proven completion; leaving
  work unresolved is not abandonment.
* Decision 341: Requests reference original obligations and specific authorization
  evidence using existing participant/evidence/command/result identities. Preserve
  successful, failed, and refused attempts through existing evidence, separately
  from acknowledgment and archival confirmation.
* Decision 342: StorageManager may attempt authorized fresh complete transfers
  and persistent-record rewrites only with trustworthy inputs and confirmed
  destination/persistence safety, without source mutation, unexpected final
  overwrites, byte-level resumption, invented evidence, or Q019 guarantees.
* Decision 343: Existing valid-journal reconstruction for an already-known Session
  remains automatic under Decisions 276-280, without new administrator authorization
  or a new Ingestor recovery mechanism. Report reconstruction failures; do not
  silently accept corrupted completed entries.
* Decision 344: AcquisitionNode partial scientific-artifact preservation and
  device/resource cleanup are independent authorized actions using existing local
  persistence and confirmed cleanup protections, not resumption of old Experiments.
* Decision 345: Controller may read and reconcile trustworthy records/confirmed
  outcomes without authorization for reading; uncertain results remain unresolved.
  New operational commands require separate authorization, not automatic replay,
  lifecycle advancement, or application restoration.
* Decision 346: SynchronizationManager preserves historical timing and active-
  Session continuity gaps/uncertainty and establishes new synchronization only
  from trustworthy current information. Do not extend old mappings across downtime,
  fabricate observations, overwrite timestamps, or automatically fail/discard a
  Session because of synchronization-service crash. Read-only reconciliation needs
  no administrator authorization.

Q024-B does not resolve journal retention/deletion, abandoned journals,
application-wide unfinished-Session discovery, Controller/application restoration,
stale reservations, or remaining memory/cache retirement. No universal recovery
infrastructure, automatic replay/retry/resumption, process supervision, new Session
states, automatic durable deletion, new evidence infrastructure, Q019 finalization
guarantees, or Q022 deployment configuration are introduced. Q024, Q019, Q022,
Phase 16, and M015 remain OPEN. Detailed execution contracts not specified by the
accepted boundaries must not be invented during documentation synchronization.

### Accepted Q024-B implementation-preparation clarifications

- Decision 347: An interrupted Evidence Archive repair requires durable Ingestor
  journal acceptance of the specific administrator authorization and attempt before
  execution. Prior preservation in the unavailable archive is not required. All
  other trustworthy-input/safety prerequisites remain; actual write confirmation
  and later outcome archival are separate. No Q019 guarantee is added.
- Decision 348: Loss of the trustworthy active Session Time reference permits
  historical reconciliation and reporting of gaps, uncertainty, and affected scope,
  not zero-based restart or an invented restoration mechanism. Preserve timestamps
  and recordings; do not automatically fail/abort/discard the Session. Healthy
  mapping updates remain unchanged and need no new administrator authorization.

These two preparation questions are resolved architecturally, not by new recovery
infrastructure. Broader Q019 is CLOSED in W050; Q024, Q022, Phase 16, and M015 remain OPEN.

### Newly resolved architecture and implementation status

The following ownership and behavioral questions are resolved architecturally in
Decisions 349-355. Supported Decisions 351-352 are complete, independently manually
validated and independently re-audited PASS after correction (W040); Decisions
350 and 353/355 remain unimplemented; bounded monthly Decision 354 implementation
is independently validated/reviewed and CLOSED in W071, and bounded Decision 349/393 retirement is
complete and independently validated/audited in W070B:

- Ingestor owns conditional temporary-journal retirement; uncertain obligations,
  reconstruction/deduplication needs, or Q019 finalization confirmation retain it.
  Abandonment is insufficient and daily/monthly temporary-journal rotation is not accepted.
- Explicit informed authorization may permit terminal deletion of identified
  unrecoverable temporary evidence; failed recovery never automatically authorizes loss.
- Every Controller startup reconciles known observable participants. Services own
  durable/unfinished-work inspection; safe active acquisition is not automatically
  stopped and unreachable participants remain unknown. No Session objects or
  application orchestration state are automatically restored.
- Node-owned Session reservations survive Controller failure. Local artifact
  finalization and device cleanup are evaluated independently before authorized
  recovery/release; no leases, arbitrary timeouts, or automatic expiration are accepted.
- All five principal services retire unnecessary temporary working information
  only after preservation/safety conditions, retaining protection and idempotency state.
- Decision 354 explicitly supersedes Decision 323's shared framework layout with
  permanent `framework/evidence/YYYY-MM/` partitions. Closed archives are immutable;
  Session archives and scientific artifacts are unchanged.
- Decision 437 qualifies historical Decision 355 deletion-safety requirements:
  operators decide historical-file archival/deletion, without framework
  safe-to-delete certification or deletion-specific dependency tracking.
  Historical files are never automatically deleted; age is not deletion safety.

### Remaining operational contracts and implementation dependencies

- **Q019 dependency:** Decisions 361-365 specify acquisition completeness and
  staged archival confirmation. W041 validates the receiving foundation;
  W042-W048 validate the bounded publication, persistence, collection, closure,
  Normal Stop, and Kill slices. Overall Q019 integration validation is complete in W050. Applicable
  confirmations are integrated with bounded Decision 349/393 journal retirement
  in W070B. Eligible canonical closed-Session journals require current permanent
  closeout proof and released bindings; local acceptance alone is insufficient.
  Legacy archives lacking required receipt provenance remain journal-dependent.
- **Accepted cross-month continuity clarification:** An operation may begin in
  one calendar month and finish in another without splitting its identity or
  rewriting historical archives. Evidence belongs in the appropriate monthly
  partition using existing operation correlations. Services retain unfinished-work
  recovery information independently of finalized historical archives; future
  recovery obligations remain protected; Decision 437 supersedes the earlier
  requirement to establish deletion independence or declare archives safe to delete
  solely for historical-file deletion. The accepted
  clarification under Decisions 353-355 authorizes no new recovery database,
  registry or elaborate reconstruction mechanism.
- **Monthly assignment (resolved architecturally):** The subsequent accepted
  clarification of Decision 354 uses StorageManager's local system clock at
  archival write time and UTC calendar-month boundaries. Partitions are
  administrative; delayed/recovered evidence is not backdated, and scientific or
  receipt timestamps are unchanged. No synchronization service is required.
  Invalid/unavailable clocks fail closed; uncertain writes require reconciliation
  before retry without duplicate cross-partition evidence. Unconfirmed writes
  never establish preservation. Decision 355 remains authoritative.
- **Cross-month implementation (W071 CLOSED):** Codex verification passed 59
  distinct checks; independent ICC IPython validation passed 6/6 and independent
  implementation/source review passed with no confirmed P0-P3 findings. No live
  NATS, hardware, OS-signal, physical power-loss or normal Windows asynchronous
  scheduling validation is claimed. See W071 in validated_workflows.md. Existing
  StorageManager framework APIs now append newly archived evidence/audit to UTC
  write-month partitions and verify exact cumulative coverage for existing guards
  and maintenance callers. Older partitions and shared-layout historical prefixes
  remain unchanged. Existing framework journals reconstruct operational evidence,
  deduplication and audit independently of archive payloads. No archive is declared
  safe to delete: preservation confirmation and maintenance lookup still require
  retained historical products. Decision 437 does not require deletion-independence
  certification; operator deletion may therefore prevent recovery or confirmation.
  Incomplete/corrupt partitions block continuation and maintenance. At W071
  closure, authorized repair was limited to identified same-month targets.
  Package 2 now permits exact durably identified interrupted-target recovery
  across UTC rollover under Decision 438; unidentified or conflicting history
  remains refused, not generally repaired or reassigned. Missing clock information
  retains journaled evidence for safe retry.
- **Interrupted monthly-write proof (Decision 438, resolved architecturally):**
  StorageManager must obtain durable Ingestor acceptance of a typed intent before
  the write and a correlated completion after exact readback/durability confirmation.
  The existing framework journal carries target, prior/intended boundaries,
  fingerprints and reconstruction references outside evidence/intake-audit
  compilation. Fresh-owner recovery requires trustworthy intent and unambiguous
  available inputs; authoritative completion or conflicting finalized state
  prohibits modification. Intent, month or damage alone is not repair authority.
  Preserve W071 complete-but-unconfirmed reconciliation and completed historical
  partitions; refuse uncertain targets without mutation. This resolves Package 2's
  proof-authority blocker; implementation and software-scope closure are now
  complete as recorded above, with the explicit correction-validation exception.
  See [Decision 438](architecture_decisions.md#decision-438-interrupted-monthly-write-recovery-requires-durable-ingestor-journal-proof).
  Q024 remains OPEN; Package 1 stays complete, Decision 435 deferred and Decision
  437 exclusions unchanged.

  **Package 2 alias correction (CLOSED; independent re-audit PASS):**
  The independent audit of `f802b64307fbabe3b0ac86e3558cb4de9788d009` found a P2:
  monthly recovery could follow Windows directory junctions or hard-linked products
  and confirm writes to unrelated physical targets. StorageManager now shares one
  monthly-product path validator across history/readback, ordinary writing,
  authorized recovery and completion. It rejects aliased/non-directory ancestry,
  Windows reparse points, and non-regular or multiply linked product files before
  mutation. Complete product checks precede any recovery product write. Existing
  durable intent/completion, reconstruction, authorization and W071 confirmation
  mechanisms remain unchanged. The subsequent independent re-audit confirmed
  resolution; earlier developer-only evidence below remains distinct from the
  final audit and explicit skipped-ICC-validation exception recorded above.

  Developer checks reproduced all 12 junction/ancestor and hard-link cases as
  false success before the fix. The initial affected disposition/monthly run
  passed 35 methods. A final 11-method selection covered all five new regression
  methods, valid recovery and selected W071 dependencies: ten methods passed;
  the remaining method's two real-symlink subcases were skipped because Windows
  creation privilege was unavailable. Actual Windows junctions and hard links
  executed, including reconstruction and unchanged unrelated-target checks.
  These overlapping runs are not additive totals or physical crash/deployment
  validation; filesystem checks do not claim atomic exclusion of external
  processes changing paths between inspection and use.
- **Historical monthly retention (Decision 437, resolved architecturally):** Keep
  existing monthly partitioning. Never automatically delete old historical journal
  files. Operators own archival/deletion decisions; age, including more than two
  months, does not establish safety. Framework deletion-safety certification,
  safe-to-delete markers, automatic historical retirement and extra dependency
  tracking solely for historical deletion are not required or authorized. Existing
  operational safety and evidence/recovery obligations remain; this does not make
  evidence dispensable.

  **Deleting historical journal files may remove evidence required for recovery, reconciliation, or unresolved operational obligations, potentially causing framework errors or preventing recovery.**
- **Unavailable auditing (refusal boundary retained):** Package 2 refuses terminal
  disposal when required auditing cannot be established. No unaudited-deletion
  exception is accepted or required for this closure. Any future request to permit
  such an exception must return for architectural clarification.
- **Maintenance-history retirement (resolved architecturally; implementation
  deferred):** Decision 435 defines the conditions and retained operational
  guarantees for temporary maintenance-command/result/attempt history. Required
  administrator decisions, recovery attempts and outcomes must be durably
  preserved; no operation, safety obligation or resource protection may depend
  on retired details. Duplicate/conflict rejection, authorization relationships,
  unfinished-recovery reporting and restart reconstruction must remain effective
  under concurrency. Uncertainty retains history. No permanent/scientific deletion,
  additional journal retirement, new persistence, automatic recovery/reconnection
  or corrupted-journal terminal-loss procedure is authorized. No implementation
  mechanism or validation result is established here.
- **Broader memory retirement:** Minimum accepted-evidence/deduplication information
  outside the bounded maintenance-history clarification and genuine operational
  limits still require assessment. Unlimited unresolved work does not imply
  constant memory consumption.
- Application-wide unfinished-Session discovery/selection beyond trustworthy known
  participants, Session/application restoration, and unsupported recovery procedures
  remain deferred. Multiple unfinished Sessions may be reported only from existing
  trustworthy evidence; this does not establish a registry or restoration mechanism.

UTC write-time assignment is now accepted; no additional monthly-partition
configuration is introduced. Scientific/institutional retention remains
separate. Decision 437 makes historical archival/deletion operator-managed, without
framework safety certification. It does not implement historical deletion or
Decision 435's separate deferred in-memory retirement optimization.

### Blocks

* Accepted deferred Decision 435 maintenance-history retirement and broader Decision 353 temporary-memory retirement beyond the completed redundant-copy work remain unimplemented; these retain Q024's OPEN status.
* Decision 391 operational reconnection and application-wide discovery/restoration remain deferred; no unsupported recovery procedure is implicitly required or authorized.
* Decision 436 installation-wide deployment verification remains distinct from the CLOSED Slice 1 and Packages 1-2 software scopes; deployment limits are not software defect findings.
* Unidentified/conflicting interrupted targets and unavailable auditing require refusal, not new general repair or unaudited disposal. Decision 437 removes historical deletion-safety certification and deletion-only independence as blockers.

These questions do not block accepted known-Session journal recovery and must
not become Slice 27 or narrow Decisions 332-338 implementation requirements.
Q024-B's accepted service-specific execution boundaries do not authorize universal
or new automatic recovery, replay, retry, resumption, deletion, GUI implementation,
process supervision,
new Session states, or an additional recovery subsystem. Q022 retains deployment
configuration and discovery. Decisions 351-352 now accept startup reconciliation
and protected reservation handling without changing Decisions 287-294's node
authority. Ordinary failed-launch rollback is distinct from application restoration.
Q019 remains CLOSED in W050; the historical Slice 28 scope is unchanged.

Decision 300 accepts initialization cleanup confirmation before node release.
An unconfirmed cleanup protects the reservation. Decision 352 accepts independent
local-finalization/device-safety assessment and authorized Session-keyed release;
its supported startup reconciliation/reservation-protection integration is complete,
independently manually validated and independently re-audited PASS after correction
in W040. This does not implement automatic stale-reservation cleanup or application
restoration, and no automatic expiry, retry, leases, or new recovery service is
introduced.

---

## Q025: What low-level contracts implement scoped framework stop/kill and durable attempt evidence?

**Status:** RESOLVED architecturally by Decisions 313-321 and 323-326 - individual-service maintenance validated (W036); progressive two-phase coordinated shutdown validated and independently re-audited PASS (W037)

**November 23, 2026 status synchronization:** Phase 16's operational software
scope is CLOSED using W035-W038 independent validation/audits; see the
[closure assessment](framework_milestones.md#phase-16---operational-service-lifetime-and-framework-stopkill).
This does not close Q022/Q024 or their separately deferred implementation work.
The [dated G5 report](validated_workflows.md#november-23-2026-ubuntu-jetson-acquisition-and-sequential-execution)
adds real Ubuntu-Jetson camera acquisition and sequential Session execution.
M015 remains OPEN: dedicated Slice 28/Decision 302 independent validation/audit
closure is still unrecorded, and uninterrupted reuse of every instance was not
reported. Broader G5 remains OPEN; historical collection is unconfirmed following
the SSH signing error. Earlier Phase 16 open-status checkpoints below are historical.

### Accepted boundaries

Decisions 304-312 settle principal operational service lifetime, Controller-owned
coordination, participant-owned actions, scope protection, durable stop-attempt
identity, and the exact `completed`, `blocked`, `failed` attempt vocabulary.
Kill is operator-authorized continuation of a blocked attempt; declining it ends
that attempt as failed. These are not open ownership or lifecycle questions.
Session end does not automatically terminate operational services, and stop/kill
must not initiate collection, verification, transfer, or export.

Decision 323 specifies the existing Evidence Archive's stable deployment-scoped
`framework/evidence/` partition for framework evidence with `session_id=None`.
Exact persistent-evidence, intake-audit, and compilation-summary preservation
does not require a Session Record or fabricated Session binding. This resolves
the concrete archive-location dependency; it does not resolve Q019 or Q024 or
by itself establish implementation or validation.

Decision 354 now explicitly supersedes only that shared framework layout with
permanent calendar-month partitions. Current code has bounded UTC write-month
implementation independently validated/reviewed and CLOSED in W071; historical W036-W040 results
remain shared-layout validation, not monthly validation. Safe historical deletion
is not implemented and Q025's resolved boundaries are unchanged.

### Resolved low-level contracts

Existing RuntimeParticipant identities, Session associations, distributed
command/result envelopes, issuer-configured bounded result windows, and command
correlation are reusable mechanisms. Stop-attempt identity, explicit kill
authorization, and correlation with the original blocked attempt are accepted
requirements requiring implementation integration, not reopened ownership or
protocol questions.

1. Scope: general shutdown is Controller-coordinated; individual administrative
   maintenance targets its service independently. Existing participant identity,
   resource ownership, and protection of unrelated shared scopes remain
   authoritative (Decisions 314 and 316). Decision 325 requires explicit
   Session-independent RuntimeParticipant scope, not SessionConfig participants.
   The initial local survey is informational, not an all-or-nothing gate;
   actual blockers are evaluated sequentially when each stop command is issued.
2. Closeout: services own explicit directional dependencies, readiness/blockers,
   cleanup, and forced actions. Active Session obligations block orderly stop;
   confirmed binding release is independent of service termination (Decisions
   313-314 and 316).
3. Outcomes: pre-stop blockers produce blocked; incomplete shutdown, failed or
   unconfirmed force, and declined kill produce failed. Confirmed orderly closeout
   or authorized forced termination produces completed, without asserting that
   unresolved cleanup succeeded (Decision 315).
   Decision 325 distinguishes each participant's outcome from the overall attempt:
   a blocked service pauses the sequence and requires separate kill authorization;
   declining force after shutdown begins ends the overall attempt as failed.
   Already stopped services remain stopped without automatic restart or rollback.
4. Evidence: framework-level evidence may lack Session identity using minimally
   extended existing RuntimeEvidenceMessage, Ingestor, and Evidence Archive
   contracts; Session evidence retains real Session identity. No fabricated
   Session or separate evidence system is allowed (Decision 318).
5. Preservation: services submit required evidence, Ingestor confirms durable
   preservation, StorageManager completes its writes, and Controller stops last.
   Authorized kill preserves whatever the initiator can confirm (Decisions 317
   and 319).
   Decision 326 resolves the coordinated cleanup-evidence handoff: StorageManager
   and Controller perform actual `prepare_stop` cleanup and archive its results
   while Ingestor remains operational. The final archival checkpoint distinguishes
   completed actions from outstanding retirement obligations. Later retirement
   confirmations remain existing command/results, not newly archived evidence.
   This contract is implemented and validated in W037. Prepared orderly retirement
   checks complete current persistent-evidence and all-intake-audit coverage through
   commitment, including after asynchronous callbacks; incomplete coverage prevents
   confirmed retirement. This does not resolve Q019 or Q024.

All five narrowed architecture questions are resolved. Decision 323's framework
partition and individual-service administrative stop/kill/cancel now have narrow
implementation paths using existing runtime messages, journals, compilation,
and exact preservation checks. W036 records successful manual software validation
and final independent audit PASS for individual-service maintenance, including
Decision 324 closeout ordering. W037 separately records successful manual validation
and independent re-audit PASS for coordinated shutdown and its complete Evidence
Archive preservation guard. W038 records completed startup/returning-service
integration under Decisions 327-331, independent manual software validation, and
final independent re-audit PASS after correction of the two initial P2 findings.
The earlier checkpoint kept Phase 16 and M015 open. Phase 16 operational software
closure is now recorded in the November 23 update above; M015 remains OPEN.
Transport publication alone is not permanent persistence, and the framework
partition never requires a Session Record or fabricated Session binding.

### Boundaries

Q019 remains the separate Session-wide consumption/final Evidence Archive
coordination question. Q020, Q021, Q023, and Q024 remain open. Q017 stays resolved
by Decision 303; no completed Session is retroactively failed by later global
processing. Service supervision/configuration remain in Q022 and broader
configuration questions; restart recovery remains Q024. Accepted administrative
maintenance adds no permission infrastructure, remote OS process management,
framework-wide state machine, new Session state, automatic retry, or remote process
termination. W036 validates the narrow individual-service maintenance slice;
W035 remains limited to Session-binding release. W037 validates progressive
coordinated shutdown, not broader Phase 16 or M015 completion. Independent startup/returning-service
recognition does not resume interrupted Sessions, transfers, or messages.

---

The roadmap distinguishes accepted architecture from implemented milestones:

Phase 13 — Global StorageManager (Evidence)
Phase 14 — Global StorageManager (Finalized Scientific Data)
Phase 15 — Controller-owned Session Launch & Runtime Assembly (launch path and Decision 302 sequential reuse implemented; independent validation/audit and M015 closure pending)
Phase 16 — Operational Service Lifetime and Framework Stop/Kill — CLOSED within operational software scope on November 23, 2026 (W035-W038 independent validation/audits; see framework_milestones.md). Q019 remains CLOSED in W050. Q022, Q024, M015 and broader G5 remain OPEN; separately deferred recovery/memory retirement and later implementation slices retain their own status.
Phase 17 — Device Acceptance / Validation
Phase 18 — End-to-End Demo Architecture

Q022-A file-based installation configuration is accepted in Decisions 367-374 and
awaits implementation/verification. The broader Configuration Model remains future
work under Q008/Q022; its phase placement
is not reassigned by this Phase 16 decision synchronization.

Runtime artifact-transfer scheduling and monitoring remain future work under
Q021; they are not silently included in Slice 28 by the earlier roadmap label.
