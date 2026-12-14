# Validated Workflows

This document records the end-to-end workflows that have been implemented and validated by the public test suite.

Each workflow represents a complete vertical slice through one or more architectural boundaries.

The purpose of this document is to answer:

> **"What can the framework do today?"**

rather than:

- why the architecture is designed a certain way (see `architecture_decisions.md`)
- what architectural terms mean (see `glossary.md`)
- where code lives (see `code_map.md`)

As the framework grows, this document should evolve into a catalog of validated capabilities.

**Current architecture qualification (Decision 377):** Routine scientific
observations and per-observation metadata now belong in AcquisitionNode-local
scientific products regardless of size; Ingestor receives operational evidence
and manifests. The bounded node acquisition/operational-evidence replacement is
complete, independently validated and re-audited after correction in W053. Scientific
envelope workflows, including W051/W052, remain historical validated capabilities,
not mandatory routine-acquisition pathways. Their results and historical records
are unchanged; active evidence durability and Q019 archival guarantees remain.

Decision 378 requires clean replacement of obsolete collection and scientific-
envelope mechanisms, not indefinite legacy API compatibility. W051/W052 remain
historical validations, not a reason to retain superseded code. Necessary
operational/historical-readback responsibilities remain; the replacement's final
independent integration audit must verify preserved functionality and absence of
obsolete architecture. Owner-level Slice 3B replacement is complete after
correction, independent validation and corrective re-audit PASS (W054). W055 records
final combined Decision 377-378 implementation acceptance after functional audit
PASS and targeted correction of the sole clean-replacement P3. The initial failed
clean-replacement verdict remains recorded; the user and ICC accepted targeted
verification without another independent re-audit for that test-only cleanup.

The socket and acquisition-envelope workflows below remain valid historical demonstrations of implemented boundaries. They are not the accepted Phase 10 runtime transport architecture: Phase 10 adopts brokered NATS communication, keeps large scientific artifacts local during acquisition, and has not yet been implemented or validated.

---

# W001 - Session Lifecycle

## Purpose

Validate the Phase 1 runtime Session lifecycle.

## Workflow

```text
Session
    |
    v
created
    |
    v
initialize()
    |
    v
start()
    |
    v
stop()
    |
    v
complete()
```

## Validates

- Session lifecycle transitions
- lifecycle recording
- readiness gating
- cleanup
- normal completion

---

# W002 - Device Readiness

## Purpose

Validate the boundary between configuration, live devices, and Session readiness.

## Workflow

```text
DeviceDeclaration
        |
        v
DeviceAdapter
        |
        v
DeviceManager
        |
        v
DeviceReadinessSummary
        |
        v
Session.initialize()
```

## Validates

- Device declarations
- live adapters
- DeviceManager lifecycle coordination
- readiness aggregation
- Session readiness gating
- required vs optional devices

---

# W003 - Service Readiness

## Purpose

Validate that Session initialization consumes readiness summaries from framework services.

## Workflow

```text
InMemoryIngestor
        |
        v
ServiceReadiness
        |
        |
InMemoryStorageManager
        |
        v
ServiceReadiness
        |
        |
SynchronizationManager
        |
        v
ServiceReadiness
        |
        v
Session.initialize()
```

## Validates

- shared ServiceReadiness contract
- Session service readiness recording
- required service gating
- Session does not inspect service internals

---

# W004 - Acquisition Envelope Boundary

## Purpose

Validate the acquisition-to-ingestion boundary.

## Workflow

```text
DeviceManager
        |
        v
DeviceRecordCollection
        |
        v
Acquisition-side caller
        |
        v
AcquisitionRecordEnvelope
        |
        v
dict
        |
        v
AcquisitionRecordEnvelope
        |
        v
InMemoryIngestor
        |
        v
InMemoryStorageManager
```

## Validates

- DeviceManager does not know Ingestor
- acquisition-side caller creates envelopes
- envelope plain-data round trip
- Ingestor receives envelopes
- StorageManager stores accepted envelopes unchanged

---

# W005 - Phase 1 Session Time

## Purpose

Validate the ownership of Session Time.

## Workflow

```text
SynchronizationManager
        |
        v
start()
        |
        v
session_time_s
        |
        v
Acquisition-side caller
        |
        v
records
        |
        v
AcquisitionRecordEnvelope
        |
        v
Ingestor
        |
        v
Storage
```

## Validates

- SynchronizationManager owns Session Time
- adapters do not assign Session Time
- acquisition-side caller attaches Session Time
- Ingestor preserves Session Time
- Storage preserves Session Time

Phase 11 clarifies the current ownership behind this earlier Phase 1 workflow:
SynchronizationManager remains the sole Session Time owner, and AcquisitionNode
now fulfills the former acquisition-side caller role by attaching framework
scientific timing. DeviceAdapters do not know Session Time or apply timing
mappings. This clarification does not claim Phase 11 synchronization behavior
has been implemented or validated.

---

# W006 - Session Acquisition Lifecycle

## Purpose

Validate the complete Phase 1 acquisition workflow.

## Workflow

```text
Session created
        |
        v
Device declarations
        |
        v
Live DeviceAdapters
        |
        v
DeviceManager
        |
        v
Device readiness
        |
        v
Service readiness
    +-- Ingestor
    +-- Storage
    +-- SynchronizationManager
        |
        v
Session.initialize()
        |
        v
Session.start()
        |
        v
SynchronizationManager.start()
        |
        v
session_start event
        |
        v
AcquisitionNode
        |
        v
run_one_iteration()
        |
        v
DeviceRecordCollection
        |
        v
AcquisitionRecordEnvelope
        |
        v
dict round-trip
        |
        v
InMemoryIngestor
        |
        v
InMemoryStorageManager
        |
        v
SynchronizationManager.stop()
        |
        v
session_stop event
        |
        v
Session.stop()
        |
        v
Session.complete()
```

## Validates

- Session lifecycle
- device readiness
- service readiness
- Session Time ownership
- session_start acquisition evidence
- bounded acquisition
- acquisition envelope boundary
- envelope serialization boundary
- ingest auditing
- storage boundary
- session_stop acquisition evidence
- normal session completion

---

# W007 - AcquisitionNode Bounded Execution

## Purpose

Validate that AcquisitionNode owns bounded acquisition-side execution without owning Session lifecycle.

## Workflow

```text
Session.initialize()
        |
        v
Session.start()
        |
        v
AcquisitionNode.start_runtime()
        |
        v
session_start envelope
        |
        v
AcquisitionNode.run_one_iteration()
        |
        v
DeviceManager.collect_records()
        |
        v
AcquisitionRecordEnvelope
        |
        v
dict round-trip
        |
        v
InMemoryIngestor
        |
        v
InMemoryStorageManager
        |
        v
AcquisitionNode.stop_runtime()
        |
        v
session_stop envelope
        |
        v
Session.stop()
        |
        v
Session.complete()
```

## Validates

- AcquisitionNode receives already-created runtime collaborators
- AcquisitionNode starts and stops Session Time through SynchronizationManager
- AcquisitionNode creates session_start and session_stop acquisition evidence
- AcquisitionNode runs bounded synchronous acquisition iterations
- AcquisitionNode attaches Session Time, monotonic AcquisitionNode local time, and `runtime_timestamped` status to rows it timestamps
- Controller hands active Experiment identity and canonical start Session Time to AcquisitionNode separately from the runtime health mapping
- AcquisitionNode derives Experiment Time only while that Experiment context is active
- DeviceAdapter-produced rows remain unaware of Session Time, Experiment Time, and timing mappings
- SynchronizationManager creates, replaces, retires, and exposes immutable active mappings per AcquisitionNode
- SynchronizationManager preserves mapping creation, replacement, and retirement evidence in memory
- MappingUpdateEvidence converts to the existing durable RuntimeEvidenceMessage boundary with evidence type `mapping_update_evidence` and its complete plain-data payload
- AcquisitionNode passively replaces its active mapping reference without creating, validating, or applying mapping mathematics
- acquired rows retain Slice 1 timing fields without a per-row mapping identifier
- AcquisitionNode sends envelopes through the plain-data boundary
- Session lifecycle remains separate from acquisition execution

---

# W008 - Persistent JSONL Storage

## Purpose

Validate that accepted acquisition envelopes can cross the StorageManager persistence boundary and be read back from JSONL.

## Workflow

```text
AcquisitionNode
        |
        v
AcquisitionRecordEnvelope
        |
        v
InMemoryIngestor
        |
        v
PersistentStorageManager
        |
        v
accepted_records.jsonl
        |
        v
AcquisitionRecordEnvelope
```

## Validates

- StorageManager remains the persistence boundary
- JSONL is the v1 storage backend
- accepted envelopes are stored as plain-data dictionaries
- stored envelopes read back as AcquisitionRecordEnvelope objects
- ingest audit remains separate from acquisition records
- session_time_s and device-local timing fields are preserved

---

# W009 - Persistent Session Record Finalization

## Purpose

Validate that a completed Session can be finalized into a durable v1 Session Record evidence package.

## Workflow

```text
Session.complete()
        |
        v
finalization caller gathers evidence
        |
        v
PersistentStorageManager.write_session_record()
        |
        v
session_record.json
        |
        v
PersistentStorageManager.read_session_record()
```

## Validates

- finalization code gathers evidence from existing owners
- SessionConfig is preserved as accepted configuration evidence
- Session lifecycle and readiness evidence are preserved
- accepted acquisition envelopes are included in the Session Record
- ingest audit evidence is included separately from acquisition envelopes
- final session status and cleanup evidence are preserved
- StorageManager writes evidence without becoming a Session lifecycle owner

---

# W010 - Local Cross-Process JSONL Handoff

## Purpose

Validate that acquisition-side and ingestion/storage-side demo code can run in separate local shell processes without sharing live runtime objects.

## Workflow

```text
writer shell process
        |
        v
plain-data AcquisitionRecordEnvelope dictionaries
        |
        v
handoff.jsonl
        |
        v
reader shell process
        |
        v
AcquisitionRecordEnvelope.from_dict()
        |
        v
InMemoryIngestor
        |
        v
PersistentStorageManager
        |
        v
accepted_records.jsonl
```

## Validates

- a local JSONL handoff file can act as a demo process boundary
- acquisition-side code emits plain-data envelopes
- ingestion/storage-side code reconstructs envelopes without live acquisition objects
- Ingestor creates audit evidence for each received envelope
- StorageManager writes accepted envelopes to persistent JSONL
- session_start, stream-like, event-like, and session_stop records preserve session_time_s

---

# W011 - Localhost Socket Envelope Transfer

## Purpose

Validate that acquisition-side and ingestion/storage-side demo code can communicate live over localhost without sharing runtime objects.

## Workflow

```text
socket sender shell process
        |
        v
newline-delimited JSON AcquisitionRecordEnvelope dictionaries
        |
        v
localhost TCP socket
        |
        v
socket receiver shell process
        |
        v
AcquisitionRecordEnvelope.from_dict()
        |
        v
InMemoryIngestor
        |
        v
PersistentStorageManager
        |
        v
accepted_records.jsonl
```

## Validates

- live local process-to-process envelope transfer
- no live DeviceAdapter, DeviceManager, AcquisitionNode, or Session object crosses the boundary
- receiver reconstructs envelopes through the public plain-data API
- Ingestor creates audit evidence for received envelopes
- StorageManager writes accepted envelopes to persistent JSONL
- session_start, stream-like, event-like, and session_stop records preserve session_time_s

---

# W012 - OpenCV Camera Metadata Adapter

## Purpose

Validate that a concrete SDK-backed camera adapter can participate in the existing acquisition path without storing image data.

## Workflow

```text
SeeedIMX219OpenCVCameraAdapter
        |
        v
DeviceManager.collect_records()
        |
        v
DeviceRecordCollection
        |
        v
AcquisitionNode
        |
        v
AcquisitionRecordEnvelope
        |
        v
InMemoryIngestor
        |
        v
PersistentStorageManager
        |
        v
accepted_records.jsonl
```

## Validates

- a concrete OpenCV-backed adapter uses the existing DeviceAdapter lifecycle
- camera frames are reduced immediately to lightweight metadata records
- image arrays and encoded image bytes are not placed in acquisition envelopes
- DeviceManager collects metadata records without creating envelopes
- AcquisitionNode attaches session_time_s
- StorageManager persists metadata records through the existing JSONL boundary
- the OpenCV capture is released during adapter shutdown

---

# W013 - OpenCV Camera Metadata Over Localhost Socket

## Purpose

Validate through the automated public test suite that the framework acquisition
path can feed the live localhost socket boundary using deterministic FakeCV2
camera input.

## Workflow

```text
FakeCV2
        |
        v
SeeedIMX219OpenCVCameraAdapter
        |
        v
DeviceManager
        |
        v
AcquisitionNode
        |
        v
newline-delimited JSON socket
        |
        v
demo_socket_ingestor_receiver.py
        |
        v
InMemoryIngestor
        |
        v
PersistentStorageManager
```

## Validates

- the socket sender can use fake OpenCV locally without physical camera hardware
- the concrete OpenCV adapter participates through DeviceManager and AcquisitionNode
- AcquisitionNode creates session_start, camera metadata, and session_stop envelopes
- camera image arrays and encoded image bytes do not cross the socket boundary
- receiver-side Ingestor and StorageManager persist accepted metadata envelopes unchanged

This workflow does not claim automated real-hardware validation. The successful
manual MSMF laptop-webcam run is recorded separately in
`docs/local_cross_process_demo.md`.

---

# W014 - Simulated Remote AcquisitionNode Readiness

## Purpose

Validate one explicitly identified, simulated remote AcquisitionNode sending a
bounded Session to a computer-side Ingestor without defining final transport.

## Workflow

```text
simulated remote AcquisitionNode
        |
        v
AcquisitionNodeReadiness
        |
        v
DeviceManager + fake DeviceAdapter
        |
        v
AcquisitionRecordEnvelope with source_node_id
        |
        v
provisional TCP socket
        |
        v
computer InMemoryIngestor
        |
        v
computer PersistentStorageManager
```

---

Public GitHub repository
        ↓
git clone on Jetson
        ↓
uv project environment
        ↓
framework imports
        ↓
full test suite
        ↓
Phase 2 remote tests

---


## Validates

- node, session, and role identity are explicit readiness evidence
- existing device and service readiness contracts are aggregated rather than replaced
- the Phase 2 demo caller does not start acquisition when required readiness fails
- source_node_id survives the plain-data and process boundary
- Session Time survives transfer unchanged
- computer-side Ingestor audit and JSONL persistence occur
- acquisition cleanup completes after the bounded run
- refused connections produce one demo-local sender failure JSONL record and a nonzero exit
- no retry, replay, buffering, or final transport architecture is introduced

---

# W015 - Jetson-to-Computer Remote Acquisition

## Purpose

Record the first successful manual validation across two physical machines: an
NVIDIA Jetson Orin AcquisitionNode and a Windows ingestion/storage computer.

This is distinct from W011 localhost transfer and W014 simulated remote
validation on one computer.

## Workflow

```text
Jetson Orin
        |
        v
AcquisitionNode
        |
        v
DeviceManager + fake DeviceAdapter
        |
        v
SynchronizationManager
        |
        v
AcquisitionRecordEnvelope
        |
        v
plain-data socket transfer over Wi-Fi
        |
        v
Windows computer socket receiver
        |
        v
InMemoryIngestor
        |
        v
PersistentStorageManager
        |
        v
JSONL persistence
```

## Validates

- the sender and receiver run on two physical machines
- the Jetson connects successfully to the Windows receiver over Wi-Fi
- three envelopes are transmitted, received, and stored
- three ingest audit records are created
- source_node_id, session_id, and source_device_id survive transfer
- Session Time survives transfer unchanged
- sender cleanup completes successfully
- sender connection failure remains covered separately by demo-local JSONL evidence and a nonzero exit

This is a manual hardware/runtime validation, not an automated test-suite claim.

---

# W016 - Jetson USB Camera to Computer Ingestor

## Purpose

Record the first successful two-machine validation using a real USB camera on
an NVIDIA Jetson, the real OpenCV/V4L2 backend, and a Windows computer Ingestor
and StorageManager.

This is distinct from W013's automated FakeCV2 socket workflow, the manual MSMF
laptop-webcam validation, and W015's Jetson fake-adapter transfer.

## Workflow

```text
Jetson USB camera (/dev/video2)
        |
        v
OpenCV / V4L2
        |
        v
SeeedIMX219OpenCVCameraAdapter
        |
        v
DeviceManager
        |
        v
AcquisitionNode
        |
        v
AcquisitionRecordEnvelope
        |
        v
plain-data socket transfer over Wi-Fi
        |
        v
Windows computer socket receiver
        |
        v
InMemoryIngestor
        |
        v
PersistentStorageManager
        |
        v
JSONL persistence
```

## Validates

- a real USB camera on the Jetson is acquired through OpenCV/V4L2
- three envelopes are transmitted, received, accepted, and stored
- three ingest audit records are created
- session_start, camera_frame_metadata, and session_stop evidence persist
- two camera metadata records preserve frame shape, dtype, frame index, read status, and V4L2 backend identity
- session_time_s and device_local_time survive remote transfer
- no image arrays or encoded image payloads cross the socket boundary

This is a manual hardware/runtime validation, not an automated test-suite claim.

---

# W017 - AcquisitionNode Stream Batching v1

## Purpose

Validate count-based and Session-Time-age batching of continuous stream rows
inside AcquisitionNode without changing the envelope, ingestion, or storage
boundaries.

## Workflow

```text
DeviceManager.collect_records()
        |
        v
timestamped stream rows
        |
        v
AcquisitionNode private pending batch
        |
        +-- max_records reached --> AcquisitionRecordEnvelope
        |
        +-- max_batch_age_s reached --> AcquisitionRecordEnvelope
        |
        +-- partial batch at stop --> AcquisitionRecordEnvelope
        |
        v
InMemoryIngestor
        |
        v
InMemoryStorageManager
```

## Validates

- batching configuration comes from SessionConfig.acquisition_configuration
- type_1 batches stream rows by configured max_records
- optional max_batch_age_s flushes partial batches using SynchronizationManager Session Time
- invalid count and age settings disable only their own flush condition
- count-flush leftovers begin a new Session Time age window
- full envelopes contain exactly max_records rows
- partial rows remain pending until stop
- pending rows flush before session_stop evidence
- non-stream records continue through the immediate envelope path
- missing or invalid batching configuration preserves immediate collection behavior
- Ingestor and StorageManager continue receiving ordinary AcquisitionRecordEnvelope objects

---

# W018 - Continuous Batched Stream Demo

## Purpose

Manually validate existing AcquisitionNode batching with larger deterministic
fake streams and persistent JSONL readback.

## Workflow

```text
ContinuousFakeStreamAdapter
        |
        v
DeviceManager
        |
        v
AcquisitionNode count/Session-Time-age batching
        |
        v
AcquisitionRecordEnvelope
        |
        v
InMemoryIngestor
        |
        v
PersistentStorageManager
```

## Validates

- 1,200 fast records produce stream envelope sizes 500, 500, and 200
- 5 slow records produce age-triggered stream envelope sizes 2, 2, and 1
- the final partial batch in each scenario flushes at stop
- both scenarios use deterministic SynchronizationManager-compatible Session Time without sleeping
- each scenario persists session_start, three stream envelopes, and session_stop as JSONL

This is a manual quality/demo validation, not an additional automated test.

---

# W019 - Controller v1 Sequential Session Orchestration

## Purpose

Validate that Controller v1 replaces manual sequencing for one bounded Session while existing components retain ownership of lifecycle, runtime execution, evidence, ingest audit, and persistence.

## Normal Workflow

```text
create_session
        |
initialize_session
        |
start_session
        |
run_one_iteration
        |
stop_session
        |
finalize_session
        |
completed
```

## Validates

- Controller uses `AcquisitionNode.start_runtime()` and `stop_runtime()`
- Session enters running only after runtime start succeeds
- normal stop preserves `session_stop` evidence and moves Session to stopping
- historical Controller v1 Session Record persistence uses a stopping-state write followed by a completed-state update
- historical successful finalization leaves a completed Session and durable completed evidence

## Validated Failure Scenarios

- a pre-running runtime start failure leaves the Session failed without passing through running
- AcquisitionNode failed status during an iteration produces a failed command result, cleanup-capable runtime stop, and failed Session outcome
- runtime stop failure produces a failed command result and failed Session outcome
- failure of the first Session Record write leaves the Session failed rather than completed

These tests validate sequential command outcomes only. They do not define Experiment orchestration, abort semantics, retry, asynchronous execution, multi-session control, or distributed orchestration.

This preserves the original Phase 4 validation claim. Current Phase 13
finalization writes the separate Evidence Archive and final Session Record before
`Session.complete()`. W019 does not establish that the current final record is a
post-completion terminal snapshot; that representation remains for separate
review, and Q019's evidence-consumption coordination remains open.

---

# W020 - Canonical Experiment Lifecycle Evidence

## Purpose

Validate the first Controller-owned, Session-scoped Experiment lifecycle evidence path without implementing protocol execution, expected participants, Validation, or Experiment-scoped health.

## Workflow

```text
running Session + active Acquisition Runtime
        |
Controller.start_experiment(experiment_id, details=None)
        |
Session-owned experiment_start evidence
        |
Controller.stop_experiment(experiment_id, details=None)
        |
Session-owned experiment_stop evidence
        |
historical Controller v1 two-step Session Record finalization
```

## Validates

- Experiment start is rejected before Session running
- Experiment stop is rejected when no Experiment is active
- starting a second Experiment while one is active is rejected without implicitly switching Experiments
- stopping an Experiment ID other than the active Experiment is rejected
- after the active Experiment stops, a different Experiment may start and stop normally
- canonical evidence includes `experiment_id`, `event_type`, Session Time when supplied, sequence, and optional details
- stopping an Experiment does not stop the Session or Acquisition Runtime
- persistent Session Record finalization includes canonical Experiment lifecycle evidence
- no device commands, participant enforcement, Validation, protocol execution, or AcquisitionNode-owned Experiment lifecycle are introduced

**Current architecture clarification:** The diagram records the historical
canonical lifecycle workflow, not the full current `start_experiment()`
signature or preparation path. Slice 20 adds scientific-output preparation
before canonical start. Decision 239 requires confirmed successful required
preparation and persistent `experiment_start_rejected` evidence for pre-start
rejection, not `experiment_fail`. Its optional-preparation and missing-result
rules are now implemented in Slice 21 but are not validated by this historical
W020 workflow. W030 separately records the completed Slice 21 manual validations
and independent audit reassessment.

---

# W021 - Persistent Experiment Descriptors

## Purpose

Validate that each Experiment receives one Session-owned scientific descriptor, separate from its lifecycle evidence.

## Validates

- first start creates one descriptor from `experiment_id` and caller-supplied `details`
- stopping an Experiment does not duplicate or replace its descriptor; repeating its configuration requires a new Experiment identity
- different Experiments receive distinct descriptors
- ordered Expected Participant declarations survive plain-data round trip and Session Record persistence
- Expected Participant evidence preserves `participant_id`, `participant_type`, `expected_contribution`, and `required`
- lifecycle evidence continues to record every successful start and stop
- persistent Session Record finalization includes Experiment descriptors
- descriptors do not bind, own, start, stop, validate, enforce, or otherwise manage live runtime resources
- descriptors do not introduce protocol schemas, lifecycle state, or timestamps

**Architecture clarification:** Earlier validation permitted same-identity
restart. Decision 238 now requires a new Experiment
identity for every execution after a terminal outcome, even without recorded
data. It supersedes that restart assumption, not the historical validation
record. Session/Controller terminal-identity enforcement is now covered by
automated tests, including metadata-only executions and new-identity repeats.
The user reported Step 4 manual validation complete; the comprehensive Slice 20
audit subsequently identified data-integrity defects. Corrective regression
tests cover partial-data preservation, frame associations, and JSONL accounting.
Slice 20 is now complete following corrective work, four successful independent
manual software validations, automated regression tests, and the reported
Jetson scientific-camera acquisition and visual inspection recorded in W029.

**Slice 21 clarification:** Decision 239 does not add rejection history to
Session or convert a rejected preparation attempt into an Experiment execution.
The current start path prepares outputs before ensuring the descriptor and
recording canonical start. Rejection evidence belongs to the existing
runtime Evidence Archive, separate from descriptors and lifecycle evidence.
W021's historical descriptor validation does not validate Slice 21; W030
separately records its completed validation.

---

# W022 - Experiment-Scoped Acquisition Health Scope

## Purpose

Validate that AcquisitionNode applies its existing acquisition-health algorithm only to live sources explicitly present in the active Experiment runtime health mapping.

## Validates

- without an active Experiment runtime mapping, no participant-scoped acquisition-health evaluation occurs
- an active mapping evaluates only its mapped live source IDs
- the active mapping, rather than DeviceDeclaration, supplies each mapped source's Experiment-specific acquisition-health policy assignment
- Session-ready but unmapped sources are ignored
- mapped sources retain the existing first-record grace-window algorithm and evidence
- missing expected evidence produces an `ExperimentScopedHealthObservation` with Experiment, source, participant, contribution, policy, required status, Session Time, and audit details
- observations are inspectable on AcquisitionNode and cross the existing acquisition-envelope evidence path
- observations do not mark AcquisitionNode failed or stop Acquisition Runtime
- runtime mappings remain runtime-only and are not added to Experiment descriptors or Session Records
- no identifier inference or participant binding is introduced

---

# W023 - Acquisition-Health Observation and Policy Definition

## Purpose

Validate that Experiment-scoped health conditions remain evidence and that acquisition-health policy definitions are inspectable plain data rather than executable consequence behavior.

## Validates

- `ExperimentScopedHealthObservation` preserves detected condition evidence without assigning an operational consequence
- `AcquisitionHealthPolicy` round-trips its policy identifier, explicit evaluation parameters, and observation-to-consequence-label interpretation mapping
- policy validation accepts only supported evaluator observation names
- consequence labels are restricted to the accepted vocabulary
- policy definitions do not execute warnings, failures, Controller actions, notifications, retry, or recovery
- policy assignment remains authoritative on `ExperimentRuntimeHealthMapping`, not `DeviceDeclaration`

---

# W024 - Immediate Acquisition-Health Policy Interpretation Evidence

## Purpose

Validate the runtime evidence chain from Session-configured policy definition through Experiment-scoped assignment, Health Observation, and immediate policy interpretation.

## Validates

- `SessionConfig` owns serializable `AcquisitionHealthPolicy` definitions
- policies use named rule-specific `evaluation_rules` rather than legacy raw dictionaries
- `ExperimentRuntimeHealthMapping` assigns a configured policy by `policy_id`
- AcquisitionNode evaluates the assigned `first_evidence` rule for mapped live sources
- each emitted `ExperimentScopedHealthObservation` receives a runtime-unique `observation_id`
- exactly one immediate `HealthInterpretationEvidence` references that ID through `originating_observation_id`
- configured interpretation labels are preserved
- a missing interpretation entry produces `uninterpreted`
- observation and interpretation evidence cross the existing acquisition-envelope path
- interpretation evidence does not stop Acquisition Runtime or mark AcquisitionNode failed
- no Controller action, lifecycle consequence, retry, recovery, notification, or orchestration is introduced

---

# W025 - Evidence-Only Controller Action Decisions

## Purpose

Validate that Controller maps explicitly presented Health Interpretation Evidence to one inspectable action decision without executing framework consequences.

## Validates

- `Controller.process_health_interpretation()` accepts exactly one explicitly supplied interpretation record
- each presentation records and returns exactly one `ControllerActionDecision`
- informational and uninterpreted evidence map to `record_only`
- warning evidence maps to `record_warning`
- recoverable-failure evidence maps to `record_recoverable_failure`
- Experiment-failure evidence maps to `experiment_fail`
- Session-failure evidence maps to `session_fail`
- decisions preserve Session, Experiment, source, policy, interpretation, and originating-observation provenance
- Controller exposes decisions in presentation order through a read-only tuple
- `record_only`, `record_warning`, `record_recoverable_failure`, and `operator_required` execute successfully without lifecycle mutation
- no polling, callback, delivery mechanism, retry, recovery, notification, aggregation, or distributed orchestration is introduced

---

# W026 - Controller Failure-Decision Execution

## Purpose

Validate Phase 8b execution of Experiment- and Session-failure ControllerActionDecisions through existing lifecycle owners.

## Validates

- `Controller.execute_controller_action_decision()` executes accepted failure decisions explicitly
- `experiment_fail` decisions record canonical `experiment_fail` Session-owned evidence
- Experiment failure ends the active Experiment and clears Controller and AcquisitionNode runtime health mappings
- Experiment failure leaves Session and Acquisition Runtime running
- `session_fail` decisions use the existing runtime cleanup and failed-Session path
- Session failure stops and shuts down devices through existing cleanup behavior
- normal `experiment_stop` remains normal completion evidence
- `experiment_abort` and generic Experiment end reasons are not introduced
- no notification, retry, recovery, distributed delivery, aggregation, polling, callback, or event bus is introduced

---

# W027 - Brokered NATS Runtime Communication

## Purpose

Manually validate the first real brokered runtime path against a local JetStream-enabled NATS server without changing domain ownership or introducing communication recovery behavior.

## Workflow

```text
Controller communication client
        |
RuntimeCommandMessage through JetStream
        |
AcquisitionNode communication consumer
        |
existing start_runtime / run_one_iteration / stop_runtime behavior
        |
RuntimeCommandResultMessage through JetStream
        |
Controller command-result consumer

AcquisitionNode RuntimeEvidenceMessage
        |
JetStream evidence stream
        |
Ingestor runtime-evidence intake and audit

RuntimeTelemetryMessage
        |
Core NATS only
        |
monitoring subscriber
```

## Validates

- command, command-result, and evidence messages use their separate accepted JetStream streams
- one Session-scoped AcquisitionNode consumer receives and executes `start_runtime`, `run_one_iteration`, and `stop_runtime`
- three commands produce three successful explicit command results
- JetStream publication acknowledgement remains separate from command success
- duplicate detection remains local and keyed by `command_id`
- one durable runtime evidence message reaches separate Ingestor evidence intake and audit
- expected runtime participants persist in SessionConfig and distributed readiness uses existing readiness evidence
- required NATS communication readiness participates in the existing Session initialization gate
- failed durable publication reports `DurablePublicationError` context without retry, buffering, or local persistence
- Controller and Ingestor independently consume the same durable health-interpretation evidence without relay or republish
- Controller uses its existing `process_health_interpretation()` behavior for distributed decision-relevant evidence
- one transient telemetry message crosses Core NATS without a JetStream telemetry stream
- telemetry remains non-authoritative and produces no lifecycle or persistence effects
- artifact manifests use `RuntimeEvidenceMessage` and `LAB_EVIDENCE` as lightweight artifact-level evidence
- Ingestor audits artifact manifests without treating them as acquisition envelopes
- artifact bytes do not cross NATS and no artifact-transfer backend is introduced
- unique demo Session identity and Session-scoped command consumption prevent stale cross-Session replay
- one group command intent fans out to configured members of one explicit component group, with one result per executing target
- the issuer aggregates returned group results and records missing expected readiness responses as unresolved rather than failed
- NATS and target components do not aggregate group outcomes
- Session Time and lifecycle behavior remain owned by existing domain components
- no reconnect, retry/replay policy, buffering architecture, broker/target-side aggregation, artifact transfer, clock synchronization, or new lifecycle semantics are introduced

The brokered command, readiness, group-command, unresolved-outcome, independent evidence-consumer, artifact-manifest, and telemetry paths were manually validated against a real local JetStream server. This remains a manual validation rather than an automated live-server test required by the normal test suite.

The artifact-manifest bullets above validate the Phase 10 transport and intake path only. Phase 12 Decisions 178-218 assign authoritative local ArtifactManifest ownership to LocalStorageManager, whose local stream lifecycle is now implemented separately. This historical brokered workflow does not validate local scientific collection or HDF5 persistence.

---

# W028 - Persistent Runtime Evidence in Evidence Archive

## Purpose

Validate that Controller finalization gathers Ingestor-owned durable runtime evidence and runtime-evidence audit records into the separate Phase 13 Evidence Archive without changing acquisition-envelope storage.

## Validates

- accepted `RuntimeEvidenceMessage` records persist in `evidence/runtime_evidence.jsonl`
- `RuntimeEvidenceAuditRecord` intake evidence persists separately in `evidence/ingest_audit.jsonl`
- artifact manifests remain lightweight runtime evidence and introduce no artifact bytes or transfer behavior
- accepted acquisition envelopes and their ingest audit remain unchanged and separate
- StorageManager writes evidence supplied by the finalization caller without taking runtime-evidence ownership
- no Session or Experiment lifecycle semantics, retry, replay, reconnect, or buffering behavior changes

This workflow validates persistence of the runtime-evidence representation. It does not validate the separately implemented Phase 12 LocalStorageManager, authoritative local ArtifactManifest lifecycle, or LocalStorageCompletionSummary, nor the future global collection path.

---

# W029 - Slice 20 Jetson Scientific Camera HDF5 Validation

**Status:** Completed - Slice 20

## Purpose

Record the user-reported successful end-to-end NVIDIA Jetson hardware validation
using `scripts/manual_opencv_camera_smoke.py`, separately from simulated tests.

## Workflow

```text
Controller
    -> AcquisitionNode
    -> DeviceManager
    -> OpenCVCameraAdapter
    -> LocalStorageManager
    -> finalized HDF5 artifact and ArtifactManifest
    -> closed acquisition resources
    -> HDF5 reopening and validation
    -> read-only recorded-frame visualization
```

Real camera frames remained local scientific data; they were not sent through
Ingestor. Canonical Experiment lifecycle, framework timestamp ownership, stream
preparation, local persistence, and manifest ownership retained their existing
boundaries.

## Hardware validation

The reported Jetson scientific acquisition passed with:

- 10-second acquisition
- 256 recorded frames
- frame shape `(480, 640, 3)` (640 x 480 pixels, three channels)
- frame dtype `uint8`
- frame indices 0-255
- successful HDF5 persistence and reopening
- finalized artifact and manifest
- `validation=PASS`

The subsequent visualization test also succeeded on the Jetson: recorded HDF5
frames were displayed and visually inspected using the existing script.

## Commands

Scientific acquisition and validation from the repository root:

```bash
python scripts/manual_opencv_camera_smoke.py 0 --scientific --duration 10 --width 640 --height 480 --output-dir ./camera_smoke_output
```

Scientific acquisition with post-validation visual inspection:

```bash
python scripts/manual_opencv_camera_smoke.py 0 --scientific --duration 10 --width 640 --height 480 --output-dir ./camera_smoke_output --show-frames
```

Separate read-only inspection of the resulting recording:

```bash
python scripts/manual_opencv_camera_smoke.py --view-hdf5 /path/to/recorded/frames.h5
```

Use the validated camera source/backend for the target Jetson; `0` is the script's
default camera index. Replace the illustrative recording path with the actual
`artifact_path` printed by acquisition. Visualization requires optional
Matplotlib. Without a graphical display it saves a PNG contact sheet beside the
recording; the reported Jetson run successfully displayed the frames.

## Software validation

- Four independent manual software validations passed.
- Full automated suite with optional Matplotlib dependencies: 284 passed.
- Supported Python 3.12 suite: 277 passed, seven optional rendering tests skipped.

Automated camera tests use simulated hardware and are not the Jetson hardware
validation. The hardware acquisition and subsequent visual inspection were
performed separately and reported by the user. These are recorded results, not
new test executions during this documentation update.

## Completion

Slice 20 is complete. At its closure, the next implementation phase remained
for the architecture chat to determine; this workflow introduces no new
architecture or future implementation requirements.

---

# W030 - Slice 21 Pre-start Experiment Preparation Failure

**Status:** Completed - Slice 21

## Purpose

Record three successful, user-reported independent manual IPython validations
using existing public framework workflows and test fixtures, the focused
automated audit results, and the subsequent independent audit reassessment.

## Workflow

```text
Required preparation and caller-collected remote outcomes
    -> Controller start gate
    -> confirmed required success: canonical experiment_start
    -> required failure or unresolved outcome: rejected command result
        -> persistent experiment_start_rejected RuntimeEvidenceMessage
        -> Ingestor intake, audit, and persistent evidence compilation
        -> StorageManager Evidence Archive writing
```

AcquisitionNode reports preparation outcomes; Controller orchestrates lifecycle
and Session records canonical lifecycle evidence. LocalStorageManager retains
stream, artifact, manifest, and local persistence diagnostic ownership.
Distributed preparation uses caller-managed orchestration: the caller collects
remote results through the existing communication boundary and supplies the
outcome to Controller. These validations are not a live NATS broker end-to-end
test and do not establish automatic remote preparation inside start_experiment.

## Manual IPython validation

Three independent scenarios passed:

1. **Required scientific preparation failure:** An unknown required scientific
   product rejected start without creating an active Experiment. The Session
   remained running; one persistent rejection matching the generated evidence
   was archived. No Experiment lifecycle events were recorded, and Session
   finalization succeeded.
2. **Optional preparation failure:** An optional service reported unavailable
   while required preparation succeeded. Experiment start succeeded without
   rejection evidence; normal experiment_start and experiment_stop events were
   recorded. The Session Record preserved the optional failure, and Session
   finalization succeeded.
3. **Missing required distributed response:** A required remote participant
   returned no preparation result. The supplied aggregate remained unresolved
   with the original command ID and unresolved reason preserved. Start was
   rejected without an active Experiment; the Session remained running.
   Exactly one matching rejection was archived, no Experiment lifecycle events
   were recorded, and Session finalization succeeded.

These are completed manual validations reported by the user, not proposed
tests or newly executed validations during documentation synchronization.

## Automated validation

The focused independent audit executed:

```text
python -B -m unittest tests.test_experiment_start_rejection tests.test_scientific_output_preparation tests.test_controller tests.test_nats_communication tests.test_experiment_scientific_finalization
```

Result: **62 tests passed.** The full suite was not rerun during the audit.
Automated tests are deterministic software checks, distinct from manual IPython
validation and live broker or camera hardware validation.

## Completion

Independent audit reassessment concluded CONDITIONAL PASS with documentation
synchronization as the only remaining closure requirement. That synchronization
is complete; Slice 21 is closed and M009 records the milestone.

Session Record failure diagnostics are legitimate under Decisions 073 and 226.
The complete rejection message currently appears twice within the Session
Record, while one matching message is archived. This is a minor, nonblocking
representation observation, not an architectural violation. Simplifying those
copies while retaining diagnostics and adding a composed distributed-preparation
test using existing NATS broker doubles are optional future improvements;
neither is required for closure. Additional live NATS validation is not required.

---

# W031 - Phase 14 / Slice 22 Artifact Collection Handoff

**Status:** Completed - Slice 22 (M010)

## Purpose

Record successful implementation, manual IPython validation, and independent
audit of Decisions 240-244 without claiming artifact-byte retrieval or global
collection.

## Workflow

```text
LocalStorageManager creates the artifact and authoritative initial manifest
    -> AcquisitionNode produces persistent artifact_manifest RuntimeEvidenceMessage
    -> existing local intake or NATS evidence publication to an independent Ingestor
LocalStorageManager finalizes the artifact and authoritative manifest
    -> AcquisitionNode produces finalized manifest evidence with the same identity
Ingestor retains runtime evidence
    -> Session-scoped compilation groups by artifact_manifest_id
    -> one complete finalized manifest per artifact when available
    -> otherwise initial manifest with missing_finalization_evidence=True
Controller.finalize_session()
    -> obtains the separate artifact_collection_handoff in command-result details
    -> preserves existing Evidence Archive and Session Record finalization behavior
```

LocalStorageManager remains the authoritative artifact and manifest owner.
Complete manifest serialization preserves Session, Experiment, AcquisitionNode,
and artifact identities. The handoff is separate from the Session Record and
Evidence Archive; no handoff persistence product or artifact-byte transfer is
introduced. Controller obtains information for later collection, not confirmation
that artifacts have been globally collected.

## Manual IPython validation

The implementation coordinator reported all five scenarios passing:

1. **Normal artifact lifecycle - PASS:** Initial and finalized manifest evidence
   preserved stable artifact identity. Compilation returned one entry containing
   the complete finalized authoritative manifest.
2. **Missing finalization - PASS:** Compilation retained the complete initial
   manifest, explicitly reported missing finalization, and invented no metadata.
3. **Controller integration and persistent outputs - PASS:** The finalization
   result exposed the correct Session/artifact handoff while existing Session
   Record and Evidence Archive outputs remained intact and separate.
4. **Explicit NATS publication with broker double - PASS:** Caller-managed local
   operations used explicit publication of newly produced initial/finalized
   evidence through the existing JetStream boundary. Repeated publication did
   not duplicate already successfully published messages on the same adapter.
5. **Subscribed-command publication with broker double - PASS:** The existing
   composed workflow exercised automatic publication after subscribed commands
   and independent Ingestor consumption. This interactively invoked an existing
   automated workflow; it was not independent live-broker validation.

Manual checks used existing fixtures and simulated devices. Broker doubles do
not establish live NATS connectivity or durability.

## Automated tests and independent audit

- Implementation full suite: **290 passed, seven optional rendering tests skipped**.
- Independent audit: **72 focused tests passed**.
- Audit verdict: **PASS**; Decisions 240-244 satisfied; no blocking defects found.

The focused audit command was:

```text
python -B -m unittest tests.test_artifact_collection_handoff tests.test_controller tests.test_experiment_start_rejection tests.test_scientific_output_preparation tests.test_nats_communication tests.test_experiment_scientific_finalization tests.test_storage
```

These are previously executed or reported results. No tests or manual validations
were run during this documentation closure. The full suite was not rerun during
the independent audit.

## Limitations and completion

Slice 22 and M010 are complete for the artifact collection handoff only.
No artifact-byte retrieval or global collection, live NATS validation, hardware
acquisition validation, Ingestor restart recovery, or diagnostic association/
compilation is included. Future Artifact Plane retrieval and restart-recovery
roadmap placement remain open questions.

**Later architecture clarification:** Decisions 276-280 place known-Session
Ingestor journal recovery in completed Slice 27 (M014), with independent manual
software validation and corrected targeted re-audit PASS recorded separately in W034.
This does not extend W031's historical validation or change its handoff semantics.
Application-wide recovery/journal lifecycle remain Q024; evidence drain remains Q019.

Additional real two-node coverage, manifest-specific publication-failure checks,
and malformed-manifest failure tests were nonblocking audit suggestions, not new
architectural requirements or prerequisites for closure.

---

# W032 - Phase 14 / Slice 24 Light Verification of Globally Copied Artifacts

**Status:** Completed - Slice 24 (M012)

## Purpose

Record implementation, final automated validation, six independent manual
IPython scenarios, and corrected independent re-audit PASS for Decisions 261-270.
This validates the software verification contract, not real Jetson/SSH-SFTP
deployment behavior. M011 remains open for that separate deployment validation.

## Workflow

```text
LocalStorageManager persists the authoritative artifact and ArtifactManifest
    -> existing Ingestor artifact-collection handoff
    -> Controller.collect_session_artifacts()
    -> StorageManager pulls one artifact per manifest through the Artifact Plane
    -> closes the temporary destination and publishes the deterministic global copy
    -> bounded, read-only verification of the completed global copy
    -> separate per-artifact retrieval and verification outcomes
    -> aggregate result returned without new Session lifecycle consequences
```

The current framework HDF5 contract applies when manifest details declare
`storage_format="hdf5"` and `external_artifact_path` is absent. External HDF5,
even with a compatible layout, and unsupported formats remain copied_unverified.
Checks use file accessibility/nonzero byte size, read-only HDF5 opening, embedded
artifact identity, shapes of the seven current datasets (`frames`,
`session_time_s`, `experiment_time_s`, `acquisition_node_local_time_s`,
`frame_index`, `timestamp_status`, `record_metadata_json`), and existing persisted
counts. Finalized manifest counts are compared only when authoritative finalization
evidence exists. Zero-record artifacts are valid; zero-byte files are not.

Retrieval failure has no verification outcome. HDF5 structural rejection without
underlying operational file-access failure is structurally_invalid; genuine
operational access/read failure preventing a conclusion is verification_failed.
Classification does not depend on a whitelist of HDF5 diagnostic strings.
Invalid or inconclusive verification preserves the completed copy. Aggregate
success requires every requested artifact to retrieve successfully and be verified;
empty collections retain the existing successful result.

## Independent manual IPython validation

All six independently designed scenarios were reported PASS:

1. **Normal current framework HDF5:** Retrieval succeeded, verification was
   verified, and aggregate succeeded was True. The deterministic copy existed,
   source and copied bytes were preserved, and no incomplete transfer remained.
2. **Valid zero-record HDF5:** Verification was verified and aggregate succeeded
   was True, distinguishing zero records from a zero-byte file.
3. **Three independent structural defects:** Missing required dataset, embedded
   identity mismatch, and dataset-length mismatch all copied successfully and
   were structurally_invalid. Aggregate succeeded was False, all copies were
   preserved, and artifact attempts remained independent.
4. **Invalid HDF5 versus operational failure:** Invalid bytes were
   structurally_invalid; simulated PermissionError was verification_failed.
   Both retrievals succeeded, both copies were preserved, and aggregate succeeded
   was False.
5. **Applicability boundary:** Unsupported JSONL and external HDF5 deliberately
   matching the current framework layout both copied successfully but remained
   copied_unverified, with aggregate succeeded False. Slice 23 external source
   selection remained intact.
6. **Missing finalization and independent retrieval failure:** Initial-only
   framework HDF5 verified using its valid embedded count despite a contradictory
   non-authoritative manifest count; no finalized count was invented. Another
   artifact's retrieval failed and received no verification outcome. Aggregate
   succeeded was False.

These were local framework software scenarios with simulated retrieval boundaries,
not real Jetson, SSH/SFTP server, or hardware acquisition validation.

## Automated validation

- Focused Slice 24 verification: **26 passed**.
- Slice 23 retrieval/handoff regressions: **21 passed**.
- Full suite: **340 run, 333 passed, 7 optional rendering skips, 0 failures**.
- The real current-layout corrupt-header regression also passed independently;
  it is included in the 26 focused tests, not an additional test in that count.
- Final test and independent reproduction processes exited normally with code 0;
  no native crash was observed in final validation.

These are previously executed/reported results. No tests, reproduction, or manual
validation were run during this documentation closure.

## Independent audit history

The initial independent audit returned **FAIL**: Decision 263 was partially
satisfied because a diagnostic-text whitelist misclassified the legitimate
corrupt-header diagnostic `bad byte number in an address` as verification_failed.

The correction removed that whitelist and classified failure by underlying I/O
provenance. A regression used a real current-layout artifact with a corrupted
HDF5 header. The targeted independent re-audit returned **PASS**, independently
reproducing the original diagnostic and confirming the public collection result:
retrieval success, structurally_invalid verification, and a preserved global copy.
Genuine operational failures remained verification_failed; verification remained
bounded/read-only, with no architectural expansion or regression.

Decision 263 is satisfied. No blocking or nonblocking implementation findings
remain from the final re-audit, and no further implementation change is required
before Slice 24 closure.

## Limitations and completion

Slice 24 and M012 are complete for Decisions 261-270's software contract.
M011 remains open pending real Jetson/SSH-SFTP deployment validation.
No checksum, full-file/scientific scan, arbitrary or external HDF5 validation,
scientific-correctness claim, repair, transformation, NWB conversion, retry,
replay, recovery, or new Session lifecycle policy is included.

Decision 303 subsequently resolves Q017: later global processing failure cannot
retroactively change a completed Session's lifecycle. This is an architecture
clarification, not additional validation performed for W032. Required
pre-completion cleanup/persistence and Q019 remain unchanged. Broader product/layout
contracts and
deeper verification remain open in Q020; durable operational evidence and
retry/resume remain in Q021, and source-existence/reachability policy in Q023.
Software closure does not resolve those future architectural questions.

---

# W033 - Phase 14 / Slice 25 Post-session Global Artifact Collection Evidence

**Status:** Completed - Slice 25 (M013)

## Purpose

Record completed implementation of Decisions 271-275, independent manual
software validation, correction of the initial audit's two blockers, and final
independent re-audit PASS. This validates the collection-evidence software
contract, not real Jetson/SSH-SFTP deployment or a Session-wide evidence drain.

## Workflow

```text
Controller.stop_session()
    -> scientific acquisition ends; Session is stopping; Session Time freezes
    -> await Controller.collect_session_artifacts_with_evidence()
    -> StorageManager independently retrieves and lightly verifies artifacts
    -> one compiled persistent RuntimeEvidenceMessage for the completed pass
    -> existing durable evidence publication
    -> generic Ingestor intake and persistent compilation when consumed
    -> Controller.finalize_session()
    -> existing Evidence Archive and final Session Record writing
    -> Session completion
```

StorageManager, not Controller, constructs and publishes
`global_artifact_collection_evidence` with `is_persistent=True`. The existing
envelope preserves Session and StorageManager source identity plus evidence ID.
Payload fields are only `started_at`, `finished_at`, and `artifact_results`.
The timestamps use ordinary operational wall-clock time and cover collection
and verification, not scientific Session/Experiment time.

Each attempted artifact result contains `artifact_manifest_id`, `experiment_id`,
`acquisition_node_id`, `artifact_type`, `collection_status`, `verification_status`,
`global_artifact_locator`, `file_size_copied`, and `failure_information`.
Identity/type come from the authoritative manifest/handoff. Collection uses
`success` / `failure`; verification independently uses `verified`,
`copied_unverified`, `structurally_invalid`, or `verification_failed`.
Failed retrieval has null verification, locator, and size. No aggregate evidence
status, duplicate manifest, invented unattempted result, or separate archive is
introduced. Empty completed passes publish one record with `artifact_results=[]`.

Collection while acquisition is running is rejected. Finalization rejects an
already-active collection/publication operation without waiting or lifecycle
mutation. Overlapping collection is rejected; the original operation's guard
is released in `finally` after success, failure, or cancellation. Ending an
individual Experiment does not initiate Session-wide collection. Collection
does not change acquisition/Experiment outcomes, local finalization, scientific
Session Time, or scientific Session-success policy.

## Independent manual IPython validation

The following results were reported from independent local software validation
using genuine framework objects/artifacts and simulated publication/retrieval
boundaries, not real Jetson, SSH/SFTP server, or live NATS validation:

1. **Scenario 1 - PASS: successful multi-artifact collection.** Two genuine
   framework HDF5 artifacts were attempted and appeared in exactly one persistent
   compiled publication. Both were success + verified with correct identities,
   locators, copied sizes, wall-clock bounds, and the three-field payload without
   aggregate evidence status. The broker first accepted without delivery, leaving
   zero Ingestor persistent records. Delivery of the same already-published message
   through the generic NATS/Ingestor callback produced one persistent record.
2. **Scenario 2 - PASS: mixed outcomes.** Retrieval failure for the first artifact
   yielded failure and null verification/locator/size. The second copied successfully
   but was structurally_invalid; its global copy remained present. Both were
   attempted and represented in one compiled evidence record.
3. **Scenario 3 - PASS: durable publication failure.** Retrieval/verification
   completed success + verified; one publication attempt raised
   DurablePublicationError without retry. The completed copy and correct copied
   size remained intact.
4. **Scenario 4 - PASS: acquisition-end/finalization boundary.** Running-Session
   collection was rejected. stop_session() froze scientific Session Time and
   entered stopping. An empty pass published one persistent record and left the
   Session stopping; later finalization completed without advancing Session Time.
   The broker deliberately did not deliver the publication, so Ingestor retained
   zero records and the archive contained no collection evidence. This demonstrates
   unresolved Q019; it does not establish a consumption guarantee.
5. **Scenario 5 - PASS: corrected P1.** A controlled publisher remained pending.
   finalize_session() returned `RuntimeError: Artifact collection/publication is
   in progress`; the Session remained stopping and scientific Session Time frozen.
   After release, collection succeeded, still leaving the Session stopping, and
   finalization then completed normally with Session Time still frozen.
6. **Scenario 6 - INCONCLUSIVE.** The initial P2 challenge wrapped the SFTP output
   rather than the actual temporary destination whose position the corrected code
   reads. This was an invalid failure-injection target, not failed implementation
   validation.
7. **Scenario 6B - PASS: corrected P2.** The first of two genuine framework HDF5
   artifacts used a temporary destination whose tell() raised OSError. It remained
   success + verified with null copied size and failure information; its copy
   was preserved. The second was still attempted, succeeded + verified, retained
   its copy, and reported size 91496. Both appeared in one evidence record and
   the aggregate collection remained successful.

## Automated validation

- Slice 25 focused tests: **18 passed**.
- Slice 23 retrieval/handoff regressions: **21 passed**.
- Slice 24 verification regressions: **26 passed**.
- Controller/communication/Evidence Archive regressions: **47 passed**.
- Full discovery: **358 total, 351 passed, 7 optional rendering skips, 0 failures**.

These are previously executed/reported implementation and independent re-audit
results. No tests, manual validation, or new audit were run during this closure.

## Independent audit history

The initial audit returned **FAIL** with exactly two blocking findings:

- **P1:** Finalization could overtake pending collection evidence publication.
  Controller-local active-operation protection now rejects finalization and
  overlapping collection, with deterministic release on success/failure/cancellation.
- **P2:** An unprotected destination Path.stat() for copied size could abort the
  pass before later attempts. Size now comes from the temporary output's byte
  position; supported position failures yield null size without changing actual
  outcomes, removing the copy, or stopping subsequent attempts.

Targeted manual validations passed. The final code-first independent re-audit
returned **PASS**, found P1 and P2 **FIXED**, and found Decisions 271-275
**SATISFIED**. No blocking finding, new blocking race, guard-cleanup defect,
public API signature change from the corrections, or Slice 23/24 regression
remained. The two existing public async collection APIs were assessed as
acceptable/minimal. No further implementation change was required for closure.

## Limitations and completion

Slice 25 and M013 are complete. M011 remains open pending real Jetson/SSH-SFTP
deployment validation; M012 remains complete.

**Q019 remains OPEN:** durable publication is not Ingestor consumption. The guard
only prevents finalization from overtaking an already-started collection/publication
operation. It does not prove that published evidence has been consumed/accepted
before archive compilation. The workflow above records generic archive inclusion
when evidence has been consumed; it does not promise automatic drain or delivery.

No consumer-ACK waiting, polling, sleeps/delays, expected-count assumptions, new
broker protocol, retry/replay/resume, background collection, checksum/deep
verification, new archive/transport, reconstruction/export, or new Session or
Experiment outcome policy was included in this historical validation. Decision 303
subsequently resolves Q017 by preserving completed Session lifecycle despite later
global processing failure; no new validation is claimed here. Closure does not
resolve Q019 or other deferred architecture.

---

# W034 - Phase 14 / Slice 27 Ingestor Crash Recovery and Handoff Reconstruction

**Status:** Completed - Slice 27 (M014)

## Purpose

Record the implemented and validated known-Session Ingestor recovery contract
of Decisions 276-280, including Decision 276's uncertain-durability clarification,
the initial audit FAIL, the minimal integrity correction, independent manual
validation, and final targeted independent re-audit PASS.

## Workflow

```text
RuntimeEvidenceMessage arrives at Ingestor
    -> validate identity/content and evidence_id deduplication
    -> append complete new message to the Ingestor recovery journal
    -> flush/fsync durable boundary reports success
    -> update normal accepted runtime-evidence working view
    -> application callback where applicable
    -> ACK broker delivery

Restart for the same known Session with an existing recovery journal
    -> validate/stage complete journal history
    -> omit/repair only a clearly interrupted final append
       (corrupt completed history fails startup instead)
    -> reconstruct normal accepted evidence and evidence_id deduplication knowledge
    -> journal/accept persistent ingestor_recovery_evidence through normal intake
    -> resume broker intake
    -> identical redelivery converges as already_accepted and is ACKed
```

Configure `InMemoryIngestor(session_id=..., recovery_journal_path=...,
component_id=...)` with an explicit known Session and caller-chosen path in an
existing parent directory. `NatsIngestorCommunication.subscribe_evidence()`
requires matching Session journal configuration. Legacy local in-memory use
remains separate from broker intake.

The journal contains complete accepted RuntimeEvidenceMessages, both persistent
and nonpersistent. It is temporary crash-recovery state, not the Evidence Archive,
Session Record, ingest audit, database, or a replacement for JetStream.
`compile_persistent_runtime_evidence()` still selects messages only through
`is_persistent`; journaling does not turn nonpersistent messages into permanent
evidence. Restored messages feed the existing
`compile_artifact_collection_handoff()` without a special reconstructed handoff.
Original intake-audit timestamps are not reconstructed; startup creates recovered
intake audit records at reconstruction time.

Same evidence_id and canonical content is already accepted: no new journal append,
working-state entry, or application callback, and broker redelivery is ACKed.
Conflicting same-ID content is an error, never an overwrite or successful ACK.

Reported append/durability failure prevents live accepted-state/audit update,
application callback, and ACK, and fails closed for further new intake until
restart. The durable outcome is uncertain: a reported failure does not prove
that complete bytes were lost. On restart, complete valid surviving journal
entries are authoritative, even after a prior reported fsync error. Genuine
interrupted final bytes may be removed; corrupt completed history is fatal.
Staging prevents exposure of a partially reconstructed working view.

Successful reconstruction generates one persistent `ingestor_recovery_evidence`
record for that startup through normal journaled acceptance. Its existing
envelope preserves Session/Ingestor identity; payload records recovered-entry
count before adding recovery evidence and ordinary operational wall-clock time,
not scientific Session Time or copies of recovered IDs/content.

## Independent manual IPython validation

These results were reported from independent software validation using the
current framework and actual NATS/Ingestor callback path with controlled delivery
and failure injection. They do not establish live JetStream server crash/recovery
or hardware deployment validation.

1. **Scenario 1 - PASS:** Journal-before-ACK on the NATS callback path. Injected
   durability failure produced no ACK, accepted working state, or acceptance
   audit; Ingestor became unready/fail-closed.
2. **Scenario 2 - PASS:** Crash-window/restart/redelivery convergence. Original
   evidence was reconstructed, recovery evidence generated, and identical
   redelivery ACKed as already_accepted without duplicate journal/application
   processing; persistence intent was preserved.
3. **Scenario 3 - PASS:** Clearly interrupted final append was omitted/repaired;
   completed corruption caused reconstruction failure, not partial continuation.
4. **Scenario 4 - PASS:** Conflicting same-ID content raised an error without ACK,
   journal/state replacement, or callback; original accepted content survived.
5. **Scenario 5 - PASS:** Restored initial/finalized artifact-manifest evidence
   produced the same Slice 22 handoff as uninterrupted operation; recovery
   evidence did not alter finalized-manifest selection.
6. **Original Scenario 6 - ARCHITECTURAL AMBIGUITY DISCOVERY:** Real fsync completed
   before the operation reported failure. Live acceptance/ACK correctly did not
   occur, yet complete valid bytes survived and were reconstructed on restart.
   Architecture review clarified Decision 276 in place, not through replacement
   or a new decision. This is neither a final PASS nor an implementation FAIL.
7. **Scenario 6R - PASS:** Under clarified Decision 276, failure reported after
   real fsync left no live state/audit/ACK/application callback and closed new
   intake. Restart recovered the surviving entry exactly once and produced
   persistent recovery evidence. Identical redelivery was ACKed as already_accepted
   without duplicate append/state/callback; the original remained nonpersistent.
8. **Scenario 7 - PASS, all nine checks:** After the integrity correction,
   corrupt `"node".` and `"node"e+` final entries each failed startup and left
   their journal unchanged (four checks). Genuine interrupted numeric exponent
   permitted recovery, reconstructed prior evidence exactly once, omitted the
   interrupted evidence, produced one normal recovery record, and removed the
   interrupted tail (five checks).

## Architecture clarification and independent audit history

Initial implementation was followed by manual Scenarios 1-5. Scenario 6's
uncertain-fsync result prompted architecture review and the existing Decision
276 clarification: live acceptance requires reported durability success, while
restart accepts complete valid surviving history. Automated regression coverage
was added and independent manual Scenario 6R passed. No candidate/commit protocol
was introduced.

The initial independent audit then returned **FAIL** for one DIFFERENT blocking
**P2 recovery-integrity defect**. Numeric-looking suffixes after completed strings,
including `"source_id":"node".` and `"source_id":"node"e+`, could be silently
discarded as interrupted numbers even though appending a missing tail could not
make them valid JSON. Decisions 276 and 278 were PARTIAL; 277, 279, and 280 were
SATISFIED. This was a genuine implementation failure, not the earlier fsync ambiguity.

The minimal correction required an appropriate adjacent numeric prefix/context;
decimal continuation requires an integer and unfinished exponent requires a
number without an existing exponent. Illegal suffixes after completed values
are rejected. Public APIs, journal format, ownership, protocol, and accepted
architecture did not change. Scenario 7 then passed all nine checks.

The targeted code-first independent re-audit returned **PASS**, found the original
P2 **FIXED**, and assessed Decisions 276-280 as all **SATISFIED**. Independent
temporary probes passed for **102 corruption cases**, **80 genuine numeric-truncation
cases**, and **one complete valid record without a final newline**. No false-positive
or false-negative defect was found in the challenged contexts; no blocking finding
or further implementation correction remained.

## Final automated validation

Final post-correction implementation results were independently confirmed during
the re-audit:

- Slice 27 recovery: **25 passed, 0 failed**.
- Storage/communication/NATS regressions: **39 passed, 0 failed**.
- Artifact handoff/retrieval/verification/global evidence/Controller/start-rejection
  regressions: **82 passed, 0 failed**.
- Full discovery: **383 total, 376 passed, 0 failed, 7 optional rendering skips**.

These are previously executed implementation/re-audit results, not tests run
during this documentation closure. Independent manual IPython results above are
separate validation evidence. No new tests, manual validation, or audit were run
for closure.

## Limitations and completion

Slice 27 and M014 are complete. M011 remains OPEN pending real Jetson/SSH-SFTP
deployment validation; M012 and M013 remain COMPLETE.

**Q019 remains OPEN:** Ingestor journal recovery does not establish how Controller
knows all Session evidence durably published to JetStream was consumed/accepted
before final archive closure. No Session-wide drain/finalization protocol is validated.

**Q024 remains OPEN:** Restart assumes an already-known Session. Application-wide
unfinished-Session discovery/selection, Session resumption, complete Controller/
application lifecycle restoration, multiple unfinished-Session orchestration,
safe journal deletion, cleanup/retention, and abandoned-journal handling are deferred.

This is software closure only: no live JetStream server crash/recovery beyond the
exercised software boundary, hardware deployment, real Jetson/SSH-SFTP, producer
publication recovery, new retry service, or scientific artifact reconstruction
beyond the existing handoff semantics was validated.

---

# W035 - Phase 16 Session-binding Release and Sequential Service Reuse

**Status:** Complete - narrow software implementation, manual IPython validation,
and independent audit PASS under Decisions 313 and 322.

## Purpose

Validate service-owned Session-binding release for Controller, Ingestor, and
SynchronizationManager after their own cleanup and evidence obligations are
confirmed, including isolation of a newer Session from delayed asynchronous release.

## Workflow

```text
Session A ends acquisition and fulfills cleanup obligations
    -> Ingestor compiles persistent messages and all runtime intake audit
    -> StorageManager writes Evidence Archive and final Session Record
    -> Controller confirms its decisions against current archival coverage
    -> Controller refreshes terminal Session Record and unsubscribes
    -> Controller revalidates captured Session object identity and preservation
    -> Controller retires only that binding under the storage guard
    -> Ingestor releases after exact archive/terminal-record coverage
    -> retained services can prepare and acquire for Session B
```

Each service releases independently; this is not a new global release order or
drain protocol. SynchronizationManager releases only after Session Time stops,
active mappings retire, and each mapping update has exact journal-backed Ingestor
acceptance. It does not require subsequent StorageManager archival and must confirm
that acceptance while Ingestor still retains the accepted evidence.

Ingestor holds intake then storage locks through release commitment. Its archive
coverage includes persistent runtime messages and every required runtime intake
audit, including nonpersistent, rejected, and duplicate intake. Nonpersistent
messages remain nonpersistent; acquisition envelopes retain their existing path.
Current archival confirmation remains stable through commitment, and failed or
partial rewrites cannot authorize release using an earlier confirmation.

Controller captures the Session object and its subscriptions, checks binding
identity after each unsubscribe await and before retirement, and holds no storage
guard across an await. Only one overlapping release can retire the binding. A stale
release returns failure for its original Session without recording against or
changing a newer binding, decisions, subscriptions, command history, or last-release
status. Cancellation propagates without retirement; unsubscribe errors preserve
the binding and evidence obligations. Already completed unsubscriptions are not
automatically rolled back. Durable records and recovery journals are not deleted.

## Independent manual IPython validation

Reported manual validation passed for refusal without preservation confirmation,
late-intake invalidation, release after complete archival, recovery-journal
preservation, and subsequent Ingestor reuse. Synchronization validation passed for
running-time/active-mapping/unconfirmed-handoff refusal, durable mapping-evidence
acceptance without downstream archival, and reuse.

The final asynchronous correction passed manual validation with release A paused
during unsubscription, another release completing A, and Session B starting before
the stale operation resumed. B's state, evidence, and subscriptions were preserved;
acquisition continued and normal B cleanup succeeded.

## Automated validation and independent audit

- Independent focused regression: **152 passed, 0 failed, 0 skipped**.
- Full discovery: **493 run, 486 passed, 0 failed, 7 optional rendering skips**.
- Independent final audit: **PASS**, no blocking defects or architectural
  ambiguities; the previous asynchronous Session-isolation defect is resolved.
- Deterministic regressions exercise overlapping release at both unsubscribe
  positions, newer-Session preservation, cancellation, unsubscribe exceptions,
  current archival enforcement, failure retention, and successive reuse through
  real framework components with controlled broker doubles.
- Independent memory-only negative controls disabled the identity checks and
  reproduced the concurrency defect. Expected negative-control failures are
  separate from the passing regression-suite results; no repository files changed.

These are previously executed and reported validation/audit results, not tests or
manual validation performed during this documentation synchronization. Earlier
implementation results remain historical records in framework_milestones.md.

## Limitations and completion

Only this narrow Session-binding release implementation slice is complete. Phase
16 remains incomplete: scoped framework stop/kill, administrative maintenance,
Session-independent framework evidence, and independent startup/returning-service
integration are not validated by W035. M015 remains OPEN with its separate remaining
completion criteria; this workflow is not broad Slice 28 closure.

Q019's Session-wide evidence-consumption/final-archive guarantee and Q024's
application restart, journal lifecycle, and recovery orchestration remain OPEN.
No new lifecycle states, automatic recovery, evidence subsystem, or global
acknowledgment/drain protocol was introduced. This is software/broker-double
validation, not real hardware, live cross-process, or external NATS deployment
validation.

---

# W036 - Phase 16 Individual-service Maintenance and Confirmed Retirement

**Status:** Complete - narrow software implementation, manual IPython validation,
and final independent audit PASS, including Decision 324 closeout ordering.

## Purpose

Validate target-owned individual-service stop, authorized kill, and cancel through
the existing maintenance interface and command/result/evidence pathways. This is
distinct from Session-binding release (W035) and general coordinated framework
shutdown.

## Workflow

```text
Orderly stop evaluates service-owned blockers
    -> preserve initial maintenance checkpoint before cleanup
    -> perform ordinary resource cleanup while evidence capabilities remain available
    -> durably preserve confirmed actions, failures, and remaining obligations
    -> preserve readiness-for-retirement checkpoint
    -> recheck obligations and atomically commit operational retirement
    -> initiating interface retains the confirmed command result
```

Pre-cleanup preservation failure blocks orderly stop; failure after cleanup starts
produces a failed outcome. Readiness for retirement and successful resource cleanup
do not imply confirmed retirement or OS process death. Evidence-owning services
need not preserve their own post-retirement events through unavailable infrastructure.
Missing command-result delivery is not successful retirement.

Authorized kill remains forced continuation of the same blocked attempt with
explicit authorization; cancel declines that continuation. Forced cleanup may
leave obligations unresolved. A truthful cleanup checkpoint uses `outcome=None`;
only confirmed operational retirement permits a completed result. Active-operation
checking and retirement commitment share the admission lock without an await.

## Independent manual IPython validation

Reported manual validation passed, including the authorized-kill failure scenario:
an admitted StorageManager collection remained active during stop and kill.
Orderly stop returned `blocked`, authorized kill returned `failed`, and
`termination_confirmed=False`. The durable framework Evidence Archive contained
outcomes `["blocked", None, "failed"]`, with forced cleanup actions and remaining
obligations recorded and no false completed termination evidence.

Successful authorized retirement was also independently exercised. Its confirmed
command result and retained evidence remained consistent without requiring
impossible post-retirement self-persistence by a retired evidence service.

## Automated validation and independent audit

- Two targeted authorized-kill regression tests passed.
- Focused regressions: **141 passed** across maintenance, framework evidence,
  Ingestor recovery, Session-binding release, and NATS communication tests.
- Full discovery: **541 run, 534 passed, 0 failed, 7 optional rendering skips**.
- Final independent audit: **PASS**; no blocking defects.
- The original four audit findings were corrected and validated: two-stage
  preservation/retirement ordering, asynchronous child-task admission protection,
  outstanding producer-owned persistent evidence guards, and explicit Ingestor
  operational-dependency rechecks.
- The subsequent authorized-kill premature-completion evidence defect was
  corrected and independently re-audited; controlled events exercised the active
  collection failure window and successful evidence-service retirement.

These are preceding implementation, manual validation, and independent audit
results, not new tests or validation executed during this documentation task.
Historical results and W035 are preserved.

## Limitations and completion

Only the individual-service maintenance implementation slice is complete.
At the W036 validation checkpoint, coordinated shutdown and independent
startup/returning-service integration were unfinished. W037 and W038 now separately
record validated coordinated shutdown and startup/return integration. Phase 16
remains incomplete and M015 remains OPEN with
its separate launch/reuse validation and audit criteria. Q019 and Q024 remain OPEN.

This is software validation, including controlled broker doubles, not real hardware,
live cross-process, or external NATS deployment validation. No new lifecycle state,
supervisor, evidence subsystem, automatic replay/recovery, or remote OS process
management was introduced.

---

# W037 - Phase 16 Progressive Framework Shutdown and Complete Archival Coverage

**Status:** Complete - narrow software implementation, independent manual IPython
validation, and final independent re-audit PASS under Decisions 325-326.

## Purpose

Validate Controller-coordinated shutdown of an explicit Session-independent
RuntimeParticipant scope using existing NATS command/result, W036 maintenance,
RuntimeEvidenceMessage, Ingestor, and StorageManager boundaries. Services retain
their own cleanup and retirement responsibilities; the informational survey is
not an all-or-nothing shutdown gate.

## Workflow

```text
Informational local stop-readiness survey
    -> preserve survey and evaluate fresh blockers at each actual stop
    -> progressively stop AcquisitionNodes, then SynchronizationManager
    -> StorageManager prepare_stop, then Controller prepare_stop
    -> archive actual preparation/coordination evidence and confirm final checkpoint
    -> Ingestor preserves its cleanup/readiness evidence and final intake compilation
    -> retire Ingestor
    -> retire prepared StorageManager with complete current archival coverage
    -> retire prepared Controller last with complete current archival coverage
    -> initiating interface retains actual confirmations and the overall result
```

Preparation performs ordinary cleanup while retaining required operational
capabilities; it is not retirement or a new lifecycle state. Prepared retirement
does not repeat ordinary cleanup or create post-Ingestor archival obligations.
Later retirement confirmations remain command/results, not newly archived records.

Before Ingestor retires, StorageManager retains its final compilation of all
accepted persistent runtime evidence and all intake audit, including duplicate,
rejected, and nonpersistent-message intake. Nonpersistent messages are not promoted
to persistent evidence. Prepared orderly retirement compares current durable
runtime evidence, intake audit, and compilation summary against confirmed products
and the retained complete requirement, before and after asynchronous callbacks.
Preservation and admission locks protect final retirement commitment without
spanning an await. Missing coverage prevents confirmed retirement and completed
shutdown, even if the retiring service's own evidence remains present.

Each blocked participant requires a separate explicit administrator authorization
for kill; declining authorization, failed kill, missing results, or unconfirmed
retirement cannot produce completed shutdown. Authorized kill retains W036's
separate semantics and does not promise complete evidence preservation. Already
stopped services remain stopped without automatic rollback or restart.

## Independent manual IPython validation

Reported independent validation passed the complete five-service shutdown and
fault injections for authorization denial, failed kill, archival failure, and
missing retirement confirmation. Following the preservation correction:

- An earlier valid compilation retaining prepared-service evidence but losing
  later Ingestor evidence/audit correctly rejected retirement.
- Removing intake audit while retaining all runtime evidence correctly rejected
  retirement.
- Audit-only loss during StorageManager's asynchronous retirement callback was
  rejected by the final guard.

## Automated validation and independent audit

- Focused regressions: **174 passed, zero failures or skips**, covering framework
  shutdown, individual maintenance, framework evidence, Session-binding release,
  NATS communication, and Ingestor recovery.
- Full discovery: **574 run, 567 passed, 0 failed, 7 optional rendering skips**.
- Final independent re-audit: **PASS**, Decisions 325-326 satisfied, no blocking
  defects or architectural ambiguities.
- Controlled-event regressions exercised earlier-compilation replacement,
  audit-only loss before/during retirement, partial archive rewrites, and complete
  duplicate/rejected/nonpersistent intake-audit preservation.
- Independent public-workflow checks confirmed mixed-intake audit loss rejects
  retirement, restored complete coverage restores confirmation, and the
  post-callback guard prevents a false completed outcome.
- Four memory-only negative controls reproduced regression failures when final
  compilation enforcement was disabled; no repository files were altered.

These are preceding implementation, manual validation, and independent audit
results, not new tests performed during documentation closure. The initial FAIL
identified incomplete archival coverage; the corrected preservation guard passed
independent validation and re-audit. W035/W036 historical validation is preserved.

## Limitations and completion

Only the progressive coordinated-shutdown implementation under Decisions 325-326
is closed here. At the W037 checkpoint, startup/return integration was unfinished;
W038 separately records its completion. Phase 16 remains incomplete and M015
remains OPEN with its separate launch/reuse
validation and audit criteria; Q019 and Q024 remain OPEN.

This is controlled software/broker-double validation, not real hardware, live
cross-process, or external NATS deployment validation. No new lifecycle state,
evidence subsystem, supervisor, automatic recovery, or remote OS termination is
introduced. Nonblocking test improvements identified by the audit are not new
architectural requirements.

---

# W038 - Phase 16 Service Startup/Return Integration

**Status:** Complete - narrow software implementation, independent manual IPython
validation, and final independent read-only re-audit PASS under Decisions 327-331.

## Purpose

Validate independent operational-service startup/return announcements, direct
configured-dependency readiness updates, protected service reuse, and truthful
framework evidence preservation through existing communication and service owners.
This is distinct from Session-binding release (W035), individual-service maintenance
(W036), and coordinated framework shutdown (W037).

## Workflow

```text
Independently started or returning service confirms required NATS connectivity
    -> subscribes directly to newly published configured-dependency announcements
    -> announces existing RuntimeParticipant identity and ServiceReadiness
    -> reports known unresolved obligations without claiming recovery
    -> receiving services update current readiness separately from last-known reports
    -> explicit readiness checks run only when operationally necessary
    -> unconfirmed communication invalidates affected current availability as unknown
    -> persistent framework evidence reaches Ingestor and StorageManager
    -> separate acceptance/archival confirmation, or warning with retained obligations
```

Historical announcements cannot establish current operational readiness. Fresh-only
dependency subscriptions do not change Ingestor's historical durable-evidence
consumption or recovery. A fresh announcement does not trigger a redundant check;
there is no proactive dependency-disappearance detection guarantee.

Current readiness, last-known readiness, technical readiness, communication
availability, reservations, and unresolved obligations remain distinct. Unknown
availability is missing current confirmation, not a fabricated `ready=False`
report. It prevents false Controller readiness while preserving historical reports.
Returning services remain subject to existing reservation, cleanup, retirement,
and ownership protections; return does not confirm interrupted work has resumed.

Private ordering counters prevent an earlier readiness result from overwriting
newer announcements or checks within the same communication binding. Result
application is atomic under the existing admission lock; old communication-binding
callbacks cannot affect a replacement binding. No synchronous lock spans an await. Unresolved
group results invalidate only missing configured dependencies. Publication failures
invalidate only the affected attempted dependency, not successful, unattempted, or
unrelated dependencies; the original publication failure still propagates.

Startup/readiness, unresolved-work reports, and explicit administrator resume/drop
choices use producer-marked persistent `RuntimeEvidenceMessage` records with
`session_id=None`. Recording a choice does not execute recovery, delete data, or
clear obligations. NATS publication, journal-backed Ingestor acceptance, and current
StorageManager archival confirmation are separate observations. Missing archival
confirmation produces an operator warning and retains producer-owned evidence,
without blocking startup when other accepted prerequisites are satisfied.
Session Record and Evidence Archive ownership and W035-W037 protections are unchanged.

## Independent manual IPython validation

The initial implementation passed eight independent manual validation cells covering:

- Public interfaces, dependency-readiness transitions, and current versus last-known reports.
- Fresh-only NATS announcements versus historical evidence consumption.
- Preservation warnings and evidence-only administrator resume/drop choices.
- Actual Ingestor acceptance, StorageManager archival, and archive-corruption detection.
- Late startup, service return, communication loss, and explicit readiness checks.
- AcquisitionNode reservations, unresolved obligations, and protected reuse.

After the first audit's corrections, three additional independent manual cells passed:

- Delayed readiness results could not overwrite newer announcements or corrupt last-known readiness.
- Unresolved group responses invalidated only missing configured dependencies.
- Group publication failures invalidated only the affected attempted dependency,
  leaving successful and unattempted peers unchanged.

Unknown current availability prevented false Controller readiness. No automatic
termination, recovery, or administrative action occurred.

## Automated validation and independent audit

- **Initial independent audit: FAIL.** It identified two P2 defects: delayed
  readiness results could overwrite newer announcements, and unresolved group
  outcomes/publication failures could leave affected availability falsely confirmed.
- Both defects were corrected before the additional manual validation and final audit.
- **Final independent read-only re-audit: PASS.** Both original findings were
  resolved; no new blocking implementation defects or architectural conflicts were found.
- Focused suite: **230 passed, zero failures or skips**, covering startup, NATS
  communication, framework evidence, Session launch/binding release, maintenance,
  and coordinated shutdown.
- Full discovery: **603 run, 596 passed, 0 failed, 7 optional rendering skips**.
- Deterministic regressions cover the original same-binding race, overlapping checks
  in both delivery orders, selective unresolved-result invalidation, and selective
  publication-failure invalidation.
- Additional independent automated probes passed for a delayed result after newer
  unknown availability, cancelled group publication, and old-binding group completion
  while a new-binding readiness check remained pending.

These are previously executed and reported implementation, manual validation, and
independent audit results, not tests or IPython validation run during this
documentation-only closure. The initial failed audit is not replaced by an
uncorrected-success claim. W035-W037 completion status and validation records remain intact.

## Limitations and completion

Only the startup/return integration slice under Decisions 327-331 is complete.
Phase 16 remains OPEN. M015 retains its separate remaining launch/reuse validation
and audit criteria; Q019, Q022, and Q024 remain OPEN.

Validation used real framework components, including Ingestor journaling and
StorageManager archival, with controlled software/NATS broker doubles. It does
not establish live external NATS deployment, cross-process, or hardware validation.
No automatic recovery/replay, resume/drop execution, supervision, heartbeat
monitoring, polling, service discovery, new lifecycle state, GUI authority, or new
persistence mechanism was implemented. Deferred behavior is not a closure requirement
for this slice and is not resolved by this workflow.

---

# W039 - Q024-B Service-Specific Authorized Recovery and Reconciliation

**Status:** Complete - supported software implementation under Decisions 339-348,
independent manual IPython validation, and final focused independent read-only
re-audit PASS after correction of the initial audit finding.

## Purpose

Validate narrow service-owned recovery attempts and informational reconciliation
using existing obligations, administrator decisions, command/results, runtime
evidence, Ingestor journals, and StorageManager preservation. This extends the
Decisions 332-338 reporting/abandonment slice without closing broader Q024.

## Workflow and seven implementation units

```text
Owner reports an existing unresolved obligation and current prerequisites
    -> administrator explicitly authorizes the specific operational attempt
    -> command references the original obligation and authorization evidence
    -> owner confirms durable intake, identity, scope, prerequisites, and safety
    -> owner executes only the supported action, or refuses it
    -> actual outcome and remaining obligations are retained through existing evidence
    -> subsequent archival confirmation is reported separately from action success
```

Read-only Controller and timing reconciliation need no administrator authorization
merely to inspect trustworthy records; they do not execute operational recovery.

1. **Authorization and execution correlation:** Existing administrator decisions
   identify the exact service-owned obligation, operation, and execution command.
   Owners revalidate immediately before action. Duplicate commands retain their
   original result; a subsequent recovery attempt requires new explicit authorization.
   Failed/refused attempts and incomplete preservation remain observable obligations.
2. **StorageManager persistent-write recovery:** Authorized Evidence Archive
   rewrites use current trustworthy Ingestor compilation; Session Record rewrites
   use retained complete original inputs. Authorization and attempt require
   journal-backed Ingestor acceptance before repair, not preservation in the
   unavailable archive. Actual durable write and later outcome archival are distinct.
3. **StorageManager fresh artifact transfer:** Reuse the original handoff and
   retrieval/verification path for a fresh complete attempt, without modifying the
   authoritative source or overwriting an unexpected final destination. Temporary
   copies are reclaimed only with proven identity; no byte-level resumption occurs.
4. **AcquisitionNode scientific-artifact preservation:** Supported local finalization
   preserves genuinely available records and authoritative manifests. If finalized
   manifest acceptance fails, a new authorized attempt resubmits the retained
   identical evidence using its original identity and Ingestor deduplication,
   without refinalizing records or changing artifact bytes. Local-finalization
   success is separate; complete recovery requires required manifest durability.
5. **AcquisitionNode device/resource cleanup:** Independently authorized cleanup
   requires actual confirmation and retains existing device lifecycle, reservation,
   Session-binding, terminal Experiment, and resource-reuse protections. Artifact
   preservation success does not establish device cleanup, or vice versa.
6. **Controller informational reconciliation:** Read existing confirmed participant
   outcomes and current durable preservation without replay or lifecycle changes.
   Preserve partial results, missing/conflicting outcomes, and uncertainty. Optional
   and non-mapping command details cannot crash reconciliation or invent a Session
   association; only explicit matching Session identities establish scoped command
   outcomes. Command success is not proof of participant completion. Evidence is
   serializable, and unchanged findings do not generate redundant evidence.
7. **SynchronizationManager historical reconciliation:** Preserve journal-backed
   timing/mappings and report continuity gaps, uncertainty, and affected scope.
   Loss of trustworthy active Session Time does not authorize zero-based restart,
   old-mapping reactivation across downtime, timestamp mutation, fabricated
   observations, or automatic Session failure. Healthy synchronization behavior
   remains unchanged.

These units preserve service ownership and existing evidence mechanisms. NATS
publication, durable Ingestor acceptance, actual action success, and StorageManager
archival confirmation remain distinct. Missing trustworthy inputs or unsupported
repairs are refused; failed preservation retains evidence and warnings. Ingestor's
existing automatic reconstruction from a valid journal for an already-known Session
under Decisions 276-280 is unchanged, not a new Q024-B recovery unit.

## Independent manual IPython validation

- Initial independent validation: **PASS, 22 behavioral checks** across the
  supported Q024-B scope.
- After the Controller correction, focused independent revalidation: **PASS,
  16 behavioral checks**, covering both original failures, correct Session
  association, unassociated uncertainty, durable evidence, deduplication, and
  absence of lifecycle changes or command replay.

## Automated validation and independent audit

- Retained scientific-manifest recovery corrections were completed before the
  initial full source audit, including identical-evidence resubmission after
  failed acceptance without repeating scientific finalization.
- **Initial independent source audit: FAIL.** One blocking P2 finding: Controller
  reconciliation assumed dictionary details. A rejected Session start with
  `details=None` and successful acquisition with `AcquisitionIterationSummary`
  both raised `AttributeError` through ordinary public workflows.
- The correction handles optional, mapping, and non-mapping details safely,
  preserves unassociated uncertainty, and avoids invented Session association
  or participant completion. Public-workflow regressions cover both failures
  and mixed scoped/non-mapping results, serialization, and unchanged runtime state.
- Final implementation full suite: **656 run, 649 passed, 0 failed, 7 optional
  rendering skips**.
- **Final focused independent read-only re-audit: PASS.** The original P2 finding
  was resolved; no blocking defects or architectural ambiguity remained within
  the focused scope. The earlier audit found no other blocking Q024-B issues.
- The final re-audit independently ran **20 relevant automated tests, all passed**,
  covering reconciliation and Controller workflows.

These are previously executed implementation tests and reported independent
manual validation/audit results, not tests or IPython validation run during this
documentation-only closure. The initial failed audit remains part of the record;
the initial implementation is not described as an uncorrected audit success.

## Limitations and completion

Only the supported Q024-B implementation slice is complete. Decision 336 remains
partially implemented: guarded release of redundant producer-owned evidence copies.
Broader Q024 remains OPEN, including journal retention/deletion, abandoned journals,
application-wide discovery/restoration, stale reservations, remaining memory/cache
retirement, and recovery/cleanup outside supported contracts. Q019, Q022, Phase 16,
and M015 remain OPEN; W035-W038 and earlier validation records remain intact.

Validation uses controlled software/NATS broker doubles and real framework
intake/persistence, not live external NATS, cross-process, Jetson, or hardware
validation. No universal recovery system, new automatic replay/retry, application
restoration, new Session states, active-Session clock restoration, GUI recovery,
supervision, or new evidence infrastructure is claimed. Missing trustworthy
information remains unresolved rather than invented.

---

# W040 - Q024 Controller Startup Reconciliation and Node-Owned Reservation Protection

**Status:** Complete - supported software implementation under Decisions 351-352,
ICC review, independent manual IPython validation, correction revalidation, and
final focused independent read-only re-audit PASS after correction.

## Purpose

Validate automatic informational Controller startup reconciliation of explicitly
known participants while preserving safe ongoing acquisition, node-owned Session
reservations, and existing evidence-preservation and authorized recovery boundaries.
This extends the supported read-only reconciliation scope without restoring Session
objects or closing broader Q024.

## Workflow

```text
Controller starts through NatsServiceMaintenanceCommunication.start()
    -> subscribes and announces readiness using existing communication/evidence
    -> obtains bounded check_readiness replies from explicitly known participants
    -> reads current owner-reported conditions and existing Session identities
    -> reports active, stopped, failed, or unknown observations independently
    -> retains informational findings through the existing framework evidence path
    -> confirms journal acceptance and safe archival separately, or reports warnings
```

Participants come from explicit `startup_participants` or existing configured
dependencies, with an explicit positive result window for nonempty scopes. There
is no automatic discovery. Missing replies or unusable diagnostics remain unknown,
not proof of participant failure, stopped acquisition, or successful cleanup.
Multiple nodes and their owner-reported Session identities are assessed independently.

Safe acquisition continues after Controller replacement. AcquisitionNode remains
authoritative for Session-keyed reservations. Local scientific finalization,
durable manifest acceptance, device cleanup, reservation release, and later global
collection remain distinct. Reconciliation does not restore a Session, replay
operations, restart an Experiment, advance lifecycle, automatically stop acquisition,
or release an unsafe reservation.

Startup/readiness evidence cannot silently repair an unconfirmed Evidence Archive.
Initial creation and healthy updates remain supported; existing corrupt, missing,
inconsistent, or otherwise unconfirmed products remain untouched. Safety is checked
after asynchronous publication and durable acceptance under existing intake/storage
locks. New evidence remains producer-retained and durably journal-accepted where
possible, with truthful preservation warnings and unconfirmed archival reported
separately. Malformed optional diagnostic collections cannot abort subsequent
participant observations or fabricate Session identities or confirmed outcomes.
Authorized Q024-B recovery remains a separate operator-authorized operation with
its existing prerequisites; W039 and Decisions 339-348 retain their completed scope.

## Implementation checkpoints

- Initial implementation: `99e80f502f376519b5e8fd4e461d0281d39e85eb`.
- Corrections: `e62fa4ebbdcbd4b5b07dd39c806df86df5648b4c`.

## Independent manual IPython validation

- Initial independent validation: **PASS, 28/28 checks**.
- Focused correction revalidation: **PASS, 25/25 checks**.

## Automated validation and independent audit

- Codex full automated suite after correction: **676 run, 669 passed, 0 failed,
  7 optional rendering skips**.
- **Initial independent source audit: FAIL.** Blocking P2: startup readiness
  announcement silently repaired an unconfirmed Evidence Archive. Nonblocking P3:
  malformed optional diagnostic collections could abort reconciliation.
- Both findings were corrected: readiness announcements use the existing guarded
  preservation path, and optional collection containers are checked before iteration.
- **Final focused independent read-only re-audit: PASS.** Both original findings
  were RESOLVED; no new blocking findings or architectural ambiguities remained.
- The final re-audit independently executed **132 focused tests, all passed**,
  covering startup, reconciliation, authorized recovery, NATS, and framework shutdown.
- Two additional independent probes passed: ordinary readiness publication left a
  corrupt archive untouched; an interrupted StorageManager write during paused
  startup invalidated archival confirmation without deadlock or implicit repair.
- Two in-memory negative controls reproduced the original defects when their
  respective guards were disabled, demonstrating meaningful regression coverage.

These are previously executed Codex automated tests, independent manual validation,
and independent audit results, not validation performed during documentation
closure. The initial failed audit is preserved; the initial implementation is not
described as having passed without corrections. The final re-audit did not repeat
full discovery; its focused tests and probes are distinct from the Codex full suite.

## Limitations and completion

Only the supported Decisions 351-352 slice is complete. Decision 336 remains
partially implemented. Decisions 349-350 and 353-355 remain accepted but
unimplemented, including Decision 354's monthly Evidence Archive partitioning;
validation uses the existing shared framework archive layout.

Broader Q024 remains OPEN: application-wide discovery/restoration, unresolved
journal lifecycle, remaining temporary-state retirement, and recovery beyond
supported contracts remain deferred. Known-node reservation protection is complete,
not an automatic stale-reservation cleanup or application restoration mechanism.
Q019, Q022, Phase 16, and M015 remain OPEN. W035-W039 and prior validation records
remain unchanged.

Validation used controlled software/NATS broker doubles and real framework
intake/persistence. No hardware, live external NATS, cross-process, or Jetson
deployment validation is claimed. No universal recovery system, recovery registry,
Session replica, new lifecycle state, or automatic reservation expiry was introduced.

---

# W041 - Q019 Decision 361 Ingestor Receiving Foundation and JetStream Routing

**Status:** Complete - narrow receiving-foundation implementation and routing
prerequisite, developer automated testing, independent manual IPython validation,
and final targeted independent read-only re-audit PASS after two P2 corrections.

## Purpose

Validate restart-safe, journal-backed Session evidence receipt through an existing
completion marker, without confusing receipt with producer confirmations, Normal
Stop, Session completion, or Evidence Archive preservation. Broader Q019 remains OPEN.

## Workflow

```text
Provision/update the existing three durable JetStream streams in place
    -> route Session-scoped and Session-independent messages with disjoint filters
    -> subscribe Ingestor with a durable Session-specific receiving position
    -> journal accepted evidence before server-confirmed ACK
    -> receive a Session-scoped acquisition_evidence_completion marker
    -> verify current receiving identity, retained history, and contiguous ACK progress
    -> reconcile the Session publication prefix through the marker with the journal
    -> confirm receipt only while exact retained journal coverage remains verified
```

The five-/six-token stream filters preserve commands, command results, and evidence
in `LAB_COMMANDS`, `LAB_COMMAND_RESULTS`, and `LAB_EVIDENCE`; telemetry remains Core NATS.
Fresh provisioning and in-place legacy-filter updates preserve unrelated settings,
stored messages, and consumer state. Configuration conflicts are surfaced rather
than silently discarded; streams are not deleted/recreated. Updates across the
three streams are not transactional; errors may leave partial configuration progress.

Session-specific durable receipt survives supported client/Ingestor restarts.
Ingestor preserves journal-before-`ack_sync()`, evidence-ID deduplication, redelivery,
known-Session reconstruction, recovery evidence, and Session isolation. Filtered
consumer sequences are not confused with global stream sequences; an ACK floor
alone cannot prove completeness.

`verify_acquisition_evidence_receipt(marker)` checks journal-backed marker acceptance,
original receiving identity, intact history, and coherent contiguous ACK progress.
It reconciles every Session-matching publication through the marker with the actual
retained journal by identity and canonical content, including duplicate-ID and both
marker comparisons. JSON type differences remain conflicts; object-key order does
not. Ingestor's intake lock covers the final synchronous confirmation, with no await
inside that guard and asynchronous readback rechecks before commitment.

Missing ACKs, history gaps, lost/truncated/conflicting journal coverage, unverifiable
receiving origin, and relevant asynchronous state changes prevent confirmation.
Historical broker ACKs cannot substitute for lost journal contents; confirmation
does not repair missing history or introduce another receiving/evidence subsystem.

## Implementation checkpoint

Final independently audited commit: `8fbfbca1bf218d119da2e517158cd57a7d3b3c46`.

## Independent manual IPython validation

ICC coordinated these checks against the user's local NATS installation at different
implementation/correction stages. They were not all rerun against the final commit.

- Initial receiving-foundation validation: **6/6 PASS** - complete receipt, restart
  recovery, missing stream history rejected, missing ACK progress rejected, missing
  durable receiving state rejected, and unknown receiving origin rejected.
- First P2 correction validation: **2/2 PASS** - intact journal after restart permits
  confirmation; lost journal with surviving broker ACK history prevents confirmation.
- Second P2 correction validation: **3/3 PASS** - conflicting `True` versus `1` and
  `False` versus `0` are rejected; an identical duplicate is accepted.

## Automated validation and independent audit

- Developer final full suite: **710 run, 703 passed, 0 failed, 7 optional skips**.
- **Initial independent audit: FAIL.** P2: a lost journal, surviving durable consumer,
  and fresh marker could falsely confirm complete receipt. P3: stale architecture
  status summaries. Both were corrected through exact published-prefix/journal
  reconciliation and status synchronization.
- **First targeted independent re-audit: FAIL.** The original P2 and P3 were resolved,
  but a second P2 remained: Python/dataclass equality could treat distinct canonical
  contents such as `true` and `1` as equal, letting conflicting same-ID publications
  conceal lost evidence. The correction reused Ingestor's canonical serializer.
- **Final targeted independent read-only re-audit: PASS.** Both P2 findings and P3
  were resolved; no remaining P0-P3 findings or implementation correction was
  required before this narrow closure.
- The final audit independently ran **107 focused tests, all passed**, including
  **seven real-server tests**; controlled broker-double tests are distinct from
  these isolated live-server checks.
- **Six additional independent isolated live-NATS probes: PASS.** `True` versus `1`,
  `False` versus `0`, `1` versus `1.0`, nested JSON type differences, and `+0.0` versus `-0.0`
  conflicts were rejected; an identical duplicate with an intact journal was accepted.

These are previously executed developer automated tests, independent manual
validation, and independent audit results, not tests performed during documentation
closure. The final focused audit is distinct from the reported developer full suite;
both earlier failed audits remain part of the validation history.

## Limitations and completion

W041 closes only Decision 361's receiving foundation and JetStream routing
prerequisite. Receipt verification has linear broker-history read cost and currently
requires intact global stream history from sequence 1. Losing unrelated older
history can prevent confirmation; this conservative failure-closed limitation is
not a full Session-closeout guarantee.

The following remain unimplemented: acquisition-stage producer publication-
confirmation orchestration; Controller publication of the marker after those
confirmations; Controller Normal Stop/Kill integration; Decision 362 Stage A/Stage B
preservation and permanent archive closure; Decision 363 temporary durable collection
outcomes; Decision 364 durable handoff and later stopped-Session collection; and
Decision 365 complete Normal Stop/partial forced closeout.

Q019, Q024, Q022, Phase 16, and M015 remain OPEN. Decisions 349-350 and 353-355
remain unimplemented; Decision 336 remains partial. W033/M013, W035, W039, W040,
and all earlier completed records retain their historical scopes.

Validation used controlled software/broker doubles and isolated/local real NATS.
No external NATS cluster, multi-host, Jetson, or hardware deployment validation is
claimed. No framework Consumer service, extra evidence transport, producer count
registry, per-producer terminal marker, polling, or new lifecycle state was introduced.

---

# W042 - Q019 Decision 366 Producer Publication Confirmation and Completion Marker

**Status:** Complete - narrow producer-confirmation and marker-publication
prerequisite, developer automated testing, independent manual IPython validation,
and targeted independent read-only re-audit PASS after the P2 correction.

## Purpose

Validate publication of applicable acquisition-stage evidence before successful
producer completion responses and the single Controller Session-scoped marker.
Use W041's existing Ingestor receiving foundation to verify durable receipt
separately. This completes the publication prerequisite, not broader Q019 closeout.

## Workflow

```text
Existing acquisition stop/cleanup orchestration
    -> participating AcquisitionNodes generate and durably publish applicable evidence
    -> existing successful node completion responses confirm publication
    -> SynchronizationManager finishes closing-Session timing/mapping publication
    -> Controller confirms producers and completed health processing
    -> Controller durably publishes its own applicable Session evidence
    -> Controller durably publishes one acquisition_evidence_completion marker
    -> Ingestor independently verifies receipt through the marker using W041
```

Every AcquisitionNode actually participating in acquisition has the publication
obligation, including nodes with selected optional devices. Unused optional devices
create no obligation. Initial and finalized ArtifactManifest messages retain their
artifact identity; applicable manifest, health, and pending runtime evidence precede
successful node completion responses. Failed, missing, or uncertain publication
prevents completion confirmation and marker publication.

SynchronizationManager stops prepared Session Time, retires only the closing
Session's mappings, and publishes applicable retained timing/mapping updates,
including closeout updates, before confirming. Other Session mappings and the
long-lived service remain independent. Ingestor-owned locally journaled recovery
evidence is not republished through JetStream.

After existing brokered stop/cleanup, callers explicitly use
`Controller.publish_acquisition_evidence_completion(communication=..., result_window_s=...)`.
It requires correlated successful participating-node stops and synchronization
publication confirmation, refuses unfinished Controller health processing, and
publishes owned decisions, rejection evidence, and pending scoped publications
before the marker. Successful results expose `details["marker"]` and
`details["publication_confirmed"]`. Interrupted operations retain evidence identity
for explicit retry; confirmed repeated calls emit no new marker. An uncertain ACK
can lead to identical retransmission, using existing evidence-ID deduplication.

Separate asynchronous locks serialize manifest and health publication passes.
Snapshot selection, durable publication, and cursor advancement are protected
together; each entry advances progress only after its acknowledgment. Failure or
cancellation releases the lock without skipping evidence and preserves retry
identity. A waiting callback rereads current progress rather than advancing a
stale cursor. No synchronous lock is held across publication awaits.

The marker is not the Stop command, Ingestor receipt proof, Evidence Archive
confirmation, or Session completion. W041 verifies the actually published prefix;
producer guarantees separately establish that applicable evidence was published.

## Independent manual IPython validation

- Initial successful two-node publication, including an optional device, ordering,
  synchronization/Controller evidence, and W041 receipt: **5/5 PASS**.
- Initial failed producer publication, unsuccessful cleanup confirmation, retained
  evidence, and marker withholding: **4/4 PASS**. The logged NATS exception was
  deliberately injected.
- After correction, real JetStream concurrency reproduction: **7/7 PASS**.
  Exactly one initial `open` manifest and one `finalized` manifest were published,
  followed by the successful stop response and completion marker. Cleanup-only
  connection-reset logs resulted from the manual harness stopping its temporary
  server before closing clients, not a demonstrated framework failure.

## Automated validation and independent audit

- **Initial independent audit: FAIL.** One blocking P2: overlapping Session-scoped
  artifact preparation and Session-independent `get_inventory` callbacks could
  publish the same initial manifest and independently increment the shared cursor.
  The later finalized manifest was skipped despite successful stop/marker results.
  Broker-double and real JetStream probes reproduced this; W041 correctly confirmed
  the published prefix but could not detect the producer's omitted message.
- The correction serializes manifest publication and the equivalent health cursor
  path with separate asynchronous locks, retaining the existing identities,
  acknowledgment, publication order, and retry contracts.
- Developer impact-selected correction tests: **10 passed, 0 failed, 0 skipped**.
  Coverage includes the exact overlapping-callback reproduction, withholding the
  marker while finalized publication is pending, failure/cancellation with waiting
  callbacks and identical retry, overlapping health publication and later evidence,
  and actual real JetStream publication followed by W041 receipt verification.
  Existing selected checks cover producer ordering, delayed/failed publication,
  retained caller-managed evidence, health Session isolation, and evidence transport.
- **Independent targeted read-only re-audit: PASS.** The original P2 was resolved;
  no confirmed remaining P0-P3 findings or directly related architectural violations
  were identified. Source review found no concrete issue requiring additional
  test execution; no suites were rerun during the targeted re-audit.

These are previously executed developer tests and independent manual/audit results,
not tests or IPython validation performed during this documentation closure. The
initial failed audit is preserved; the implementation is not described as having
passed without correction. No full-suite result is claimed for this correction.

## Limitations and completion

Only Decision 366's producer-confirmation/marker prerequisite is complete. W041's
historical record remains unchanged: its then-unimplemented producer work is the
subsequent scope closed here. W041 receiving-history limitations still apply.

Q019 remains OPEN for complete Controller Normal Stop/Kill integration, Decision
362 Stage A/Stage B preservation and permanent archive closure, Decision 363
temporary durable collection outcomes, and Decision 364 durable artifact handoff
and later stopped-Session collection. Decision 365 complete normal/partial forced
closeout remains unimplemented. Marker publication alone does not advance lifecycle
or implement these archival and collection responsibilities.

Q024, Q022, Phase 16, and M015 remain OPEN. Decision 336 remains partial and
Decisions 349-350 and 353-355 remain unimplemented. Earlier validated workflows
retain their historical scopes. Validation used controlled software/broker doubles
and isolated/local real JetStream, not an external NATS cluster, multi-host, Jetson,
or camera hardware deployment. No producer registry, per-producer terminal marker,
new evidence transport, automatic retry/replay, polling, or lifecycle state is added.

---

# W043 - Q019 Stage A Acquisition Evidence Archival

**Status:** Complete - bounded Stage A archival implementation, developer automated
testing, independent manual IPython validation, and independent read-only audit PASS.

## Purpose

Validate acquisition evidence preservation under Decisions 357 and 362 after
W041's durable receipt proof of the W042 completion marker. This completes Stage A
archival only, not Session completion, binding release, or broader Q019 closeout.

## Workflow

```text
Existing acquisition stop/cleanup and W042 producer/marker confirmation
    -> Controller requests W041 verification of durable receipt through the marker
    -> Ingestor confirms current durable journal coverage under its intake guard
    -> Ingestor compiles persistent runtime evidence and complete runtime intake audit
    -> StorageManager durably writes evidence, audit, and compilation summary
    -> StorageManager durably writes the separate final Session Record
    -> StorageManager records Stage A completion and an OPEN archive in the summary
    -> current exact readback confirms all products through Stage A commitment
```

Call `await controller.archive_acquisition_evidence(communication=ingestor_communication)`
after the confirmed W042 marker. The matching Ingestor receiving adapter must
independently verify durable receipt; marker publication or acceptance alone cannot
authorize successful archival. Current journal coverage is checked again before
compilation, so historical ACK progress cannot substitute for a lost journal.

The existing Ingestor compilation selects accepted persistent runtime evidence
using only producer-controlled `is_persistent`. Applicable locally journaled
Ingestor evidence is included without republishing it to JetStream. Complete
retained runtime intake audit includes duplicate, rejected, and nonpersistent
intake; nonpersistent messages are not added to the archive merely for coverage.

StorageManager persists the existing Session products:

- `evidence/runtime_evidence.jsonl`
- `evidence/ingest_audit.jsonl`
- `evidence/compilation_summary.json`
- `session_record_final.json`

Session Record and Evidence Archive remain separate. The summary records counts,
evidence identities, `stage_a_complete=True`, completion-marker identity and stream
sequence, Ingestor evidence provenance, and `archive_closed=False`. A flag or
historical write result is insufficient: confirmation requires exact current
readback of the evidence, audit, summary, and final Session Record.

Intake, StorageManager preservation, and Controller admission locks protect the
synchronous compilation, persistence, readback, and commitment in that order.
No synchronous lock is held across asynchronous receipt verification. Overlapping
Stage A requests are rejected; cancellation during verification does not write
products. Failed or partial persistence invalidates confirmation and preserves
the journal and Session binding. Interrupted persistence requires existing
authorized recovery, not implicit repair by ordinary retry. Explicit retry after
incomplete receipt and repeated healthy Stage A calls remain supported.

Successful results expose `details["stage_a_complete"]`, `details["archive_closed"]`,
receipt information, and persisted paths. The Session remains stopping and bound;
Stage A does not advance lifecycle, release resources, or close the Evidence Archive.

## Independent manual IPython validation

- Successful end-to-end Stage A archival using local real JetStream: **7/7 PASS**.
- Incomplete receipt, rejection, and successful explicit retry: **5/5 PASS**.
- Injected persistence failure, preserved journal, rejected unsafe retry, and
  retained Session binding: **5/5 PASS**.

Total independent manual validation: **17/17 PASS**.

## Automated validation and independent audit

- Developer impact-selected automated tests: **16 passed**. Ten new public-workflow
  checks cover full persistent evidence/all-audit preservation, incomplete ACK
  progress and retry, lost journal coverage, archive/record/summary write failures,
  corruption, healthy repetition, cancellation/overlap, and receiver isolation.
  Six existing directly affected checks cover legacy archive/record writing,
  exact preservation and release, failed rewrite invalidation, guarded concurrent
  rewriting, and the existing bounded Controller Session workflow.
- **Independent read-only source audit: PASS.** No confirmed P0-P3 defects,
  architectural violations, or required corrections were found. It reviewed
  receipt gating, protected compilation, exact current readback, failure behavior,
  concurrency, and unchanged ownership/lifecycle boundaries.
- Additional deterministic cross-thread archive-rewrite coverage was suggested
  as an optional test improvement, not a defect or closure condition. No additional
  tests were run during the audit because no concrete unresolved suspicion
  warranted execution under impact-based testing.

These are previously executed developer tests and independent manual/audit results,
not software tests or IPython validation performed during documentation closure.
No full-suite result is claimed for this slice; no failed audit or correction is
being omitted from this Stage A history.

## Limitations and completion

Only the bounded Stage A archival implementation is complete. W041 and W042 retain
their unchanged historical records and independently validated scopes. W041's
receiving-history limitations still apply. Validation used controlled software/
broker doubles and local real JetStream, not an external NATS cluster, multi-host,
Jetson, or camera hardware deployment.

Q019 remains OPEN for Stage B operator artifact collection and permanent Evidence
Archive closure, Decision 363's temporary durable collection outcomes, Decision
364's durable ArtifactManifest handoff, and full Decision 365 Normal Stop/Kill
integration. Stage A does not substitute an in-memory handoff for the deferred
durable handoff, perform global collection, or authorize premature binding release.

Q024, Q022, Phase 16, and M015 remain OPEN. No new service, lifecycle state,
registry, evidence transport, automatic retry/replay, or recovery mechanism is
introduced by this slice.

---

# W044 - Q019 Durable ArtifactManifest Handoff

**Status:** Complete - bounded handoff implementation under Decisions 359/364,
developer automated testing, independent manual IPython validation, and independent
read-only source audit PASS.

## Purpose

Validate durable preservation of Ingestor's existing ArtifactManifest collection
handoff so it remains readable without original Session runtime bindings, including
after StorageManager restart. This completes the bounded handoff slice, not Stage B
collection, permanent archive closure, or full Normal Stop/Kill integration.

## Workflow

```text
Confirmed W043 Stage A preservation after W041/W042 receipt/publication prerequisites
    -> Controller requests explicit handoff preservation
    -> current durable journal/intake and Stage A coverage are protected and checked
    -> Ingestor compiles the existing ArtifactManifest handoff
    -> StorageManager writes and fsyncs same-directory temporary JSON contents
    -> non-overwriting publication and supported directory fsync preserve the handoff
    -> exact current readback confirms preservation
    -> later known-Session readback needs no original runtime bindings
```

After confirmed Stage A, call `controller.preserve_artifact_collection_handoff()`.
Controller checks current Stage A evidence/audit coverage against the protected
Ingestor compilation and verifies durable journal coverage. The existing compiler
groups accepted artifact-manifest evidence by artifact identity within the Session,
prefers finalized manifests, and retains initial manifests when finalized evidence
is missing. Missing or uncertain finalization remains explicit through
`missing_finalization_evidence` and the retained manifest information. Neither
missing artifacts nor successful finalization is invented.

StorageManager persists `session_<session_id>/artifact_collection_handoff.json`
using the existing `session_id` plus `artifacts` handoff representation. This file
is separate from `session_record_final.json`, the Evidence Archive, and scientific
artifact bytes. The handoff identifies artifacts; it is not collection success.

`PersistentStorageManager.write_artifact_collection_handoff(session_id, handoff)`
uses its preservation lock, fsynced/closed temporary contents, a same-directory
non-overwriting hard link, supported directory fsync, and exact readback. Identical
retries reconfirm durability without replacing or rewriting existing contents.
Conflicting or corrupted existing files are refused, not silently repaired.
Interrupted persistence remains unconfirmed; an explicit identical retry can
confirm complete matching contents after a failed publication/durability step.
Malformed identities, inconsistent finalization flags, duplicate artifacts/JSON
fields, and invalid handoff structure cannot establish preservation.

`PersistentStorageManager.read_artifact_collection_handoff(session_id)` validates
the saved handoff with a new StorageManager instance without the original
Controller, Ingestor, or AcquisitionNode Session bindings. No registry, discovery,
Session restoration, or scientific-file retrieval is needed for known-Session readback.

Applicable Q019 Controller and Ingestor release guards require current handoff
coverage, not merely a historical preservation result. Comparisons distinguish
JSON types. Controller rechecks after asynchronous unsubscription; Ingestor retains
intake/preservation guards through release commitment. Delayed preservation
requests cannot record their outcome in a subsequent Session's binding/history.
Existing non-Q019 paths retain their historical scope.

Handoff preservation itself does not complete or release the Session, alter Stage A
products, or close the Evidence Archive. The Evidence Archive remains OPEN for later Stage B.

## Independent manual IPython validation

- Durable preservation, new StorageManager restart readback, identical retry,
  unchanged Stage A and lifecycle: **6/6 PASS**.
- Finalized versus missing/uncertain finalization and independent handoff
  persistence: **5/5 PASS**.
- Conflicting/corrupted handoffs, rejected overwrite, interrupted publication,
  and safe explicit retry: **6/6 PASS**.

Total independent manual validation: **17/17 PASS**.

## Automated validation and independent audit

- Developer impact-selected automated checks: **24 passed**. Fifteen new tests
  cover durable roundtrip/restart, initial/uncertain and empty handoffs, identical
  retry, competing writers, corruption and malformed data, persistence interruption,
  protected post-Stage-A integration, release safety, and delayed-request isolation.
  Nine existing directly relevant checks cover Stage A success/failure, manifest
  grouping and initial-only compilation, journal-restored handoff compilation,
  legacy/stale Controller release, and exact/concurrent Ingestor release.
- **Independent read-only implementation audit: PASS.** No confirmed P0-P3 defects
  or required corrections. Source review verified the supported Decisions 359/364
  boundaries, preservation/readback, concurrency, identity consistency, and release
  safety. No additional probes or suites were executed during the audit because
  no concrete unresolved suspicion warranted them under impact-based testing.

These are previously executed developer tests and independent manual/audit results,
not software tests or IPython validation performed during documentation closure.
No full-suite result or new deployment validation is claimed for this slice.

## Limitations and completion

Only the bounded durable handoff slice is complete. W041-W043 retain their unchanged
historical records and independently validated scopes. Existing hard-link support,
same-filesystem publication, and platform-specific filesystem durability
prerequisites remain applicable. Power-loss behavior was not independently tested.
Validation concerns software/local persistence, not external NATS deployment,
multi-host, Jetson, or camera hardware operation. No new handoff repair operation
or automatic retry/replay is introduced.

Q019 remains OPEN for Stage B artifact collection and collection-evidence
persistence, permanent Evidence Archive closure, eligible-Session selection, and
full Normal Stop/Kill integration. Later Stage B use of the saved handoff remains
deferred. Q024, Q022, Phase 16, and M015 remain OPEN. No accepted architecture,
component ownership, lifecycle state, or evidence transport is changed.

---

# W045 - Q019 Stage B Artifact Collection and Persistent Evidence

**Status:** Complete - bounded Stage B collection/evidence-persistence implementation,
developer automated testing, independent manual IPython validation, and final
targeted independent read-only re-audit PASS after correction.

## Purpose

Validate later collection from W044's durable ArtifactManifest handoff under
Decisions 357, 358, 362, and 363 and their accepted LLC clarifications. StorageManager
uses a trustworthy persisted Stage A baseline without original Session bindings,
preserves actual collection outcomes, and directly archives its own evidence.
This completes collection/evidence persistence only, not permanent archive closure
or full Normal Stop/Kill integration.

## Workflow

```text
Explicit collection request for a known Session and stable evidence identity
    -> validate persisted Stage A products and W044 handoff under preservation lock
    -> retrieve scientific artifacts through existing Artifact Plane mechanisms
    -> retain actual retrieval/verification results and uncertain outcomes
    -> durably preserve temporary collection outcome and evidence identity
    -> append StorageManager evidence directly to the Session Evidence Archive
    -> update compilation summary with separate preservation origins
    -> exact current readback confirms archival independently of collection success
    -> safely retire the temporary outcome; Evidence Archive remains OPEN
```

Use `controller.collect_saved_session_artifacts(session_id, evidence_id=attempt_id)`
or `storage.collect_saved_artifacts(session_id, evidence_id=attempt_id)`. Retain the
caller-supplied unique identity for repeated requests and result readback. Existing
storage-root/component identity and deployment-local retrieval configuration remain
required; no Session restoration or participant discovery is performed.

StorageManager validates existing `runtime_evidence.jsonl`, `ingest_audit.jsonl`,
`compilation_summary.json`, `session_record_final.json`, and
`artifact_collection_handoff.json` after restart or another Session's archival.
Counts, evidence identities, provenance, completion information, Session associations,
and file/supported-directory durability are checked; a status flag or historical
cached confirmation is insufficient. Cross-Session acquisition envelopes and
incomplete intake-audit records cannot establish preservation confirmation.

Collection reuses existing source selection, deterministic non-overwriting
destinations, independent artifact attempts, and light verification. Scientific
sources remain unchanged. Retrieval success, verification, aggregate collection
result, temporary-outcome durability, archival confirmation, and preservation
warnings remain distinct. Failure and unknown outcomes are retained without
inventing success or treating evidence uncertainty as scientific-data loss.

`artifact_collection_outcome.json` durably retains the actual collection message
and stable evidence ID before append. StorageManager directly appends its persistent
`RuntimeEvidenceMessage` to the existing archive, without a JetStream round trip or
fabricated Ingestor audit. Summary provenance distinguishes Ingestor-accepted
acquisition evidence from directly persisted StorageManager evidence. Original
acquisition evidence, intake audit, final Session Record, handoff, and previously
confirmed collection evidence remain protected. Missing or inconsistent provenance
cannot authorize destructive replacement by an acquisition compilation.

Reusing an already confirmed identity returns its outcome without refetch or
duplicate evidence. Interrupted persistence remains unconfirmed. Existing
`ServiceMaintenanceInterface` recovery requires a new explicit administrator
`resume` decision and correlated `recover_archive_write` command with
`obligation={"session_id": session_id, "evidence_id": attempt_id}`. Journal-backed
authorization/attempt acceptance precedes recovery. A trustworthy matching pending
outcome can complete evidence append/summary persistence after restart without the
old Session intake, repeated scientific transfers, or replacement of confirmed
history. Conflicting or untrustworthy products are refused, not silently repaired.

## Independent manual IPython validation

- Initial Stage B independent manual validation: **9/9 PASS**.
- Independent correction validation of the two audit findings: **3/3 PASS**.

These are separate validation stages; the initial successful scenarios did not
establish that the subsequent source audit would pass without correction.

## Automated validation and independent audit

- Initial developer impact-selected automated checks: **32 distinct tests passed**.
- Initial independent source audit: **FAIL**, with two confirmed P2 defects:
  missing/inconsistent provenance could permit replacement of existing Stage B
  evidence, and cross-Session acquisition envelopes or incomplete intake audit
  could establish an invalid persisted Stage A baseline.
- Corrections strengthened pre-write archive consistency/provenance protection,
  validated envelope Session association and required audit fields, and retained
  the separately authorized interrupted-write recovery path.
- Developer correction checks: **14 passed**, including targeted regressions for
  both findings and directly affected creation, persistence, and recovery behavior.
- Final targeted independent read-only re-audit: **PASS**. Both original P2 findings
  were resolved; no remaining confirmed P0-P3 defects were found within scope.
  One additional temporary-directory probe confirmed authorized acquisition-archive
  repair after Ingestor journal reconstruction with durable acceptance and actual
  write confirmation. No full suite or unrelated regressions were rerun.

These are previously executed developer tests and independent validation/audit
results, not tests run during documentation closure. No full-suite result is
claimed for W045.

## Limitations and completion

Only the bounded Stage B collection and persistent collection-evidence slice is
complete. Preservation does not complete/release a Session or permanently close
the Evidence Archive. Known-Session lookup is not application-wide discovery.
Owner preservation locking serializes operations; multiple simultaneously
authoritative StorageManagers sharing one directory are not supported.

If interruption precedes temporary-outcome durability, missing outcomes are not
reconstructed from artifact existence; only still-retained live outcomes can be
preserved. Existing hard-link/filesystem and fsync prerequisites apply; power-loss
behavior was not independently tested. Validation used controlled software and
SSH/SFTP boundary doubles, not live external NATS, multi-host, Jetson, or hardware
acquisition validation. No automatic retry/refetch, new recovery subsystem,
evidence transport, registry, or lifecycle state is introduced.

W041-W044 retain their unchanged historical records and validated scopes. Q019
remains OPEN for permanent Evidence Archive closure, full Normal Stop/Kill
integration, eligible-Session selection, and overall integration validation.
Q024, Q022, Phase 16, and M015 remain OPEN.

---

# W046 - Q019 Permanent Evidence Archive Closure

**Status:** Complete - bounded explicit permanent closure implementation, developer
automated testing, independent manual IPython validation, and targeted independent
read-only re-audit PASS after correction.

## Purpose

Validate the separate operator-requested permanent closure contract under Decisions
357, 358, 362, and 363 and the accepted explicit-closure clarification. W045 collection
and evidence preservation do not automatically close an archive. This slice does
not implement Normal Stop/Kill orchestration or complete Q019.

## Workflow

```text
Separate explicit operator closure request for a known Session
    -> StorageManager checks unresolved writes under its preservation lock
    -> validate current persisted Stage A/B products, provenance, and final record
    -> fsync/readback confirms consistency and durability without cached bindings
    -> publish archive_closed=True in the existing compilation summary
    -> current readback reconfirms protected contents and closure
    -> ordinary and authorized writes cannot mutate closed products after restart
```

Call `storage.close_session_evidence_archive(session_id)` using the existing storage
root and original StorageManager component identity. No original Session binding,
SSH connection, new transport, or Session restoration is required. Collection
outcomes, evidence preservation, Session lifecycle, and archive closure remain
separate. Closure does not require successful retrieval or verification of every
scientific artifact: failed or unknown collection outcomes may coexist with closure
when all applicable outcomes are durably recorded.

StorageManager reuses the persisted Stage A/B baseline to check evidence identities,
Session associations, counts, provenance, complete intake audit, final Session
Record, and durable handoff. Pending outcomes, unresolved writes, conflicting or
incomplete products, and unconfirmed preservation block closure. A status flag,
cached confirmation, or successful artifact result alone cannot establish closure.

Only `evidence/compilation_summary.json` changes. Fsynced same-directory temporary
contents are atomically published, with supported directory fsync and current
product readback through commitment. Acquisition evidence, collection evidence,
intake audit, final Session Record, handoff, and scientific artifacts remain
unchanged. The existing preservation lock serializes closure with collection,
record writing, and recovery; overlapping closure requests publish only once.

Success returns `session_id`, `archive_closed=True`, `archival_confirmed=True`, and
product paths. Unsuccessful publication, durability, or readback raises instead of
confirming closure. If interruption follows summary publication, mutation remains
blocked; explicit retry, including after restart, reconfirms current closed contents
without rewriting or reopening them. Corruption remains unconfirmed, not silently
repaired. Existing authorized evidence recovery remains distinct and cannot modify
closed products. No extra closure file or self-referential evidence is introduced.

## Independent manual IPython validation

- Initial independent validation: **8/8 PASS**.
- Independent P2 correction validation: **2/2 PASS**.

These are separate validation stages. The initial successful scenarios did not
establish immutability for every equivalent path spelling.

## Automated validation and independent audit

- Initial developer impact-selected tests: **27/27 PASS** (17 new closure tests and
  10 directly affected persistence/recovery regressions).
- Initial independent source audit: **FAIL**, with one confirmed P2 defect.
  `session_session/nested/../session_record_final.json` bypassed the generic record
  guard because it inspected the unresolved parent name. After closure and restart,
  the protected final Session Record could be overwritten while the archive still
  reported closed. An independent temporary-directory probe reproduced the defect;
  two existing nearby tests passed but did not cover that alias after closure.
- Correction resolves the complete target path and configured storage root before
  identifying the managed final record. Public signatures and existing closure
  contracts are unchanged.
- Developer correction tests: **6/6 PASS**. The new regression reproduced the defect
  before correction and covers original/restarted owners and an aliased storage
  root; a positive regression preserves legitimate pre-closure writing. Selected
  existing tests cover alias concurrency, closed-write rejection, authorized record
  recovery, and normal record writing.
- Final targeted independent read-only re-audit: **PASS**. The original P2 finding
  was resolved, with no remaining confirmed P0-P3 findings within scope. No additional
  tests or probes were necessary during that re-audit under impact-based testing.

These are previously executed developer tests and independent validation/audit
results, not software tests or a new audit performed during documentation closure.
No full-suite result is claimed for W046.

## Limitations and completion

Only explicit permanent Evidence Archive closure is complete. W041-W045 retain
their unchanged historical records and validated scopes. Existing single-owner,
filesystem/fsync, and owner-access prerequisites apply; multiple simultaneously
authoritative StorageManagers sharing a directory remain unsupported. Power-loss
behavior was not independently tested. Validation used controlled local software
and SSH/SFTP boundary doubles, not live external NATS, multi-host, Jetson, or hardware
acquisition validation. No registry, database, new lifecycle state, automatic replay,
recovery subsystem, or scientific transformation is introduced.

Q019 remains OPEN for full Normal Stop/Kill integration, eligible-Session selection,
and overall integration validation. Q024, Q022, Phase 16, and M015 remain OPEN. Archive
closure does not complete or release the Session or close these broader milestones.

---

# W047 - Q019 Normal Stop Integration

**Status:** Complete - bounded Normal Stop implementation, developer automated
testing, independent manual IPython validation, and targeted independent read-only
re-audit PASS after correction of two P2 findings.

## Purpose

Validate Normal Stop under Decisions 356, 357, 362, 364, and 365, using the completed
W041 receipt, W042 producer/marker, W043 Stage A, and W044 durable handoff mechanisms.
Normal Stop completion is separate from later operator-requested Stage B collection
and separately requested permanent Evidence Archive closure.

## Workflow

```text
Explicit Normal Stop for the launched Session
    -> retain the Session's Q019 closeout association before asynchronous shutdown
    -> stop/finalize participating AcquisitionNodes and confirm their publications
    -> release only confirmed-clean node reservations and record active Experiment end
    -> confirm SynchronizationManager and Controller closing-Session publications
    -> durably publish the Session acquisition_evidence_completion marker
    -> independently verify complete durable Ingestor receipt through W041
    -> archive current protected Stage A evidence, audit, summary, and final record
    -> compile and durably preserve the separate ArtifactManifest handoff
    -> recheck current preservation under intake/storage/admission locks
    -> Session completes; Evidence Archive remains OPEN
```

Call `await controller.normal_stop_session(communication=controller_communication,
receiving=ingestor_communication, result_window_s=..., reason=None)` with the original
launch communication, matching Ingestor receiver, and configured StorageManager.
The launch window bounds node shutdown requests; the explicit result window bounds
producer closeout requests. No new command schema, lifecycle state, transport, or
service ownership is introduced.

Completion requires confirmed producer publication, independent receipt verification,
current durable Stage A readback, marker identity, all required Controller-owned
evidence, and matching durable handoff. Current acquisition envelopes and their
audit must match the preserved final Session Record. Intake, StorageManager
preservation, and Controller admission locks remain held in that order through
the synchronous completion commitment; no synchronous lock spans an await.

Cancellation propagates and clears temporary operation admission, but retains the
Session's Q019 association, evidence, journals, and outstanding obligations. Failed
or uncertain preservation cannot permit legacy finalization or binding release.
Node cleanup failures retain the existing failed-Session behavior. Late accepted
or rejected acquisition intake blocks completion when record/audit coverage is
missing, without replacing the preserved baseline. Explicit retry can persist
changed intake through existing Stage A interfaces, without repeating confirmed
node shutdown or refinalizing scientific files. Unsafe or interrupted products
still require existing authorized recovery, not implicit repair.

Normal Stop does not automatically collect artifacts, permanently close the archive,
or release retained service bindings. Existing explicit binding release preserves
the terminal Session Record. Later Stage B uses the durable saved handoff without
restoring original bindings; permanent closure remains a separate operator request.

## Independent manual IPython validation

- Initial independent validation: **6/6 PASS**.
- Independent correction validation: **3/3 PASS**.

These are separate validation stages; the initial passing scenarios did not cover
the two subsequently reproduced failure windows.

## Automated validation and independent audit

- Initial developer impact-selected tests: **19/19 PASS**.
- Initial independent read-only audit: **FAIL**, with two confirmed P2 defects.
  Cancellation before marker creation allowed legacy finalization to complete
  without receipt verification, Stage A preservation, or durable handoff. A separate
  controlled cross-thread probe accepted late acquisition intake after handoff
  preservation; Normal Stop completed while the final Session Record omitted the
  envelope and its audit. Stored scientific data was not demonstrated lost.
- Correction establishes the existing Q019 association before the first await and
  retains it through failure/cancellation. Completion now compares current envelopes
  and audits against the durable final record under existing locks, rejecting missing
  coverage without substituting an unarchived snapshot.
- Developer correction tests: **12/12 PASS** - four new regressions and eight directly
  affected existing tests. Coverage includes pre-marker cancellation, missing
  synchronization confirmation, late accepted and rejected intake, preservation
  of existing products/journals, explicit retry, and unchanged public interfaces.
- Final targeted independent read-only re-audit: **PASS**, both original P2 findings
  resolved, with no remaining confirmed P0-P3 findings. No additional tests were
  necessary during that source re-audit under impact-based testing.

These are previously executed developer tests and independent validation/audit
results, not software tests or another audit performed during documentation closure.
No full-suite result is claimed for W047.

## Limitations and completion

Only bounded Normal Stop integration is complete. W041-W046 retain unchanged
historical validation records and scopes. Controlled local software/broker-double
coverage and reported IPython checks do not establish live external NATS, multi-host,
Jetson, hardware, or power-loss validation. Existing W041 receiving-origin/history
requirements and StorageManager filesystem/durability prerequisites still apply.
No automatic replay, recovery subsystem, scientific transformation, eligible-Session
discovery, or implicit Stage B/closure operation is introduced.

Q019 remains OPEN for Kill Session integration, eligible-Session selection, and
overall integration validation. Q024, Q022, Phase 16, and M015 remain OPEN.

---

# W048 - Q019 Kill Session Integration

**Status:** Complete - bounded Kill implementation, targeted developer testing,
independent manual IPython validation, and final independent read-only re-audit
PASS after correction of all previously identified findings.

## Purpose

Validate explicitly authorized Kill under Decisions 034, 113, 313, and 357-365,
using existing evidence, handoff, storage, lifecycle, and recovery mechanisms.
Kill preserves available information without claiming Normal Stop completeness.

## Workflow

Call `await controller.kill_session(communication=controller_communication,
result_window_s=..., operator_authorized=True, reason=None)` for the launched
Session with its original evidence owners.

```text
Explicit operator-authorized Kill
    -> retain the bound Ingestor's Kill handoff obligation before any suspension
    -> record experiment_abort for an active Experiment and abort the Session
    -> attempt participant shutdown; report actual cleanup results and uncertainty
    -> preserve available journal-backed evidence, intake audit, partial summary,
       final aborted Session Record, and verified ArtifactManifest handoff
    -> retain outstanding safety, preservation, and resource-release obligations
```

Local `cleanup_occurred=True` does not confirm participant cleanup or hardware
safety. Partial preservation does not establish complete acquisition receipt;
unavailable information and unconfirmed cleanup remain explicit. Kill neither
automatically collects scientific artifacts nor permanently closes the archive.

Later operator-requested Stage B collection can use the durable partial handoff
without original runtime bindings. Additional verified manifests from authorized
recovery may refresh it only before the first Stage B attempt. Any attempt,
including failed or incomplete collection, makes the handoff immutable. Existing
historical evidence, collection outcomes, and permanent archive closure remain
protected. Repeated Kill reports the verified durable closure state without mutation.

Ingestor release requires matching current durable preservation and handoff
coverage, including admitted Kill obligations with empty intake or unavailable
archival confirmation. Failed release retains the binding, evidence, and journal.
Kill retry and Controller release reject current acquisition envelopes or intake
audit not represented in the immutable final Session Record. Intake and storage
guards protect synchronous confirmation; release rechecks after asynchronous
unsubscription without holding synchronous preservation locks across an await.
Unsafe writes require existing authorized recovery, not implicit repair or replay.

## Independent manual IPython validation

- Initial independent validation: **5/5 PASS**.
- First correction revalidation: **4/4 PASS**.
- Final empty-intake correction revalidation: **2/2 PASS**.

## Automated validation and independent audit

- Original developer impact-selected tests: **45/45 PASS**.
- Initial independent audit: **FAIL**, two P2 findings and one P3 finding.
  Partial Kill without a completion marker could release Ingestor without durable
  handoff; late accepted acquisition envelopes or rejected-intake audit could be
  omitted from the immutable final record while preservation was reconfirmed;
  repeated Kill incorrectly reported an already closed archive as open.
- First corrections require partial-Kill handoff coverage, exact current
  acquisition-envelope/audit coverage, and verified closure-state reporting.
  Developer correction tests: **13/13 PASS**.
- Subsequent independent re-audit: **FAIL**, remaining P2 empty-intake case.
  Failed compilation-summary persistence left confirmation unavailable; release
  incorrectly interpreted that absence as no Kill preservation obligation.
- Final correction registers a binding-local Kill handoff obligation before
  asynchronous shutdown, retains it through failure/cancellation, and clears it
  only after confirmed release. Targeted developer tests: **9/9 PASS**.
- Final independent read-only re-audit: **PASS**, all previous defects resolved,
  with no remaining confirmed P0-P3 findings. It independently ran four focused
  tests covering failed summary persistence, cancellation/retry, empty-intake
  handoff failure/retry, and concurrent intake during release unsubscription;
  **4 passed, zero failures or skips**.

These are prior developer testing and independent validation/audit results, not
tests or another audit performed during documentation closure. No full-suite
result is claimed for W048.

## Limitations and completion

Only bounded Kill integration is complete. W041-W047 historical records remain
unchanged. This record does not claim live external NATS, multi-host, Jetson,
hardware, or power-loss validation. Existing journal, receiving, filesystem,
and explicit authorized-recovery prerequisites remain applicable. No automatic
recovery, application restoration, new lifecycle state, or evidence subsystem is
introduced. Normal Stop completeness and resource-safety requirements are unchanged.

Q019 remains OPEN for eligible-Session selection and overall integration
validation. Q022, Q024, Phase 16, and M015 remain OPEN.

---

# W049 - Q019 Eligible-Session Selection and Multi-Session Collection

**Status:** Complete - bounded implementation, targeted developer testing,
independent manual validation, and final independent read-only audit PASS after
correction of the original P2 and P3 findings.

## Purpose

Validate Decisions 359, 360, and 364's saved-Session enumeration, independent
eligibility and collection-availability assessment, and operator-selected collection
using existing W041-W048 persistence, handoff, recovery, and closure mechanisms.

## Workflow and interfaces

```text
StorageManager enumerates existing persistent Session directories and records
    -> independently confirms each candidate's lifecycle and collection availability
    -> retains unavailable candidates with separate blockage reasons
Operator selects one or multiple confirmed eligible and available Sessions
    -> Controller independently processes each selected Session
    -> StorageManager revalidates under collection guards before retrieval/persistence
    -> existing per-Session collection preserves actual outcomes and evidence
    -> report individual results and complete_success, partial_success, or failure
```

- `PersistentStorageManager.list_saved_sessions()` lists saved candidates without
  a registry, original runtime bindings, or application restoration.
- `get_saved_session_collection_status(session_id)` reports Session identity,
  confirmed lifecycle state, eligibility, availability, and separate reasons.
- `collect_saved_artifacts(session_id, *, evidence_id, require_eligible=True)`
  enforces ordinary selection requirements by default. Explicit `False` preserves
  existing internal Stage B/recovery preconditions, not ordinary operator selection.
- `Controller.collect_saved_session_artifacts(session_id, *, evidence_id)` enforces
  the same requirements for the existing single-Session operator entry point.
- `collect_selected_session_artifacts(selections)` accepts a Session-ID-to-stable-
  evidence-ID mapping and reuses per-Session collection independently. Ineligible or
  unavailable candidates are rejected without collection; individual failures do
  not prevent processing other valid candidates. Results include assessments,
  collection outcomes/errors, and an overall summary.

Eligibility requires durably confirmed `completed`, `failed`, or `aborted`;
`stopping` or unverified terminal information does not qualify. Scientific-file
incompleteness, absence, corruption, or unconfirmed participant cleanup does not
independently disqualify a terminal Session. Collection availability separately
requires verified safe preservation information. Missing, inconsistent, corrupted,
or interrupted preservation blocks ordinary collection pending existing authorized
recovery; permanently closed archives cannot accept further collection.

Listing is observational; collection revalidates under existing preservation and
handoff guards. Stable evidence identities preserve idempotency without automatic
refetch, repair, retries, or cross-Session transactions. No special ordering is
required. Selection does not authorize hardware/resource release or change lifecycle.
Existing handoff freezing, immutable records/history, and archive closure remain intact.

## Validation and audit history

- Initial developer tests: **14/14 PASS**.
- Initial independent manual IPython validation: **6/6 PASS**.
- Initial independent read-only audit: **FAIL**. P2: the existing single-Session
  API omitted eligibility enforcement, allowing retrieval from persisted `stopping`.
  P3: nested W049 `IsolatedAsyncioTestCase` fixture cleanup silently failed because
  the nested fixture had no initialized runner, causing temporary-resource problems.
- Corrections explicitly enforce eligibility in ordinary Controller APIs and
  change StorageManager's default after caller review. Internal Stage B/recovery
  callers explicitly retain different preconditions where permitted. W049 fixture
  cleanup callbacks register with the active owner; tests verify both resource
  removal and observable cleanup failure without skipping remaining callbacks.
- Corrective developer tests: **24/24 PASS**.
- Independent manual correction validation: **6/6 PASS**; the Windows HDF5
  temporary-file cleanup error did not recur.
- Final independent read-only audit: **PASS**. Both original findings fully
  resolved; no new confirmed P0-P3 findings. Six focused tests passed with zero
  failures or skips. An independent mixed-selection resource probe confirmed zero
  test errors/failures, removed temporary root, and zero additional open HDF5 files.

These are prior developer tests and independent validation/audit results, not tests
or another audit performed during documentation closure. No full-suite result is
claimed. No production resource-lifecycle defect was demonstrated by the fixture issue.

## Limitations and remaining work

Enumeration uses the configured records directory, not discovery of other storage
roots, and does not pre-probe scientific sources. Validation is software/fixture-
based; it does not establish live external NATS, multi-host, Jetson, hardware,
deployment, or power-loss guarantees. Existing filesystem, journal, receiving,
and authorized-recovery prerequisites remain applicable. GUI presentation remains
future work outside this repository; no new lifecycle, registry, or recovery
infrastructure is introduced. W041-W048 historical records remain unchanged.
Decision 426 later places the separately packaged GUI project under top-level
`gui/` in this repository; that placement amendment does not change W049's scope,
evidence or limitations.

Q019 remains OPEN for overall integration validation across its completed bounded
slices, including their combined lifecycle, preservation, recovery, and collection
boundaries. W049 does not establish that broader validation or close Q019.
Q022, Q024, Phase 16, and M015 remain OPEN.

---

# W050 - Q019 Consolidated Session Preservation and Collection Integration

**Status:** Complete - W041-W049 independently validated/audited, overall
independent manual integration validation PASS, and final independent integration
source audit PASS with no confirmed P0-P3 production defects. Q019 is CLOSED.

## Scope and accepted contracts

Decisions 356-366 and the accepted Decision 364 selection clarifications are
implemented through the completed W041-W049 slices:

- W041: durable Session-specific receiving progress, journal-before-confirmed-ACK,
  independent receipt proof, and non-overlapping JetStream routing.
- W042: producer publication confirmations and stable Controller completion marker.
- W043: protected Stage A evidence/audit/summary and separate final Session Record.
- W044: verified durable ArtifactManifest handoff independent of runtime bindings.
- W045: Stage B collection and direct durable collection evidence with authorized
  interrupted-write recovery and no implicit refetch.
- W046: separate explicit permanent closure and immutable archived products.
- W047: complete Normal Stop preservation before successful completion.
- W048: authorized Kill, Experiment abort, explicit partial preservation and safety
  obligations, and authorized pre-collection partial-handoff refresh.
- W049: persisted enumeration, terminal eligibility versus collection availability,
  independent single/multi-Session collection, and aggregate outcome reporting.

Historical slice records and their failed audits, corrections, and validation
results remain unchanged. Closure does not change accepted contracts or owners.

## Composite integration scenarios

`tests/test_session_preservation_integration.py` uses actual domain and command
owners with controlled broker/SFTP doubles:

1. Scientific acquisition and Normal Stop, durable receipt and preservation,
   handoff and safe service release, retained-service reuse for Kill with Experiment
   abort, restart enumeration, saved single/multi-Session collection, idempotency,
   and explicit permanent closure. Source bytes, historical evidence/audit/records,
   retained Kill reservations, and post-closure rejection are checked.
2. Interrupted collection-evidence persistence, unavailable status after restart,
   rejected unauthorized recovery, accepted specifically authorized recovery,
   stable-outcome readback without refetch, and subsequent closure.
3. Permanent sequential-Normal-Stop regression: both Sessions produce actual
   scientific output, retain separate durable marker/receipt and finalized handoff
   identities, safely release and reuse the same services/adapters, preserve the
   first Session's bytes/records, and appear eligible and available after restart.

The third scenario is named
`test_successive_normal_stops_preserve_separate_sessions`. Test-double delivery
selects the current Session's consumer by filter and delivers only matching
history; it does not feed one Session's history into another's journal.

## Validation and audit evidence

- Prior developer integration testing: **7/7 PASS** (two composite workflows and
  five impact-selected existing controls).
- Independent manual IPython integration validation: **2/2 PASS**, including
  temporary-resource cleanup.
- Final comprehensive independent read-only source audit: **PASS**, no confirmed
  P0-P3 production defects and no required correction. Both committed composites
  passed independently (**2 tests, zero failures/skips**). An additional temporary
  sequential Normal Stop probe passed after matching real Session-filtered broker
  delivery; initial probe failures were test-double delivery issues, not production
  defects. The audit recommended retaining the successful probe as permanent coverage.
- Closure preparation added that permanent regression. Newly executed developer
  tests: **3/3 PASS**, covering the new scenario and the two existing composites
  directly affected by the test delivery helper. No production code was changed,
  no full suite was run, and no additional independent validation/audit is claimed.
- `git diff --check` and documentation consistency checks passed during closure.

## Limitations and remaining work

Integration validation uses simulated broker/SFTP infrastructure. It does not
establish live hardware, external NATS deployment, multi-host/Jetson operation,
or power-loss guarantees. The integrated scientific product is JSONL and correctly
reports `copied_unverified`; validated HDF5 verification remains in the slice
coverage. Existing intact broker-history, journal, hard-link/filesystem, and
durability prerequisites remain applicable.

Q019 closure does not implement automatic recovery, application restoration,
journal deletion, scientific transformation, a GUI, or new lifecycle states.
Q022, broader Q024 (including deferred journal/resource retirement), Phase 16, and
M015 remain OPEN, with their existing separate implementation, deployment, and
validation criteria unchanged. W050 closes Q019's supported evidence-closeout,
collection, selection, and overall software integration scope only.

---

# W051 - NATS Ingestor-StorageManager Persistence Boundary

**Status:** Complete, independently validated and audited after correction.

## Implemented workflow and interfaces

Under Decisions 137 and 375, `NatsIngestorCommunication.persist_accepted_envelope()`
delivers previously accepted Session intake to the existing StorageManager owner
through NATS. `NatsStorageManagerCommunication` executes `persist_envelope`,
`read_envelopes`, and `read_session_preservation` through authoritative owner
methods and locks. Stable command/requester/target identities accompany envelopes
in the existing records JSONL; no new persistence store or service owner is created.

StorageManager flushes/fsyncs writes, performs supported directory synchronization,
and verifies exact current owner-side readback before durability confirmation.
Identical retries, including after restart, reconfirm rather than append;
conflicting command reuse is rejected. Fresh-only NATS replies and per-attempt
`request_nonce` correlation reject historical and delayed responses. Failed,
timed-out, or cancelled requests retain Ingestor's accepted intake.

Ingestor's `compile_session_evidence` and `verify_acquisition_receipt` NATS
operations reuse journal-verified compilation and W041 receipt proof. Publication,
journal acceptance, receipt, and archival confirmation remain distinct.
Point-in-time owner readback is not a distributed lock or permission to release
or complete a Session. Existing Q019 recovery and immutable-archive guards remain.

Every present `persistence_command` block is validated before retry matching or
confirmation. Malformed, null, incomplete, or invalid identity metadata is refused
without appending, truncating, rewriting, or automatically repairing history.
Legitimate legacy records without that field remain supported.

## Validation and audit evidence

- Initial developer testing: **32 targeted tests PASS**.
- Initial independent manual IPython validation: **11/11 PASS**.
- Initial independent audit: **FAIL**, one P2: damaged persisted correlation was
  mistaken for an absent command, allowing duplicate envelope writes on retry.
- Correction: validation in StorageManager's locked record reader before matching
  and readback; public NATS regressions for null/incomplete metadata, restart,
  unchanged history, and legacy compatibility.
- Corrective developer testing: **13 targeted tests PASS**.
- Independent manual IPython revalidation: **14/14 PASS**.
- Final independent read-only re-audit: **PASS**, original P2 resolved and no
  remaining confirmed P0-P3 findings. Five committed focused tests and one
  temporary probe passed; the probe covered four additional malformed metadata
  cases, new-command rejection, direct confirmation rejection, and unchanged bytes.

These are previously executed results, not new testing during documentation closure.

## Limitations and remaining work

Validation uses actual service owners/adapters with broker doubles; it establishes
no live NATS, multi-host, hardware, or independently tested power-loss guarantees.
Completely removed correlation metadata is indistinguishable from genuine legacy
history; no tamper-proof integrity guarantee is claimed.

This bounded slice does not establish full independent-service deployment.
Controller closeout/release, AcquisitionNode and SynchronizationManager adaptation,
cross-process maintenance and authorized recovery, role launchers, and installation
verification remain outstanding. Q022 remains OPEN. Q019 remains CLOSED in W050;
Q024, Phase 16, and M015 remain OPEN. Historical workflows are unchanged.

---

# W052 - Shared-Process Correlated Envelope Persistence

**Status:** Complete, independently validated and audited.

## Implemented workflow and interfaces

Decision 376 permits local communication between distinct Ingestor and StorageManager
owners within one process. Construct `InMemoryIngestor` with its existing
`PersistentStorageManager` and `correlated_persistence=True`. In this explicit
mode, `receive_envelope()` retains accepted intake without legacy automatic
uncorrelated forwarding. `await persist_accepted_envelope(envelope,
command_id=...)` calls the same authoritative StorageManager correlated writer
locally, without internal NATS, a second owner, or another persistence mechanism.
Legacy construction and transport-callback behavior remain supported.

Stable command/requester/target identity remains in existing records JSONL.
StorageManager retains persistence locking, flush/fsync, supported directory
synchronization, correlation validation, and exact current readback. Identical
retries, including after reconstructing both components, do not append; conflicting
command reuse is refused. Invalid correlation/history cannot authorize repair or
duplicate append, and legitimate uncorrelated legacy records remain compatible.

Ingestor retains its binding lock through synchronous local owner confirmation,
using existing intake-to-storage lock ordering. Concurrent Session-binding abort
cannot overtake persistence; subsequent persistence against the aborted binding
is rejected without another append. Persistence failure retains accepted intake.
A failed runtime-evidence journal blocks confirmation; existing runtime evidence
journal-before-acknowledgment behavior is unchanged. Persistence confirmation is
not acquisition-intake durability or archival completion.

W051's NATS adapters remain compatible for existing external/compatibility use.
Existing Q019 preservation, authorized recovery, and immutable archive protections
remain; closed archives reject new writes while identical persistence readback
can reconfirm already stored records without changing archived products.

## Validation and audit evidence

- Developer verification: **17 distinct targeted tests PASS**.
- Independent user-run manual IPython validation: **16/16 PASS**.
- Independent read-only audit: **PASS**, no confirmed P0-P3 defects.
- Audit checks: **eight focused tests and two temporary probes PASS**, including
  binding-abort ordering and rejection of combined legacy/correlated forwarding.
- The binding-abort probe was retained as
  `test_binding_abort_waits_for_local_persistence` in
  `tests/test_local_persistence.py`; **four focused developer tests PASS**.
  Explicit events coordinate actual owner calls without sleeps or mocked locks;
  byte readback verifies no append after abort. Its presence in committed HEAD
  was verified before closure (file commit
  `cb7dc6160aed96e794840bfc6a61012105b8af84`).

These are previously executed results, not new software testing or independent
validation during documentation closure. W051's history is unchanged.

## Limitations and remaining work

Synchronous local disk I/O may block the calling event loop and cannot be
interrupted by task cancellation during the synchronous section. Restart coverage
resupplies acquisition intake; durable AcquisitionNode-to-Ingestor intake
reconstruction remains unimplemented. Shared-process bootstrap and lifetime
enforcement are deferred, not established merely by constructing both components.
No independently validated live NATS, multi-host, hardware, or power-loss
guarantees are claimed.

Q022 remains OPEN for acquisition/Experiment/synchronization adaptation,
Controller closeout/release, external maintenance/recovery, configuration/launch
and installation verification. Q019 remains CLOSED; Q024, Phase 16, and M015
remain OPEN. This closes only the supported local persistence slice.

---

# W053 - Product-Based Scientific Acquisition and Operational Evidence

**Status:** Complete, independently validated and audited after correction;
bounded Q022 Slice 3A under Decisions 377-378.

## Implemented workflow and interfaces

Installation-declared `ScientificProductDeclaration` records define supported
products; explicit Experiment `ScientificOutputSelection` records determine what
is acquired. `DeviceAdapter.collect_products(products, *, session_id,
experiment_id, acquisition_node_id)` produces selected declaration-keyed rows
separately from operational RuntimeEvidenceMessages.
`DeviceManager.collect_products(products_by_device, *, session_id, experiment_id,
acquisition_node_id)` coordinates adapters and retains completed partial results.
Empty product selections perform no scientific reads. No legacy
`collect_records()` or `collect_scientific_records()` fallback remains in the
active node collection pathway.

`AcquisitionNode.run_one_iteration()` coordinates selected observations and their
per-observation metadata into LocalStorageManager products, not Ingestor intake.
JSONL/HDF5 persistence retains applicable observation identity/order, available
native timestamps, framework Session/Experiment timing, provenance, and artifact
manifests. Non-frame metadata stays with its scientific observation without
frame-name inference. Iteration counts describe rows accepted by local storage;
they do not replace its flush/finalization durability confirmation.
AcquisitionNode no longer produces, batches, or forwards routine scientific
envelopes.

Session start/stop, acquisition-health observations and interpretations, failures,
and artifact manifests remain separate operational evidence. Retained immutable
RuntimeEvidenceMessage snapshots preserve producer/Session identity across
publication failure and retry. `publish_new_runtime_evidence()` and the existing
manifest publisher complete applicable durable publication before Session-scoped
command results. Ingestor retains journal-before-ACK, evidence-ID deduplication,
known-Session reconstruction, and persistent compilation. Publication, durable
acceptance, complete receipt, and archival remain distinct confirmations.

## Audited failure and correction

The initial audit found a P2: DeviceManager collected both devices, but an
operational-evidence intake exception while processing the first result stopped
AcquisitionNode before persisting the second device's already-acquired observation.
The first artifact finalized with one row and the second with zero.

Correction `2afac85` attempts scientific persistence across all completed results
before operational-evidence handling. Individual row, product, device, and
evidence errors do not unnecessarily prevent other writable observations from
receiving persistence attempts. Partial-collection results follow the same
preservation path. Single failures remain identifiable; multiple independent and
nested failures retain their original exceptions. Failure-evidence handling errors
do not mask the acquisition failure. Failed iterations report failure and prevent
ordinary iteration replay; retained evidence is not duplicated.

Failed writes are reported, not claimed recovered. No new durable scientific
retry mechanism, evidence transport, or automatic replay was introduced.
Scientific finalization and existing Q019 receipt, Stage A/B, handoff, Normal
Stop/Kill, release, authorized recovery, and immutable archive protections remain.

## Validation and audit evidence

- Initial developer verification: **80 distinct targeted tests PASS**.
- Initial independent user-run manual IPython validation: **17/17 PASS**, covering
  selected products, local observations/metadata/timing/provenance, manifests,
  lifecycle evidence, unselected products, no scientific-envelope intake,
  operational durability/deduplication, restart reconstruction, and partial failure.
- Initial independent source audit: **FAIL**, the P2 scientific-observation loss
  after operational-evidence intake failure described above.
- Corrective developer verification: **37 distinct targeted tests PASS**, including
  seven permanent regressions for two-device intake failure, independent scientific
  writes, multiple errors, partial collection, other products/rows, and failure-
  evidence error reporting, with preservation, lifecycle and publication controls.
- Independent user-run corrective manual IPython validation: **18/18 PASS**.
- Final independent read-only re-audit of `2afac85`: **PASS**, original P2 resolved,
  no remaining confirmed P0-P3 findings. **13 focused regression tests and two
  independently constructed negative probes PASS**. The probes combined row
  serialization, invalid/duplicate operational evidence, nested ExceptionGroups
  and failure-evidence errors, and injected an actual Ingestor journal `fsync`
  failure. Writable scientific observations survived without false acceptance,
  successful iteration, or scientific replay.

These are previously executed results, not new software tests, manual validation,
or another audit during documentation closure. Developer runs overlap; the initial
and corrective counts are separate, not an additive unique-test total.

## Limitations and remaining work

Verification used temporary local storage, simulated devices and broker doubles.
It establishes no live external NATS, multi-host deployment, hardware, or power-loss
guarantees; an injected `fsync` failure is not power-loss validation. A persistence attempt
does not guarantee successful storage, and unavailable evidence acceptance remains
unconfirmed. This is not complete independent-service deployment.

Slice 3B still owns removal of obsolete Ingestor scientific-envelope intake/audits,
StorageManager scientific-envelope persistence/recovery, NATS commands and
compatibility paths, redundant exports/tests/demos/active documentation, and
reconciliation of owner-level Session Records, Normal Stop/Kill, release blockers,
compilation, recovery, and archival closeout. Retain historical interpretation only
where accepted contracts require it; do not rewrite preserved records. Decision
378's final independent integration audit must verify functional preservation and
absence of obsolete scientific-envelope architecture after replacement.

W051/W052 remain unchanged historical validations, not justification for keeping
superseded code. Only Slice 3A is closed. Decision 378's overall replacement and
Q022 remain OPEN; Q019 remains CLOSED. Q024, Phase 16, and M015 remain OPEN.

---

# W054 - Operational Evidence Closeout and Scientific-Envelope Removal

**Status:** Complete, independently validated and audited after correction;
bounded Q022 Slice 3B under Decisions 313 and 376-378.

## Implemented boundary and interfaces

Scientific observations and per-observation metadata remain AcquisitionNode-local
in LocalStorageManager products under the installed/selected product contract
validated in W053. Ingestor no longer accepts or persists routine scientific
observations. Obsolete scientific-envelope intake, journaling, auditing,
compilation, recovery, correlated persistence, NATS commands/dispatch, exports,
compatibility paths and redundant tests/demos are removed, not retained as shims.
The removed Ingestor APIs include `receive_envelope()`,
`persist_accepted_envelope()`, `accepted_envelopes`, `ingest_audit`, and the
scientific `correlated_persistence` constructor option.

`InMemoryIngestor.receive_runtime_evidence()` retains operational evidence and
ArtifactManifests, journal-before-ACK, evidence identity/conflict rejection,
deduplication, complete runtime intake auditing and known-Session reconstruction.
`compile_persistent_runtime_evidence()` and
`compile_durable_session_evidence(session_id)` retain persistent compilation and
journal-verified operational evidence, audit and manifest-handoff readback. W041
receipt verification remains independent of publication and archival confirmation.

`PersistentStorageManager(storage_root, *, global_artifact_root=None,
retrieval_endpoints=None, evidence_publisher=None, component_id="storage")` takes
an explicit directory root, not a scientific-envelope record filename. It retains
Session Records, Evidence Archives, global scientific-artifact collection,
authorized recovery and permanent closure, without observation appenders or
correlated envelope writers. Ingestor and StorageManager remain distinct owners
with permitted local calls under Decision 376; no second owner is instantiated.

`NatsIngestorCommunication` retains operational compilation and verified-receipt
requests. `NatsStorageManagerCommunication` retains readiness and preservation
readback. Existing fresh-only replies and per-attempt correlation remain; no
envelope persistence/readback command remains. This is not complete cross-process
orchestration or shared-lifetime bootstrap.

## Preserved closeout and release guarantees

Normal Stop still requires producer publication confirmation, its completion
marker, independently verified durable receipt, Stage A preservation and durable
ArtifactManifest handoff before completion. Kill preserves available operational
evidence with explicit uncertainty rather than claiming complete receipt or
participant cleanup. Admitted Kill obligations block release even with empty
intake or unavailable archival confirmation. Scientific-envelope counts or
receipts are no longer completion requirements.

New Session Records preserve configuration, lifecycle, Experiment outcomes and
cleanup context separately from operational archive contents. Strict plain-data
interpretation of historical Session Record envelope/audit fields remains where
required; no legacy writers are restored and historical products are not rewritten.
Current operational evidence, the complete intake audit and manifest coverage
govern preservation and release. Stage A/B, saved-Session eligibility/collection,
authorized interrupted-write recovery without refetch, immutable permanent
closure, and successive service reuse retain their existing contracts.

Controller release locks Ingestor intake before StorageManager preservation,
retaining both through the final synchronous checks and binding retirement,
never across asynchronous unsubscription. Intake completed before the final
guard invalidates stale confirmation; intake attempted inside it waits.
Evidence accepted after Controller retirement remains Ingestor-owned. Ingestor
retains its binding/evidence and rejects release against stale archival coverage.
Existing compilation and Stage A reconciliation can preserve additional coverage
only within accepted lifecycle boundaries; Stage B history and closed archives
are not rewritten, and no automatic recovery is introduced.

## Audit findings and corrections

The initial independent audit of `4f7ee65` returned **FAIL**:

- **P2:** Normal Stop Controller release could miss concurrent accepted evidence,
  rejected intake, or duplicate redelivery after its final intake snapshot. Release
  succeeded with 11 current audit entries but only 10 archived; Ingestor's own
  release guard retained the evidence. The correction extends existing intake ->
  preservation locking across authoritative checks and Controller retirement.
- **P3:** A product-acquisition failure test retained unused envelope-handoff
  policy configuration. The obsolete fields were removed while preserving the
  actual `collect_products()` failure regression.

Three deterministic race regressions reproduced the P2 before correction. Six
permanent regressions cover all three intake variants during unsubscription and
final readback, retained evidence/audit, stale-archive rejection and serialized
retirement. The final independent corrective re-audit of
`7f500684e7288a20ead03400038ac9989f7064c1` returned **PASS**: both findings resolved,
with no remaining confirmed P0-P3 findings in the corrective scope.

## Verification history

- Initial developer full regression: **848 run, 841 passed, 7 optional skips**.
- Initial independent user-run IPython validation: **9/9 manual checks and 3/3
  Session-preservation integration tests PASS**.
- Initial independent audit: **FAIL**, the P2/P3 above; **21 focused tests PASS**
  with independent negative probes, including the three release-race reproductions.
- Corrective developer verification: **32 focused tests PASS**; full regression
  **854 run, 847 passed, 7 optional skips, zero failures/errors**.
- Independent user-run corrective IPython validation: **9/9 PASS**, comprising
  the six race regressions and three preservation integration tests.
- Final independent corrective re-audit: **PASS**, with **25 focused tests and
  10 independent deterministic probes PASS**. Probes exercised the three intake
  variants at unsubscription, final readback and immediately before retirement,
  plus cancellation with waiting intake. They also checked accepted-boundary
  reconciliation, release/reuse and cross-Session rejection.

These are recorded prior results, not tests or a new audit during documentation
closure. Runs overlap and must not be combined into a unique-test total.

## Limitations and remaining scope

Verification used simulated devices, broker/SFTP infrastructure and temporary local
storage; it does not establish live hardware, multi-host deployment or power-loss
guarantees. Synchronous storage I/O can block the calling event loop. Remaining
cross-process Controller, acquisition/Experiment, synchronization,
maintenance/recovery and release adaptation, shared-process bootstrap/lifetime
enforcement, configuration, role launching and installation checks are not closed.

W041-W053 retain their historical records, including superseded W051/W052
scientific-envelope validation. W054 closes only Slice 3B. The combined Decision
377-378 replacement still requires final independent functional integration and
legacy-removal (zombie-code) auditing across AcquisitionNode, DeviceAdapter,
DeviceManager, Ingestor, StorageManager, Controller and NATS boundaries. No final
Decision 378 acceptance is claimed. Q019 remains CLOSED; Q022, Q024, Phase 16 and
M015 remain OPEN.

---

# W055 - Scientific-Product Replacement Integration and Final Acceptance

**Status:** Complete, final implementation acceptance of Decisions 377-378,
following W053/W054 independent validation/audits, the combined integration audit,
and targeted verification of its remaining test-only P3 correction.

## Accepted implementation and integration scope

Installation-declared ScientificProductDeclarations and explicit Experiment
ScientificOutputSelections govern DeviceAdapter/DeviceManager collection.
AcquisitionNode coordinates LocalStorageManager JSONL/HDF5 persistence of
scientific observations and associated metadata regardless of size. Identity,
ordering, available native timestamps, framework timing and provenance remain
with local artifacts. Scientific observations and per-observation metadata do
not enter Ingestor; manifests describe artifacts without embedding observations.

Operational lifecycle/terminal, health/failure, timing and manifest evidence retain
their authoritative owners and existing RuntimeEvidenceMessage mechanisms.
Ingestor retains journal-before-ACK, identity/conflict checks, deduplication,
known-Session reconstruction, intake auditing and durable compilation. Publication,
durable receipt and archival confirmation remain distinct. Controller closeout
and StorageManager preservation/collection use operational evidence and manifest
coverage, not obsolete scientific-envelope counts or receipts.

The combined independent audit traced declaration -> selection -> product
collection -> local persistence/finalization -> manifest publication -> operational
intake -> Controller closeout -> StorageManager preservation and global collection.
It covered partial acquisition, scientific writes, operational validation/intake,
journal and publication failures, missing producer completion, Normal Stop/Kill,
Stage A/B, handoff/release guards, restart, saved-Session selection, authorized
recovery, idempotency, permanent closure and successive service reuse.
Completed scientific observations receive independent preservation attempts;
failed attempts remain failures, not claims of recovered observations or replay.

Repository-wide inspection covered source, tests, exports, demos/scripts and active
documentation. Historical decisions/workflows and strict saved-record interpretation
remain legitimate history; active operational messaging, health policies, local
buffering and journal/publication identity mechanisms remain required. Superseded
scientific-envelope collection, intake/persistence, transport, recovery and
compatibility paths are removed rather than retained as shims. W051/W052 retain
their historical results, not an active scientific-envelope requirement.

## Combined audit result and P3 correction

The final combined independent audit returned **functional integration PASS** and
**clean replacement FAIL**, hence **overall FAIL** at that checkpoint. No confirmed
production P0-P2 defects were found. The sole P3 was
`HealthFakeAdapter.__init__()` in `tests/test_acquisition_health.py`: an obsolete
`record_kind` argument and unused `self._record_kind` assignment remained from the
removed `collect_records()` contract. The accepted-looking setting had no effect.

Correction `aabc4a3774cb60c2e3f60b0a1c07a6201540d5bc` removes only that argument
and assignment. No callers required changes; active health-policy `record_kind`
fields remain intact. No production code, compatibility alias or replacement
parameter was introduced. The correction is committed; the user reports it pushed.

The user and ICC explicitly determined that another independent re-audit was
unnecessary for this narrowly scoped test-only cleanup: the combined functional
audit remains valid and targeted verification is sufficient to resolve the P3.
Final implementation acceptance closes Decisions 377-378's replacement scope on
that basis. This is not a post-correction independent clean-replacement audit PASS
and does not erase the original failed audit or W053/W054 correction histories.

## Validation and verification evidence

- W053 records Slice 3A independent manual validation, initial P2 audit failure,
  scientific-observation preservation correction, and successful final re-audit.
- W054 records Slice 3B independent validation, initial P2/P3 audit failure,
  corrections and successful final corrective re-audit. Both records are unchanged.
- Combined independent audit: **26 selected tests PASS** across product acquisition,
  scientific/operational failure preservation, producer publication, journal and
  readback, Normal Stop/Kill, release, saved collection, recovery and immutability.
- **Four independent negative/integration probes PASS:** large non-frame metadata
  through local artifacts/collection/closure without scientific intake; invalid
  operational identity with preserved scientific output and partial Kill;
  actual journal fsync failure with retained obligations and no false closeout;
  foreign scientific Session identity rejected while another device's valid
  observation remains independently preserved.
- P3 corrective verification: **9 targeted tests PASS** (six acquisition-health
  tests and three adapter product-contract checks for selected, unselected and
  invalid products); `git diff --check` PASS. Sandbox temporary-file permissions
  required an approved rerun, not a production correction.

These are previously executed checks, not new software tests, independent manual
validation or another audit during documentation closure. Counts describe separate
runs and are not an additive unique-test total.

## Limitations and remaining Q022 work

Verification used temporary local storage, simulated devices and broker/SFTP
infrastructure. It establishes no live hardware, multi-host deployment or
independently demonstrated power-loss guarantee. Injected fsync failure is not
power-loss validation; preservation attempts are not proof of successful writes.
Synchronous persistence can block the event loop. Physical synchronization and
complete independent-service deployment are not established by this acceptance.

Remaining Q022 work includes owner-side NATS operational-evidence acceptance and
readback, acquisition/Experiment and synchronization adaptation, cross-process
Controller closeout/collection/release, maintenance/authorized recovery,
shared-process bootstrap/lifetime enforcement, configuration/explicit-role launch
and installation verification. Use the existing dependency map in
`installation_and_deployment.md` before enabling dependent launch paths; local
owner locks cannot be replaced by assumed distributed locks or cached confirmation.
Future online scientific streaming remains an unresolved, out-of-scope possibility,
not a prerequisite or an implemented feature of Decisions 377-378.

W001-W054 and accepted architectural substance/numbering remain unchanged.
Q019 remains CLOSED; Q022, Q024, Phase 16 and M015 remain OPEN. Only the combined
Decision 377-378 implementation replacement is accepted and closed here.

---

# W056 - Distributed Synchronization and Experiment NATS Integration

**Status:** Complete - Q022 Slice 2; independently validated and audited.

## Implemented scope

AcquisitionNode, Experiment operations and SynchronizationManager communicate
through existing NATS commands and correlated results. SynchronizationManager
owns measured cross-clock exchanges, conservative explicit rate bounds, mapping
validity and configurable periodic quality assessment. AcquisitionNode applies
authorized affine Session-Time mappings locally and prospectively, derives
Experiment Time, and retains mapping activation and quality history. Session
acquisition and each Experiment require acceptable synchronization; degradation
retains explicit timing quality under existing policy and Controller authority.

Launched Experiment context, health activation and finalization use NATS and
preserve applicable evidence publication before successful responses. Scientific
observations and native/local timing remain in AcquisitionNode-local storage;
Ingestor receives operational evidence and manifests, not scientific observations.
Existing Q019 preservation, release and archive protections remain unchanged.

Public entry points include Controller.start_launched_session(),
start_launched_experiment() and stop_launched_experiment(), explicit
SessionConfig.synchronization_configuration, AcquisitionNode's
synchronization_source_id, and NatsSynchronizationManagerCommunication.

## Audit findings and corrections

The initial independent audit of d9624adf07289e2e7135958a80078f7ab4b9c14f
returned FAIL with two P2 findings:

- Buffered observations used processing-time synchronization readiness. Retained
  acquisition-time quality transitions, expiry and mapping boundaries now prevent
  later recovery or degradation from relabeling earlier observations. Local and
  available native timestamps remain intact; persisted records are not rewritten.
- A transient timing-publication exception terminated periodic assessment.
  Recoverable cycle failures now retain stable evidence identities and resume at
  the configured cadence; cancellation and shutdown still terminate monitoring.

Re-audit of b37ff381b9df395e19583758c24e486a73dfab25 confirmed those fixes but
returned FAIL with another P2: a conflicting stop_runtime command cancelled
monitoring before admission. Command identity and Session scope now precede
stop-related effects. Serialized admission preserves duplicate-command identity;
periodic cancellation is awaited outside the runtime lock to avoid deadlock.
Rejected stops leave acquisition and monitoring running. Valid stops publish
required retained evidence before success, and failed publication supports retry.

Final independent read-only audit of **3e573f5: PASS**, with no confirmed P0-P3
findings. All three P2 findings are resolved; no closure is inferred from an
earlier failed audit.

## Validation evidence

- Developer corrective verification: 45 distinct targeted tests passed, including
  seven historical-quality/publication-recovery regressions. Final rejected-stop
  correction verification: 42 targeted tests passed, including local JetStream.
- Independent user-run IPython validation passed for historical degraded quality
  after recovery, preservation of local/native timestamps, transient publication
  recovery and resumed evidence publication, and handler task cleanup.
- Independent user-run IPython validation passed for conflicting stop rejection,
  continued owner/node operation and subsequent periodic assessments, followed by
  successful valid shutdown.
- Final audit verification: 34 distributed synchronization tests passed, five
  directly affected preservation/timing-publication tests passed, and one
  additional read-only live JetStream probe passed. Coverage includes actual local
  JetStream with separate participant processes. The additional probe covered
  rejected/wrong-Session stops, overlapping stops, injected publication failure,
  retained evidence, retry and stable duplicate results.

These are overlapping verification runs, not an additive unique-test total.
Earlier developer test failures caused by coarse local-clock ticks and assumed
distinct activation times were corrected with explicit clock-boundary coordination;
they were test assumptions, distinct from the three confirmed production P2s.
Injected publication exceptions are expected negative-test evidence, not successful
publication. No tests or independent audit were repeated for documentation closure.

## Limitations and status

Local JetStream, separate local processes, simulated devices and broker doubles
do not establish multi-host clock accuracy, physical hardware timing, power-loss
recovery or advanced synchronization guarantees. Q006/Q018 remain OPEN for their
advanced scope. Full deployment bootstrap, remaining external-service integration
and installation verification are not established by this record.

Only Q022 Slice 2 is CLOSED here. Q019 remains CLOSED; Q022, Q024, Phase 16 and
M015 remain OPEN. W001-W055 and accepted decision substance/numbering are unchanged.

---

# W057 - AcquisitionNode-to-Ingestor Durable Operational Evidence over NATS

**Status:** CLOSED - Q022 Slice 3; independently validated and audited.

## Implemented scope and interfaces

AcquisitionNode retains immutable operational evidence and manifest identities
before existing NATS publication. Unconfirmed publication remains retained for
retry, and publication cursors advance only after durable JetStream confirmation.
Scientific observations and per-observation metadata remain AcquisitionNode-local
regardless of size; no scientific-envelope intake or replacement streaming path
is introduced. StorageManager and artifact-handoff responsibilities are unchanged.

Ingestor uses the existing Session-specific durable JetStream consumer, validates
subject/payload Session, source and evidence-type consistency before intake, and
persists and fsyncs new journal entries before server-confirmed ACK. Stable
evidence identities suppress duplicate accepted messages and journal appends;
conflicting content is rejected. Receiver restart reconstructs accepted identity
state through existing journal recovery. Binding identity is revalidated following
asynchronous callbacks before Session ACK. Failed journal persistence prevents
acceptance/ACK and retains the existing recovery obligations.

`NatsControllerCommunication.request_persistence_command(participant, command_type,
session_id, payload, result_window_s, *, command_id)` now supports
`read_runtime_evidence_acceptance` with `{"evidence": message.to_dict()}`.
`NatsIngestorCommunication` delegates this read-only request to the authoritative
Ingestor's existing journal-history guard. Successful readback reports
`durable_acceptance_confirmed=True` for exact current journal-backed evidence,
with evidence identity and per-attempt reply correlation. Missing, stale,
mismatched or timed-out responses are not confirmation. Damaged or missing
journal contents cannot establish acceptance confirmation. Constructors and
existing ownership boundaries are unchanged; no additional persistence owner,
transport or recovery infrastructure is introduced.

Evidence publication, durable intake acceptance, complete acquisition receipt
under W041, and archival preservation are four separate guarantees. Neither
publication nor acceptance authorizes scientific-artifact release. W041 receipt,
Q019 closeout/release protections, Stage A/B preservation, artifact handoff and
permanent archive immutability remain authoritative; W056 timing/Experiment
integration remains closed and unchanged.

## Consolidated verification evidence

- Developer verification: **52 targeted tests PASS** for intake/readback, receipt,
  publication ordering, scientific boundaries and preservation integration.
- Additional developer verification: **9 directly affected checks PASS** for
  journal/ACK, recovery, callback delivery fixtures and framework evidence.
- Developer actual local JetStream verification with a separate Ingestor process
  passed offline publication, lost publication confirmation, retry, receiver
  restart and deduplication checks.
- Independent user-run IPython validation: **PASS**. Publication alone did not
  establish durable intake; journal-backed intake confirmed exact acceptance;
  duplicate delivery did not duplicate accepted evidence or journal entries;
  conflicting evidence identity was rejected; journal corruption invalidated
  acceptance confirmation.
- Final independent read-only audit of **880b108: PASS**, with no confirmed
  P0-P3 findings. Audit execution included **50 targeted tests PASS**, including
  actual local JetStream with a separate Ingestor process and affected lifecycle,
  preservation, scientific timing and producer-publication integration.
- **Three additional independent probes PASS:** callback failure with concurrent
  redelivery; release during a paused callback; and malformed readback requests,
  mismatched replies and missing journal history.

These counts describe overlapping verification runs and must not be summed into
a unique-test total. Local JetStream coverage is part of the cited runs, not an
additional additive test count. No software tests or further independent audit
were performed for this documentation-only closure.

## Limitations and remaining boundaries

NATS subject consistency is not sender authentication; broker access control
remains a deployment responsibility. Optional callbacks are not a durable retry
queue: failure leaves journaled evidence available, but identical redelivery does
not rerun the callback. Exact acceptance readback is point-in-time journal
verification, not complete receipt, archival confirmation or release permission.

Multi-host, hardware and power-loss guarantees remain unverified. Broader
Controller orchestration, cross-process recovery and deployment integration are
outside this slice. No scientific streaming architecture is selected.

W057 and Q022 Slice 3 are CLOSED. Q022 overall remains OPEN; Q019 and the prior
W001-W056 closure records are preserved. Q006, Q018, Q024, Phase 16 and M015 remain
OPEN. Accepted architectural decision substance and numbering are unchanged.

---

# W058 - Controller Remote Saved-Session Collection over NATS

**Status:** CLOSED - bounded Q022 Slice 4; independently validated and audited.

## Implemented scope and interfaces

`Controller.collect_saved_session_artifacts_remote(session_id, *, evidence_id,
communication, storage_participant, result_window_s)` requests collection for one
explicitly selected saved Session without local Ingestor/StorageManager references.
Existing NATS command/results communicate with the separate shared
Ingestor/StorageManager process. StorageManager retains authority over eligibility,
availability, locks, retrieval and durable Stage B evidence through existing
`get_saved_session_collection_status()` and `collect_saved_artifacts()` methods.
Eligibility and preservation are revalidated under owner collection guards.

The command identity is the canonical compact JSON pair `[session_id, evidence_id]`.
Each explicit retry has a fresh request nonce; redelivery retains the old attempt
identity. Fresh-only StorageManager subscriptions prevent automatic execution of
retained commands after restart. Commands published while the owner is offline
remain unconfirmed and require an explicit retry. Collection attempts are
serialized through result publication; unpublished resolutions are retained in
memory until publication succeeds. Exact durable `LAB_COMMAND_RESULTS` readback
supports restart-safe reuse, while existing durable collection evidence permits
retry without refetching scientific files.

Complete scoped result history is validated before admission, including records
after a matching result. Missing, unavailable, detectably incomplete, malformed,
inconsistent or conflicting history fails closed without retrieval, new collection
evidence or history repair. Within the Session/owner/operation scope, the nonce
identifies the attempt; conflicting command or destination identities block
admission. Valid unrelated nonces, other Sessions and other operations remain
isolated. Normal failure replies may still be appended; this is not history repair.
Success requires matching Session/evidence identity, confirmed collection-evidence
preservation and successful scientific collection. Missing replies and unconfirmed
outcomes remain uncertain, not successful.

Publication, operational intake acceptance, W041 complete receipt, Stage A/B
preservation and release authorization remain distinct. Scientific observations
remain AcquisitionNode-local; Stage B evidence is archived directly by
StorageManager. Existing local APIs, handoff, recovery, historical preservation,
permanent closure and release protections are unchanged.

## Validation and correction history

Earlier independent audits returned FAIL with three successive P2 findings:

- P2-A: A historical collection rejection could execute after restart when
  eligibility changed. Fresh-only subscriptions and durable attempt-result
  matching prevent replay; fresh explicit retries remain possible.
- P2-B: Malformed persisted correlation could make rejection appear absent.
  Complete scoped-history validation now fails closed on missing nonce,
  subject/source inconsistency and other invalid correlation.
- P2-C: The original nonce with changed command/destination identity could appear
  unrelated. Nonce-scoped matching and identity consistency checks reject it,
  including conflicting records after a matching resolution.

All three findings were corrected and independently verified.

- Developer verification: **39 targeted tests PASS**, covering admission,
  duplicates, concurrency, retries, cancellation, malformed history, evidence
  readback and preservation integration, including actual local JetStream
  separate-process restart scenarios.
- Independent user-run IPython: **3/3 PASS** for same-nonce destination conflict,
  same-nonce canonical command conflict, and a valid distinct attempt succeeding.
  These identity fault injections used controlled broker-history fixtures.
- Final independent read-only audit of **d788d2e: PASS**, no confirmed P0-P3
  findings. Audit execution included **39 targeted tests PASS** and three
  additional fault-injection checks for destination, command and conflicting
  history after a matching resolution. Rejections caused zero retrievals and
  preserved historical products/results.
- Actual local JetStream verification passed with a separate shared
  Ingestor/StorageManager process: restart-only replay prevention, old rejected
  nonce rejection, fresh explicit retry and durable-outcome reuse without refetch.

These verification runs overlap and are not additive. The additional audit probe
run stalled under sandbox execution and passed outside it; no application defect
was established. No software tests or new audit were performed during this
documentation-only closure.

## Limitations and remaining boundaries

This is single saved-Session collection, not full cross-process Normal Stop/Kill,
Stage A receipt/handoff orchestration, automatic saved-Session enumeration or batch
collection, permanent closure, or resource-release orchestration. Configuration,
explicit-role launching, broader maintenance/recovery and deployment integration
remain outside this slice. Existing owner-local closure functionality is unchanged.

Retained-result-history scanning is linear and depends on required history being
available and intact. Unpublished in-memory results are not a new durable store.
SFTP was simulated; physical SSH/SFTP, hardware, multi-host production and
power-loss guarantees were not validated.

W058 and bounded Q022 Slice 4 are CLOSED. Q022 overall remains OPEN. Q019 and
W001-W057 remain CLOSED with historical records preserved. Q006, Q018, Q024,
Phase 16 and M015 remain OPEN. No accepted architectural decision is changed.

---

# W059 - Controller Remote Saved-Session Evidence Archive Closure over NATS

**Status:** CLOSED - bounded Q022 Slice 5; independently validated and audited.

## Implemented scope and interfaces

`Controller.close_saved_session_archive_remote(session_id, *, communication,
storage_participant, result_window_s)` sends a separate explicit closure request
over NATS without local Ingestor/StorageManager references. This closes one saved
Session's Evidence Archive, not the Session lifecycle or its resource obligations.
StorageManager retains closure eligibility, locks, consistency/preservation guards,
durable publication and readback through its existing
`close_session_evidence_archive(session_id)` method. Missing prerequisites and
unresolved preservation writes prevent closure. Durably preserved failed or unknown
collection outcomes do not automatically prevent otherwise valid closure.

The NATS operation is `close_session_evidence_archive`, with canonical compact JSON
`[session_id, "close_session_evidence_archive"]` command identity and fresh
per-attempt nonce. StorageManager records closure in the existing
`compilation_summary.json`; no new evidence ID, closure file or persistence owner
is introduced. Success requires matching Session identity, owner-confirmed
`closure_outcome` and current matching closed-archive readback. A cached response
or historical success alone is insufficient.

Fresh-only command subscriptions and complete scoped-result-history validation
prevent historical rejections from becoming executable when prerequisites change.
Fresh explicit retries remain possible. Duplicate/overlapping requests, lost
replies, cancellation and owner restart preserve existing guards. Successful
retries reconfirm current preservation without rewriting the closed archive.
Retained successful responses undergo the same complete history scan before
archive reconfirmation; malformed correlation, same-nonce identity conflicts and
persisted resolutions conflicting with the retained outcome fail closed.
Retained rejections remain rejected. Pending responses are in memory, not a new
durable store; missing replies never establish confirmation.

Closure neither terminates a Session nor releases services, bindings or hardware.
It does not collect or mutate scientific artifacts. Scientific observations stay
AcquisitionNode-local; existing Stage A/B, recovery and release ownership remains.

## Validation and correction history

- Original developer verification: **67 targeted tests PASS**, including local
  JetStream with a separate shared Ingestor/StorageManager process, closure,
  collection, preservation and NATS readback coverage.
- Original independent user-run IPython validation: **4/4 PASS** for explicit
  closure without release, historical rejection/fresh retry, lost reply/restart
  reuse without rewrite, and corrupted archive readback rejection.
- Subsequent independent audit of **6742383: FAIL**, one confirmed P2. A successful
  closure response retained after result-publication failure could bypass complete
  scoped-result-history validation on identical redelivery. Injected scoped
  history missing `request_nonce` incorrectly allowed a successful reply.
- Correction: retained-success reuse now enters the existing full history
  validator before current archive reconfirmation and rejects disagreement with a
  persisted resolution. Permanent regressions cover malformed history without
  archive rewrite/history repair and conflicting retained/persisted resolutions.
  Python syntax validation and `git diff --check` passed; sandbox runtime attempts
  stalled without results. **No automated test passes are claimed for the correction.**
- Independent user-run IPython correction validation: **3/3 PASS**. Malformed
  scoped history blocked cached success; a conflicting persisted resolution blocked
  cached success; a valid retry succeeded without rewriting the closed archive.
- Final focused independent read-only audit of **31b2c7e: PASS**, no confirmed
  P0-P3 findings. Source inspection confirmed the corrected admission path and
  preservation of existing closure guards. Six relevant automated tests were
  attempted inside the sandbox, stalled without results and were stopped. No
  automated passes, elevated permissions or out-of-sandbox execution were claimed
  for that re-audit.

The verification runs describe distinct stages and must not be summed into an
additive test total. Sandbox execution limitations are not application failures.
No software tests or new audit were performed for this documentation-only closure.

## Limitations and remaining boundaries

This does not establish full cross-process Normal Stop/Kill, Stage A receipt/handoff
orchestration, resource release, saved-Session enumeration/batch operations, broader
maintenance/recovery or deployment bootstrap. Required retained history must remain
available and intact; scanning is linear. Local separate-process JetStream coverage
used simulated SFTP and does not establish multi-host, hardware/physical SFTP or
power-loss validation. Corrective automated runtime verification remains limited
by the reported sandbox stalls; independent correction validation and audit passed.

W059 and bounded Q022 Slice 5 are CLOSED. Q022 overall remains OPEN. Q019 and
W001-W058 remain CLOSED with historical records unchanged. Q006, Q018, Q024,
Phase 16 and M015 remain OPEN. Accepted architecture and decision numbering are
unchanged.

---

# W060 - Distributed Session Closeout and Independent Release over NATS

**Status:** CLOSED - implemented, independently validated and audited under
Decisions 313 and 382 and their existing preservation/lifecycle dependencies.

## Implemented scope

Controller coordinates Normal Stop and explicitly authorized Kill across
independently deployed AcquisitionNode, SynchronizationManager and the paired
Ingestor/StorageManager process using NATS, without local persistence-owner
references. Scientific observations and per-observation metadata stay node-local.

Normal Stop obtains required producer-publication confirmations and publishes the
Session-scoped completion marker. Ingestor independently verifies the complete
publication interval, contiguous durable receipt and journal consistency before
finalizing acquisition intake. Late and duplicate acquisition deliveries cannot
change finalized evidence, intake audit or the final Session Record. Framework
evidence retains its independent intake boundary.

The paired StorageManager owns durable Stage A publication and verification of
evidence, audit, Session Record and applicable artifact handoff. Finalized intake
and verified Stage A establish acquisition-preservation eligibility, not lifecycle
completion by themselves. Controller alone applies terminal lifecycle transitions
after its existing cleanup/safety obligations. Kill preserves available evidence
with explicit uncertainty and an aborted lifecycle, never claiming complete
Normal Stop receipt or confirmed participant cleanup.

Correlated owner confirmation, durable readback and restart reconciliation support
explicit retries without rewriting finalized products or unnecessarily repeating
confirmed preservation. Publication, durable intake acceptance, complete receipt,
Stage A preservation, lifecycle completion and release remain distinct guarantees.
Missing, cancelled or unconfirmed results do not authorize completion or release.

Each service independently satisfies its own cleanup, preservation and safety
obligations before releasing its binding. Controller requires coverage of its
current owned evidence through asynchronous release and final authoritative
readback. Successfully unsubscribed subscriptions are immediately retired from
pending release work; failed or unconfirmed obligations remain available for
explicit retry. Failed final readback retains the Controller binding and evidence
without repeating completed unsubscribe operations. Stage B collection and
permanent Evidence Archive closure remain separately requested operations.

## Validation and correction history

Independent user-run IPython validation passed the following separately reported
sets; overlapping runs are not an additive total:

- **9/9** finalized-intake and preservation tests.
- **7/7** distributed closeout tests using the simulated broker.
- **4/4** real JetStream infrastructure tests.
- **3/3** real JetStream closeout tests with independent service processes,
  covering Normal Stop/post-finalization immutability, Kill uncertainty/release
  protection, and lost preservation reply with restart and explicit retry.
- **8/8** targeted regressions for the original three P2 corrections.
- **6/6** subscription-release retry and readback regressions.

The initial independent audit failed with three P2 findings: Session finality
incorrectly blocked framework evidence; early closeout association prematurely
blocked health processing before the marker; remote release could discard newer
Controller evidence absent from preservation. Corrections restored independent
framework routing, permitted in-flight health before last-call, and required
current Controller evidence coverage through release and final readback.
Independent re-audit confirmed all three resolved but identified a further P2:
successful unsubscriptions remained pending after failed final readback, so retry
could raise BadSubscriptionError. Immediate confirmed-unsubscribe bookkeeping and
non-idempotent subscription regressions corrected that defect. Focused independent
re-audit passed that correction; no confirmed finding remains outstanding.

A final focused investigation of ambiguous unsubscribe cancellation with installed
nats-py **2.16.0** found no reproducible defect. Four controlled core/JetStream
unsubscribe probes and a Controller cancellation/readback/retry probe passed.
The installed client's flush path catches CancelledError, permitting successful
unsubscribe bookkeeping before another await. These probes used real client
methods with controlled transport/coroutine suspension, not live Task.cancel()
execution. Windows asyncio stalled creating its socket pair before task-level
verification could run. No task-level pass or speculative correction is claimed.
Earlier sandbox-blocked automated attempts likewise are not runtime passes;
independent user-run results above remain the reported validation evidence.

## Limitations and status

Local separate-process JetStream coverage is not multi-host clock-accuracy,
physical hardware/SFTP or power-loss validation. Ambiguous unsubscribe task-level
cancellation remains environment-limited as described above. This record does not
claim application restoration, full deployment bootstrap, broader remote
maintenance/recovery or remote saved-Session enumeration/batch integration.
No new software tests or independent audit were performed during this
documentation-only closure.

W060 is CLOSED. Q022 remains OPEN; Q019 and W001-W059 remain CLOSED with their
historical records preserved. Q006, Q018, Q024, Phase 16 and M015 remain OPEN.
Accepted architectural decisions are unchanged.

---

# W061 - Common Service Launcher and Local Graceful Shutdown

**Status:** CLOSED - implemented, independently validated and independently
re-audited PASS under Decisions 376 and 383-388 and existing maintenance contracts.

## Implemented scope

The installed `lab-sync-acquisition` console entry point exposes five logical role
names. Only `ingestor` and `storage-manager` launch, as aliases for one shared
process containing two distinct authoritative owners. Startup requires explicit
existing constructor settings and an operational-dependency declaration. The CLI
supports only an explicit declaration of no external operational dependents;
`launch_storage_services()` accepts existing configured dependency callbacks.
Controller, AcquisitionNode and SynchronizationManager paths reject startup
without creating hidden owners. Configuration provisioning is not implemented.

`ServiceLauncher` installs interrupt protection before asynchronous operational
admission. Interrupted initialization is cancelled and awaited before existing
local maintenance Stop/Cancel. Ctrl+C uses a temporary requester and OS username;
blocked Stop automatically Cancels the same attempt and retains the process.
Failed or unconfirmed shutdown retains unresolved obligations. Repeated interrupts
never authorize Kill. Pre-admission startup failure is not orderly retirement.

The pair reuses StorageManager preparation, Ingestor Stop and prepared
StorageManager retirement. Services remain alive independently of Session lifetime.
Process exit requires confirmed retirement of every owner, required final result
handling and communication cleanup. Remote notification carries the exact request
and result only after result publication and command acknowledgment; conflicting
rejections cannot substitute cached success. Identical retries remain valid.
Publication/acknowledgment does not establish requester receipt. Existing service
authority, maintenance identities, evidence obligations and outcomes are unchanged.
Remote administrative command issuance is not supplied by this CLI slice.

## Validation and correction history

- Initial independent user-run IPython validation: **18/18 PASS**.
- Initial independent audit: **FAIL**, two confirmed P2 findings. A conflicting
  rejection could substitute an unpublished successful retirement cached by command
  ID. SIGINT/task cancellation during partial startup could bypass maintenance
  after operational admission.
- Corrections pass the exact published-and-acknowledged request/result pair to the
  launcher and establish interrupt protection before startup, cancelling and
  awaiting initialization before maintenance. Permanent regressions cover both
  defects, identity conflicts, retained obligations and early startup failure.
- Independent user-run IPython validation after correction: **22/22 PASS**, zero
  failures, errors or skips. This overlaps the initial set; counts are not additive.
- Focused independent read-only re-audit: **PASS**, no confirmed P0-P3 findings.
  Five synchronous CLI tests and three controlled coroutine probes passed,
  covering conflicting rejection, publication failure/retry and ACK failure/retry,
  with successful temporary-resource cleanup. These are not live task/signal tests.

Codex sandbox verification also included passing synchronous tests and controlled
coroutine probes. Normal asynchronous execution stalled in Windows asyncio
socket-pair initialization before test setup. Those blocked runs are not passes
or application failures; independent IPython results remain separate evidence.
No new implementation tests or audit were performed for documentation closure.

## Limitations and status

No live JetStream, physical hardware, full five-role deployment, actual OS
signal-delivery or power-loss validation is established by these results.
Unsupported role composition, remote administrative issuance, file-based
configuration/provisioning and broader deployment integration remain outstanding.
No supervision, automatic restart, discovery or new lifecycle states are supplied.

W061 is CLOSED. Q022 remains OPEN. Q019 and W001-W060 remain CLOSED with historical
records unchanged; Q006, Q018, Q024, Phase 16 and M015 remain OPEN.

---

# W062 - Remote Service Maintenance CLI

**Status:** CLOSED - implemented, independently validated and independently
re-audited PASS under Decisions 383-388 and existing maintenance dependencies,
preserving Decision 376.

## Implemented scope

The common `lab-sync-acquisition` CLI supplies addressed `stop`, `kill` and
`cancel` actions over existing NATS/JetStream interfaces without requiring a
running Controller or creating service owners. Each invocation requires explicit
server settings, target service type/ID, administrator identity and a positive
finite result window, with a temporary requester identity and fresh command ID.
Kill requires explicit authorization and the existing blocked stop-attempt ID;
Cancel uses that blocked attempt without force. A subsequent Stop creates a new
attempt. Existing owner-side authority, safety, preservation and idempotency
remain unchanged; no timeout, blocker or interruption automatically issues Kill.

The terminal subscribes before publication using fresh-only owner/operation
result subjects and verifies command, requester, target, Session and applicable
attempt correlation. Bounded waiting and transient subscription/connection cleanup
do not substitute publication or missing replies for confirmation. Feedback
reports actual outcomes, identities, blockers, failures, unresolved obligations
and operator action. Only confirmed successful completion returns 0; blocked,
failed, rejected or unconfirmed outcomes return nonzero. Existing Cancel reports
`failed` / `Administrator cancelled` and nonzero, not a new maintenance outcome.

Ingestor and StorageManager remain separately addressed authoritative owners in
one shared process. Confirmed maintenance is not proof of OS process exit: W061
still requires all hosted owners' retirement and final result publication/handling.
The CLI does not add service launch paths, configuration provisioning,
authentication infrastructure, discovery, supervision or recovery mechanisms.

## Validation and correction history

- Initial independent user-run IPython validation: **41/41 PASS**, zero failures,
  errors or skips across the remote maintenance CLI and W061 launcher suites.
- Initial independent architectural audit: **FAIL**, one confirmed P3; no
  confirmed P0-P2 findings. Interrupted explicitly authorized Kill incorrectly
  reported `no force requested` even when the owner had already retired before
  result publication was interrupted.
- Correction: interrupted Kill warns that submission or execution may already
  have occurred and interruption does not revoke a submitted request. Neither
  continued activity nor retirement is claimed without confirmation. Stop/Cancel
  interruption reports no automatic force escalation. Nonzero/unconfirmed
  reporting, authorization, maintenance semantics and correlation are unchanged.
  Permanent coverage reproduces interruption after actual owner retirement and
  checks both Stop and Cancel interruption feedback.
- Post-correction independent user-run IPython validation: **42/42 PASS**, zero
  failures, errors or skips across the same suites. These overlap the initial
  run and are not an additive test total.
- Focused independent read-only re-audit: **PASS**, no confirmed P0-P3 findings.
  Both affected regression methods passed as controlled coroutine checks,
  including Stop/Cancel subcases and executed Kill with an unconfirmed reply.
  An additional independent controlled pre-publication Kill-interruption probe
  passed. These checks do not establish live task, OS-signal or JetStream behavior.

Codex sandbox checks passed where executable, including synchronous CLI checks
and controlled coroutine checks using actual owners and transport doubles.
Normal asynchronous execution encountered Windows asyncio socket-pair
initialization stalls before setup; blocked runs are not claimed as passes or
application defects. Independent IPython results remain separate evidence.
No implementation tests or independent audit were performed for this closure.

## Limitations and status

No live JetStream, actual OS-signal delivery, hardware, multi-host, full
distributed deployment or power-loss verification is established by W062.
Controller, AcquisitionNode and SynchronizationManager launch paths remain
unsupported and explicitly reject startup. Complete role composition, file-based
configuration/provisioning, installation verification, remote saved-Session
enumeration/batch integration and broader accepted maintenance/recovery work
remain outside this slice. No next implementation slice is selected here.

W062 is CLOSED. Q022 remains OPEN. Q019 and W001-W061 remain CLOSED with historical
records preserved. Q006, Q018, Q024, Phase 16 and M015 remain OPEN; accepted
architectural decisions are unchanged.

---

# W063 - Independent Service Launch Paths and Distributed Retirement Preservation

**Status:** CLOSED - implemented, independently validated and independently
audited PASS under Decisions 311, 316, 319, 324, 375-376 and 383-388, including
the accepted service-specific evidence-boundary clarification.

## Implemented scope

The common `lab-sync-acquisition` launcher now supports independent Controller,
AcquisitionNode and SynchronizationManager roles, each constructing only its
intended local owner and required adapters. Explicit identities, dependencies,
Controller known-node registration, existing NATS readiness/reconciliation and
runtime command handlers are reused. No hidden persistence owners, discovery,
supervision or new lifecycle states are introduced. Ingestor and StorageManager
remain separate authoritative owners in their required shared process and lifetime
under Decision 376; their local communication is not replaced by extra owners.

`load_acquisition_node(path, synchronization_source_id)` loads deployment-local
JSON installation settings from an explicit path or the CLI's default location.
It reuses device/product declarations and the existing OpenCV adapter, constructing
adapters without opening hardware. Persistent node identity, node-owned storage
paths and device initialization baselines remain separate from Session overrides;
baselines are reused across Sessions. Loading is not configuration provisioning
or proof of hardware readiness, and installation changes require restart.

`ServiceMaintenanceInterface` snapshots the retiring owner's required persistent
evidence and sends it through existing NATS evidence publication and the new
`preserve_service_evidence` request. Ingestor verifies exact journal-backed
acceptance; the paired StorageManager preserves and reads back framework products
under existing locks. Existing Session products require verified Stage A coverage
and are not rewritten or repaired by this operation. Results identify the actual
StorageManager and exact evidence boundary. Stable identities, fresh reply
correlation and complete scoped-result-history checks prevent stale, conflicting
or incomplete confirmations from authorizing retirement. Identical preserved
boundaries reuse durable products without rewriting them.

The service closes new-work admission and rechecks its current required evidence
and obligations under its local retirement guard. New owned evidence cannot use
an older confirmation; unrelated framework producers may continue without
invalidating the service-specific boundary. No global archive freeze is required.
Publication alone is not durable acceptance or preservation, and preservation is
not scientific acquisition receipt, artifact-release authorization or OS exit.
Missing confirmation or corrupt history retains obligations and blocks orderly
Stop; authorized Kill retains its existing explicit authorization and uncertainty.

W061 protected startup, local Ctrl+C Stop/Cancel and process-retention rules and
W062 addressed remote Stop/Kill/Cancel are reused. Fresh command subscriptions
prevent automatic replay of historical Stop or Session-launch commands. Final
remote maintenance handling notifies the launcher only after exact result
publication and command acknowledgment; operational retirement remains distinct
from process exit and requester receipt.

## Validation and audit evidence

- Independent user-run IPython validation: **60/60 PASS**, zero failures, errors
  or skips across `tests.test_independent_service_startup`,
  `tests.test_service_launcher` and `tests.test_service_maintenance_cli`.
- Independent read-only architectural audit: **PASS**, no confirmed P0-P3
  findings; W063 was assessed as eligible for documentation closure.
- Audit execution: **10 focused synchronous tests passed** and **seven selected
  workflows passed controlled coroutine execution**. Two additional targeted
  probes passed: a prior successful boundary cannot mask current archive
  corruption; cancellation before preservation confirmation retains evidence and
  prevents retirement. Counts are separate verification sets, not additive totals.
- A normal async concurrency test was attempted but stalled before setup in
  Windows asyncio socket-pair initialization. No runtime pass is claimed for that
  attempt. Controlled coroutine execution does not establish normal asynchronous
  scheduling, task/deadline behavior or OS signal delivery.

No implementation tests or independent audit were performed during this
documentation-only closure. Historical W001-W062 results remain unchanged.

## Limitations and status

W063 does not establish verified live JetStream, actual OS signal delivery,
physical hardware operation, multi-host timing, power-loss guarantees or complete
multi-process distributed deployment. The existing OpenCV adapter is the supported
installation-loader adapter, not a general camera assumption. General-service
file configuration, configuration provisioning, installation verification and
broader deployment/integration remain outstanding. Actual paired-process
operational dependents must still be configured through the existing callback
interface; an explicit no-dependents CLI declaration cannot stand in for them.
Broader maintenance/recovery and saved-Session enumeration/batch integration are
not completed by this slice. No next implementation slice is selected here.

W063 is CLOSED. W061/W062, Q019 and W001-W062 remain CLOSED with historical
records preserved. Q022 remains OPEN. Q006, Q018, Q024, Phase 16 and M015 remain
OPEN; accepted architectural decision bodies are unchanged.

---

# W064 - Deployment-Local Configuration and Service Startup Integration

**Status:** CLOSED - implemented, independently validated and independently
audited PASS under Decisions 367-376 and 383-388, preserving W061-W063 lifecycle
and maintenance contracts.

## Implemented scope

The existing common CLI accepts `--deployment-config PATH` for Controller,
AcquisitionNode, SynchronizationManager, Ingestor and StorageManager. The role
remains an explicit command-line choice, not a configuration decision. Both
storage role names launch the existing shared Ingestor/StorageManager process
with separate authoritative owners and a shared lifetime under Decision 376.
No alternate launcher, configuration authority or additional service owner is
introduced.

`load_service_configuration(path, role)` validates deployment-local general-service
JSON and returns arguments for the existing launchers. File inputs and explicit
constructor flags cannot be combined; there is no silent override, fallback or
live reload, and existing flag-based launch behavior remains supported. Committed
templates contain placeholders, not actual machine values or credentials. Local
configuration changes take effect on restart.

General-service configuration supplies connection/identity settings, Controller
known-node registration, storage/journal paths and retrieval endpoints. The
AcquisitionNode's separate installation file retains persistent node identity,
installed devices, explicit adapters, physical connection settings and node-owned
scientific storage. The existing hardware reader validates this file without
constructing another owner or opening hardware. Session participant selection,
device overrides and scientific timing policy remain Session-specific; they are
not moved into general-service files.

Validation rejects malformed JSON, duplicate/unknown general-service fields,
missing settings, invalid identities/URLs/windows, duplicate registered nodes,
invalid local references and invalid hardware configuration before operational
startup. Relative paths use the containing configuration file's directory.
StorageManager receives existing `SshRetrievalEndpoint` objects and the global
artifact root through its existing constructor. Validation checks local endpoint
settings and key/known-host file references, not connectivity or authentication;
offline nodes do not prevent startup. Valid configuration is not hardware,
scientific or installation readiness.

The existing shared-storage CLI's explicit `no_operational_dependents=true`
restriction remains mandatory for file launches. It is never inferred from an
omitted list, and must not be used where external operational dependents exist.
Those installations still require their actual maintenance callbacks through
`launch_storage_services(operational_dependents=...)`; file-based callback
composition is not supplied. W061-W063 Stop/Kill/Cancel, closeout, preservation
and process-exit safeguards remain authoritative and unchanged.

## Validation and audit evidence

- Independent user-run IPython validation: **9/9 deployment-configuration tests
  PASS**; configured shared Ingestor/StorageManager startup integration **PASS**.
- Independent read-only architectural audit: **PASS**, no confirmed P0-P3 defects
  and no unresolved architectural blockers; the bounded implementation was
  assessed as eligible for documentation closure.
- Audit execution: **12 focused synchronous tests passed** (nine configuration
  tests and three affected node-loader regressions). Configured shared-owner
  startup with an offline retrieval endpoint and graceful retirement passed
  controlled coroutine execution. This is not normal asynchronous scheduling
  verification and is separate from independent IPython execution.
- Two additional configuration probes passed: a missing key reference prevents
  startup without creating storage/journal products; relative paths resolve
  against the configuration file rather than the process working directory.

These verification sets overlap and are not additive totals. The implementation's
normal async startup test attempt stalled before setup during Windows asyncio
socket-pair initialization; no runtime pass is claimed for that attempt. No
implementation tests or another independent audit were performed during this
documentation-only closure.

## Limitations and status

W064 does not establish live NATS/JetStream communication, actual SSH/SFTP
retrieval, real hardware operation, OS-signal handling, normal task scheduling
through controlled execution, full multi-computer deployment or power-loss
guarantees. It does not provision installations, verify Controller-to-node
communication in a deployment, or retrieve/compare an installation dummy file.
Existing external-dependent maintenance callback requirements are not waived.

W064 is CLOSED. Q022 remains OPEN for applicable accepted installation provisioning,
installation verification (including Controller-to-node communication and
SSH/SFTP dummy-file retrieval/content comparison) and remaining deployment
integration. Q019 and W001-W063 remain CLOSED with their records preserved.
Q006, Q018, Q024, Phase 16 and M015 remain OPEN. No next slice or architectural
decision is selected by this closure.

---

# W065 - SSH/SFTP Installation Retrieval Verification

**Status:** CLOSED - implemented, independently validated and independently
audited PASS under the accepted Q022 installation/retrieval architecture, including
Decisions 247, 298 and 367-376. No new architectural decision is introduced.

## Implemented scope

The explicit installation command is:

```text
lab-sync-acquisition verify-retrieval --deployment-config PATH --node-id NODE_ID --source-path REMOTE_FILE --expected-file EXPECTED_FILE --max-bytes 65536
```

The command uses StorageManager's existing deployment-local retrieval endpoint
mapping and SSH/SFTP transport through
`PersistentStorageManager.verify_installation_retrieval(...)`. Expected bytes come
from an independently established local file, not the downloaded content. Exact
content matching and successful temporary-resource cleanup are both required
before PASS; cumulative size enforcement bounds temporary storage and cannot
accept truncated content merely because a prefix matches. Invalid configuration,
unknown nodes, missing files, authentication/transfer failures, mismatches and
interruption cannot establish successful verification. Failure reports omit raw
authentication exception details.

The operation does not modify scientific artifacts, Session records, Evidence
Archives or lifecycle state. It is explicit installation verification, not a new
certification state, runtime gate, scientific-artifact policy or service launch.
It preserves existing collection and shared-process ownership. Reading retrieval
configuration does not waive operational launchers' external-dependent maintenance
callback requirements.

## Independent validation and audit

- Independent user-run IPython validation: **11/11 installation-retrieval tests
  PASS**, zero failures or errors.
- Independent read-only architectural audit: **PASS**, no confirmed P0-P3 findings
  and no unresolved architectural blockers; eligible for documentation closure.
- Audit execution: **12 focused tests PASS**, including the installation tests and
  one directly affected configuration check. These overlap with the independent
  validation and are not an additive total.
- Two additional independent probes passed: cumulative size overflow cannot be
  concealed by a matching prefix, and cleanup failure cannot authorize PASS.

## Limitations and status

SSH/SFTP was simulated. No live infrastructure, hardware or actual OS-signal
verification was performed. Two existing collection regressions were blocked at
hard-link promotion by Windows sandbox permissions (`os.link`, WinError 5); they
were not claimed as passing and this environment limitation is not a confirmed
W065 defect. No implementation tests or additional audit were run for this
documentation-only closure.

W065 is CLOSED. Q022 remains OPEN for Controller-to-AcquisitionNode installation
communication verification, applicable manual installation/provisioning integration
and any other accepted deployment requirements not yet implemented. Actual live
installation checks remain distinct from the validated simulated procedure.
Q019 and W001-W064 remain CLOSED with historical records preserved. Q006/Q018,
Q024, Phase 16 and M015 remain OPEN. No subsequent slice is selected here.

---

# W066 - Controller-to-AcquisitionNode Installation Communication Verification

**Status:** CLOSED - implemented, independently validated and independently
re-audited PASS under the accepted Q022 installation and NATS contracts.

## Implemented scope

```text
lab-sync-acquisition verify-node --deployment-config PATH --node-id NODE_ID
```

The command reads the existing Controller deployment-local configuration and
explicitly registered AcquisitionNode identities. It uses existing NATS transport
and the Session-free `check_readiness` command, not another Controller owner.
Communication confirmation requires a fresh node/operation-scoped response with
matching requester, command, source, Session scope and attempt nonce. Historical
announcements, publication acknowledgments and stale or mismatched responses
cannot establish success. A valid hardware-unready response confirms communication,
not scientific readiness. Offline/unconfirmed responses do not classify the node
as failed or stopped.

Verification does not initialize hardware, reserve devices, create or modify
Sessions, reconcile Controller state or invoke maintenance. Temporary subscriptions
and connections must be cleaned before PASS. The boundary owns its client before
the handshake and joins one owned cleanup task despite repeated caller cancellation;
it does not treat nats-py's early `is_closed` flag as transport-closure proof.
Cleanup failures remain unconfirmed, retain ownership and prevent replacing an
unresolved client. Successful connections preserve flush, graceful drain,
`allow_reconnect=False` and existing public signatures/subscription behavior.

## Independent validation and audit history

- Independent user-run IPython validation: **17/17 installation communication
  tests PASS** and **11/11 NATS connection regression tests PASS**. These are
  separate reported runs, not a combined validation total.
- Initial independent audit: **FAIL**, P2-A. Partially initialized clients could
  escape cleanup when handshake failure/cancellation preceded client acquisition.
  The correction acquires the client before awaiting connection establishment.
- First focused re-audit: **FAIL**, P2-A resolved but P2-B confirmed. Repeated
  cancellation could interrupt cleanup after the client reported closed but before
  its transport closed. The second correction retains and shields one cleanup
  operation, joins it before propagating caller cancellation and clears references
  only after successful cleanup.
- Final focused independent re-audit: **PASS**, both P2 findings resolved, no
  confirmed remaining P0-P3 findings. Source inspection included installed nats-py
  2.16.0 client/transport cleanup and Python `asyncio.shield` behavior.
- An additional controlled, socket-free concurrency probe **PASS** used actual
  asyncio tasks/shield and nats-py/TcpTransport cleanup with simulated I/O. Two
  concurrent close callers shared one operation; three caller cancellations did
  not interrupt transport closure. Writer close and wait-closed each completed
  once before cancellation propagated; no cleanup task was detached.

## Limitations and status

IPython validation used its running event loop. Controlled coroutine checks and
the controlled I/O-free event-loop probe are not normal Windows asynchronous
scheduling validation; normal async execution previously stalled during Windows
socket-pair initialization. No live NATS server, real sockets, physical hardware
or OS-signal validation was performed. Cleanup can delay cancellation while the
underlying close finishes. This workflow is not complete installation
certification, a runtime gate or a new connection-recovery policy.

W066 is CLOSED. Q022 remains OPEN for applicable manual installation/provisioning
integration and other accepted deployment requirements not yet implemented.
Q019 and W001-W065 remain CLOSED; Q006/Q018, Q024, Phase 16 and M015 remain OPEN.
No implementation tests or additional audit were run for this documentation-only
closure, and no subsequent slice is selected here.

---

# W067 - Manual Installation and Provisioning Integration

**Status:** CLOSED - bounded manual workflow implemented, independently validated
and independently audited PASS under Decisions 367-376 and 383-388.

## Implemented scope

The operator runbook in `installation_and_deployment.md` integrates existing
W061-W066 capabilities: package/runtime and computer preparation, explicit service
identities and dependencies, deployment-local service files, separate AcquisitionNode
hardware settings, node-owned scientific/error-evidence paths, SSH/SFTP provisioning,
host-key trust and permissions, manual service startup and node additions/replacements.
Session-specific configuration remains separate. The common storage role aliases
retain one shared Ingestor/StorageManager process with distinct authoritative owners.

Five JSON examples in `config_templates/manual_installation/` cover Controller,
SynchronizationManager, AcquisitionNode service settings, its separate hardware
declarations and the shared storage pair. Guidance identifies placeholders, local
path/reference requirements, illustrative settings and the storage example's
isolated-only restriction. They conform to existing strict loaders and maintain
consistent peer identities, NATS addresses, synchronization authority, node
registration/retrieval mapping and camera configuration. They are not production
credentials or a complete concurrently launchable distributed deployment.

The runbook integrates W065 `verify-retrieval` with independently expected exact
bytes and bounded temporary storage, and W066 `verify-node` with fresh correlated
readiness responses. Communication success is not hardware/scientific readiness.
Device acquisition checks remain strongly recommended, not certification or runtime
gates. No installer, orchestrator, discovery, GUI, new lifecycle/configuration
authority, standalone StorageManager deployment or secret-management system is added.
No production code or public APIs changed.

## Independent validation and audit

- Independent user-run validation: **4/4 permanent tests PASS**, zero failures or
  errors, in `tests/test_manual_installation.py`.
- Independent read-only architectural audit: **PASS**, no confirmed P0-P3 findings.
  It inspected actual loaders, CLI dispatch, launch composition, startup reconciliation
  and SSH/SFTP interfaces. Documented commands, flags, dependencies and guidance
  match those interfaces within the explicitly bounded supported scope.
- Additional read-only audit checks: **PASS** for cross-file identity/address/
  registration/product-shape consistency, sequential W001-W066 workflow numbering,
  open-status tracking and runbook link targets. The established four-test validation
  was not rerun by the auditor; these checks are not an additive test total.

The four tests exercise public example loading/identity relationships, CLI dispatch
and help, and standalone retrieval settings without a false no-dependents declaration.
Dispatch tests replace runtime startup and do not establish running services.

## Limitations and remaining Q022 obligations

Physical provisioning, live networking/NATS, SSH/SFTP, hardware operation, OS signals
and full distributed deployment remain unverified. Manual operator actions and
recommended device checks are not automated installation certification.

The shared Ingestor/StorageManager CLI cannot compose the external-dependent
maintenance callbacks required for full distributed deployment. Its file/flag path
supports only a truthful absence of external operational dependents. The runbook
does not resolve that implementation gap; never use an empty callback map or false
no-dependents declaration to bypass it. Existing callback interfaces remain required
for actual dependents. This remains an explicit Q022 implementation obligation.

W067 is CLOSED. Q022 remains OPEN for that callback composition and other accepted
deployment requirements not yet implemented. Q019 and W001-W066 remain CLOSED;
Q006/Q018, Q024, Phase 16 and M015 remain OPEN. Accepted decision bodies and prior
validation history are preserved. No tests or additional audit were run solely for
this documentation closure, and no subsequent slice is selected.

---

# W068 - Shared-Storage External-Dependent Maintenance Integration

**Status:** CLOSED - implemented under Decisions 376, 389 and 390, independently
manually validated and independently audited PASS, with no remaining confirmed
P0-P3 findings.

Synchronization-time implementation-status notes in Decisions 389/390 remain
historical; this record establishes current closure without altering accepted
decision bodies.

## Implemented scope

The shared Ingestor/StorageManager launcher accepts explicitly configured external
RuntimeParticipant dependents through service files or CLI settings, retaining the
truthful isolated path without discovery or a false no-dependents declaration.
The two authoritative components retain their shared process lifetime and separate
state, locks and responsibilities. Independently deployed services use existing
NATS maintenance commands/results and journal/archive mechanisms.

Dependent instances register before new operational work. Exact service-owned
retirement confirmation identifies participant, operational instance, maintenance
attempt and actual outcome; Ingestor verifies and preserves acceptance before the
dependent launcher may exit. Missing, stale, contradictory or incorrectly
correlated confirmation retains blockers. New instances supersede old release
evidence; duplicates and explicit retries do not repeat completed cleanup.

Prepared Controller remains operational. Only its specifically authorized
dependency release at the preserved final archival checkpoint, with no further
Ingestor-dependent work permitted, removes that dependency before infrastructure
retirement. Controller continues the accepted coordination and retires last.
Stop, explicitly authorized Kill and Cancel remain distinct; publication alone
does not establish preservation, dependency release or OS process exit.

Decision 390 continuation runs before eligible dependent-release restoration.
Ingestor verifies recovered journal/compilation agreement. StorageManager verifies
intact historical products, exact evidence and applicable audit prefixes, a common
intake boundary and summary consistency; existing archival mechanisms then preserve
additional recovery evidence and verify complete current readback. Repeated
ordinary restarts are supported without silently invoking interrupted-write repair.
Archival coverage alone does not substitute for Decision 389 release requirements.

## Correction and audit history

Investigation found ordinary restart lacked the connected historical-prefix
verification/current archival continuation needed to restore eligible releases.
Accepted Decision 390 resolved that boundary; implementation and focused restart,
integrity and preservation-failure regressions followed.

The subsequent independent audit returned **FAIL**, identifying one confirmed P2:
after startup rejected corrupted archive history, maintenance preservation could
overwrite it, restore an older dependent release and authorize coordinated exit.
The audit reproduced this through actual owners/disk persistence and production
launching with simulated NATS boundaries.

The correction enforces write safety at StorageManager's public framework archive
writer for all ordinary callers. Rejected continuation remains distinct from a
pristine target, including missing products; ordinary Stop/prepare_stop, Cancel,
Kill evidence, readiness and administrator-decision preservation cannot repair
rejected history. Legitimate initial creation remains available. Physical writes
follow ordinary safety checks, verified continuation, or the existing authorized
interrupted-write recovery checks under Decisions 339, 342 and 347.

Final independent read-only post-correction audit: **PASS**, no remaining confirmed
P0-P3 findings. The original P2 was independently confirmed resolved.

## Validation evidence

These reported runs overlap and are not an additive test total:

- Earlier independent Decision 390 disk validation: **5/5 PASS**, covering normal
  restart, three consecutive restarts, archive corruption, exact-prefix mismatch
  and injected archival write failure. This preceded the final maintenance guard.
- Final implementation verification: **83 focused tests PASS**, covering dependent
  maintenance, launcher/CLI behavior and affected authorized-recovery contracts.
- Final audit verification: **41 targeted tests PASS** and **two independent probe
  workflows PASS**. Production-launcher probes covered corrupted, missing and
  partial history with repeated Stop; products stayed byte-for-byte unchanged,
  preservation remained unconfirmed, dependents remained blocked and exit stayed
  disabled. Deleting products after rejection remained blocked. An injected
  archive fsync failure left ordinary retry/continuation refused and failed
  products unmodified by subsequent operations.
- Independent manual IPython validation: **3/3 scenarios PASS across two
  executions**, covering corrupted archive restart followed by local Stop, valid
  archive continuation and legitimate initial creation. A manual harness error was
  corrected before the third scenario passed; it was not a production defect.

The manual result completes the independent-validation requirement that remained
outstanding at the first documentation-closure check. Audit probes and Codex tests
are not substitutes for that separate stage.

## Limitations and remaining scope

Verification used simulated NATS and controlled socket-free asyncio execution,
real temporary disk persistence, and independent IPython scenarios. Controlled
execution is not a normal Windows asynchronous scheduling campaign. No live NATS,
hardware, real OS-signal, power-loss or full physical deployment validation is
claimed. Existing authorized repair is not broadened into automatic recovery.

W068 is CLOSED. Q022 remains OPEN for remaining accepted deployment integration,
applicable adapter-defined parameter constraints/inventory/Controller readback,
and installation/operator verification. No complete distributed deployment or new
architecture is established. Q019 and W001-W067 remain CLOSED; Q006/Q018, Q024,
Phase 16 and M015 remain OPEN. No implementation tests or audit were rerun solely
for this documentation closure, and no next slice is selected.

---

# W069 - DeviceAdapter Adjustable-Parameter Exposure

**Status:** CLOSED - bounded Decision 370 implementation independently validated
through IPython and independently architecturally audited PASS, with no confirmed
P0-P3 findings.

## Implemented scope

DeviceAdapters define the parameters operators may adjust for a Session and their
applicable constraints. Existing AcquisitionNode inventory and NATS `get_inventory`
expose those definitions alongside installed device identities and scientific
products. Controller retrieves fresh nonce-correlated inventory for future clients
without device-specific controls, hardware initialization, reservations or a
Session. No GUI, discovery service, registry or additional transport is introduced.

Operator selections continue through `SessionConfig.device_configurations` and
existing Session initialization. Adapters validate partial overrides before
application, rejecting unsupported keys, installation-only overrides, invalid
types and constraint violations without silently ignoring or coercing values.
Omitted overrides preserve deployment defaults; detached configuration resolution
and existing cleanup protect successive-Session isolation under Decision 302.
Installation-only connections remain separate under Decisions 368-369. Scientific
product, readiness, reservation, lifecycle and evidence ownership are unchanged.

## Independent validation and audit

- Independent IPython Part 1: **6/6 PASS**, covering parameter constraints,
  partial overrides, Session configuration isolation, installation-only settings,
  inventory serialization and absence of hardware initialization.
- Independent IPython Part 2: **9/9 PASS**, covering Controller inventory retrieval,
  request nonce correlation, response identity, malformed/unsuccessful response
  rejection and subscription cleanup.
- Additional boundary probe: the selected adapter received its Session override;
  the unselected adapter remained DECLARED and uninitialized. The probe then
  encountered unrelated missing local-storage configuration. Only that observed
  selection boundary is confirmed; the probe does not establish successful full
  Session initialization.
- Independent architectural audit: **PASS**, no confirmed P0-P3 findings.

These are reported independent results, not tests newly executed for closure.
Earlier implementation verification reported 80 focused automated tests PASS and
four overlapping synchronous checks PASS; those runs are not additive to the
independent validation counts and do not replace validation or audit.

## Limitations and status

No live NATS, camera hardware or normal Windows asynchronous scheduling validation
is claimed. Simulated transport/controlled execution does not establish complete
physical deployment or actual hardware support for particular requested settings.

W069 is CLOSED. Q022 remains OPEN for remaining accepted deployment integration
and installation/operator verification. W001-W068 and Q019 remain CLOSED;
Q006/Q018, Q024, Phase 16 and M015 retain their OPEN statuses. Accepted decisions
and historical workflow records are unchanged. No implementation tests or further
audit were run for this documentation-only closure; no new slice is selected.

---

# W070A - Durable Closed-Session Enforcement

**Status:** CLOSED - bounded Decision 392 implementation and W070A-A1 correction
independently validated through IPython and independently source-audited PASS,
with no remaining confirmed P0-P3 findings.

## Implemented scope

Ingestor establishes independently durable closed-Session admission records before
releasing authoritatively terminal, preserved Session intake. StorageManager
remains authoritative for preservation confirmation, not closed-Session admission.
Existing terminal-state, journal-integrity, archival coverage and applicable Q019
handoff checks remain required. Empty initialization-binding release is distinct
from terminal Session closure.

The deployment-local `closed_sessions/records.json` and
`closed_sessions.initialized` survive independently of temporary recovery journals.
Construction/recovery, preparation and new or redelivered Session evidence reject
closed identities after restart. Missing, corrupt, conflicting or unreadable
closure information fails closed. Closure uses flush/fsync, atomic replacement,
POSIX directory synchronization and current readback; failure or interruption
cannot be reported as successful release.

The existing root-local `publication.lock` now spans admission checks through
actual recovery/preparation, journal acceptance/checkpoints, or release validation,
closure publication/readback and binding retirement across Ingestor instances.
Same-instance recovery intake is reentrant. Contention and stale locks fail
closed without expiration or automatic reclamation. Session-independent framework
intake remains separate, and existing ownership/deployment boundaries are unchanged.

## Validation and correction history

- The initial implementation passed **6/6 independent manual IPython checks**.
  Subsequent source audit identified **P2 W070A-A1**: another root-sharing instance
  could publish closure between an admission ledger check and actual preparation
  or ingestion. The initial audit therefore did not authorize closure.
- The correction extends the same root-local exclusion through the complete
  admission/release commit. Seven permanent concurrency/interruption regressions
  cover paused constructor/preparation/intake checks, publication pending readback,
  stale locks, cancelled admission and cancelled closure with explicit retry.
- Post-correction Codex verification: **60 distinct checks PASS**, comprising
  **54 synchronous checks** and **six controlled asynchronous checks**. The seven
  new regressions are included, not additional. Three interleaving regressions
  also detected the original defect against pre-correction source loaded in memory.
- Final independent manual IPython validation: **16/16 checks PASS**.
- Final independent source audit: **PASS**, no remaining confirmed P0-P3 findings.

These are reported completed results, not checks newly executed for documentation
closure. The initial and final manual runs and overlapping implementation runs
are separate evidence, not additive validation totals. Automated verification
does not replace independent manual validation or audit.

## Limitations and remaining scope

Concurrency regressions used independent Ingestor instances, real temporary disk
files and controlled thread interleavings. Controlled asynchronous execution is
not normal Windows asyncio scheduling validation. No live NATS, independent-process
deployment, hardware, real OS-signal, physical crash or power-loss validation is
claimed. Three previously sandbox-hard-link-blocked Stage A/handoff integration
checks were not rerun for the correction and are not claimed as passing.

W070A is CLOSED. W070B / Decision 349 conditional temporary journal retirement is
not implemented; W070A deletes no journals, Evidence Archives or scientific
recordings. Decision 350 terminal deletion, Decisions 353-355 cleanup and Decision
391 Controller reconnection are outside this closure; operational reconnection
remains deferred. Q024 and Q022 remain OPEN; Q019 and W001-W069 remain CLOSED.
All unrelated question/milestone statuses and accepted architectural contracts
are unchanged. No implementation tests or additional audit were run for this
documentation-only closure, and no next slice is selected.

---

# W070B - Conditional Ingestor Recovery Journal Retirement

**Status:** CLOSED - bounded Decisions 349/393 implementation independently
validated by ICC through IPython and independently source-audited PASS, with no
confirmed P0-P3 findings.

## Implemented scope

Post-release `read_session_closeout()` can verify closed Sessions independently of
their temporary recovery journal using the permanent Session Evidence Archive,
complete intake audit, compilation summary, terminal Session Record, artifact
handoff and current StorageManager confirmation. Normal finalization retains the
original verified receipt as `acquisition_evidence_completion.receipt` in the
existing summary; partial Kill uses existing authoritative preservation and
uncertainty evidence without claiming complete receipt. No duplicate closeout
record or evidence store is created. Legacy normal archives lacking the required
receipt provenance retain journal-backed verification and are not retirement-eligible.

Ingestor owns explicit `retire_recovery_journal(session_id)` for the identified
canonical deployment journal, not arbitrary paths or directory sweeps. Eligibility
requires durable closed-Session admission protection under Decision 392, completed
binding release, current permanent preservation/finality proof and no remaining
journal need for reconstruction or deduplication. A present journal must be intact
and match permanent proof. Existing root/storage guards span proof and deletion.
Uncertainty retains journals; a retry after interrupted deletion re-verifies proof
even if the journal is already absent. No framework evidence, permanent closed-
Session records, scientific artifacts, Evidence Archives or Session Records are
deleted. Administrative abandonment does not authorize retirement.

## Validation evidence

- Gate A journal-independent closeout verification passed before retirement was
  enabled. Final implementation verification passed **69 distinct checks**:
  **11 Gate A**, **20 Gate B** and **38 affected existing checks**. These comprise
  64 synchronous and five controlled asynchronous checks, not normal Windows
  asynchronous scheduling validation. Overlapping earlier runs are not additive.
- Coverage includes normal/partial-Kill proof, missing/corrupt/conflicting permanent
  evidence, active/unreleased retention, restart, duplicate/late admission rejection,
  publication/deletion failure, interruption, repeated retirement, Controller
  reconciliation and unrelated Session isolation.
- Independent ICC manual IPython validation: **9/9 probes PASS**.
- Independent ICC source audit: **PASS**, no confirmed P0-P3 findings.

These are reported completed results, not tests or audits rerun for documentation
closure. Implementation checks do not replace independent validation or audit.

## Limitations and remaining scope

Three existing integration checks were blocked at hard-link handoff publication
by Windows sandbox permissions and are not claimed as passing: terminal Stage A
closure in `test_closed_session_admission`, and normal/partial-Kill restart
readback in `test_finalized_intake`. Focused fixtures used a valid pre-existing
empty handoff. No live NATS, real sockets, hardware, actual OS-signal, physical
power-loss or normal Windows asynchronous scheduling campaign is claimed.

W070B and W070A are CLOSED. Q024 remains OPEN: Decision 350 terminal-loss deletion,
Decisions 353-355 memory retirement/monthly archives/deletion safety, and associated
cross-month lookup, deletion-safety and unavailable-audit contracts remain outside
this bounded closure. Decision 336 remains partial and Decision 391 operational
reconnection remains explicitly deferred. No new implementation slice is selected.
Q019 and historical W001-W069 remain CLOSED; unrelated statuses are unchanged.

---

# W071 - Monthly Framework Evidence Archives and Cross-Month Continuity

**Status:** CLOSED - bounded Decision 354 implementation independently reviewed
by ICC and validated through IPython, with no confirmed P0-P3 findings.

## Implemented scope

StorageManager assigns newly archived framework evidence and intake audit to
`framework/evidence/YYYY-MM/` using its local system clock at archival write time
with UTC calendar-month boundaries. These are administrative partitions, not
scientific timing records. Original event, receipt, Session, node and synchronization
timestamps remain unchanged. Delayed/recovered evidence is not backdated, and no
SynchronizationManager participation or new configuration is required.

Existing framework archive APIs append unarchived evidence/audit suffixes and
verify cumulative preservation coverage. Cross-month operations keep existing
operation identities. Historical partitions and existing shared-layout prefixes
remain unchanged; framework journals retain accepted evidence, intake audit and
operational reconstruction/deduplication information. Existing Session closeout,
closed-Session admission and W070B journal-retirement contracts remain intact.

Invalid/unavailable clocks, backward month assignment, duplicate evidence,
conflicting or corrupted history, and incomplete writes cannot establish new
preservation. Journaled evidence remains available for safe retry. Complete but
uncertain writes require durable restart reconciliation before their prefix can
be reused without duplicate cross-partition evidence. Existing administrator-
authorized repair remains limited to an identified same-month interrupted target;
older or unidentified incomplete targets remain blocked, not implicitly repaired
or reassigned. No new recovery subsystem, registry or lifecycle authority is added.

## Validation evidence

- Codex implementation verification: **59 distinct checks PASS**, comprising
  **35 synchronous** and **24 controlled asynchronous** checks, including 19 new
  permanent regressions. Coverage includes UTC/December-January boundaries,
  delayed/recovered evidence, cross-month Stop/Cancel identity, duplicate delivery,
  invalid clocks, restart reconciliation, historical corruption, maintenance-write
  safeguards, authorized repair and selected W070B preservation guarantees.
- Independent ICC IPython validation: **6/6 checks PASS**.
- Independent ICC implementation/source review: **PASS**, no confirmed P0-P3
  findings, as reported for documentation closure.

These are previously completed results, not checks newly executed for this
documentation-only closure. Codex and ICC runs are separate evidence and are not
combined as an additive validation total. No implementation tests or new audit
were run for closure.

## Limitations and remaining scope

Controlled coroutine execution used an explicit test event loop without socket-
pair initialization; it is not normal Windows asynchronous scheduling validation.
Default sandbox temporary paths were inaccessible; successful implementation runs
used permitted workspace temporary directories. No live NATS, real sockets,
hardware, OS-signal or physical power-loss validation is claimed.

W071 is CLOSED, but Q024 remains OPEN. No historical archive is declared safe to
delete: cumulative confirmation and maintenance lookup still require retained
historical products and have cumulative read/memory cost. Historical deletion
independence/eligibility, broader Decision 353 memory retirement, Decision 350
terminal-loss deletion, older/unidentified interrupted-target repair and other
outstanding Q024 contracts remain unresolved. Decision 391 operational reconnection
remains deferred. Permanent archives and framework journals are not deleted or
rotated by this slice. Prior workflow history and accepted decisions are unchanged;
Q019 and W001-W070B remain CLOSED, and unrelated question/milestone statuses are
unchanged.

---

# G3 - Sustained Acquisition Execution

**Status:** CLOSED - bounded software implementation, independent ICC-coordinated
IPython validation and separate independent Codex audit PASS; ICC authorized
documentation closure within this validated software scope.

## Implemented scope

The existing Jetson AcquisitionNode service composition enables one adapter-owned
sustained execution task. An Experiment selecting scientific camera outputs
activates repeated existing bounded acquisition iterations without per-iteration
Controller commands. Temporary Controller disconnection is not a stop trigger.
Existing timestamps, Session/Experiment identities, scientific storage and health
evidence paths remain authoritative; scientific observations remain node-local.

Experiment finalization quiesces execution, idle intervals do not collect frames,
and subsequent activation can resume recording within the running Session.
Authorized cleanup disables and joins the owned task. Existing Stop/Kill/Cancel
semantics remain unchanged. Acquisition failure retains partial scientific data
and failure evidence while attempting existing device cleanup and finalization;
it does not independently change the Controller's Session lifecycle.

Scheduling remains in the existing service adapter, not the bounded acquisition
core. Blocking reads or awaited evidence publication can delay progress; no hard
real-time, sustained-rate or lossless-camera guarantee is established. See
[Sustained Acquisition Execution](installation_and_deployment.md#sustained-acquisition-execution-g3-closed)
for composition and usage, and `tests/test_sustained_acquisition.py` for workflows.

## Validation evidence

- Implementation verification: **26 checks PASS**.
- Independent ICC-coordinated IPython validation: **5/5 PASS**, covering autonomous
  recording and sequential HDF5 integrity, Controller disconnection and authorized
  Stop, Experiment idle/reactivation, acquisition failure with partial data and
  evidence retention, and blocked Stop/Cancel/unauthorized and authorized Kill.
- Separate independent Codex audit: **PASS**, no confirmed P0-P3 findings.
  Independent execution passed **15 automated checks** and **two adversarial
  workflows**: cancellation during finalization with explicit retry, and concurrent
  duplicate finalization with subsequent Experiment activation. Finalized HDF5
  remained unchanged and no additional reads occurred after quiescence.

These are distinct completed validation stages, not additive test totals or tests
rerun for documentation closure. Controlled asyncio execution exercised tasks and
cancellation but is not normal Windows asynchronous scheduling validation.

## Limitations and remaining scope

Three distributed closeout checks remained blocked by Windows hard-link
permissions: `test_normal_stop_quiesces_sustained_recording_before_finalized_intake`,
`test_normal_stop_preserves_science_and_releases_independent_services`, and
`test_kill_preserves_partial_evidence_without_confirming_missing_cleanup` in
`tests/test_distributed_session_closeout.py`. A separate minimal workspace-local
`os.link()` probe reproduced the permission failure independently of acquisition.
These checks are not claimed as passing; their end-to-end outcomes remain
unverified in this environment. Assertions and persistence mechanisms were not
weakened to obtain a pass.

No live PC-Jetson deployment, live NATS/JetStream integration, physical camera
recording or sustained performance, OS-signal or power-loss behavior was validated.
G3 alone is CLOSED. G2, G4 and G5 are not completed by this record. Q022, Q024,
M015 and Phase 16 remain OPEN with their separate requirements. Accepted decisions
and previous workflow validation history are unchanged.

---

# G2 - Experiment Capacity Preflight and Autonomous Duration Expiry

**Later accepted scope:** Decision 394's [Expected size clarification](architecture_decisions.md#accepted-expected-size-and-adjustable-budget-clarification-2026-11-23)
has developer implementation present, with independent validation/audit and
physical deployment verification pending. The
closure and results below cover existing G2 only; no automatic-installation,
preparation-readback or new budget-minimum verification is claimed by this update.
G2 and Phase 16 remain CLOSED.

**Status:** CLOSED - bounded software implementation under Decisions 394-395,
independent ICC IPython/adversarial validation and separate independent Codex
read-only audit PASS; ICC authorized documentation-only closure.

## Implemented scope

Every Experiment requires a positive finite configured duration. It supplies the
storage-estimation horizon and the common Session-Time deadline; runtime duration
extension remains deferred. Installation product/capability declarations, the
Session-resolved device baseline and per-Experiment operating overrides remain
distinct. Failed preparation cannot replace the baseline. A later explicit
preparation reuses existing device cleanup, initialization, readiness and start
methods to establish the requested settings; it is not automatic rollback.

Before each Experiment, existing owners inspect actual recording destinations and
StorageManager's evidence and configured scientific-artifact preservation roots.
Declared encoded-size bounds and selected settings support estimates where
defensible; otherwise explicit authoritative byte budgets are required. Shared
filesystems sum distinct required writes against conservative observed free space,
without multiplying available capacity. Insufficient or indeterminate capacity
cannot establish readiness. No invented margins or storage reservation is added.

After synchronization readiness, one common Experiment start plus duration is
translated through authorized mappings into each node's local monotonic deadline.
The existing G3 execution task enforces expiry independently of Controller
connectivity, including idle Experiments and subsequent synchronization
communication loss. Publication waits remain deadline-bounded while active;
early transport timeouts are not mistaken for expiry. Nodes finalize local
scientific products and retain expiry/failure evidence without ending the Session.

Controller retains canonical lifecycle authority. Expiry proof must match the
prepared configuration, common start and captured authorized activation mapping
and deadline, with confirmed finalization. Invalid/conflicting proof fails closed;
duplicates do not add canonical ends, and valid delayed proof remains usable after
mapping replacement. Existing owner readback supports missed evidence delivery.
Publication, durable intake and archival preservation remain separate guarantees.

Pre-start preparation rejection remains distinct from an already-started
Experiment failing activation. Local post-start activation failure records
`experiment_fail`, clears active runtime context and attempts existing scientific
finalization while retaining the activation error. Cleanup uncertainty is reported
separately; retained artifacts and evidence remain available for explicit retry.
An unconfirmed failure end time is not fabricated. Subsequent valid Experiments
can record and finalize within the same Session. G3 autonomy, scientific timing,
Experiment identity/isolation and existing Stop/Kill/Cancel behavior are preserved.
See [Experiment Capacity And Duration](installation_and_deployment.md#experiment-capacity-and-duration-g2-closed)
and `tests/test_experiment_capacity.py` for interfaces and public workflows.

## Validation and correction history

- Codex implementation verification passed **33** distinct checks initially,
  **40** after the original four P2 corrections, **43** after failed-preparation
  remediation, and **47** after local activation-failure remediation. These are
  overlapping runs, not additive totals. The final run covered 31 capacity/expiry
  and local-failure checks, ten G3 checks and six directly affected persistence/
  distributed-start checks.
- The initial independent audit returned **FAIL** with four P2 findings: incomplete
  expiry proof, early publication timeout bypass, omitted scientific-preservation
  capacity and stale local initialization settings. All were corrected with
  permanent regression coverage.
- Subsequent independent re-audits identified failed preparation contaminating
  later configuration/device state, then local activation failure leaving a
  phantom active Experiment and open scientific products. Both P2 findings were
  corrected with permanent failure/retry regressions. The four local activation
  regressions failed before their correction and passed afterward.
- Independent ICC IPython/adversarial validation: **PASS**, including six
  post-correction scenarios covering forged expiry proof, recovery after invalid
  evidence, unknown preservation capacity, recovery after rejected preflight,
  blocked publication and independent local initialization. Further independent
  validation passed scientific-storage preparation failure with baseline recovery,
  and post-context activation failure with partial finalization failure, retained
  artifacts, explicit retry and subsequent valid HDF5 recording.
- Final separate independent Codex read-only audit: **PASS**, no confirmed
  remaining P0-P3 findings. **Four supporting automated tests** and **four
  independently designed adversarial workflows** passed: inconsistent activation
  readback plus post-finalization manifest-intake failure/retry; lost distributed
  activation reply spanning autonomous expiry; activation failure after nonempty
  two-product acquisition; and changing shared-filesystem free-space observations.
  Canonical resolution, retained science/timing, repeated finalization without
  rewriting and subsequent Experiment operation were checked.

The final distributed probe initially encountered the broker double's inline
propagation of consumer rejection into publication. Separating consumer handling
from publication acknowledgment corrected the harness; it was not an application
defect. These are previously completed verification stages, not tests or an audit
rerun for documentation closure. Implementation, ICC validation and independent
audit remain separate evidence.

## Limitations and remaining scope

Validation used controlled software fixtures, simulated camera/NATS I/O and clock
advancement, temporary HDF5 products, synchronous checks and controlled asyncio
execution. It does not establish normal Windows asynchronous scheduling, live
PC-Jetson/NATS deployment, physical camera operation or sustained performance,
OS-signal handling or physical power-loss behavior. Synchronous device calls
remain nonpreemptible; no hard real-time or hardware deadline tolerance is claimed.
The three Windows hard-link-blocked G3 closeout checks remain unverified and are
not counted as passing G2 checks. Runtime duration extension, remote/shared-volume
capacity coordination and the future GUI warning implementation remain outside
this closure.

G2 alone is closed by this record. G3 and prior W-record closures remain unchanged;
G4/G5, Q022, Q024, M015 and Phase 16 are not closed by it. Accepted decision bodies
and numbering are unchanged; no next implementation slice is selected.

---

# G4-A - Deployed Lifecycle Isolation and Fatal Health Accounting

**Status:** CLOSED - validated software scope at implementation commit `2672879`,
after independent ICC IPython validation and separate independent Codex read-only
audit PASS. ICC accepted the audit and authorized documentation-only closure.

## Implemented scope

Under Decisions 375-376 and 407-408, Controller is the sole deployed Session
launcher. All deployed Controller-to-service communication uses NATS regardless
of physical computer placement. Ingestor and StorageManager retain their accepted
shared process and separate responsibilities; Controller does not borrow either
owner through direct Python references.

`launch_session()` rejects direct service collaborators before reservation or
Session creation. Historical in-process lifecycle, health-action execution,
finalization and collection interfaces cannot operate on launched Sessions.
Legitimate pure in-process development workflows remain available separately,
not as a supported hybrid deployment mode.

Supported launched lifecycle, health-action execution, every-node scientific
finalization, Normal Stop, explicitly authorized Kill, preservation and independent
binding release use their existing NATS commands and authoritative confirmations.
The competing direct-owner Normal Stop/Kill orchestration, obsolete Kill cache
and associated private archival/completion helpers were removed. Public
Controller constructor/method signatures and properties remain unchanged.

Decisions 407-408 retain first-admitted closeout ownership, independent durable
fatal-decision accounting, original Session/Experiment applicability and the
health-admission cutoff before immutable final intake. Already-admitted Normal
Stop may complete despite accounted fatal evidence only when its existing
completion guarantees are satisfied. Standalone fatal Session closeout retains
FAILED and unresolved obligations; Experiment-only failure remains Experiment-only.
Scientific finalization, publication, durable acceptance, Stage A preservation
and permission to release remain distinct.

## Accepted validation and audit evidence

- **Codex implementation verification:** 142 distinct selected methods passed
  under controlled verification. These are implementation results, not independent
  validation or a normal Windows asyncio scheduling campaign.
- **Independent ICC IPython validation: 3/3 PASS.** Historical Controller calls
  rejected launched Sessions without changing Experiment lifecycle evidence,
  stopping the node or issuing NATS commands; supported NATS Experiment Stop
  finalized scientific output; supported NATS Session Stop stopped the node.
  These checks established only their tested single-node behavior.
- **Separate independent Codex read-only audit: PASS**, no confirmed P0-P3
  findings at `2672879`. The audit traced the public lifecycle, finalization,
  collection and health-action entry points and independently passed five
  additional two-node adversarial workflows:
  lost finalization replies after both scientific owners finished, with safe retry;
  fatal Session cleanup with an unreachable second owner and explicit recovery;
  two fatal inputs during Normal Stop, durable archival and late-input rejection;
  historical API isolation after launched Stop followed by valid NATS closeout;
  and Kill authorization with a wrong-operation reply, partial preservation and
  refused unsafe release.

The audit checked actual scientific-owner state, disk-backed products, canonical
events, durable decision acceptance, acknowledgment and preservation evidence,
not only command returns. Its five workflows are separate from the reported
implementation methods and ICC checks. Earlier FAIL findings, corrections and
overlapping validation runs remain preserved in
[Q013](open_questions.md#q013-what-further-framework-behavior-follows-controlleractiondecision-execution);
they are not additive totals or outstanding findings against this final correction.
No tests or independent audit were rerun for documentation closure.

## Limitations and remaining scope

No live NATS, physical hardware, OS-signal, power-loss or normal Windows asyncio
scheduling validation was established by these checks. Initial hard-link promotion
was not independently validated; archival-success checks used existing-identical
handoff fixtures and actual preservation/readback, not verified initial promotion.
The implementation's Windows `os.link()` permission-denied control is not counted
as passing. Broader cancellation/replacement and G2/G3 behavior were not
exhaustively revalidated by the final audit; source review and existing regression
coverage are distinct from newly executed independent checks.

At this G4-A closure, G4-A alone was CLOSED. G4-B (legacy completion proof),
G4-C (startup/rollback
correlation), broader G4/Q013, G5 live PC-Jetson validation, Q022, Q024, M015 and
Phase 16 remained open or deferred under their existing tracking. G4-B's
subsequent closure is recorded below. Accepted
architectural decisions, numbering and earlier validation history are unchanged.

---

# G4-B - Historical Controller Completion Retirement And Release Retry

**Status: CLOSED within validated software scope.** ICC accepted the independent
re-audit PASS with no confirmed remaining P0-P3 findings and authorized
documentation-only closure under Decision 419.

## Implemented scope

The obsolete historical in-process Controller completion workflow, including
`Controller.finalize_session()`, its exclusive final-record writer, tuple-based
confirmation handling and finalizer-only archival snapshot dependencies, is
removed. Unsupported local release fails without lifecycle, resource or binding
release. Legitimate standalone `Session.complete()` and shared scientific-record,
compilation, archival and owner preservation mechanisms remain.

Supported deployed completion and release use the existing NATS owner contracts,
retaining scientific finalization, complete acquisition intake, Stage A
preservation, required cleanup and independent binding release. No replacement
completion-proof pipeline was added and G4-A's accepted ownership boundary is
unchanged.

## Validation and correction history

- Initial implementation verification: 45 distinct focused methods passed;
  the separate teardown correction passed eight focused release methods under
  controlled asyncio execution. These implementation results are not independent
  validation or additive totals.
- Initial independent G4-B audit: FAIL for one inherited P2, also reproduced
  against pre-G4-B `770113f`. Actual nats-py 2.15.0 closed local subscription
  interest before UNSUB transport drain failed; retries then encountered
  `BadSubscriptionError` and retained the binding indefinitely. No evidence loss
  or false release confirmation was observed.
- Correction at `cd10e7e`: existing pending handles remain owned until connected
  transport UNSUB/flush reconciliation and callback/JetStream task completion.
  Local closure, transport errors and cancellation are not release confirmation;
  existing preservation guards and final readback remain required.
- Independent ICC focused subscription teardown validation: **4/4 PASS**.
- Separate independent Codex read-only re-audit: **PASS**, no confirmed remaining
  P0-P3 findings; **14 distinct checks passed**. Eight existing release regressions
  and six independent workflows covered actual-SDK UNSUB failure/recovery,
  separate flush failure, flush cancellation, cancellation during task completion,
  archive corruption during teardown and authorized Kill/release. Checks verified
  retained bindings, safe explicit recovery, subsequent Session admission,
  unchanged archived products and no repeated physical device Stop. The original
  P2 was independently confirmed resolved.

## Limitations and remaining scope

Actual nats-py behavior used simulated I/O, controlled asyncio execution and
disk-backed owners, not live NATS or real sockets. Existing-identical-handoff
fixtures do not validate initial hard-link promotion. Nine Windows
hard-link-blocked integration checks remain unconfirmed and are not counted as
passes. No hardware, OS-signal, power-loss or normal Windows asyncio validation
is established. No tests or audit were rerun for documentation closure.

At G4-B closure, G4-A and G4-B were CLOSED within their validated software scopes;
G4-C and G4/Q013 remained OPEN. Their subsequent software closure is recorded
below. G5 was not started by this closure. Q022,
Q024, M015, Phase 16 and all unrelated statuses remain unchanged. Decision 419
and all accepted decision bodies and historical validation records are preserved.

---

# G4-C - Scoped Startup And Failed-Launch Resource Cleanup

**Status: CLOSED within validated software scope.** ICC accepted the independent
post-correction audit at `9f6f73b`: PASS with no confirmed P0-P3 findings, and
authorized documentation-only closure of G4-C and the corresponding G4/Q013 scope.

## Implemented scope

Decision 420 remains authoritative: failed launches are not recoverable failed
Sessions. Controller retains only original-attempt resource cleanup obligations.
Startup and rollback use existing participant/type/operation-scoped NATS commands,
including attempt correlation and conflicting-resolution checks. Pre-Session
readiness and inventory retain `session_id=None`. Controller remains the sole
Session launcher and communicates through NATS regardless of service placement.

Existing Controller coordination serializes launch admission and leftover cleanup.
Potential reservation/initialization side effects remain attributable to the
original attempt despite lost replies or cancellation. A subsequent launch first
confirms cleanup and participant-owned availability, or rejects admission before
acquiring new reservations. Successful cleanup permits an entirely new Session
identity, not continuation of the failed launch. Existing successfully launched
Session failure, preservation, Normal Stop/Kill and release obligations remain.

## Validation and correction history

- Initial implementation verification: 40 distinct focused methods passed under
  controlled asyncio execution. Correction verification: 31 focused methods passed.
  These overlapping implementation campaigns are not additive totals.
- Earlier ICC independent validation: 5/5 PASS. The independent audit at `4e6c383`
  nevertheless returned FAIL with two P2 findings: malformed affirmative optional
  reservation replies could abandon acquired ownership, and Ingestor abort teardown
  could become stuck after SDK-local subscription closure and transport failure.
- The corrections retain unresolved reservation obligations and reuse existing
  SDK-aware teardown reconciliation. Optional omission does not abandon resources;
  local closure alone is not confirmed transport/task cleanup. Ingestor journal
  and evidence obligations remain independent of completed subscription teardown.
- ICC independent correction validation: 7/7 PASS; **12/12 scenarios PASS** across
  the two independent behavioral validation stages.
- Separate Codex independent re-audit at `9f6f73b`: **PASS**, no confirmed P0-P3
  findings; **16/16 scenarios plus four selected regression checks PASS**. Six
  independent workflows challenged malformed optional confirmations, blocked
  cleanup and recovery, actual nats-py teardown failure/recovery/cancellation,
  wrong source/requester, and stale, mismatched, contradictory or duplicate abort
  responses. Selected regressions covered preservation failure, corrupt terminal
  proof, closeout contradictions and stable owner-command retries. Both original
  P2 mechanisms were independently confirmed resolved.

## Limitations and status boundaries

These are controlled software checks using simulated transport and disk-backed
owners, including actual SDK behavior, not live NATS or hardware validation.
No OS-signal, physical power-loss or normal Windows asyncio scheduling validation
is established. Initial hard-link promotion remains unverified; archival-success
fixtures used existing-identical handoffs. Nine previously Windows hard-link-blocked
integration checks remain unconfirmed and are not counted as passes.

**G4-A, G4-B and G4-C are CLOSED; G4/Q013 are CLOSED within the accepted software
scope.** This does not certify deployment or close Q022, Q024, M015 or Phase 16.
G5 live PC-Jetson integration is not started by this task. Accepted decisions and
earlier audit history remain unchanged. No tests or audit were rerun for closure.

---

# G5 - First Real-Hardware Distributed Camera Integration

## November 23, 2026 Ubuntu-Jetson acquisition and sequential execution

**Status: Bounded real-hardware acquisition/sequential-execution achievement
reported; broader G5 remains OPEN.** These are user deployment observations
conveyed by ICC, not files independently inspected or new tests/audits by Codex.
The deployed revision is not supplied and is not inferred from this documentation
checkout. The earlier Windows-Jetson report below remains separate historical evidence.

Ubuntu hosted Controller, Ingestor, StorageManager, SynchronizationManager,
NATS/JetStream and GUI; Jetson hosted AcquisitionNode `2p-ball-node` and USB camera
`cam1`. All five framework services reported Ready. The earlier Ingestor readiness
publication timeout did not recur in this startup; permanent resolution is not established.

The experimenter launched a Session and Experiment through the GUI, completed the
Experiment, performed Normal Stop, confirmed a recording on Ubuntu, inspected its
HDF5 datasets and extracted/visually inspected an actual camera frame:

`/mnt/miceball-data/artifacts/0f6eeaa6764c44e7930156b48ea3f73c/test3/2p-ball-node/dffaff61bc9e4610bb9e64f8841ff638/frames.h5`

| Reported inspection | Value |
| --- | --- |
| File size | Approximately 113 MB |
| Camera frames | 128; 640 x 480 x 3; `uint8` |
| Frame indices, Experiment timestamps, Session timestamps | 128 entries each |
| Acquisition-node timestamps, timestamp status, frame metadata | 128 entries each |
| Image | An actual camera frame was visually inspected successfully |

A second Session and Experiment executed successfully, and the second Session
appeared in StorageManager historical readback. This demonstrates sequential
execution; uninterrupted retention of every service process is not reported.
Storage GUI discovered five historical Sessions and permitted initial selection.

A subsequent historical collection attempt raised
`paramiko.ssh_exception.SSHException: key cannot be used for signing`; the GUI
reported `StorageManager collection response is unavailable; outcome remains unconfirmed`.
The retrieval key signed successfully after unlocking, but no successful historical
collection, transfer verification or deletion eligibility is established by that fact.
The successful acquisition/recording and this separate unconfirmed collection must
not be conflated. The collection incident remains for separate investigation.

This report does not validate synchronization quality/accuracy, complete HDF5
integrity, full Session preservation, historical SSH/SFTP collection, original
deletion, physical crash/power-loss recovery, exhaustive real-hardware maintenance,
multi-node acquisition or permanent startup-timeout resolution. It does not close
M015's dedicated independent validation/audit requirement, Q022, Q024 or all of G5.
Phase 16 operational software closure reuses the existing W035-W038 independent
validation/audits, not an invented new deployment audit; see
[the closure assessment](framework_milestones.md#phase-16---operational-service-lifetime-and-framework-stopkill).

## Earlier Windows-Jetson report (date and deployed revision not supplied)

**Status: Deployment evidence recorded; G5 remains OPEN.** This records the first
successful real-hardware G5 integration reported by the user, not a new Codex
test, independent audit or milestone closure. Earlier software-only validation
limits remain historical; this observation adds only the deployment evidence below.
No tested revision, software versions or test date were supplied, so none is
inferred from the documentation checkout.

## Observed deployment and workflow

| Component or identity | Observed placement/value |
| --- | --- |
| Controller | Windows, `ball-controller` |
| NATS/JetStream | Windows |
| Ingestor, StorageManager and SynchronizationManager | Windows |
| AcquisitionNode | Jetson, `2p-ball-node` |
| USB camera | `cam1` |
| Session | `47a950941e7e40f6807e29dc607748b1` |
| Experiment | `camera-test-5s` |

The reported workflow successfully launched and started the Session, acquired
real USB-camera frames on the Jetson, reached Experiment expiry, performed Normal
Stop, collected the artifact from Jetson to Windows, obtained StorageManager
verification and archival confirmation, read the historical Session, and finally
released the Session. The final Session state was `completed`, with cleanup
confirmed.

This is deployment evidence for the existing Controller-owned lifecycle, not a
new execution path. Decisions 375-376 retain NATS communication across process
boundaries and shared Ingestor/StorageManager process lifetime; Decision 395
retains AcquisitionNode deadline enforcement and Controller lifecycle authority;
Decision 382 retains acquisition-intake and Stage A preservation guarantees.
Decision 422's external request/uncertainty contracts remain unchanged. Service
placement on the same Windows computer does not authorize Controller direct-owner
shortcuts or bypass any mandatory service.

## Reported artifact and preservation evidence

| Observation | Reported value |
| --- | --- |
| Artifact | `frames.h5` |
| File size | 118,138,944 bytes |
| Frames | 128 |
| Frame shape and type | 480 x 640 x 3, `uint8` |
| First-to-last-frame span | 4.233240142 seconds |
| Observed frame rate | Approximately 30.00066 fps |
| Frame indices | Continuous |
| Timestamp status | All 128 frames marked `runtime_timestamped` |
| Visual inspection | A real frame was visually inspected |

StorageManager reported completed collection, a verified artifact, an archived
outcome, no collection issues, and `archival_confirmed: true`. These reported
owner outcomes, together with later historical readback, establish the observed
successful collection/archival result; an earlier pending client response alone
did not establish it. The frame span is the interval between the first and last
recorded frames, not proof of five full seconds of recorded frames or an independent
measurement of Experiment deadline accuracy.

## Unresolved observations

1. Client collection polling ended while the operation was still pending. Later
   historical readback confirmed successful archival, but the client did not
   retain its request ID. Recovery of that particular request's pending/completed
   result was not demonstrated. Pending/timeout is not failure, cancellation or
   permission to replay an uncertain operation under Decision 422.
2. Jetson historical-state readback was unconfirmed. This remains distinct from
   the successful StorageManager/historical Session result and is not recorded as
   confirmed AcquisitionNode historical-state verification.
3. Transient NATS connection reset/aborted messages occurred. Their cause and
   recovery implications were not established by this successful run; it does not
   prove Decision 423 reconnect or physical-failure recovery behavior.

These are retained observations, not confirmed framework defects. No root cause,
severity or corrective implementation is assigned by this documentation task.

## Scope and remaining validation

This was one short Experiment in one Session, on one AcquisitionNode with a
temporary USB validation camera. Synchronization initialization and recorded
timestamps do not establish synchronization accuracy, cross-clock alignment,
drift or scientific timing quality. `runtime_timestamped` is a recorded status,
not an independent synchronization-quality pass; continuous frame indices alone
do not establish absence of camera/driver losses outside the recorded sequence.

Long recordings, repeated Sessions, multi-node acquisition, physical failure and
interruption recovery, power loss and the complete planned deployment topology
remain unverified by this run. The observed Windows/Jetson placement is not
qualification of other placements, network/storage arrangements, future cameras
or the full intended deployment. Machine/device identities and the short recording
are test inputs, not universal framework requirements. No general performance,
reliability or recovery guarantee is inferred.

G5 remains OPEN; Q022, Q024, M015, Phase 16 and other unfinished work are not
closed. No hardware experiments, implementation tests, independent validation or
audit were executed during this documentation-only recording of supplied evidence.

---

# Q006-Q018 - Adaptive Synchronization Software

**Status:** CLOSED within the bounded adaptive-drift software scope of Decision
379 and Decisions 154-175, 380-381. Final independently audited implementation:
`321009d64043cf9e14d7400341197f22c970fb57`; audit **PASS**, no confirmed P0-P3
findings. Broader Q006/Q018 remain OPEN.

## Implemented behavior and boundaries

SynchronizationManager extends its existing bounded cross-clock assessment with
accumulated feasible affine offset/rate constraints. Consistent informative
measurements narrow the feasible rate range without assuming symmetric network
delays. Isolated incompatible observations leave the fit unchanged; independent,
chronological pending observations can establish a changed segment, allowing
sustained drift adaptation without treating historical drift as constant forever.

Refinement acceptance and current applied-mapping quality are separate. Rejected
observations still inform quality and remain timing evidence. Future validity
retains configured rate bounds rather than treating learned confidence as a
future-drift guarantee. Assessment-only calls preserve the applied mapping.
Complete node-local and Session-time boundaries govern pending combinations;
rejected candidates do not advance trusted admission cursors.

Existing mapping creation/replacement, immutable runtime timestamps, prospective
node activation, retained historical mappings, Session/node isolation and
evidence-confirmed retirement remain authoritative. Controller retains lifecycle
authority, and deployed communication remains NATS-based. Partial measurements,
failure/cancellation evidence and stable publication identities use the existing
timing-evidence path. No new synchronization service, configuration parameter or
public command is introduced. `assess_cross_clock_exchanges()` keeps its signature;
`mark_synchronization_unavailable(..., *, exchanges=None)` accepts available
partial exchanges. AcquisitionNode quality admission reuses its existing history
and owner-issued sequence checks; it does not acquire estimation authority.

## Failed audits and bounded corrections

- Audit of `597de41` returned **FAIL, P2**: a rejected future timestamp advanced
  trusted ordering cursors and blocked genuine recovery. Cursors now advance only
  on accepted refinement; rejected evidence and pending candidates remain separate.
  The corresponding node-side check derives trusted ordering from existing quality
  history while retaining authority, sequence, duplicate and conflict checks.
- Re-audit of `c6b252905a5b403b14ca27ac82df723b660b1949` returned **FAIL, P2**:
  midpoint progression and Session-time ordering allowed overlapping node-local
  candidates to confirm sustained drift. The existing pending tuple now also
  retains its final node-local send time; combining candidates requires complete
  non-overlapping boundaries on both clocks without promoting rejected timestamps.
- Final independent audit of `321009d64043cf9e14d7400341197f22c970fb57`
  returned **PASS** and confirmed both findings resolved within exercised scope.
  Earlier implementation/validation results did not establish those corrections;
  their historical reports remain in Q018.

## Accepted verification evidence

- **Codex developer verification: 24/24 PASS**: 18 adaptive/publication methods,
  four measurement-bound methods and two isolated real-NATS workflows. The new
  regression reproduced the overlap defect before correction and then covered ten
  boundary/interruption combinations, recovery and replay.
- **Independent ICC IPython validation: 14/14 PASS**, including the audited overlap,
  refusal without mapping replacement, rejected-evidence preservation, future-anomaly
  recovery and genuine sustained drift at scale 1.01.
- **Separate independent Codex audit: PASS**: 98 adversarial boundary cases with
  551 passing checks; one independent real-NATS workflow covering multiple rejected
  future reports, assessment-only recovery, explicit remapping, AcquisitionNode
  admission, Controller Experiment start/stop and durable evidence; 12 disk-backed
  cancellation/retry/retirement checks; and nine selected repository regressions.

These are distinct evidence sources and overlapping workflows, not an additive
unique-test total. No tests, deployment validation or audit were rerun for this
documentation-only closure. W056's earlier minimum-method validation is unchanged.

## Limitations and remaining scope

Validation used synthetic clocks, simulated devices, injected faults and an
isolated local broker. It does not establish physical timing accuracy, cross-machine
deployment, hardware synchronization, actual process-crash/power-loss recovery or
exhaustive concurrency behavior. Journal/owner reconstruction is not a physical
crash test. Existing G5 deployment evidence does not establish synchronization
quality and is not expanded by this closure.

At this adaptive-runtime closure, only that scope was complete and independently
validated. Q006/Q018 remained OPEN for accepted per-observation uncertainty reconstruction,
separate versioned offline timestamps/uncertainty and reconstruction-quality
reporting, plus deployment validation. Decision 379's remaining-software
clarification settles these requirements. The subsequent offline developer
implementation then awaited separate independent validation/audit and was not certified
by this adaptive-runtime closure;
hardware-assisted synchronization is explicitly DEFERRED. The adaptive closure,
evidence and correction history above are unchanged. No deployment certification,
clock restoration or unrelated milestone closure is implied. The subsequent
offline software closure below supersedes that pending-software status, not the
adaptive evidence or remaining deployment limitations.

# Q006-Q018 - Offline Timing Software Closure

**Status:** CLOSED within the accepted software timing scope of Decisions 029,
154-175 and 379-381. Final audited implementation:
`e192ebf454b40276381365f6c3e37218eadbd321`; independent Codex audit **PASS**, no
confirmed P0-P3 findings. Adaptive runtime software retains its separate closure
above. Q006/Q018 remain OPEN for the already tracked deployment validation;
hardware-assisted synchronization remains explicitly DEFERRED.

## Implemented scope

SynchronizationManager remains the Session Time, assessment and mapping-lifecycle
owner; AcquisitionNode applies immutable mappings prospectively. Reconstruction
uses original timestamps, historical mapping/quality applications and retained
cross-clock evidence to recover per-observation uncertainty. Shared runtime/offline
exchange validation includes recorded clock quantization, individual causal
feasibility and explicit clock-rate envelopes. No mandatory per-frame uncertainty
field, new clock authority or runtime timestamp rewriting is introduced.

Offline bounded-clock refinement produces separate timestamps, conservative
uncertainty and quality diagnostics within supported measurement segments.
JSONL/HDF5 identities, observation positions, counts and finalized timing/index
endpoints are reconciled with manifests. Provenance links original observations,
runtime mappings, assessments and supporting evidence. Invalid or unavailable
inputs cannot certify complete reconstruction; damaged artifacts retain diagnostics.
StorageManager owns immutable version publication, identical retries, conflicting
write refusal and readback. Original scientific files, Runtime Timing, Session
Records, Evidence Archives and earlier derived versions remain unchanged.

Mapping history is reconciled by owner timestamp and predecessor contracts,
independently of transport delivery order. For equal-timestamp groups, exactly one
complete transition chain is required; zero or multiple complete chains are
refused. Forks, contradictory predecessors, duplicate retirements and conflicting
authority remain invalid. Multiple initially eligible transitions alone do not
establish ambiguity. Existing adaptive anomaly-recovery and pending-window
safeguards are preserved.

## Correction history and accepted evidence

Earlier failed audits identified omitted quantization and individual-exchange
feasibility, incomplete structural/semantic consumer validation, incomplete derived
coverage, contradictory lifecycle history and inconsistent trusted-window admission.
The bounded corrections consolidated shared numerical/assessment/coverage checks
and cross-record reconciliation; historical reports remain in `code_map.md`.
The audit of `16b0229a731a0fc2f563cb4549de88cc827d856b` then found that greedy
equal-timestamp selection rejected a uniquely complete create/retire/create history.
Complete-chain reconciliation replaced that selection; the final audit confirmed
the reproduction resolved without weakening invalid-history refusal.

- **Developer verification: 87/87 PASS.**
- **Independent ICC validation:** cross-record checks 59/59 PASS and targeted
  equal-timestamp checks 20/20 PASS.
- **Independent Codex audit:** 52 passing assertions across ten independently
  constructed disk-backed workflows, 15 ordering checks against exhaustive
  permutation results, and 14 selected regression methods PASS. The original
  six-observation JSONL/HDF5 reproduction succeeded under all six tied-event
  delivery permutations; separated-time control, invalid-history diagnostics,
  reconstructed-owner readback and unchanged original/archive bytes were checked.

These evidence categories are distinct and overlapping, not an additive unique-test
total. No validation or audit was rerun for this documentation-only closure.

## Limitations

The final audit used synthetic clocks, simulated devices and local disk-backed
owners. It did not establish live NATS, hardware timing accuracy, cross-machine
deployment, actual process-crash/power-loss recovery or exhaustive concurrency.
Earlier bounded broker checks retain their own scope, not a broader deployment
claim. Pathological large equal-timestamp groups have not been performance-validated.
Owner reconstruction is not physical crash testing. Hardware-assisted
synchronization is neither implemented nor validated. Q006/Q018 retain deployment
validation as outstanding; this closure does not close G5 or unrelated milestones.

# Q034 Slice 1 - Historical Scientific-Artifact Inventory

**Status: CLOSED within validated read-only software scope.** ICC accepted the
final independent Codex re-audit PASS with no confirmed P0-P3 findings and
authorized documentation-only closure. Decisions 431-432 remain authoritative,
not fully implemented. At Slice 1 closure, Q034 remained OPEN for the remaining
Storage backend and later GUI integration. Slice 2's subsequent software-scope
closure is recorded below; broader Q034 and Storage GUI work remain OPEN/deferred.

## Implemented scope

LocalStorageManager discovers persisted ArtifactManifest/metadata pairs from the
configured node root; AcquisitionNode delegates through its owner interface
without attaching historical storage or reconstructing an old Session. Readback
works after reservation release and during another Session without changing
current bindings, adapter status, evidence, manifests or scientific bytes.

Existing Session, Experiment, node, storage and artifact identities are reused.
Exact scientific source fields, not auxiliary managed paths or broad directories,
identify individual originals. Separate timing/index manifests remain separate
artifacts; an Experiment is not assumed to be one recording. Logical recording
associations remain explicitly unresolved. Missing, damaged, inconsistent,
duplicate and aliased information is reported without guessing targets.

Safe claim extraction checks the readable/unambiguous manifest, owner and
directory identities, explicit source selection and path containment/alias safety.
Safely established path/file claims survive later manifest or sidecar validation
failures. Complete validation still gates positive confirmation; cross-Session
identity, alias and administrative-file reconciliation precedes Session filtering.

## Validation and correction history

- The initial independent audit of `539e7a5e8b27b4531cbd00b185015290ee4cd0c6`
  returned FAIL for a P2: damaged metadata could suppress a competing source
  claim and falsely confirm another original. Shared external paths, JSONL hard
  links and real HDF5 hard links reproduced the defect.
- The first correction moved registration before sidecar validation. The next
  independent re-audit returned FAIL for a second P2: auxiliary manifest checks
  (`details=[]`, null managed paths or unknown lifecycle) could still suppress
  safely detectable conflicts. Nine combinations reproduced false confirmations.
- The second correction separates safe source extraction from complete artifact
  validation, reusing existing reconciliation maps rather than adding a registry.
  The accepted final audit covers these uncommitted working-tree corrections
  based on `539e7a5`, not the original commit alone. Both P2 findings are resolved.
- Final implementation verification: **21 passed, 1 skipped** across 22 inventory
  methods, including 44 manifest/sidecar combinations, HDF5, JSONL, external
  sources, unsafe-source controls and current-Session isolation.
- Independent manual IPython validation: **38 PASS, 0 FAIL** across the initial
  20 checks, 5 Round 1 checks and 13 Round 2 checks.
- Separate independent Codex re-audit: **PASS**, no confirmed P0-P3 findings;
  **26 additional adversarial scenarios passed**. Probes covered simultaneous
  failures, out-of-root auxiliary paths, metadata filesystem errors, reversed
  discovery, three-way conflicts, source-stat failure after path registration,
  junctions, administrative hard links and AcquisitionNode/HDF5 binding isolation.
  These scenario counts are distinct from implementation test-method counts.

## Limitations and remaining scope

Direct-symlink testing remains skipped. Permission failures were injected; Windows
junctions and hard links were exercised. No live NATS, hardware, power-loss or
crash-recovery validation is established. Inventory is point-in-time readback,
not an atomic filesystem snapshot, scientific-content integrity validation,
durable preservation confirmation or deletion eligibility. When the manifest
itself cannot be read or parsed unambiguously, no source claim is guessed;
unreadable or malformed sidecars do not erase safely established manifest claims.
Unsafe and outside-root sources remain unconfirmed. No deployment certification
is claimed.

This owner slice adds no Controller/NATS/GUI query exposure, collection, deletion,
authorization, durable deletion-operation records or retry workflow. Existing
lifecycle and preservation behavior is unchanged. At Slice 1 closure, the planned
next boundary was the complete remaining Storage backend, excluding GUI integration,
with scope review and implementation authorization still separate. That closure
neither started that work nor closed Q034 or Decisions 431-432's remaining scope.
No tests, manual validation or audit were rerun for Slice 1 documentation closure.

---

# Q034 Slice 2 - Storage Backend

**Status: CLOSED within independently validated software scope.** ICC accepted
the final independent adversarial audit PASS with no confirmed P0-P3 findings
and authorized documentation-only closure. The audited implementation is commit
`502686f726e6e13553e93ba01fb3173cab819175`, under accepted Decisions 431-434.
Slice 1 remains CLOSED. Broader Q034 remains OPEN for Storage GUI integration and
remaining deployment validation; this does not mark Decisions 431-434 fully
implemented or close other questions/milestones.

## Implemented scope

The original Controller coordinates historical Session/Experiment/artifact,
collection, capacity and deletion-history readback through existing external
requests and scoped NATS commands. Cooperative ownership uses the experimenter
name accepted at Session launch and conveyed administrator mode under Decision
433; client routing identity is not human authentication. Historical readback
does not reconstruct or rebind an old Session.

Collection remains whole-Session through StorageManager. Manual deletion selects
one or more Experiments or an entire Session and does not require collection.
Optional post-collection deletion is disabled by default and requires current
exact-original collection, verification and preservation proof. Only positively
identified AcquisitionNode scientific originals, including applicable timing/index
files, are targeted. Collected copies, historical metadata, manifests, evidence
and closed Session archives are protected.

LocalStorageManager retains exact admitted targets and durable intent before
unlink, with per-file outcomes, non-destructive duplicates and newly admitted
linked retries. Missing originals and replacement files retain truthful
uncertainty; restart readback does not automatically retry deletion. Controller
retains the complete global selection while dispatching exact node-local subsets.
Selection uses authoritative manifest `experiment_id`, not remote path parsing.
Existing lifecycle, reservation, cleanup and maintenance safety remain in force.

Deletion evidence follows AcquisitionNode -> NATS -> Ingestor durable intake ->
StorageManager monthly framework preservation, with `session_id=None` in the
envelope and original Session/Experiment/artifact scope in the payload. Physical
outcome, local durability, publication, intake and archival confirmation remain
distinct. Later deletion evidence does not reopen finalized Session intake or
closed Session archives. See [the interface map](code_map.md#q034-slice-2-storage-backend-closed-software-scope).

## Validation and correction history

The independent audit of `1ee6d948bb18f5144bf53ca41c6937a955f83429` returned FAIL
with two P2 findings and one P3. Corrections at
`e0b71a51f7a43180b7cfdc08c80973259d047b38` addressed them. Its independent
re-audit confirmed those corrections within the exercised scope but found a
remaining cross-platform P2, corrected at the final audited commit above:

| Finding | Correction confirmed by the final independent audit |
| --- | --- |
| P2: Incomplete persisted deletion outcomes could produce false success | Complete admitted-target/per-file proof is checked at owner, Controller, intake and archive boundaries; omitted outcomes cannot confirm deletion or preservation. |
| P2: Global multi-Experiment selection was incorrectly required on every node | Controller retains global selection and sends each node its exact authoritative local manifests, including disjoint and shared Experiment ownership. |
| P3: Replacement files were misclassified during pending-operation reconciliation | Recorded original file identity distinguishes a replacement; uncertainty remains and neither duplicate execution nor linked retry deletes it. |
| P2: Controller-local path conventions misidentified remote Experiments | Selection uses manifest `experiment_id`; missing, malformed, inconsistent or ambiguous scope fails before deletion dispatch. |

Accepted verification evidence is recorded separately, not added together as one
test count:

- Final-correction developer verification: **11 passing regression methods**
  (two new methods and nine selected existing regressions).
- User-run independent IPython validation: **23 PASS, 0 FAIL** across two runs
  (12 earlier deletion checks and 11 cross-platform Controller-selection checks).
  The latter used independently constructed inventories and simulated transport,
  not live NATS, actual Linux execution or archival confirmation.
- Separate independent Codex adversarial audit: **PASS**, no confirmed P0-P3
  findings; **86 passing assertions across eight independently constructed
  workflows**, using actual nats-py, an isolated JetStream broker and disk-backed
  AcquisitionNode, Ingestor and StorageManager owners. Developer test outcomes
  were not counted as independent audit evidence.

| Independent audit workflow | Passing assertions |
| --- | ---: |
| Windows/POSIX path emulation; single, multiple and whole-Session selection | 24 |
| Malformed, contradictory, ambiguous and unavailable inventory | 14 |
| Incomplete retained deletion record and downstream rejection | 7 |
| Disjoint-node deletion, duplicates and conflicting operations | 12 |
| Interrupted unlink, replacement file and owner reconstruction | 9 |
| Insufficient owner proof, linked retry, preservation failure, stale replies and ownership | 11 |
| Collection, conditional deletion and permanent-archive protection | 6 |
| Shared Experiment across nodes and duplicate handling | 3 |
| Total assertions (not separate deployment scenarios) | 86 |

The audit reproduced missing-outcome rejection without a second unlink or false
archival confirmation; checked durable per-node outcomes and reconstructed archive
readback; retained replacements and current reservations after interrupted deletion;
and verified that collected HDF5 bytes and closed Session products remained
unchanged. Two audit-harness assumptions were corrected (the collection-proof
field name and expected duplicate intake-audit appends); neither was a production
finding. All four implementation findings are resolved within this exercised scope.

## Validated boundaries and limitations

Cross-platform behavior was emulated, not validated on an actual Linux Controller
communicating with Windows nodes. No hardware or cross-machine deployment
validation is claimed. Collection used simulated SSH transport with real files and
owners and a constructed historical Stage A baseline. That fixture does not
independently validate the preceding acquisition/closeout lifecycle.

Interruption checks reconstructed owners/connections and injected failures;
they do not establish actual process-crash, OS-crash or power-loss recovery.
There is no exhaustive concurrency or unrelated lifecycle regression claim.
Previously skipped direct-symlink coverage and historically blocked integration
checks are not converted to passes by this closure. Records lacking sufficient
admitted-target proof remain unconfirmed; no automatic repair, migration or
destructive reconciliation is claimed.

Storage GUI integration, detailed deletion-warning presentation, and the default
30-day successful-collection display filter/older-history search remain deferred;
backend history is not discarded. Q034 remains OPEN. Existing decisions and
historical audit/implementation reports are preserved. No implementation tests,
manual validation, deployment experiments or audit were rerun for this
documentation-only closure.

---

# Q024 Package 2 - Service-Owned Disposition and Monthly Recovery

**Status:** CLOSED within audited software scope at
`509eab34248227eb565f9346c4c8cf12d9140ca1`. The final independent re-audit passed
with no confirmed P0-P3 findings. This closure records the explicit user-authorized
validation exception below; it does not close broader Q024.

## Implemented scope

Under Decisions 339-342, 350, 353-354 and 438, the existing service-owned
administrator command interface supports:

- Terminal disposal of an exactly identified, proven-corrupt inactive temporary
  Session journal, with explicit permanent-loss acknowledgment and durable
  authorization/pre-action audit. Valid recoverable evidence, interrupted tails,
  finality-bearing journals, changed identities and unavailable auditing cannot
  authorize disposal. Actual outcomes and unresolved preservation remain explicit;
  intentional loss is not successful preservation. Restart guards retain disposed
  or uncertain Session identity without automatically repeating disposal.
- Redundant working-copy cleanup through a compact exact archive commitment,
  while retaining authoritative journal evidence, deduplication, pending producer
  publication and recovery obligations. This is not general service-history or
  all-service memory retirement under deferred Decision 435.
- Explicit interrupted monthly-write recovery from typed intent and completion
  records durably accepted by Ingestor outside the compilation they describe.
  StorageManager reconstructs exact target/products and prior/intended boundaries,
  verifies durability/readback, supports owner reconstruction and UTC rollover,
  and preserves completed historical partitions and W071 complete-but-unconfirmed
  reconciliation. Missing, conflicting or insufficient proof refuses recovery.

The initial independent audit of `f802b64307fbabe3b0ac86e3558cb4de9788d009`
found a P2: recovery could follow Windows junctions or hard-linked products and
modify unrelated targets while reporting confirmation. The correction consolidates
directory-ancestry/reparse-point and regular/singly-linked file checks into the
existing StorageManager monthly-product boundary, shared by history/readback,
ordinary writes, recovery and completion. All products are checked before recovery
mutation. The final independent re-audit confirmed the original P2 resolved.

## Evidence and validation exception

- Earlier independent ICC validation: **64 local assertions passed**. Live NATS
  and pending publication through a configured boundary were not exercised there.
- **Additional ICC validation after the alias correction: SKIPPED, not PASSED, by
  explicit user authorization.** The re-audit is separate evidence, not a replacement
  ICC PASS. This exception is part of the accepted closure record.
- Final independent Codex re-audit: **PASS**, no confirmed P0-P3 findings;
  **51 assertions passed** (30 alias/unchanged-target/unresolved-intent checks,
  17 valid-recovery/readback/completion/W071 checks, and 4 isolated actual
  NATS/JetStream refusal/explicit-recovery checks), plus **four selected W071
  regression methods passed**. Assertions and regression methods are not one
  additive scenario count. Implementation-test outcomes were not audit evidence.

The audit reproduced both original alias cases, including fresh owners and all
three products; refusal preserved unrelated bytes, prior partitions and unresolved
intent without completion. Valid recovery and later explicit recovery after
restoring target safety succeeded. Expected pre-repair archive-preservation
warnings retained journaled obligations rather than authorizing false preservation.

## Limits and Q024 boundary

Filesystem time-of-check/time-of-use (TOCTOU) exposure remains: external processes
can replace paths between inspection and use; existing service locks do not provide
atomic filesystem exclusion. Windows junctions and hard links were exercised, but direct file and
directory symlink probes were unavailable (Windows error 1314). Actual Linux
deployment, hardware, physical crash/power-loss recovery and exhaustive concurrency
remain unvalidated. Owner reconstruction/failure injection and isolated local NATS
do not establish those deployment guarantees.

Package 1 remains CLOSED. **Q024 remains OPEN** because accepted Decision 435
maintenance-command/result/attempt memory retirement and broader Decision 353
temporary-memory retirement beyond guarded redundant copies remain deferred and
unimplemented. Completion of Packages 1 and 2 does not establish those contracts
or authorize their implementation. Decision 391 operational reconnection remains
deferred; Decision 437 does not require historical deletion-safety certification
and does not authorize automatic historical deletion. No general repair,
restoration, new recovery authority or unrelated milestone closure is implied.
No implementation tests, deployment validation or audit were rerun for this
documentation-only closure.

# Q024 Package 1 - Controller Replacement Authority

**Status:** CLOSED within Decision 436's bounded software scope at
`994119f6ece36172c28456c51b4b6cd7565c9d8e`.

Implemented capabilities: explicitly authorized manual claim recovery after
independently verified prior-Controller termination, exact owner/revision-conditional
clearing, service-instance-bound Controller registration and acknowledgments,
superseded-command rejection, and authority reconfirmation after service restart.
Existing admitted work, independent administrator maintenance, service-owned
preservation and Controller retirement/release boundaries remain intact. No TTL,
automatic takeover, election or separate persistent registration registry is added.

Distinct completion evidence:

- Codex focused implementation tests passed.
- Independent ICC live-JetStream validation passed, including failed Stop-result
  publication followed by broker redelivery, identical authoritative success replay,
  exactly-once cleanup, retained-result integrity and launcher completion.
- Independent Codex focused re-audit PASS, with no confirmed P0-P3 findings.

Validation used local/single-process participants and simulated prior-Controller
termination; the re-audit additionally used controlled transport faults with
production callbacks and disk-backed preservation. Independent multi-process/host
behavior, actual host termination verification and physical deployment are not
certified. These are validation limits, not confirmed implementation defects.
Shared authoritative persistent JetStream storage, verified durability and adequate
KV history remain deployment prerequisites; insufficient reconciliation proof fails
closed. Operators must independently verify termination before manual clearing.

At Package 1 closure, Q024 remained OPEN pending Package 2; its subsequent closure
is recorded above. Q024 remains OPEN for deferred retirement work, including
Decision 435. No tests or audit were rerun during Package 1 documentation closure.

# Q024 Slice 1 - Controller Exclusivity Claim and Operational Admission

**Status:** CLOSED within the bounded implemented software scope of Decision 436,
at audited commit `acdf7a02613fea63df730da52ddf8aa12b1cf3a3`.
ICC implementation review, independent manual IPython validation and separate
independent Codex post-correction audit are complete; the owner authorized this
documentation-only closure. Broader Q024 remains OPEN.

## Implemented workflow and architectural basis

Decision 436 permits Controller on any suitable host but requires one atomic,
persistent, non-expiring JetStream KV claim for installation-wide operational
authority. This slice implements explicit acquisition from already-provisioned,
verified authority storage; shared Controller admission, including direct
construction and archive mutations; and exact owner/revision-conditional release
after confirmed irreversible Normal Stop or authorized Kill retirement.

Occupied, missing, inaccessible or unverifiable authority storage denies startup.
Construction alone grants no authority. Crashes, blocked shutdown and uncertain
retirement retain the claim. There is no TTL, election, automatic failover,
time-based takeover or runtime recreation of missing authority storage.

Existing maintenance instances, admission/retirement guards, NATS boundary,
dependent-confirmation delivery and launcher completion remain authoritative.
Decisions 386 and 389-391 preserve operational retirement versus OS-process exit,
prepared dependency release, final result handling and bounded Session recovery.
Decision 423 transport reconnection does not transfer authority. Decision 437's
operator-managed historical-file policy is separate; no historical-file deletion
or Decision 435 in-memory retirement is implemented or closed here.

## Evidence and correction history

The following are distinct prior evidence sources, not an additive test total:

- **Developer implementation checks:** the original implementation report recorded
  40 distinct focused tests passed. These did not establish independent validation
  or eliminate the subsequently discovered defects.
- **Initial independent ICC manual IPython validation:** 11 reported checks passed
  against persistent JetStream, covering contention, broker restart, occupied
  replacement refusal, premature release rejection, Stop/Kill retirement, a
  pre-deletion failure and retry, and replacement-claim protection.
- **Initial separate Codex audit:** FAIL against
  `4113eb96538931c47ca33ef2ddf6492338c1cb8d`, with P1 post-retirement coordinated
  command issuance and P2 non-convergent completion after committed deletion with
  lost acknowledgment. The earlier passes did not cover these failures.
- **Developer corrections/regressions:** the exact P1 interleaving and P2 retries
  before/after replacement were reproduced before correction. Post-correction
  verification reported 29 distinct focused tests passed, including in-flight
  quiescence, self-retirement, cancellation, insufficient proof, stale-revision
  races and existing publication/ACK obligations. No full-suite run was claimed.
- **Renewed independent ICC live-JetStream validation:** both corrected workflows
  passed. P1 confirmed quiescence before Kill retirement/release, no further A
  commands after B acquired, and B's subsequent successful retirement. P2 confirmed
  uncertainty reporting and inactive retired ownership, successful reconciliation
  before/after replacement, and protection of the replacement claim. No numerical
  check total was supplied for this renewed validation.
- **Final separate independent Codex audit:** PASS, no confirmed P0-P3 findings,
  at the audited commit above. Standalone probes used production classes and
  disposable disk-backed JetStream without developer or ICC fixtures. They checked
  cancellation after committed deletion followed by replacement and broker restart
  at history depths one/two, rejection of a matching-owner DEL lacking conditional
  revision evidence, cancellation of Kill during coordinator quiescence, and an
  explicit Stop retry followed by complete coordinated self-retirement. The
  self-retirement probe used controlled command routing; claim persistence and
  proof reconciliation used actual JetStream.

## Corrected safety and completion boundaries

P1: Controller owns its coordinated-shutdown task. Unrelated authorized forced
retirement cancels and joins that task before retirement commits. Dispatch checks
authority/admission after suspension. Framework, requester and participant-attempt
correlation distinguish its own final retirement, avoiding self-retirement
deadlock. Previously issued remote work retains its existing service-owned and
delayed-command contracts; no global freeze or new lifecycle is introduced.

P2: Conditional KV DEL retains the operational-instance bytes and expected acquired
revision in the existing KV record. Bounded reconciliation requires the exact
subject, operation, owner and conditional revision; missing live state alone is
not proof. Confirmed prior deletion can complete without deleting a replacement.
Unavailable, mismatched or overwritten proof fails closed. Launcher feedback
distinguishes authority-release uncertainty from final result-delivery obligations.

## Deployment prerequisites, limitations and remaining work

Every Controller host must share the installation's authoritative JetStream
account, bucket and key. Account verification/access permissions, persistent file
storage, no expiry/eviction of the live claim, and actual broker durability settings
must be verified for deployment; the software does not certify them from metadata.
See the [Controller claim runbook](installation_and_deployment.md#controller-claim-implementation-q024-slice-1).

KV history depth is not a startup minimum enforced by this slice. Depth at least
two retains deletion through one replacement acquisition; depth one can overwrite
that proof immediately, and further writes can exhaust larger bounded histories.
The final audit confirmed safe refusal at depth one and successful reconciliation
at depth two across broker restart, with replacement unchanged in both cases.
This is an accepted fail-closed evidence/availability limitation, not expiry or
transfer of the live claim. Buckets are not automatically resized and no parallel
evidence store is introduced.

Closure does not establish multi-host or fully deployed installation-wide
exclusivity, hardware, physical power-loss, clustered-broker/HA, exhaustive
scheduling, or full historical demo/test compatibility. Existing bare-Controller
callers require explicit authority setup. Manual stale-claim recovery, service-side
instance registration/supersession and restart reconfirmation, GUI integration,
broader Session reconnection/recovery and remaining Q024 obligations stay deferred
or pending separate authorized slices. Decision 435 retirement remains deferred;
Q024, Q022, M015 and Phase 16 are not closed by this workflow.

No production code, tests or configuration changed and no tests, IPython validation
or audit were rerun during this documentation-only closure.

---

# GUI Integration Unit 1 - Software Scope Closure

**Status:** CLOSED within the accepted Unit 1 software scope by ICC-authorized
documentation closure. Final independent full audit: PASS, no confirmed P0-P3
findings, at `83ee000f885744e0486b5873acde5625a0d5b0d6`.
Decisions 413, 422-426 and 431 retain their existing authority and scope.

## Implemented and verified boundary

The separately packaged GUI backend connects the original shared presenters to
the authorized external Controller NATS interface. Controller owns browser grants,
View Only/Take Over, lifecycle admission and authoritative Session/configuration
readback. Backend-assigned browser identity, superseded-control fencing and
Session/request correlation preserve that boundary. Admitted operations continue
during disconnect/takeover; pending, uncertain and terminal outcomes remain
distinct, with non-executing lookup and no automatic lifecycle replay.

Original controls support inventory retrieval, explicit Session/Experiment
configuration, launch/start, Experiment Stop/expiry readback, Normal Session Stop,
release and reuse. Monitoring selects the active or latest canonically started
Experiment, including completed work after reconnect or fresh observation;
read-only executed values remain separate from preparation. Exact output identity,
string fidelity, numeric refusal and escaped rendering preserve accepted values.
Inventory confirmation is not readiness. Connected Services displays unknown or
unavailable information; the disconnected demonstration remains separate.

## Evidence and correction history

- **Developer verification:** latest string-fidelity report recorded 66 passing
  tests, including production-browser checks. Earlier implementation counts in
  the code map and GUI README remain historical developer evidence, not independent
  validation or audit results.
- **Prior independent manual GUI checks:** reported through ICC before the
  Services/inventory and presentation-preservation corrections. No new manual
  validation count or hardware pass is inferred from those reports.
- **Final independent full audit:** 215 numerical/string-codec/identity checks
  (including 176 numeric cases); 13 production-browser scenarios; 351 real-NATS
  checks across 17 workflow boundaries, including polling/correlation assertions;
  12 additional browser scenarios; and four selected existing regression methods,
  all PASS. Security probes included nine inert bound-injection payloads. Browser
  checks covered both themes at 1440x1000 and 800x900, with 127 comparison screenshots
  and representative visual inspection. Controlled browser transport checks are
  distinct from real-NATS workflows; existing regression methods supplement, not
  replace, independently constructed probes.

Earlier audit FAIL results are not retroactive passes. Corrections addressed
device-attribute injection, Session-summary fallback precedence, broader rendering
safety, configuration/key integrity, numeric fidelity, scientific-output identity
and deselection, completed-Experiment reconnect selection, and multiline/control-
character string representation. The final full audit independently exercised
these boundaries and confirmed no remaining P0-P3 findings within Unit 1 scope.

## Limitations and remaining work

Audit workflows used simulated devices, disposable disk-backed owners and an
isolated local broker. Controller/backend reconstruction is not physical process-
crash or power-loss validation. No Jetson/hardware, cross-machine deployment,
physical failure recovery, exhaustive concurrency or exhaustive security proof is
claimed. Controlled transport scenarios do not prove live connectivity.

Scientific visualization, Analysis/Validation integration, Storage GUI integration,
live Services readiness/administration/freshness, notifications and other later-
unit functionality remain unavailable/deferred. Q029/Q030 and related broader
questions remain OPEN; no G5 or broader GUI/deployment milestone is closed.
This documentation closure reran no implementation tests, manual validation or audit.

---

# Decision 445 - NATS Authentication Compatibility

**Status:** CLOSED within the bounded authentication implementation and validated
scope under [Decision 445](architecture_decisions.md#decision-445-explicit-nats-username-and-password-preserve-authentication-compatibility).

Optional explicit credentials are validated before connection and forwarded
unchanged through SDK `user`/`password` arguments. Omitting both retains legacy
URL-only authentication. Incomplete, empty, null, wrong-type and conflicting
URL/explicit settings are rejected, including conflicts in secondary URLs.
Shared validation covers installer verification, configuration loading, independent
and paired service startup, maintenance/Controller-claim CLI, GUI backend and the
runtime connection boundary. Existing authority and lifecycle contracts remain.

## Completed verification evidence

- Independent Ubuntu manual validation, reported through ICC: successful explicit
  authentication against the live broker, incorrect-credential rejection, exact
  special-character/Unicode credential preservation, confidentiality in captured
  failure logs and exceptions, and exact maintenance CLI/runtime forwarding.
- Independent Codex audit: PASS, no confirmed P0-P3 defects or architectural
  violations. Target HEAD was `8ed4b3cc06a7fbb9af0ba08aab56386df9d065a7`.
  The audit executed 136 selected automated tests with no skips (133 framework/
  installer tests and three GUI backend tests), plus 82 independently constructed
  checks (64 rejection/loading/confidentiality and 18 wire/installer-child checks).
  Automated authentication/reconnection used a disposable real NATS broker;
  wire probes used a simulated endpoint and are not proof of broker authentication.

These are separately attributed manual and independent-audit results, not a
relabeling of earlier developer verification. No validation or audit was repeated
during documentation closure.

## Audit qualification and remaining limits

Six preexisting modifications were present during the audit: four documentation
files (`architecture_decisions.md`, `code_map.md`, `installation_and_deployment.md`,
`open_questions.md`), `scripts/install_framework.py` and
`tests/test_install_framework.py`. The audited installer included the Decision 446
overlay; this was not a clean committed-tree-only certification.

The independent audit ran on Windows with Python 3.12.13, nats-py 2.15.0 and
isolated NATS 2.14.3; it did not contact the live deployment. The complete supported
SDK range, TLS/WebSocket authentication and complete end-to-end deployment of
every service role were not established. Ubuntu authentication evidence does not
certify all installation/deployment functionality. At Decision 445 closure,
Decision 446 remained pending independent validation/audit; its subsequent
[bounded closure](#decision-446---guided-installer-software-scope) is recorded below.
Q022 remains OPEN. No broker policy, Controller authority or Session lifecycle
change is implied by this closure.

---

# Decision 446 - Guided Installer Software Scope

**Status:** CLOSED within validated and independently audited software scope under
[Decision 446](architecture_decisions.md#decision-446-guided-installation-discovers-configuration-before-requesting-operator-choices).
The existing installer follows Discover -> Present findings -> Confirm or choose
-> Validate -> Configure using local or explicitly selected configuration, with no
network scanning or broker provisioning. It preserves per-service credentials,
Controller authority and existing files/data; presents the paired Ingestor/
StorageManager job; validates through existing loaders; and prints existing launch
commands without starting services. Installation does not establish readiness.

## Completed evidence and correction history

- Independent Ubuntu x86_64 validation on `nvlsetuppc` at
  `e6d59bf5d8a28268f0a5c97ba27e31552cdaee4c`: the existing-laboratory workflow
  completed, exercising configuration discovery, paired selection, NATS candidate
  discovery/confirmation, Controller authority reuse, configuration/scientific-data
  preservation, explicit retirement/installation confirmations, package installation,
  validation and launch-command generation, without automatic service startup.
- The first independent audit returned FAIL: a valid paired-service preservation
  window of zero was reused for a new Controller without an opportunity to replace
  it, then rejected by the authoritative loader. Its 75 passing focused tests and
  33 passing independent checks did not invalidate that P2 finding.
- The bounded correction checks timing applicability per new role, explains
  incompatible zero values and requests replacements only for those new roles.
  Existing values and authoritative/runtime timing rules remain unchanged.
  Developer verification: 73 focused tests passed, zero failures or skips.
- Separate independent Windows re-audit: PASS, no remaining confirmed P0-P3
  findings; 73 focused automated tests passed with zero failures or skips, plus
  109 independently constructed checks across 13 workflows. Checks exercised
  Controller, SynchronizationManager and AcquisitionNode additions, positive reuse,
  invalid replacements, cancellation, imported-zero mixed-role setup, preservation
  and confidentiality. No unintended regression was identified in discovery,
  authentication, Controller authority, paired deployment or offline behavior.

The re-audit target was `e6d59bf5d8a28268f0a5c97ba27e31552cdaee4c` plus four
uncommitted modifications: `scripts/install_framework.py`,
`tests/test_install_framework.py`, `docs/code_map.md` and
`docs/installation_and_deployment.md`. This was not a committed-tree-only audit.
Developer, Ubuntu manual and independent-audit evidence are separate and their
overlapping counts are not additive. No validation or audit was repeated here.

## Explicit validation exception and operational limits

Live Ubuntu validation of the corrected P2 scenario was explicitly DEFERRED
because another deployment computer was unavailable; it was not passed. The
Windows software checks used disposable configurations and simulated Git, package
installation and connectivity operations, with production installer entry points
and authoritative loaders. They do not establish a fresh Ubuntu deployment of the
corrected scenario, hardware operation, physical crash recovery or exhaustive
concurrency behavior. Earlier Ubuntu evidence retains only its exercised scope.

The Ubuntu installer reported NATS connectivity PENDING / NOT VERIFIED. Subsequent
TCP reachability did not establish authenticated connectivity during that run.
Its warning's cause remains unknown, not a confirmed authentication defect;
Decision 440's nonblocking behavior remains applicable. Decision 445 retains its
separate CLOSED authentication scope. Q022 remains OPEN for the remaining
deployment/verification and unresolved-history/interface work tracked there.

---

# GUI disconnected Windows revalidation — partial reported evidence

ICC reports independent Windows GUI revalidation PASS for centralized Activity
History, initial connection failures, successful catalog operations, local
validation failures, absence of repeated polling noise, presentation corrections,
automatic catalog loading and mutation visibility, and removal of manual catalog
reload. The exact validation commit was not captured and remains unidentified.

Earlier successful installation, catalog persistence and project-specific animal
filtering evidence retains its original scope. Connected workflows remain
independently untested. This records supplied evidence, not a new validation run,
independent audit or decision closure. The separately reported historical-identity
rendering regression remains unresolved and is not covered by this PASS.

---

# Decisions 456-457 Software Scope

**Status:** CLOSED within the bounded implemented software scope, November 28,
2026, after ICC accepted independent validation and Codex audit PASS at
`6d304ba7ab3efa8f5df9d23d5e6aad623dc92318`. This is not deployment qualification
or closure of Q002, Q022, Q024 or any broader milestone. G2 and Phase 16 retain
their previously closed scopes.

## Implemented boundary

- All three framework streams use native file-backed InterestPolicy, with durable
  responsibility-scoped service consumers, non-durable GUI consumers and consumer
  retirement only at resolved lifecycle boundaries. Recipient-addressed results
  share the intended service's existing reception mechanism.
- Current authoritative owner outcomes replace unnecessary historical broker-result,
  evidence and acknowledgment reconstruction. Genuinely transient observations use
  Core NATS; state-changing work and outstanding delivery remain reliable.
- Producers apply Decision 457's exact 14 persistent/six nonpersistent assignments.
  Permanent scientific evidence remains preserved; nonpersistent information remains
  available while needed for outstanding obligations. Permanent Ingestor intake
  auditing and its redundant historical archive product are removed, not replaced
  by another permanent audit subsystem.
- Qualified existing checkpoint boundaries compact completed recovery-journal
  content. Checkpoint publication precedes journal replacement; current authority,
  unresolved obligations, necessary authorization/duplicate protection and exact
  owner-backed confirmation remain. Ordinary qualified recovery avoids completed
  historical-prefix reconstruction; explicit archive integrity checks remain.
- Decision 457 Section 7 uses lifetime-scoped protection for side-effect-free
  pre-admission collection rejections. Previous-instance attempts remain fenced;
  fresh explicitly authorized attempts can evaluate current eligibility. Actual
  admitted collection outcomes remain durable, including failed or uncertain work.
- Existing stream admission rejects expiry or limits that can evict required
  unacknowledged messages. Safe finite discard-new backpressure remains supported,
  including explicit per-subject discard-new protection. Capacity exhaustion can
  refuse publication without falsely confirming it or losing accepted messages.
  Fresh stream defaults, scientific ownership, Controller authority, timing,
  Normal Stop/Kill distinctions, preservation and recovery guarantees are retained.

## Evidence and correction history

Counts below describe separate, potentially overlapping stages, not an aggregate.

| Stage | Recorded evidence |
| --- | --- |
| Developer verification | Focused implementation verification reported; the bounded retention correction passed 4/4 selected developer test methods. |
| ICC independent checks at `ac38cd05a62da4093318c3e241d44e6d20c309e2` | Checks 01-31: 31/31 PASS, including owner-backed collection recovery without historical broker-result retrieval. |
| ICC integrated lifecycle validation | Two Normal Stop, durable scientific preservation, Release, Session-consumer retirement and sequential-reuse lifecycles PASS without service replacement. |
| ICC producer classification | 18/20 source-expression checks and 9/20 actual runtime checks PASS, including runtime checks of both dynamically constructed types. Combined source or runtime coverage: 20/20, with no observed mismatches; not exhaustive runtime emission coverage. |
| ICC corrected Kill-only validation | 5/5 PASS: baseline, genuine authority/current registration, native InterestPolicy, partial preservation with an unavailable registered node and unresolved cleanup, and resource cleanup. |
| Original independent Codex audit at `ac38cd05a62da4093318c3e241d44e6d20c309e2` | FAIL: objectives B-G PASS, objective A failed with one P2. An existing `max_msgs=1` discard-old stream was accepted and evicted an offline recipient's unacknowledged result despite successful publications. |
| Bounded correction | Shared stream compatibility validation now rejects expiry/global/per-subject eviction settings without changing existing streams; safe backpressure remains accepted. |
| ICC independent correction validation | 42/42 substantive checks PASS: 11 compatibility cases on each of the three streams, plus nine capacity-exhaustion cases. Capacity checks used production `_publish_durable()` and native durable consumers. |
| Targeted independent Codex re-audit at `6d304ba7ab3efa8f5df9d23d5e6aad623dc92318` | 27/27 scenarios PASS, including public command-result routing under count, byte and per-subject capacity exhaustion, exact recovery and native ACK retirement. Original P2 resolved; no new confirmed P0-P3 findings. Objectives B-G retained their original PASS; overall audit PASS. |

The first integrated Kill run passed its substantive assertions, then failed during
external-harness teardown by unsubscribing through the deliberately closed node
connection. Corrected teardown ordering passed developer verification and then ICC's
separate 5/5 check. This was a validation-harness defect, not a production Kill failure.
The first ICC retention-validation run passed 11 assertions before its disposable
cleanup attempted to disable creation-only native TTL. ICC corrected that harness
and completed the remaining 31 checks. This was also a harness defect; the 42
substantive checks do not include a claim that the original cleanup passed.

## Operational limitations

- An outstanding unacknowledged command can block subsequent delivery until native
  redelivery, approximately 30 seconds with the validated default consumer settings.
  The initially unconfirmed collection check recovered its exact durable outcome
  after that interval without repeating transfer; a shorter request window can
  truthfully return unconfirmed. This delay is not an accepted-contract defect.
- Existing incompatible streams need an explicit installation transition. No
  automatic conversion, purge, migration or historical-data deletion is implemented
  or authorized by this closure. Safe capacity limits retain native backpressure.
- Validation used Windows, Python 3.12.13, `nats-py` 2.15.0 and NATS Server 2.14.3.
  Compatibility with the older deployed NATS Server remains unverified. Integrated
  lifecycle services shared one Python event loop.
- Hardware execution, actual distributed deployment, process-separated crash
  recovery, physical power-loss and exhaustive concurrency behavior are unestablished.
  Producer runtime emission was not exercised exhaustively across every branch.
- The historical slowdown is not established as resolved in the actual installation;
  that requires deployment verification. Broader open-question obligations remain.

---

# Decision 395 - Publication-Independent Acquisition Software Closure

**Status:** CLOSED within the bounded software scope at
`c182587cebee3e62d93659db7dd0ed8fc9c3cfa1`. ICC accepted the independent audit and
authorized documentation closure. Existing G2/G3 and Phase 16 closures are unchanged;
this does not close broader deployment, synchronization, recovery or hardware work.

## Implementation and developer evidence

AcquisitionNode scientific collection, timestamping, local storage and captured
deadline finalization progress independently of evidence publication. Existing
serialized publication retains exact identities/content across uncertainty;
receiving-owner acceptance, preservation and delivery retirement remain distinct.
The earlier 35 distinct passing developer checks are retained in
[the code map](code_map.md), not counted as
independent validation.

ICC validation exposed a timing-dependent Normal Stop race: publication of retained
Controller action-decision evidence created a native ACK obligation in the broad
Session health consumer. The redundant second health-processing check could observe
that obligation; explicit continuation could republish the same evidence and
recreate the race. The bounded correction removed only that second check. Initial
health-processing confirmation, atomic admission cutoff, fatal accounting, exact
publication coverage, producer confirmations, stable marker, preservation and
retirement guards remain intact. Deterministic developer regressions reproduced
the original error and passed after correction; a real-JetStream release check
retained the consumer until its outstanding ACK resolved.

The correction's selected developer verification ran 22 tests: 12 passed and ten
existing tests failed (17 assertions/subtests), also failing with the original
Controller implementation and the same fixtures. They remain missing regression
coverage, not passing results or confirmed regressions introduced by this correction.
Details and reproduction commands remain in the
[correction record](code_map.md#bounded-normal-stop-race-correction-2026-11-28).

## ICC independent validation

All ten substantive requirements passed. The six earlier successful checks below
were retained because the bounded Controller correction did not change acquisition
or publication execution; the other four were executed at the final audited
revision. They are separate evidence sources, not ten fresh executions at that revision.

| Requirement | Result | Evidence timing |
| --- | --- | --- |
| V395-01 Autonomous acquisition | PASS | Earlier successful execution retained |
| V395-02 Continued acquisition during blocked publication | PASS | Earlier successful execution retained |
| V395-03 Scientific data and timestamp integrity | PASS | Earlier successful execution retained |
| V395-04 Local Experiment expiry | PASS | Earlier successful execution retained |
| V395-05 Publication restoration and exact receiving-owner acceptance | PASS | Earlier successful execution retained |
| V395-06 Uncertain ACK retry: identical evidence attempts, one compiled persistent owner record | PASS | Final audited revision |
| V395-07 Preservation before delivery-responsibility retirement | PASS | Final audited revision |
| V395-08 Local scientific finalization independent of publication | PASS | Earlier successful execution retained |
| V395-09 Genuine outstanding health processing blocks Stop; corrected explicit continuation succeeds with outstanding non-health ACK and preserved science | PASS | Final audited revision |
| V395-10 Subsequent Session recording, preservation and release without service restarts | PASS | Final audited revision |

Authority, current registration, native InterestPolicy and fixture cleanup also
passed. The software environment used an isolated real NATS broker, five framework
services, simulated camera acquisition and actual HDF5 scientific recording.
Developer/diagnostic version details are recorded separately in the code map.
No physical camera or distributed Ubuntu-Jetson verification is implied.

Three validation-harness defects were corrected for successful independent
executions: assuming frame indices reset between Experiments, failing to reopen a
released simulated camera, and incorrectly counting compiled RuntimeEvidenceMessage
objects. These are distinct from the production Normal Stop race.

## Separate independent audit

| Audit area | Result |
| --- | --- |
| A. Acquisition independence | PASS |
| B. Local expiry and finalization | PASS |
| C. Retry and preservation | PASS |
| D. Corrected Normal Stop | PASS |
| E. Release and Session isolation | PASS |
| F. Implementation complexity | PASS |

Overall PASS, with no confirmed P0-P3 findings and no architectural clarification
required. The audit independently inspected source, supported by ICC integration
evidence. No additional runtime checks were required or executed during the audit.
The ten failing developer tests were considered missing coverage; the inspected
enforcement and independent integration evidence resolved the material questions
within this bounded scope.

## Remaining limitations

Outstanding distributed operational verification is retained. This record does not
verify physical camera timing or sustained hardware acquisition performance,
distributed Ubuntu-Jetson communication interruption/recovery, process-crash or
power-loss recovery of unpublished in-memory evidence, or indefinite disconnected
operation. Existing finite-Experiment RAM retention and accepted resource-exhaustion
behavior remain; no restart-durable outbox or broader recovery guarantee is added.
Decision 394's later estimation clarification, Decisions 458-459 and broader open
questions/milestones retain their separate statuses.

---

# Decision 458 Software Scope

**Status:** CLOSED within the bounded implemented software scope on November 28,
2026, after ICC accepted independent validation and the independent Codex re-audit
PASS at `b8c4e1e1d608a0d43741654bf0334ece0b572898`. Accepted architecture is
unchanged. This does not complete deployment qualification, expand earlier Q013/G4
closures, close Q022 or broader milestones, or change Decision 459.

## Implemented and validated boundary

Confirmed scientific acquisition/recording failures use the actual Experiment's
participating device identities and existing mandatory/optional classification,
without requiring configured health mappings. Optional failures isolate the
affected device and preserve partial science while unaffected devices, including
those on another AcquisitionNode, continue. Mandatory and genuinely shared failures
affecting mandatory participants cause Controller-owned failure of the affected
Experiment, not failure of its Session. Nonparticipants do not independently cause
Experiment failure. Configurable policies retain their consequences for other
health conditions; missing synchronization mapping does not suppress confirmed
scientific-failure evidence.

Existing evidence identity, duplicate protection, delayed/historical evidence
handling, subsequent-Experiment isolation, independent publication, receiving-owner
acceptance, scientific preservation, Normal Stop/Release and sequential Session reuse
remain. Canonical failure does not establish cleanup or preservation. Decisions 395
and 456-457's timing, authority, accounting and native delivery protections remain.

## Verification and correction history

The counts describe separate stages and overlapping scope; they are not additive.

| Stage | Recorded evidence |
| --- | --- |
| Original developer verification at `bf6287a917311e09ae7e787277607d88684420bd` | 24/24 targeted checks PASS: 14 new workflow tests and 10 selected existing regressions. |
| Original ICC independent validation | 15/15 substantive checks PASS: thirteen numbered requirements plus configurable-policy precedence and persistent negative expiry. Authority, registration, native InterestPolicy and subsequent Experiment isolation also passed. |
| Original independent Codex audit | FAIL with one confirmed P2: a valid ordinary configurable health interpretation named `decision_458` silently excluded a healthy device from subsequent scientific acquisition. |
| Bounded correction at `b8c4e1e1d608a0d43741654bf0334ece0b572898` | Both AcquisitionNode exclusion and the equivalent Controller early canonical failure predicate now require confirmed scientific collection/recording observation types. Regression-first checks reproduced both defects. Policy names remain unrestricted; no public interfaces or architecture changed. |
| Developer correction verification | 7/7 selected methods PASS, including sustained warning/informational collisions, ordinary configured fatal ordering, partial science and genuine optional/mandatory failure with cleanup uncertainty. |
| ICC independent correction validation | 6/6 substantive checks PASS in three isolated environments. Warning collision: 77 collections/76 recorded rows. Informational collision: 30 collections/29 rows. Configured fatal finalization ordering, genuine optional isolation/partial preservation, mandatory Experiment failure and truthful cleanup uncertainty passed. Authority, current registration, native InterestPolicy and fixture cleanup passed in each environment. |
| Independent Codex targeted re-audit | 7/7 review requirements PASS. Complete correction diff, classification sites/callers and narrow fixture change reviewed using existing independent runtime evidence; no additional runtime execution was required. Original P2 resolved, no new confirmed P0-P3 findings; original unaffected audit conclusions retained. Overall audit PASS at the corrected revision. |

The initial persistent negative-expiry validation incorrectly required complete
health-processing settlement while its injected scientific finalization fault was
still active. Targeted investigation confirmed publication and durable acceptance
of the negative report, dedicated expiry-receiver ACK, canonical Experiment failure
with a running Session, and unresolved scientific cleanup/fatal-health accounting.
The publication task remained alive; the reported NATS RuntimeError came from a
subscription callback, not an established transport failure.

Corrected independent validation passed with the persistent fault still active,
without production changes, longer timeouts or forced ACKs. The dedicated expiry
consumer had zero pending/ACK-pending messages; the broad health consumer retained
two pending and one ACK-pending message. This establishes neither successful
cleanup, complete health accounting, full delivery retirement nor recovery after
fault removal.

## Limitations and remaining scope

Validation used simulated devices, actual scientific storage and isolated real NATS
on Windows with `nats-py` 2.15.0. Physical hardware behavior, deployed communication
interruptions and abrupt remote crashes remain outside established verification.
Recovery following removal of persistent finalization faults remains runtime-
unverified. Three legacy health tests fail in fixture preparation on both starting
and implemented revisions; they remain missing regression coverage, not passing
evidence, and were not repaired by this slice.

Existing Q013/G4 software closure boundaries and their deployment limitations are
preserved. Q022 and other broader outstanding obligations remain open. G2 and Phase
16 retain their previous closures. No new recovery requirement, remote-crash
detector, restart-durable outbox, deployment qualification or Decision 459 completion
is established.

---

# Decision 459 Software Scope

**Status:** CLOSED within validated software scope on November 29, 2026, after
ICC accepted the independent re-audit PASS at
`6dba3af1e79857cbd2cb0bbdad1276742702e183`. Accepted architecture is unchanged.
Physical and distributed deployment verification remains outstanding; Q022, Q034
and broader deployment/storage/framework milestones are not closed by this slice.

## Implemented and validated boundary

- Optional AcquisitionNode hardware declaration specifies required/disabled status,
  stable filesystem UUID and mount point, reusing existing scientific/error paths.
  Absent or disabled requirements preserve legacy behavior.
- Standard OS mount configuration requires explicit administrator authorization
  for additions and preserves compatible existing and unrelated entries. Only
  startup may attempt an absent, authorized standard mount; the service remains
  an ordinary-user process. Wrong mounts are not replaced automatically.
- Shared verification checks the declared mount and actual backing identity of
  resolved protected destinations, using nearest existing ancestors without
  creating missing directories. Unsafe root/mount relationships are rejected
  before installer mutation, with hardware-file-relative path semantics retained.
- LocalStorageManager retains path/persistence ownership and enforces the same
  requirement at concrete stream, JSONL/HDF5, metadata, manifest and local evidence
  creation/opening boundaries. Preconstructed managers inherit the requirement
  without silent removal or conflicting replacement. Historical inventory prunes
  unverified subtrees; concrete historical sources and deletion originals, intent,
  temporary and outcome destinations are checked.
- Manual restoration can recover readiness without restarting or automatically
  remounting. Valid scientific preparation remains distinct from overall node
  readiness when only the separate failure-evidence destination is incorrect.
  Appends/flushes reuse verified open handles without per-observation inspection.

Existing Controller authority, storage ownership, lifecycle, historical identity,
deletion authorization/durability, exact duplicate outcomes and interrupted-operation
uncertainty contracts remain unchanged. No new filesystem-management subsystem,
privileged service or persistent mounting state was introduced.

## Verification and correction history

These stages overlap and their counts are not additive. Evidence below was retained
for documentation closure; no validation or audit was repeated during closure.

| Stage | Recorded evidence |
| --- | --- |
| Original implementation `622de543ad3cc8bf37cdd168307e65ba4f344d16` | Developer verification: 27 new focused methods and seven affected regression methods PASS. ICC independent validation: 14/14 PASS. |
| Initial implementation review | FAIL: two P2 findings, nested backing-filesystem bypass at configured roots and premature installer creation of protected parent directories. This review was performed by the original implementation chat and explicitly qualified as non-independent; it did not satisfy the independent audit gate. |
| First correction `aa1bf89b94de8bc99bb2f3380a315166ff61ce43` | Both defects reproduced before correction. Shared backing-identity checks and pre-mutation path validation added. Developer verification: 36 distinct selected methods PASS. ICC independent correction validation: 7/7 PASS. |
| Independent audit of first correction | FAIL: one remaining P2, a concrete scientific artifact destination beneath a verified root could lie on a foreign filesystem. A static foreign Session mount allowed preparation and one recorded scientific row; this was not concurrent mount loss. |
| Second correction `6dba3af1e79857cbd2cb0bbdad1276742702e183` | Concrete destination enforcement moved to the existing storage owner, including failure evidence, historical access and deletion. Developer verification: 14 new workflow methods PASS, included within 26 distinct selected methods PASS. |
| ICC independent second correction validation | 12/12 PASS: concrete Session/Experiment/stream/scientific/metadata/manifest destinations, real disposable HDF5 frame readback without per-frame inspection, historical inventory protection/recovery, original deletion, deletion evidence/recovery/exact duplicate outcome after replacement, preconstructed manager enforcement/recovery and legacy behavior. |
| Independent re-audit of final revision | All five audit areas PASS. Two newly executed targeted runtime checks PASS: the original foreign-Session reproduction was rejected before attachment/creation; declaration mutation, disabled/None rebinding and conflicting replacement could not bypass protection. Previous P2 resolved; no new confirmed P0-P3 findings. Overall PASS within bounded software scope. |

Validation harness corrections were not production defects. First-correction
C459-02 initially required scientific preparation to fail when only the separate
error destination was incorrect, then attempted duplicate manager attachment after
recovery. Corrected assertions retained the valid manager and distinguished
scientific preparation from node readiness. Second-correction validation limited
its no-write assertion to the foreign subtree (allowing legitimate evidence
elsewhere), imported NumPy before Linux-on-Windows simulation, supplied an
adapter to DeviceManager and corrected the selected IPython history entry.
No production changes were needed for these harness corrections.

## Limitations and remaining scope

Runtime verification used simulated OS mount responses and real disposable
scientific files. Actual Linux/Jetson filesystem inspection, mounting and
ordinary-user mount authorization remain unverified. Distributed deployment
verification is pending. Continuous mount-change detection and automatic
remounting remain outside the accepted scope.

Three methods in `tests/test_storage_backend.py` remain blocked by their unchanged
fixture's missing confirmed Controller claim:
`test_entire_session_and_duplicate_after_owner_restart_do_not_repeat_unlink`,
`test_intent_write_failure_prevents_all_destructive_work`, and
`test_interrupted_outcome_write_retains_uncertainty_after_owner_restart`.
They are missing Controller-routed regression coverage, not passing evidence.
Owner-level intent-failure, duplicate/replacement and interrupted-outcome workflows,
ICC validation and source review support this bounded closure but do not replace
that missing Controller-level runtime evidence.

Q022, Q034, M015 and broader deployment/storage/framework obligations remain open.
G2 and Phase 16 retain their previously closed scopes; Decision 453 remains deferred.

---

# December 8, 2026 - Consolidated ICC and physical deployment evidence

**Attribution and scope:** Recorded from ICC's December 8 consolidation handoff,
not newly performed independent validation or audit by the documenting Codex chat.
Physical deployment and the inspected clean checkout were
`35eb14f0d87548bbe4c9dcd8413a7f4e7a2e96e7`. Separate ICC software results below
retain their own reported scopes; no unreported audit target is inferred.
No deployment changes, service restarts or new scientific hardware tests accompanied
this record. See the [current status and audit handoffs](framework_milestones.md#december-8-2026---consolidated-status-and-next-work).

## Decisions 464 and 466 - Independent software evidence, audit outstanding

Decision 464 ICC results: Block A **17/17 PASS**, B **31/31 PASS**, original C
**13/14 PASS**, D **33/33 PASS**, E **26/26 PASS**. The original C failure exposed
the Controller's lost-activation-confirmation defect; Decision 466 corrected it
and ICC independently revalidated the affected boundary. Do not retrospectively
replace original C with an unqualified green result or add overlapping checks.

Coverage includes idle suspension, fresh preactivation synchronization, alternating
and simultaneous participants, autonomous and confirmed early demand retirement,
conservative per-node bounds, pending evidence publication independent of demand,
exact-content recovery, scientific preservation, Normal Stop and Release.
Mathematical bounds establish correctness under configured clock assumptions,
not that deployed hardware satisfies those assumptions. Physical observations
separately found no periodic cross-clock measurement traffic over **30-second and
90-second idle windows**, fresh preactivation synchronization and active assessments.
The subsequent estimator rejection is recorded below; it is not evidence that
measurement-demand retirement failed.

Decision 466 ICC validation: **232/232 corrected checks PASS**. Covered original
authorization before dispatch; actual execution despite lost activation response;
confirmed rejection and scientific failure; confirmed versus unresolved cleanup;
next-Experiment admission; partial multi-node activation/cleanup; delayed, duplicate
and invalid expiry; immutable terminal outcomes; subsequent-Experiment isolation;
readable scientific artifacts; Normal Stop, Release and Session consumer retirement.

Preserve the distinct diagnostic history: some ICC assertions inspected the wrong
evidence location or sampled demand before its conservative bound; a delayed-
publication diagnostic was interrupted and then reproduced correctly. Those are
diagnostic corrections, not production fixes. Empty prepared scientific artifacts
after confirmed activation rejection are not successful acquisition. The original
production defect remains part of the evidence history. Complete independent audit
of Decisions 464/466 is still outstanding; neither is closed by this record.

## Decision 461 - Idle stability and remaining browser observation issue

ICC independently established removal of unconditional two-second general state
polling, passive View Only idle behavior, configurable approximately 60-second
controlling-GUI readiness retrieval, browser takeover/revocation, browser-independent
completion and authoritative reconnection readback. In a six-service configuration,
approximately seven requests and seven replies per minute belonged to the authorized
controlling readiness cycle, not the former general polling.

One-hour continuous Windows ICC run: Session `ee40abf144564236a592738cd41c450e`,
running without an active Experiment, both browsers intended to be View Only,
3,600 seconds and thirteen five-minute checkpoints: **13/13 PASS**.

| Stream | Initial sequence | Final sequence | Retained messages |
| --- | ---: | ---: | ---: |
| KV_AUTHORITY | 1 | 1 | 1 |
| LAB_COMMANDS | 1022 | 1022 | 0 |
| LAB_COMMAND_RESULTS | 1023 | 1023 | 0 |
| LAB_EVIDENCE | 310 | 310 | 0 |

No new durable publications, observed recurring application requests, demand,
pending/ACK-pending/redelivered messages, consumer growth or diagnostic errors;
observer reconnect counter stayed at eight. Shared Python resident memory decreased
68.54 to 21.52 MiB, potentially due to OS working-set trimming: not proof of absence
of leaks. Application observation excluded diagnostic JetStream API and inbox
traffic, so this is not every broker message. ICC retains
`icc_idle_1h_20261208_140600.json`; this documentation task did not inspect that file.

Same Session subsequently executed `icc461_after_one_hour_idle`: start
12669.546999999962 s, completion 12699.546999999962 s, duration 30 s, conservative
bound 12699.623914652144 s. Activation, participant demand, autonomous completion
and retirement succeeded without restart. Actual frontend observation was not
performed for that Experiment. Windows resets between interactive IPython cells
and their possible event-loop-suspension explanation remain unproven causally.

Later `icc461_final_gui_check` canonically started at 31185.671999999962 s
(sequence 22) and stopped at 31215.671999999962 s (sequence 23,
`configured_duration_expired`). Active identity and demand cleared. After continuous
execution, one browser still showed Running at estimated 133.5 s; another showed
the previous completed Experiment. A further 60-second diagnostic found no active
Experiment or demand and no observer-reconnect increase beyond ten. Decision 461
remains open. The source/actual-browser investigation and the conflict between
the newly desired live View Only behavior and recorded Decision 461 are in the
[code map](code_map.md#december-8-source-investigations-not-independent-audits).

**December 9 architecture-only follow-up:** The experimenter explicitly accepted
Decision 461's live passive observation clarification, qualifying the historical
initial/explicit-only and no-general-notice-readback restrictions. The
[focused source assessment](gui_design_notes.md#decision-461-live-passive-observation-assessment-december-9-2026)
proposes bounded frontend reconciliation, not polling. No correction has been
implemented or newly validated here. All December 8 evidence, including the
one-hour idle success, stale-observer reproduction and incomplete browser-harness
teardown, retains its original scope; this clarification is not a new test result.

**Subsequent December 9 developer correction:** ICC authorized frontend observer
notice/readback, queued follow-up and outcome-display corrections. The
[developer report](gui_design_notes.md#decision-461-live-passive-observation-developer-implementation)
records actual-browser and selected regression evidence separately from independent
validation, including a preexisting obsolete-selector blocker. The correction is
not independently validated/audited or closed here. The December 8 one-hour result
is retained historical evidence, not a new run at the corrected working tree.

## Physical Ubuntu-Jetson deployment

Ubuntu hosted NATS, Controller, SynchronizationManager, Ingestor, StorageManager and
GUI; Jetson hosted AcquisitionNode with USB camera and local scientific storage.
Collected copies were on Ubuntu. No production code or synchronization settings
changed during this deployment round. Services were left available to other users.

| Stream | Initial sequence | Final sequence | Final retained messages |
| --- | ---: | ---: | ---: |
| KV_CONTROLLER_AUTHORITY | 1 | 1 | 1 |
| LAB_COMMANDS | 16 | 730 | 0 |
| LAB_COMMAND_RESULTS | 16 | 731 | 0 |
| LAB_EVIDENCE | 18 | 322 | 0 |

The three application streams advanced by **1,733 durable publications**. All
16 consumers had zero pending, ACK-pending and redelivered messages at final
inspection; no residual consumer growth and 162 retained broker bytes. This followed
multiple Sessions, successful/unsuccessful attempts, node shutdown/restart,
preservation and remote collection. It supports Decisions 456/457 in this physical
deployment, not every retention-limit configuration or server-version compatibility.
No physical one-hour idle run was performed; the one-hour run above was Windows ICC.

Session `f6e5d33f2f1e41fd8aedbf8b600413d3`, Experiment `test2`, finalized manifest
`bcf470a4cce549c38b052a3730a3fcd8`, storage ID
`e366ad7c1bda48a1beaa8f11a850c36b`: two-minute autonomous acquisition produced
2,845 persisted `uint8` frames, shape `(2845, 480, 640, 3)`, continuous frame indices,
finite strictly increasing timestamps, readable sampled images and confirmed expiry.
The problematic USB camera caused degradation: this is finalization/preservation
evidence, not a sustained acquisition performance benchmark.

One **2,623,821,688-byte HDF5 artifact** was collected Jetson-to-Ubuntu, retaining
the original. Original and collected SHA-256 both were
`e61da98f059e16748c68eeff5a9a3a93100b2d356616cf9399d929a0f7ed3655`.
The GUI initially reported an unavailable StorageManager response/unconfirmed
outcome. Transfer continued without a manual collection retry and subsequently
showed archived successful collection, one reported/verified artifact and originals
preserved. Automatic versus refresh-triggered GUI reconciliation was not established.
Initial confirmation uncertainty is not transfer failure. This supports M011's
bounded physical retrieval closure below, not complete Q034 or Storage GUI closure.

The camera also failed standalone: OpenCV opened it but returned zero successful
frames while the kernel reported USB errors/reset. After physical reconnection,
without software/configuration changes, standalone acquisition returned 3,574 frames
over 120 seconds at approximately 30 Hz, zero failed reads and no intervals over
50 ms. Three subsequent short framework recordings achieved approximately 30 Hz,
continuous indices, increasing timestamps and no synchronization-degraded frames.
No camera correction, recovery policy or acquisition redesign follows from this
temporary-device evidence.

## Decision 467 - Bounded framework software closure

**December 14, 2026: CLOSED within the independently validated and audited
framework software scope at `c376013c881952ec6b806e829211a86a546187f5`.** ICC accepted
the focused re-audit PASS with timing attribution INCONCLUSIVE. This excludes
reliable timely distributed reward delivery, external application integration and
physical laboratory qualification. Accepted architecture and timing requirements
are unchanged. See [Decision 467](architecture_decisions.md#decision-467-minimum-distributed-cabmi-execution-preserves-independent-devices-bounded-closed-loop-communication-and-native-scientific-files)
and the [implemented interfaces](code_map.md#decision-467-developer-interfaces-and-verification).

### Closed software scope

The framework implements independent microscope/CaBMI identities, explicit
external/simulated collaborator boundaries and Experiment-specific scientific
execution; Controller-issued authorization for dedicated transient Core NATS
frequency/reward communication; latest-valid-frequency and reward duplicate
protection; conservative freshness enforcement and execution-time Stop/deadline
fencing. Scientific recording can continue during interruption, with decision,
frame and occurrence correlation. Native registration/finality, resolved scientific
input/configuration provenance and existing artifact preservation/collection are
included, along with bounded GUI configuration and native-file interfaces.

Native copies remain `copied_unverified` where applicable and do not authorize
verified-original deletion. Recipient SDK observations establish known
recipient-to-broker connectivity, not source availability, peer reachability or
end-to-end delivery. They add no silence inference, heartbeat or automatic
termination. GUI browser verification used controlled WebSocket infrastructure,
not independently validated connected CaBMI GUI operation.

### Retained verification and correction history

These are reported historical results, not checks rerun for documentation closure.
Counts describe their respective stages and overlap; they must not be added into
an aggregate independent coverage count.

- **Original developer verification:** The integrated selection ran 55 tests:
  52 PASS and three baseline Ingestor-readiness setup failures, no skips. The same
  three failures were reproduced in an isolated baseline copy; they are not passing
  regression evidence. After the original closed-loop corrections, all 11 CaBMI
  integration methods passed again. The browser method passed with headless
  Edge/Playwright and controlled WebSocket replies; adapter/manager/storage checks
  passed 40/40. Two subsequent targeted methods passed, one extending an already
  counted method: 12 distinct new framework methods had passing developer evidence,
  not a new 12-method run. See the [retained developer record](code_map.md#decision-467-developer-interfaces-and-verification).
- **Original ICC validation at `81a2a31d7f4810bf18ef76a505b89bf5aac3d8d7`:**
  Distributed workflow 44/44 PASS; execution boundaries 21/21 PASS. The distributed
  campaign used disposable authenticated NATS, separate AcquisitionNodes, five
  logical devices, simulated collaborators and controlled SFTP collection. Fine
  clock-resolution information was modeled. Its approximately 15.0123 ms simulated
  reward decision-to-execution interval is not physical latency qualification or
  evidence of consistently successful timely distributed delivery. These counts
  retain their original scope, harness correction history and evidence limitations;
  they do not revalidate the corrected revision. The execution-boundary campaign
  exercised the actual configured 30-second deadline, explicit invocation of node
  expiry finalization, uncertain reward non-replay and concurrent Stop serialization.
- **Original independent audit at `81a2a31`: FAIL.** P2-1: selecting external mode
  could retain a simulated collaborator and incorrectly report Ready. P2-2:
  inherited scientific input and resolved configuration provenance were missing
  from persisted scientific records. Recipient-only interruption/restoration
  history was additionally not established. This failed audit remains historical
  evidence, not retrospectively a PASS.
- **Bounded corrections at `c376013`:** All five adapter roles select the requested
  collaborator; unavailable external implementations remain unready and supplied
  external collaborators survive supported transitions. Per-Experiment resolved
  settings are retained in native and ordinary
  `details.resolved_device_configuration`; late native identification/finality uses
  the original Experiment's snapshot. Actual SDK recipient connection observations
  enter existing scientific event streams. Accepted configuration semantics,
  original scientific bytes and preservation guarantees are unchanged.
- **Developer correction verification:** Regression-first reproduction covered
  the mode/provenance defects and missing connection history. Initial correction
  checks 3/3 PASS; the focused 16-method integration module returned 15 PASS, one
  error, no skips. Targeted distributed diagnostics established a freshness
  rejection, not timely execution; the shared connection-error confidentiality
  check passed. Expanded correction follow-up 2/2 PASS. These checks overlap; the
  three original baseline setup failures were not rerun or repaired.
- **ICC correction validation at `c376013`: 70 assertions PASS, zero FAIL.**
  Manual IPython execution used a separately authored script, developer fixture
  reuse and substantial scenario overlap, without invoking developer test methods.
  This is not 70 independently designed test scenarios. It covered all five roles,
  transitions/cleanup, actual framework reconfiguration, inherited/overridden
  inputs, successive Experiments, late native identification/finality, historical
  provenance, durable collection handoffs, unchanged scientific bytes and actual
  recipient SDK disconnect/reconnect. Disposable real NATS and simulated
  scientific/hardware collaborators were used; deliberate interruption produced
  an expected `UnexpectedEOF` diagnostic followed by reconnection.
- **Focused re-audit at `c376013`: PASS for bounded corrections; timing attribution
  INCONCLUSIVE.** Both P2 findings were resolved; recipient connection history was
  resolved within the broker-connectivity scope. No new confirmed P0-P3 defect or
  architectural conflict was found. This was a distinct read-only verification
  stage in the existing Codex chat, not a fresh-agent audit. Source/diff inspection
  and retained ICC runtime evidence support the dispositions; unsuccessful new
  probes below add no passing delivery evidence.

### Unresolved timing and re-audit execution limitations

The unsuccessful corrected developer distributed check reported approximately
74 ms source uncertainty, 46 ms delivery age and additional recipient uncertainty.
The first two components already exceeded the accepted 100 ms reward limit; the
framework correctly rejected the reward. This demonstrates conservative freshness
enforcement, not successful timely distributed reward delivery.

The correction diff does not change synchronization estimation, freshness limits
or decision routing, but smaller elapsed-time effects from additional metadata
work were not excluded. Actual-clock comparative probes stopped during setup:
original revision at unconfirmed `start_runtime`, corrected revision at unconfirmed
reservation cleanup. Neither reached decision delivery. Environmental variability
versus correction-induced performance contribution therefore remains unresolved;
there was no successful comparative latency measurement and no demonstrated
absence of a performance regression.

The first re-audit probe accidentally discovered imported developer test classes.
Its original-revision run reported 9 PASS, 2 FAIL and 2 ERROR; the corrected run was
interrupted. The restricted two-probe comparison subsequently failed during setup
as described above. These executions are verification limitations, not additional
independent coverage. Disposable source directories were removed, no NATS servers
remained, and the repository was unchanged. No freshness limits, clock assumptions
or timing requirements were changed to obtain a PASS.

### Outstanding external and physical obligations

Actual CaBMI application integration, SlideBook observations/native imaging, actual
microscope frame timing and writer finality, physical speaker/pump-TTL/lickometer
implementations and source-specific deployment ACL qualification remain open.
Reliable timely distributed decision delivery and comparative timing attribution
remain unqualified. Actual acoustic latency <=20 ms, reward-to-TTL latency <=100 ms,
physical water delivery and lick detection, concurrent physical acquisition/storage
load, approximately 30-minute real operation and complete scientifically usable
real recordings have not been established.

Q026-Q029 remain OPEN. Q030's accepted communication-loss warning and
Administrator-configurable timeout remain deferred; no numerical default is
accepted. No unrelated question, milestone, earlier bounded closure or external
integration obligation is closed by this software disposition.

## CaBMI transport feasibility, not scientific requirements

Earlier sequential four-byte request/reply benchmark: 1,000 measured exchanges per
condition after warmup. These are retained measurements, not newly executed checks.

| Condition | Mean RTT ms | Median ms | P95 ms | P99 ms | Maximum ms |
| --- | ---: | ---: | ---: | ---: | ---: |
| Ubuntu local | 0.104 | 0.097 | 0.151 | 0.267 | 0.456 |
| Ubuntu-Jetson idle | 0.955 | 0.934 | 1.151 | 1.267 | 1.365 |
| Ubuntu-Jetson acquiring | 1.061 | 1.023 | 1.389 | 1.510 | 1.969 |

December 8 standalone Core NATS Jetson-to-Ubuntu synthetic throughput: approximately
ten seconds per workload; all 1,400 publications were received.

| Metric | A | B | C |
| --- | ---: | ---: | ---: |
| Payload bytes | 4096 | 65536 | 262144 |
| Target Hz | 100 | 30 | 10 |
| Published / received | 1000 / 1000 | 300 / 300 | 100 / 100 |
| Measured Hz | 99.987365 | 30.000760 | 9.999878 |
| Nominal payload MB/s | 0.4096 | 1.96608 | 2.62144 |
| P50 arrival interval ms | 10.233738 | 33.337314 | 100.066077 |
| P95 ms | 10.521378 | 33.729975 | 100.862043 |
| P99 ms | 10.626249 | 33.878181 | 100.941056 |
| Maximum ms | 10.942601 | 34.244072 | 101.003190 |

These provisional workloads support bounded visualization/coordination feasibility,
not accepted CaBMI rates, maximum throughput, one-way latency, sequence-level or
independent payload integrity, actual algorithm performance, concurrent acquisition/
compute/storage/visualization performance, or closed-loop deadlines. Q026-Q029 and
scientific CaBMI integration are not closed by these benchmarks.

## M011 bounded physical retrieval closure

**Previously OPEN solely for real Jetson/SSH-SFTP deployment validation; now
COMPLETE within the demonstrated retrieval scope.** Existing implemented retrieval,
independent software validation and audit evidence remain in W032/W058 and Q034
Slice 2. The December 8 actual Jetson-to-Ubuntu transfer and exact full-file hash
agreement satisfy the outstanding physical success-path prerequisite. No new audit
is claimed and no new milestone/workflow identifier is introduced. This does not
certify exhaustive SSH failures, interrupted transfer, crash recovery, automatic
GUI reconciliation, arbitrary payload performance, or complete Q022/Q034/G5/M015.
The earlier M011-pending statements remain historical at their recorded dates.

# December 10, 2026 - Consolidated bounded closure

**ICC-authorized documentation closure at baseline
`522436fbff889377ad88aaded7108e024cb93575`.** This records accepted verification
reports, not a new validation campaign or audit. Historical records above retain
their dates, revisions, failures and scope; this dated record supersedes their
current-facing pending labels only for the items below.

## Closure scope

| Item | Final disposition and boundary |
| --- | --- |
| D461 | CLOSED: passive authoritative observation, controlling configurable readiness cadence and installation-owned failure destinations, including the accepted December 9 observer clarification. Not complete GUI Unit 2. |
| D464 | CLOSED: activity-scoped periodic synchronization, conservative demand bounds, publication recovery and idle behavior within verified software scope. No activity polling or physical clock qualification. |
| D466 | CLOSED: retained original authorization and positive completion proofs despite missing activation confirmation; cleanup uncertainty and late-evidence handling remain distinct. |
| D443 | CLOSED within its D456-D457-qualified checkpoint scope, aligned with the existing closure at `6d304ba7ab3efa8f5df9d23d5e6aad623dc92318`. No new standalone checkpoint audit or power-loss validation is asserted. |
| Q033 | RESOLVED: Decision 425 does not require independent Experiment Kill in the initial GUI. |
| Q006 / Q018 | CLOSED within current drift, uncertainty, observation, adaptive-estimation and offline software/model scope (D379-D381, D464 and D466). Earlier closures at `321009d64043cf9e14d7400341197f22c970fb57` and `e192ebf454b40276381365f6c3e37218eadbd321` retain their scope. Hardware anchors remain Q001; physical deployment qualification remains Q022. |
| Q009 | CLOSED within node-specific mapping distribution, timing provenance and participant software/model scope (W056, D379-D381, D464 and D466), not every physical topology or multi-Controller deployment. |
| Q016 | CLOSED for responsibility-scoped native health delivery, acknowledgment, deduplication and action correlation (D422/436/456-D457, W050/W060 and D466). General Controller/Session restoration remains Q024/D391; no restart-authorized scientific replay. |
| Q020 | CLOSED for v1 finalized-product handoff, direct retrieval, light verification and collection-evidence ownership (D240/248-D274/303, M010-M013, W032/W033/W058, Q034 Slices 1/2 and M011). Additional formats/deeper verification are future extensions; accepted Analysis persistence remains Q027 and integrated Storage GUI remains Q034. |
| Q031 | CLOSED for D441/D461 service-status freshness and passive observation. Full Unit 2 diagnostic/current-instance readback and maintenance/recovery verification remain under Unit 2/Q030. Missed notices can leave observers stale until another relevant notice, reconnection or explicit refresh. |
| Q023 | RESOLVED/superseded for current direct-retrieval source checks (D251/303/431-D434/450). Local finalization, discovery, present reachability and global verification remain distinct. Optional future pre-probes are not an active requirement. |
| G5 | CLOSED only for demonstrated single-camera PC/Jetson distributed integration: original Windows-Jetson launch/acquire/Stop/collect/verify/Release, November 23 Ubuntu-Jetson camera/sequential execution, and December 8 physical retrieval/hash evidence at `35eb14f0d87548bbe4c9dcd8413a7f4e7a2e96e7`. This is not physical qualification of baseline `522436f` or arbitrary deployments. |

The D443 alignment preserves checkpoint-before-journal replacement, necessary
current recovery state, suffix recovery and removal of redundant historical-prefix
startup/archive work, as covered by the existing D456-D457 audit B-G and final
overall PASS. It does not reinstate permanent intake auditing or full-prefix checks.

## Independent validation and audit evidence

**D464:** ICC A 17/17, B 31/31, original C **13/14**, D 33/33 and E 26/26.
The original authorization-retention defect is retained, corrected through D466,
not retrospectively marked PASS. **D466:** corrected independent validation
**232/232** (A 15, B 33, C 52, D 54, E 78). All required participants need valid
completion proofs. Uncertainty with confirmed cleanup yields framework
`experiment_fail`, not invented scientific failure; unresolved cleanup retains
execution context. Late valid proof is processable/acknowledgeable without reversing
terminal outcomes or interfering with another Experiment. Wrong evidence location,
premature demand sampling, interrupted delayed-publication diagnostics and corrected
assertions remain diagnostic history, not additional production defects or checks.

**D461 independent ICC evidence:** retain the original idle/readiness/takeover,
autonomous completion and one-hour 13/13 checkpoint observations. The stale View
Only browser reproduction exposed the frontend guard; its interrupted teardown
remains disclosed. Following the accepted clarification, **17/17** independent
lifecycle/artifact checks passed with two actual observing Chrome GUIs and a
diagnostic controlling WebSocket, not three actual browser roles. Five-minute and
additional three-minute stream/timing stability are not per-browser request counts.
An explicit 90-second Experiment stopped at 15.829 seconds (notice sequences 13/14);
scientific failure used sequences 15/16. Normal Stop confirmed preservation,
acquisition intake, configuration, terminal and cleanup obligations. Returned
`controller_evidence_confirmed` and `archive_closed` remained false: successful
Release through its own guards is not complete archival closure.

Artifact hashes were captured **after Normal Stop and before Release**, unchanged
after Release; this does not prove byte identity across Normal Stop itself.
The explicit-Stop artifact had 2,963 uint16 frames, shape `(2963, 2, 4, 3)`, SHA-256
`61ccc04d70fff98dae88d53f9393409fc6b64388b2eeba9a5bdd9cd5370495ce`;
the failed artifact had 7,599 frames, SHA-256
`1e514d22cc9c1ec5bdd8e8165f3103dbf100b1b715ce0f536002c0b32e298a66`.
A wrong-manager AttributeError was a diagnostic error, corrected by filesystem
readback. A denied wildcard subscription and empty counters were not traffic proof.

**Subsequent automated browser re-verification, not independent ICC validation:**
three actual headless Edge browsers (one controlling, two observing), default
60-second cadence. In 130.008 seconds, the controller made 10 service, two state
and two timing reads; observers made zero. In 65 seconds after takeover, the new
controller made five service, one state and one timing read; revoked/other observers
made zero. Durable sequences stayed `40/40/5`, timing 2, in the first idle window
and `43/43/5`, timing 2, in the second. Same-browser reconnect did not acquire
control; forced SDK reconnect preserved legitimate takeover. Monitor/history
Stop, autonomous completion and failure observations passed; Activity History
coverage was local GUI Stop and configured-expiry projection, not a general history
extension. Follow-up **30/30 assertions**, 12 visible captures and clean teardown
in 83.021 seconds passed. The initial long probe failed a wrongly selected
Experiment-history assertion after both idle windows passed; those windows were
not rerun. Environment: Python 3.12.14, nats-py 2.16.0, NATS 2.14.3,
Edge 158.0.4370.61.

**Accepted consolidated technical audit:** D461, D464 and D466 PASS, no confirmed
P0-P3 findings or required production correction. Provenance: a distinct read-only
audit stage in the implementation-author chat, expressly directed by the user and
accepted by ICC, **not a separate-author/context audit**. Seven targeted methods
passed, no skips, 131.965 seconds: activity bound projection/late work, delayed
exchange without another read, pending publication recovery after retirement,
all-participant completion proofs, partial cleanup retaining context, delayed expiry
without terminal reversal/next-Experiment interference, and queued scientific failure
preceding successful expiry. Injected RuntimeError/DurablePublicationError logs were
expected failure-path evidence, not failed methods. **600/600** independent
80-digit Decimal vectors crossing before/after anchors passed. These counts are
separate from ICC validation, not aggregate independent coverage or universal
mathematical/hardware proof. No new audit was performed for documentation closure.

## Limitations and remaining work

Physical hardware timing, arbitrary topologies, deployed interruptions, abrupt
remote crashes, recovery after removal of persistent finalization faults and older
deployed broker compatibility remain outside this closure's established scope.
No physical one-hour run or new hardware campaign is asserted. The protective
estimator rejection after idle and expired mapping lacks exact historical estimator
state for replay; it is not a confirmed production defect or a guarantee that the
next measurement batch will pass. Original Windows/IPython 10053/10054 resets were
not reproduced/attributed. A standalone IPython 9.14.0 autoawait pulse diagnostic
(7, unchanged during 300 ms between cells, then 14 on next await) demonstrates a
scheduling mechanism only; initial diagnostic cleanup errors were corrected without
production changes. These matters do not reopen D461/D464/D466. Activity History's
desired extension remains a separate D448 clarification.

All **30** question records remain. From **27** active, one architectural resolution
(Q033), six bounded closures (Q006/Q009/Q016/Q018/Q020/Q031), and one superseded
resolution (Q023) leave **19 active**. Q013, Q019 and Q025 were already closed or
resolved and are not counted anew. M001-M014 remain complete. **M015 is the sole
incomplete named milestone, including G5**: independent retained-adapter
configuration-isolation and failed-cleanup reuse coverage, followed by scoped audit;
no repeat of the whole lifecycle campaign is required. Future Phases 17/18 remain
planning placeholders. Q022, Q024, Q030/Unit 2, Q034 and other active questions
retain their outstanding work; graphical installer D453 deferral is unchanged.

# Future Workflows

The following workflows are expected to be added as the framework evolves.

## Planned

- Reconstruction
- NWB export
- Multi-node acquisition
- Hardware synchronization
- Device file transfer
- Validation reports

These sections should only be added after the corresponding public workflow has been implemented and validated.
