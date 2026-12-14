# Code Map

## Minimum distributed CaBMI integration (Decision 467 scope review)

**December 14, 2026: bounded framework software CLOSED at `c376013` after independent
validation and focused re-audit PASS; timing attribution INCONCLUSIVE.** Reliable
timely distributed reward delivery, external integration and physical qualification
are excluded. See the [canonical closure evidence and limitations](validated_workflows.md#decision-467---bounded-framework-software-closure).
The original scope assessment below is retained as planning history; current interfaces and
external integration limitations follow here.

### Decision 467 developer interfaces and verification

#### Bounded audit corrections at baseline 81a2a31 (developer stage)

The original independent audit at `81a2a31d7f4810bf18ef76a505b89bf5aac3d8d7`
returned FAIL with two P2 findings: simulated collaborators survived selection of
external mode, and inherited scientific input/configuration was missing from
native provenance. Those findings and the reported ICC campaigns (A: 44/44 and
B: 21/21) retain their original scope. The developer correction record below does
not itself constitute independent verification. Subsequent ICC correction
validation (70 assertions PASS with fixture reuse and overlapping scenarios) and
focused re-audit PASS support the bounded closure linked above; the original FAIL
is not rewritten. Timely distributed delivery and its performance attribution
remain unqualified.

- Adapter `initialize` now selects the requested mode after checking lifecycle state; external selection uses only the explicitly supplied external collaborator and otherwise remains unready, while normal shutdown closes the currently selected collaborator.
- AcquisitionNode captures the existing resolver's per-device parameters once for each prepared Experiment in private execution metadata, not another editable configuration owner; accepted `ExperimentConfiguration` still means the submitted values/overrides.
- Native manifests/sidecars and ordinary scientific-product manifests/sidecars add `details.resolved_device_configuration`; native `details.experiment_configuration` is unchanged. Late identification/finality uses the original captured Experiment settings, not the current adapter or another resolution pass.
- `AcquisitionNode._record_closed_loop_connection(connected)`: Writes known recipient connection observations, their authorized channel expectations and node-local occurrence time through selected scientific event streams under the existing reservation lock.
- `NatsCommunicationBoundary._record_acquisition_connection(connected)`: Delegates known SDK connection observations to the existing AcquisitionNode owner without allowing a recording error to prevent SDK reconnection.
- `NatsCommunicationBoundary._acquisition_disconnected()`: Records an actual SDK disconnect; existing connection/reconnection paths record known availability, retaining the existing publication wakeup and callbacks.

Connection rows have `outcome="transport_connection"`, boolean `connected`,
`channels` containing the applicable granted source/recipient identities and kind,
and the existing scientific occurrence/Session/Experiment fields. They distinguish
the recipient's connection to the broker from peer reachability or end-to-end
delivery. No silence-based inference, reward-absence alarm, heartbeat, timeout X,
new evidence type, transport message or automatic termination is added. A real SDK
recipient disconnect/reconnect previously produced no such rows; the focused
correction test now reads `[true, false, true]` after normal scientific finalization.
Scientific recording errors retain the existing failure handling; transport loss
itself does not fail the Experiment. Q030's full GUI warning remains deferred.

Regression-first execution reproduced all five role mode failures, the inherited
provenance omission and the missing connection history. The three correction
methods subsequently passed. The focused CaBMI module run was **15 PASS, one
error, no skips** across 16 methods. The inherited two-node timing check did not
observe execution; targeted diagnostics established an explicit correct freshness
rejection (source uncertainty about 74 ms plus delivery age about 46 ms, before
receiver uncertainty), not an unavailable response. No timeout or admission bound
was increased. The shared connection-error/confidentiality check passed in that
targeted run. Earlier ICC successes are retained evidence, not rerun here.
An expanded two-method follow-up passed, covering all requested mode transitions
and persisted inherited/overridden provenance across successive Experiments,
late native identification/finality, historical readback, durable handoff reopen
and byte-preserving `copied_unverified` collection using controlled SFTP.
These are overlapping developer checks, not additive independent coverage counts.

For focused independent verification, use the public adapter initialize/readiness/
shutdown lifecycle and the existing Experiment start/stop/native registration
interfaces below. Compare `details.resolved_device_configuration` in original and
late manifests, their metadata sidecars and saved collection handoffs; no constructor
or public method signature changed. The actual SDK reconnect check uses only an
isolated authenticated broker and deliberately closes its disposable client
transport; an expected `UnexpectedEOF` diagnostic is not a production deployment
finding. The three previously documented baseline Ingestor setup failures were
not rerun or repaired. Physical qualification and external interfaces remain open.

- `cabmi_devices.CaBMIDeviceAdapter(device_id, device_type, declared_capabilities, required, *, implementation=None)`: Wraps an explicitly supplied local scientific application without implementing its algorithms; `MicroscopeDeviceAdapter`, `SpeakerDeviceAdapter`, `WaterPumpDeviceAdapter` and `LickometerDeviceAdapter` share this constructor and the existing adapter lifecycle/configuration contract.
- Adapter methods `get_session_parameter_definitions`, `initialize`, `check_ready`, `prepare_experiment`, `begin_experiment`, `end_experiment`, `collect_products`, `execute_closed_loop`, `stop`: Declare parameters and delegate Experiment-scoped scientific work, finalization and physical initiation to the device-specific implementation; `role` identifies the bounded device responsibility and `implementation` is the supplied collaborator.
- `cabmi_devices.SimulatedCaBMIDevice()`: An explicit software-only collaborator whose `collections` queue supplies observations/decisions/files and whose `executions` list records simulated requests; `check_ready`, `prepare`, `start`, `stop`, `close`, `collect` and `execute` exercise the same adapter contract without hardware claims.
- `DeviceAdapter.prepare_experiment(*, session_id, configuration, selected_devices, products)`, `begin_experiment(*, session_id, context)`, `end_experiment(*, session_id, experiment_id)`: No-op-compatible per-Experiment hooks at existing preparation, activation and termination boundaries; Session device startup alone does not start CaBMI science.
- `DeviceCollectionResult`: Adds default-empty `native_artifacts` and `closed_loop_decisions` tuples to the existing device/product result, retaining ordinary product rows and operational evidence separately.
- `closed_loop.experiment_closed_loop_grants(configuration, nodes, *, device_configurations=None)`: Issues transient Experiment channel identities from Controller-confirmed participants and resolved prepared target settings, including inherited installation/Session settings.
- `closed_loop.closed_loop_subject(session_id, experiment_id, grant)`: Builds the dedicated source/recipient Core subject using that Controller-issued channel identity.
- `closed_loop.validate_closed_loop_message(message)`: Validates complete scientific occurrence and correlation fields without conferring execution permission.
- `AcquisitionNode.closed_loop_time(local_time_s)`: Maps a node-local occurrence through existing authorized mapping history and projects its measured uncertainty using the existing clock interval function and configured rate envelope.
- `AcquisitionNode.queue_closed_loop_decision(source_device_id, decision)`: Records a CaBMI source decision and retains only the latest pending frequency per channel, with discrete non-replayable reward attempts.
- `AcquisitionNode.execute_closed_loop(message, *, received_local_time_s=None)`: Checks current scope, exact granted source/target, freshness, sequence/reward identity and Stop/expiry at serialized physical initiation; reserves reward identity before an uncertain device call.
- `AcquisitionNode.activate_experiment_runtime(context, health_mapping, *, authorized_mapping=None, closed_loop_grants=())`: Extends existing activation with exact Controller-issued channel grants and per-Experiment adapter notification; identical activation preserves the scope and conflicting grants are refused.
- `NatsAcquisitionNodeCommunication.publish_closed_loop_decisions()`: Attempts dedicated Core publication once, recording unconfirmed execution/unavailable transport without durable actuation replay.
- `LocalStorageManager.register_native_artifact(*, experiment_id, source_component_id, data_product_id, artifact_type, path, schema, details)`: Registers one original file under existing local ownership with one manifest and no native-byte copy.
- `LocalStorageManager.confirm_native_finalization(storage_id, *, finalization_confirmed)`: Requires explicit true writer/operator finality and preserves the original filesystem identity; ordinary finalization cannot manufacture this confirmation.
- `AcquisitionNode.register_native_artifact(*, source_device_id, data_product_id, path, details, finalization_confirmed=False, experiment_id=None)`: Requires a prepared selected native product in the current Session and preserves its accepted Experiment configuration; explicit Experiment identity permits confirmation after unconfirmed Stop.
- `Controller.register_native_artifact(node_id, *, experiment_id, source_device_id, data_product_id, path, details, finalization_confirmed, expected_session_id=None)`: Mediates native identification through current reserved owner command admission and validates the returned manifest identity.
- GUI `register_native_artifact`: Existing authenticated WebSocket/Controller mutation, not a read-only operation; Parameters supplies explicit node/product/Experiment, original path, recording/capture identity and optional writer-finality confirmation, while existing Storage handles inspection/collection.
- GUI `parameters-view.renderNativeArtifactIdentification`: Renders the bounded native-file form in the existing Parameters workspace without modifying immutable Experiment settings or creating a second configuration owner.

Installed adapter names are `slidebook_microscope`, `cabmi`, `speaker`, `water_pump`
and `lickometer`. Parameters are `implementation` (`external` or `simulated`),
optional `input_path`/`native_path`, CaBMI `microscope_device`, and speaker/pump
`source_node`, `source_device`, `source_kind` (`frequency`/`reward` respectively).
No external implementation is silently substituted: unavailable physical/local
application collaborators remain unready. Native products declare
`storage_format="native"`; explicit recording/preservation budgets are required
where automatic estimates are unavailable. Closed-loop participants select a
JSONL `closed_loop_events` product; CaBMI additionally requires its co-located
participating microscope and selected native original product.

The collaborator methods are `check_ready() -> True`,
`prepare(configuration, *, session_id)`, `start(*, session_id, experiment_id)`,
`stop(*, session_id, experiment_id)`, `close()`,
`collect(products, *, session_id, experiment_id) -> dict`, and, for output devices,
`execute(message) -> dict`. Physical initiation must occur synchronously within
`execute`, not in an independently queued action after it returns; device-specific
Stop must safely terminate its work. A reported execution timestamp must be in the
node monotonic domain or explicitly converted by that implementation. The actual
CaBMI/SlideBook/audio/TTL/lick interfaces are not implemented or qualified here.
`collect` must drain available local observations without waiting for a future
frame or running blocking scientific computation on the framework event loop;
the independently running CaBMI application retains that scientific work.
For the microscope, collaborator Start/Stop means observation/registration lifetime,
not starting or stopping SlideBook acquisition. Original SlideBook elapsed/frame
clocks require actual association/conversion evidence; they must not be passed as
node monotonic times merely because both are numeric.

A decision contains `kind`, nonnegative integer `sequence`, unique `event_id`,
`frame={capture_id, frame_index, ...}`, `decision_local_time_s` in the source node's
monotonic domain, and `frequency_hz` (positive for frequency, null for reward).
The node adds `session_id`, `experiment_id`, `channel_id`, source/target node/device,
mapped `decision_session_time_s` and `uncertainty_s`. Scientific source, receipt,
request, rejected/unconfirmed and reported execution records retain these identities.
Core subjects are `closed_loop.<session>.<experiment>.<source-node>.<target-node>.<channel>`;
channel capabilities arrive only through Controller-authorized activation. Existing
broker authentication/appropriate source-specific permissions remain prerequisites;
self-declared source text alone is not accepted. No broker configuration was changed.
Degraded/unconfirmed timing retains source scientific observations and an explicit
`timing_unconfirmed` decision outcome without sending an actuation request; it does
not itself classify the CaBMI device as scientifically failed.

Native paths remain under the existing node scientific root, with existing alias
and required-filesystem checks. Missing identification or writer finality blocks
successful finalization, but partial files remain inspectable/retrievable. A stat
identity check protects finalized originals during readback; it is not content
verification. Native collection uses the existing exact-source SFTP and deterministic
destination, remains `copied_unverified`, and does not authorize verified-original
deletion. No general format verifier or scientific conversion was added.

Developer verification uses `tests/test_cabmi_integration.py` and
`gui/tests/test_cabmi_parameters.py`; real disposable authenticated NATS covers
Controller claims/current registration, separate nodes, sustained CaBMI collection,
Core reward execution, native owner registration and Stop. Fine clock resolution is
explicitly modeled in the distributed behavior check; this is not physical timing
qualification. The browser check uses real HTTP/Edge with controlled WebSocket
replies, not live deployment. Base adapter/manager/storage regressions passed.
Three selected legacy sustained-acquisition checks failed in setup at mandatory
Ingestor readiness and provide no passing regression evidence; the same three
failures were reproduced from baseline HEAD in an isolated source/test copy and
the fixtures were not altered. The integrated run was 55 tests: 52 passed, three
baseline failures, no skips. After the final closed-loop corrections, all 11
`tests.test_cabmi_integration` tests passed again; these are overlapping checks,
not an additional independent coverage count. The browser method passed using
headless Edge/Playwright; the base adapter/manager/storage selection was 40/40.
Two subsequent targeted methods also passed: concrete native filesystem protection
and reward refusal on a fresh node with no runtime context (the latter extends an
already counted method). Thus 12 distinct new framework methods have passing
developer evidence, not a single new 12-method full run or independent validation.
The preceding developer results retain their original scope; subsequent independent
validation and focused re-audit close only the bounded framework software scope
described in the canonical record above. Actual CaBMI/SlideBook integration,
source-specific deployment ACL qualification, reliable timely distributed delivery,
comparative timing attribution, physical output latency and 30-minute operation
remain outstanding. Q026-Q030 and earlier closure boundaries are unchanged.

Run the new framework examples with `python -B -m unittest tests.test_cabmi_integration -q`
and the browser example with `python -B -m unittest gui.tests.test_cabmi_parameters -q`
using the checkout's `src` and `gui/src` on `PYTHONPATH`, an isolated `nats-server`
available through `LAB_SYNC_NATS_SERVER`/PATH, and Node/Playwright for the browser
test. `LAB_SYNC_PLAYWRIGHT_MODULE` may identify an existing Playwright installation;
`LAB_SYNC_BROWSER_CHANNEL=msedge` was used here. On Windows, sandbox restrictions
initially prevented native atomic file publication and browser startup; final
verification used authorized disposable execution outside that sandbox, not live
framework processes or deployment directories.

### Retained pre-implementation assessment
See [Decision 467](architecture_decisions.md#decision-467-minimum-distributed-cabmi-execution-preserves-independent-devices-bounded-closed-loop-communication-and-native-scientific-files).
Framework inspected: `ad47451215a2b3018f5d222267cad81cf2500fc6`, initially clean.
Reuse the previous assessment of CaBMI main `a6cd5e7c7d21177d6b8b95e05b3c08e6b202ae4e`.
The separate technical review examined development `0a56f48bf1ef47313bbbf73e5d42157e15bb1409`;
current remote review head is `4dcedc122518eee83d0d9edf94b059914161f57b` (its commit
diff was inspected, not a new complete review). It fixes the SBAccess baseline's
array dimensions, not the entire external execution/interface dependency. Local
`making_gui` at `3c67811cbc5c1534c6dc8ac9f687fcbc5a59402e`, its uncommitted GUI edit and
SlideBook cache remain untouched. CaBMI main is unchanged. No old finding is assumed
to remain unfixed in future CaBMI work without that team's confirmation.

### Reusable entry points and necessary changes

| Existing owner / source entry points | Proposed minimum change, not implemented |
| --- | --- |
| `deployment_configuration.create_installed_adapter`, `service_startup.load_acquisition_node` | Extend the existing explicit supported-adapter construction for microscope, CaBMI, speaker, pump and lickometer; preserve validation and configuration loading. No installer work, plugin discovery or dynamic service registry. |
| `DeviceAdapter` lifecycle/configuration/`collect_products`, `DeviceManager.collect_products` | Concrete adapters wrap externally supplied scientific/hardware implementations. Separate microscope and CaBMI identities/products share local observation access without another camera acquisition pipeline. DeviceManager remains orchestration, not Analysis or closed-loop science. |
| `Controller.start_launched_experiment`, local `start_experiment`, `_request_launched_runtime` | Reuse selected-device/readiness/capacity checks, original authorization, current participant instances and synchronization assessment; convey only necessary source/recipient authorization through existing Experiment preparation/activation, not a second control interface. Cover both local and distributed paths. |
| `AcquisitionNode._prepare_experiment_scientific_outputs`, `activate_experiment_runtime`, `finalize_experiment_scientific_outputs`, `clear_experiment_runtime_context`, `_stop_runtime` | Prepare external inputs and selected products; add only needed adapter-facing per-Experiment activation/termination notification at these existing boundaries. Session-level `adapter.start()` is not permission to start closed-loop science. Serialize execution validity and physical initiation with existing reservation/admission context so queued callbacks cannot actuate after Stop/expiry. Preserve failed cleanup, partial files and completion proofs. |
| `NatsCommunicationBoundary`, `NatsAcquisitionNodeCommunication` connection/execution/publication lifetime | Add a bounded dedicated Core closed-loop publisher/receiver, reusing the owned client, source/current-instance authorization and Experiment context. Do not repurpose `RuntimeTelemetryMessage`, JetStream commands/results, or general GUI subscriptions as actuation. Keep wire translation separate from scientific/physical implementation and reuse current task/subscription cleanup. |
| `AcquisitionNode._with_session_time`, mapping activation history, `SynchronizationManager` mappings | Preserve native source-frame/decision/receipt/execution occurrences; map node-local times through existing authority and retain original device time/association evidence. Never assign observation-drain or persistence time as exposure/execution time. Clock-domain conversion must be explicit, not an assumed equivalence with SlideBook elapsed time. No estimator change is needed. |
| `LocalStorageManager.create_stream`, `append_rows`, `finalize_stream`, historical inventory and required-filesystem helpers | Extend these owned mechanisms for explicit native-file registration/finality without opening native files as JSONL/HDF5 streams. Preserve actual path, per-file manifest, selected device/product, multi-file and original/derived relationships, timing/index sidecars, explicit finalization proof and partial/unconfirmed obligations. Registration must not copy, rename or modify original imaging. |
| `PersistentStorageManager._retrieve_artifact`, `_verify_artifact`, `_validate_artifact_collection_handoff`; Ingestor manifest intake/handoff | Reuse exact-source SSH/SFTP, deterministic destinations and durable owner outcomes. Native registration must feed existing manifests/handoffs. Limit changes to demonstrated native metadata/path compatibility. External formats currently yield `copied_unverified`; preserve that truthful distinction and existing aggregate/authorized-deletion checks, rather than invent a verifier or silently call native copies verified. |
| GUI inventory/Parameters, `connected.js` input browsing and preparation, backend existing operations, Storage detail/results | Reuse device definitions and the single Parameters workspace. Add only missing selection/explicit native identification/finalization submission needed by the adapter contract, through existing Controller-mediated operations. Do not manufacture recording satisfaction as scientific execution. Reuse final artifact inventory/outcomes; no Analysis or visualization implementation. |

### Single coherent implementation boundary and ordering

1. Agree the small external local CaBMI/SlideBook and physical-device callables with
   their owners; use a deterministic simulated producer/device implementation first
   where the real application is not ready. Expose actual inputs/parameters, status,
   Start/cooperative Stop, outputs/events with frame and occurrence identities, native
   paths and finality. CaBMI is not required to implement NATS or framework clocks.
2. Extend existing device/product/local-file ownership and per-Experiment runtime
   preparation/termination as a shared contract, then connect the five concrete
   adapters. The microscope adapter observes/registers original acquisition, not a
   competing physical capture. The CaBMI adapter alone invokes CaBMI science.
   Its explicit configuration identifies the co-located microscope source; validate
   the applicable participating device/product and capture relationship during
   preparation, without choosing the first device or adding a generic dependency
   graph/registry. Preserve required original imaging as well as derived outputs;
   do not silently substitute CaBMI processed-frame counters for microscope identity.
3. Implement bounded Core frequency/reward translation under the same authoritative
   activation and lifetime. Keep one latest valid frequency per applicable recipient
   rather than a backlog. Keep reward-event duplicate protection within the retained
   valid Experiment context across reconnects; reserve identity before physical
   initiation, do not replay uncertain events, and fail closed after context loss.
   This is temporary execution protection, not another persistent result database.
4. Wire occurrences/physical outcomes and communication-health information into
   selected local scientific streams, and native files into existing registration,
   finalization, handoff and global collection. Reuse explicit recording/preservation
   budgets where automatic estimates are unavailable. Do not disguise every native
   product as a camera or impose format conversion.
5. Connect only any demonstrated missing GUI preparation/finality controls and run
   integrated software verification before ICC independent validation and audit.
   All steps remain one coherent implementation, not separate lifecycle authorities.

Likely production files are the existing `device_adapter.py`, `device_manager.py`,
`device.py`, `acquisition_node.py`, `controller.py`, `nats_communication.py`,
`deployment_configuration.py`, `local_storage.py`, and only necessary native
compatibility branches in `storage.py`; `service_startup.py` needs changes only if
existing construction cannot supply collaborators. Concrete adapter modules and a
small closed-loop message/validation module are justified by actual device-specific
ownership, not a generic manager or plugin framework. Exact new module/API names
are implementation choices for the authorized slice, not accepted public APIs.
GUI files are limited to affected Parameters/input/Storage controls plus backend or
external request validation only if explicit finality needs an additional operation
within the existing Controller channel. No generic Analysis changes or unrelated
reconstruction parser work is needed: timing/index sidecars retain native-file
relationships without interpreting SlideBook/CaBMI scientific contents.

### Impact and invariant coverage

| Invariant | Existing enforcement / concrete gap / selected verification |
| --- | --- |
| Independent logical devices, one original acquisition/storage owner | Existing declarations, selected products and LSM manifests apply. No microscope/CaBMI adapters exist; verify separate device/product manifests, shared actual frame identity, no duplicate capture or original-file copy, and refusal of conflicting ownership. |
| Actual authorization through termination | Existing Controller exclusivity, current-instance registration, Experiment context, `_reservation_lock`, service-operation admission and deadlines apply. Existing runtime context lacks dedicated closed-loop source grants and per-Experiment adapter notification. Test unauthorized/replacement sources, activation uncertainty, local/distributed calls, concurrent/queued execution versus Stop, expiry, failure and Session Kill. Never use observation/GUI authority as control permission. |
| Frequency freshness and reward at-most-once | New bounded Core use is accepted but not implemented. Test reordered/coalesced frequency delivery; expired, duplicate, contradictory and wrong-context rewards; reconnect without losing identities; no automatic replay or post-restart acceptance without valid context; a failed/uncertain actuator call cannot cause a second TTL. Check immediately before initiation under the same existing serialization boundary. |
| Scientific timing and communication interruption | Existing affine maps, provenance and separate evidence publisher apply. Test native/source clock distinctions, explicit occurrence preservation through delayed collection, uncertainty-aware freshness, continued CaBMI/lick recording during loss, connection/update receipt information, and fresh-only resumption. A legitimate interval without rewards is not a communication-loss detector. No timer/default X or new automatic termination policy. |
| Native-file finality, capacity and scientific preservation | Current LSM creates only JSONL/HDF5 streams; historical sources remain root/filesystem checked. Test actual native paths, multi-file association, partial/open/unconfirmed/changing files, required filesystem/alias and immutable-finalized protections, explicit byte budgets, source untouched after collection, durable manifests, restart/readback and clear finalization failures. Do not bypass these protections to accept arbitrary paths. |
| Truthful retrieval/GUI state | Existing native `external_artifact_path` retrieval and copied-versus-verified outcomes are reusable; external reconstruction is not an implemented native decoder. Test native byte-preserving collection, per-file failures, `copied_unverified`, no unsafe original deletion, correct GUI device/parameter/input association, View Only/control restrictions and original executed snapshots unchanged. |

### Focused verification and external dependencies

Extend public workflow coverage in `tests/test_device_adapter.py`,
`tests/test_device_manager.py`, `tests/test_product_acquisition.py`,
`tests/test_scientific_output_preparation.py`, `tests/test_remote_acquisition_node.py`,
`tests/test_experiment_scientific_finalization.py`, `tests/test_local_storage.py`,
`tests/test_historical_artifact_inventory.py`, `tests/test_acquisition_filesystem.py`,
`tests/test_artifact_retrieval.py`, `tests/test_artifact_verification.py`,
`tests/test_remote_saved_collection.py`, and affected `gui/tests/test_backend.py`
and browser tests only where changes actually affect them. Add bounded public
closed-loop/native-file workflow tests where none exist; use isolated authenticated
NATS and simulated hardware, not production connections or mocked successful
preservation. Do not run every listed module automatically or repeat closed campaigns.
Required gaps are execution-race fencing, duplicate TTL prevention, shared original
ownership, native finality and actual occurrence correlation; timing limits are not
proved by a software return value. No tests were run for this assessment.

The external CaBMI team must confirm its supported callable/version and address or
explicitly account for commented audio, direct startup/in-loop serial rewards,
data-versus-`bmi_info` preservation, processed-frame versus SlideBook identity,
processing-duration `time_vector`, and disabled save commands. Exposing decisions
must not also leave competing direct physical rewards enabled. These are integration
dependencies, not authorization to modify external science. The separate development
review is not runtime/hardware validation and its findings require version-specific
confirmation; current hardware models, pins, pulse/audio behavior and supported
SlideBook metadata semantics must come from their owners, not invented defaults.

No concrete architecture conflict is established by this source review: Decision
467 settles the formerly missing bounded actuation and native registration scope.
Exact callables/wire fields/subject spelling and adapter modules are ordinary
implementation choices to agree within it. Keep native copies `copied_unverified`
where no applicable structural contract exists; stronger format verification or
changed deletion guarantees would be additional scope, not an implicit requirement.
Physical microscope-to-node timing anchors, original-file closure and real device
behavior remain external evidence prerequisites, not assumptions. A simulated
producer can verify the same contract before those prerequisites are available.
Lab readiness still requires actual acoustic update <=20 ms and TTL activation
<=100 ms after their respective decisions, uncertainty-aware measurement, independent
pump/water and lick qualification, concurrent storage/synchronization load and an
approximately 30-minute complete recording/collection run. None is newly validated.

## December 10, 2026 closure status

D461/D464/D466 are CLOSED within their validated and audited software scopes;
D443 is aligned with the existing D456-D457-qualified checkpoint closure. See the
[canonical evidence and limitations](validated_workflows.md#december-10-2026---consolidated-bounded-closure).
Earlier developer-stage verification-pending labels for these items are historical.
No functions, public APIs or architecture changed in this documentation closure.
This does not close D465, GUI Unit 2, Q022/Q024/Q030/Q034 or M015.

## December 8 source investigations (not independent audits)

See the [consolidated source assessment, findings and limits](framework_milestones.md#gui-and-synchronization-source-assessment)
for Controller notification, backend/browser readback, estimator rejection and
legacy-test findings at `35eb14f0d87548bbe4c9dcd8413a7f4e7a2e96e7`.
No production functions or tests changed during that assessment; reported evidence
and independent audit obligations remain separately attributed.

## Parameters ownership correction (Decision 465; developer implementation)

One root-owned `state.parameterWorkspace` contains current per-occurrence
Protocol configurations or one Free configuration. Catalog templates and
immutable Session/Experiment captures remain separate. Navigation, preparation,
repetition and readback never load historical values into that workspace.

- `parameter-workspace.parameterWorkspace(state)`: Initializes the sole current owner, using accepted initial preparation only when no applicable workspace exists.
- `parameter-workspace.parameterSteps(state)`: Resolves the fixed procedure or current Free operation without owning values.
- `parameter-workspace.procedureConfiguration(state)`: Independently captures the complete configured procedure.
- `parameter-workspace.nextExperimentName(base, used)`: Proposes collision-free underscore names from the original basis.
- `parameter-workspace.experimentNameIssue(name)`: Rejects unsafe filename components without renaming values.
- `experiment-defaults.exampleConfiguration(operation)`: Reuses existing fictional defaults for demonstration preparation and fixture templates.
- `experiment-demo.experimentView/updateExperiment`: Resolve/edit the sole applicable current configuration, including during acquisition.
- `experiment-demo.parameterEntries(state)`: Enumerates all Steps without inventing unsupported operation parameters.
- `experiment-demo.applicableParameters(state, occurrence=null)`: Resolves one applicable configuration for bounded estimation.
- `experiment-demo.prepareExperimentRepeat`: Prepares naming without replacing current values.
- `session-context.activeProtocolPlan/applyControllerSnapshot`: Capture initial preparation separately from structural Steps and reconstruct immutable execution attempts without working bundles.
- `parameters-view.parameterOwner/entryFor`: Resolve catalog ownership and the rendered occurrence's working values.
- `parameters-view.saveSessionTemplate`: Explicitly saves complete occurrence configurations through existing owner/revision checks.
- `parameters-view.renderParameters/renderStorageEstimate`: Pack Step/device cards and scope feedback while preserving disclosure state.
- `connected.state.actions.startExperiment/refreshExpectedSize`: Capture values before asynchronous admission and retain participant filtering and scoped stale-result rejection.
- `backend.create_gui_app`: Also rejects unsafe Experiment names before transport.
- `CatalogStore`: Uses existing SQLite transactions with schema 2, structural-only Steps and complete Session Template configurations.

Removed contextual-owner modules, `preparedFreeOperation`, per-record working/
editing/comparison bundles and historical repeat-time copying. Existing typed
controls, lossless strings, authority, progression and core immutability remain.
No new framework API or persistence mechanism is introduced. Operator catalog
recreation, including synchronization-default preservation, is documented in
`gui/README.md`; no operator catalog or scientific record was reset.
Developer verification does not close independent validation, audit or Q008/Q030.

- `gui/tests/test_parameter_workspace.mjs`: Exercises occurrence/Free ownership, immutable capture, naming/path safety, template independence, estimates and reconstruction.
- `gui/tests/test_parameter_execution.py.ParameterExecutionTests`: Reuses the isolated integration fixture to test pending/running edits, actual camera configuration and finalized HDF5 records through real NATS.
- `gui/tests/test_parameters_browser.py.ParametersBrowserTests`: Checks complete template save/load, typed inputs, packed Steps, oversized/no-device Steps and View Only in light/dark and narrow layouts.
- `gui/tests/test_expected_size.py.ExpectedSizeBrowserTests`: Checks existing estimation, stale replies, retained preparation, reconnect and participant-only submission.

Developer verification: 36 selected Python cases passed, including the real-broker
execution workflow. The affected model selection passed 74/79; all five failures
were reproduced unchanged from baseline `07ddded` in an isolated archive (four
optional-step fixture expectations and one Services interval expectation).
Device Validation checks passed 8/8. These are developer results, not independent
validation/audit. No full framework suite or hardware validation is claimed.



## Unconfirmed Experiment activation (Decision 466; developer implementation, independent verification pending)

`Controller.start_launched_experiment()` retains each participant's authorized
mapping/deadline in `_experiment_deadlines` before activation dispatch and validates
responses and expiry against that same record. Authorization does not confirm
execution. Missing/invalid confirmation uses Session/Experiment-scoped command
diagnostics with `outcome="unconfirmed"`; explicit owner rejection remains distinct.

`_resolve_experiment_end()` shares terminal classification across activation cleanup,
explicit Experiment Stop and Normal Stop. Complete validated positive proofs can
resolve uncertainty before termination; otherwise all affected cleanup must be
confirmed before unconfirmed execution becomes a framework-level `experiment_fail`.
Unconfirmed cleanup retains context and overlap restrictions. Existing fatal-action
accounting and admitted Normal Stop ownership remain authoritative.

Original authorization remains available to validate late evidence without rewriting
terminal outcomes or affecting the next Experiment. `reconcile_launched_experiment_expiry()`
reports complete positive-proof coverage, not inactive identity or cleanup alone.
The existing expiry consumer ACKs after valid processing independently of Ingestor
durable acceptance; native delivery and Release safeguards are unchanged. No new
registry, public API, protocol or GUI production change is introduced. Independent
ICC corrected validation passed 232/232 checks as reported December 8; subsequent
accepted audit and bounded Decision 464/466 closure are recorded in the December 10
closure section. See the consolidated evidence
record; developer counts are not added to independent counts.

- `tests/test_activity_scoped_synchronization.py:UnconfirmedActivationTests`: Exercises lost activation replies, proof reconciliation, cleanup uncertainty, delayed evidence, scientific failure and preservation/Release over isolated authenticated JetStream with simulated devices.

## Activity-scoped synchronization (Decision 464; developer implementation, independent verification pending)

ICC principal independent software validation is now recorded in the December 8
evidence section (including original C 13/14 and its D466 correction). The accepted
audit and bounded closure are recorded above; physical clock assumptions and the estimator rejection
above are not automatically qualified by configured-envelope checks.

`NatsSynchronizationManagerCommunication` reuses its existing timing task for
bounded participant measurement intervals and independent pending publication.
Session start retains initial assessments but creates no periodic measurement demand.
There is no Session-wide reserved-node measurement path or activity-query polling.

Controller's `start_launched_experiment()` assesses participants after capacity and
stream preparation, extending `assess_synchronization` with `measurement_duration_s`.
The returned `session_time_s` is the common start; per-node
`measurement_end_session_time_s` bounds derive from that assessment's exact map,
uncertainty anchor and configured rate envelope. Activation checks
`authorized_mapping` before enabling acquisition, retaining Controller reply checks.
Confirmed finalization shortens only the interval matching
`retire_measurements_started_at_s`; unavailable shortening leaves bounded expiry,
not a new cleanup prerequisite. Each periodic exchange rechecks its bound; a partial
batch at expiry remains evidence without pretending to be a valid new assessment.
Idle operational readiness no longer requires an unexpired acquisition mapping;
initial runtime admission, activation and row-specific quality remain strict.

The accepted Decisions 395/464 final-in-flight clarification resolves the earlier
safe-bound scope question: periodic measurement retirement needs only conservative
local-deadline crossing, not completion of acquisition or downstream obligations.
Separately, `_run_acquisition()`/`_collect_iteration()` check expiry at iteration
entry, `DeviceManager.collect_products()` synchronously calls sequential adapters,
and OpenCV's `collect_products()` can perform multiple blocking reads without an
operation-level deadline check. Decision 395 operation-initiation enforcement
remains a separate pending correction. OpenCV does not supply an explicit node-local
observation timestamp; `_with_session_time()` currently supplies processing time.
Historical mapping/quality selection preserves provenance of that supplied time,
not proof of physical camera exposure time. Decision 395 is not implemented here.
Existing estimator and reconstruction software closure is not reopened.

- `tests/test_activity_scoped_synchronization.py:ActivityScopedSynchronizationTests`: Exercises isolated authenticated NATS demand, cutoff, recovery, communication and scientific-preservation workflows without invoking other test methods.
- `workflow(other=False, **settings)`: Reuses the existing authorized service fixture with an optional second node and account-local traffic observation.
- `reads(traffic)`: Selects original clock-read publications without double-counting native delivery.
- `communication_summary(traffic)`: Separates Core reads, JetStream publications, deliveries and API requests with payload-byte totals.
- `until(predicate)`: Bounds event-driven fixture progress without assuming a fixed processing latency.
- `synchronize(f, **payload)`: Issues the existing authorized synchronization operation through actual NATS.
- `experiment(f, name, duration)`: Launches an explicitly configured Experiment through Controller.
- `test_idle_session_and_isolated_assessment_do_not_poll`: Checks that initial and isolated assessments create no periodic demand.
- `test_only_participants_are_measured_and_confirmed_stop_retires_interval`: Checks participant scope, early Stop, repetition and stale retirement isolation.
- `test_idle_expiry_refreshes_at_activation_after_preparation`: Checks operational readiness during idle expiry and fresh post-preparation activation mapping.
- `test_failed_preparation_never_arms_periodic_measurements`: Checks that stream preparation failure cannot enable measurement demand.
- `test_bound_is_mapping_projection_for_each_node_and_ignores_late_work`: Checks multiple owner-derived crossing bounds and autonomous retirement without Controller continuation.
- `test_mapping_changed_before_activation_cannot_enable_acquisition`: Checks pre-activation mapping race rejection without scientific rows.
- `test_unconfirmed_activation_and_cleanup_cannot_leave_unbounded_measurements`: Checks bounded expiry despite unresolved activation/cleanup.
- `test_pending_publication_recovers_after_measurement_retirement`: Checks durable retained-evidence retry without idle measurement demand.
- `test_started_collection_keeps_late_observation_after_measurements_retire`: Uses a separate node event loop to check blocked in-flight collection and truthful late-row preservation.
- `test_actual_idle_active_and_retired_communication`: Measures actual publication/delivery traffic rather than treating empty retention as silence.
- `test_invalid_or_unconfirmed_demand_cannot_activate_experiment`: Rejects invalid duration and incomplete bound readback without activation.
- `test_delayed_exchange_does_not_start_another_read_after_bound`: Retains an actual partial exchange while preventing subsequent reads after its interval.
- `test_sustained_acquisition_and_preservation_across_experiments_and_sessions`: Checks production sustained execution, finalization, durable evidence and reuse without changing earlier scientific artifacts.

## Ordered Protocol progression (Decision 463; developer implementation, independent verification pending)

- `gui/src/miceball_gui/protocol_progression.py:protocol_progression(snapshot, decisions)`: Derives ordered eligibility and applicability from fixed procedure, authoritative execution outcomes and minimal Ingestor-retained decision metadata.
- `prepare_protocol_action(snapshot, decisions, operation, parameters)`: Enforces application-owned order and required-Step constraints before existing Controller operations, attaching predecessor identity references rather than copying execution history.
- `backend.create_gui_app(...)`: Serializes application progression preparation across browser connections, retrieves authoritative state/duplicate proofs and projects applicability through existing readback without polling or authoritative application-state caching.
- `InMemoryIngestor._progression_proof(decision, fingerprint)`: Retains compact exact-content and original-submission fingerprints for retries without retaining superseded decision contents.
- `InMemoryIngestor.read_application_progression(session_id, *, decision=None, requester_id=None)`: Returns current durable decisions and optionally confirms an exact prior submission without exposing historical contents.
- `Controller.read_application_progression(*, expected_session_id=None, decision=None)`: Mediates current decisions or a selective duplicate lookup without interpreting scientific progression.
- `session-context.advanceProtocolCompletion(state, previous, snapshot)`: Fences newly confirmed successful-completion navigation by Controller, Session and control generation.
- `session-context.selectNextUnresolvedStep(state, occurrence)`: Selects the next subsequent included unresolved occurrence without execution or lifecycle commands.

Applicability uses existing descriptor `details.progression_basis` and optional
decision `applicability`: an execution sequence boundary, predecessor identity
references, current fulfillment identity and original submission hash. Confirmation
retains the fulfillment identity; successful repetition/replacement changes it.
Clearing retains the current invalidation tombstone where necessary so historical
executions cannot silently restore applicability. Journal/checkpoint replay and
the existing final Session Record preserve these fields. No new persistence
subsystem or scientific-content transfer is introduced. Existing Controller active
and pending-operation readback fences application preparation while an earlier
operation remains unconfirmed; no additional polling or pending-operation store is
introduced.

`protocol-setup.renderSetup()` refreshes capability options for an open draft from
current declarations, preserving unsaved fields and required/optional selections.
Initial controlling attachment/takeover reuses inventory retrieval for configured
nodes; View Only retains existing passive/bounded reconstruction behavior.
Independent validation, audit and closure remain pending.

The bounded Decision 463 D18 correction preserves explicit progression lookup
rejection and its owner reason at the GUI preparation boundary. Controller
readback distinguishes correlated refusals from missing/invalid responses and
unavailable owner journal reads, reusing the existing `outcome: unconfirmed`
result contract. Other runtime operations retain their prior error handling.
The focused connected-backend regression uses real isolated NATS for conflict,
exact/superseded retry, authority, unavailable-owner and missing-responder checks;
injected reply loss covers transport exceptions without fabricating success.
ICC subsequently reported successful connected validation, including the D18
correction; the retained evidence and its limits are summarized in
`gui_design_notes.md`. Separate audit and closure remain pending.

The graphical follow-up reuses the shared parameter editor for initially expanded
Experiment information, device settings, separate Scientific outputs and Storage budgets, shared supporting typography
and unfilled Step status labels. `renderSession()` derives its compact completion
message directly from confirmed included-Step fulfillment; no completion state or
lifecycle action is added. `gui/tests/test_protocol_presentation.py` and its browser
companion cover both-theme layout, working edits, read-only executed parameters,
status/skip presentation and completion reconstruction using controlled readbacks.

## Local scientific inputs (Decision 462; developer implementation, independent verification pending)

The initial assessment at `17248bad29882f2275e7d45464b81cdbc243f49a` found missing
designation/access boundaries. Decision 462's final accepted clarification resolves
them: acquisition browsing follows existing device/node associations and service
account permissions, while Analysis deployment/consumption remains deferred. The
bounded implementation adds explicit metadata-only Core NATS navigation and uses
Decision 460 satisfaction/supersession/clearing, not new persistence or execution.
Multiple applicable acquisition locations appear as directory roots in the dialog,
not a new execution-node setting. No arbitrary first-node choice or one-node
Experiment restriction is introduced. Prior inventory reconstruction is preserved.

- `AcquisitionNode.browse_scientific_inputs(session_id, *, path=None, offset=0)`: Returns an explicit local directory page (100 entries) or file stat metadata under OS permissions, without reading scientific contents or changing files.
- `Controller.browse_scientific_inputs(node_id, *, path=None, offset=0, expected_session_id=None)`: Mediates current reserved-node navigation between operations using existing lifecycle serialization and correlated owner readback.
- `NatsCommunicationBoundary._authorized_dispatch(message, target_component_type)`: Shares the existing Controller registration, instance proof and in-flight dispatch ownership between durable dispatch and protected Core readback; ordinary authority-independent reads retain their previous representation.
- `scientific-input-picker.openScientificInputPicker({nodes, read, confirm, isCurrent})`: Presents ephemeral directory navigation, file highlighting and explicit durable-satisfaction confirmation, closing on obsolete control context.
- `connected.state.actions.browseScientificInputs(node_id, path=null, offset=0)`: Requests explicit Controller-mediated navigation with connection/instance/Session/control-generation fencing.
- `session-view.progressionMarkup(step, record, launch='')`: Renders the consolidated launch/load/skip row, authoritative recording decision, Clear selection and Undo skip without manual provenance fields.
- `session-context.applyControllerSnapshot(state, snapshot, {advance=false}={})`: Reconstructs accepted procedure/executions and optionally navigates after only a newly confirmed successful autonomous completion in an unchanged controlling context.
- `experiment-demo.prepareExperimentRepeat(state, step, record)`: Uses current Step values and underscore naming without copying accepted execution parameters (Decision 465).
- `protocol-demo.selectProtocol(state, id)`: Includes optional Steps on fresh selection while explicit exclusions and separately applied template choices remain working preparation.

- `Controller.start_launched_experiment`: Uses explicit reserved node/device participation for acquisition, not a designated non-acquisition scientific executor.
- `Controller.get_node_inventory`: Reuses current-node addressing and correlated readback for declarations/parameter definitions, not directory navigation.
- `Controller._read_original_owners`: Retrieves framework historical artifact inventory from identified AcquisitionNodes, not arbitrary external files.
- `local_storage._historical_path`: Enforces root containment, unaliased paths and applicable required filesystem checks for framework historical storage access.
- `recording-picker.openRecordingPicker`: Selects browser-host demonstration metadata without absolute node paths, content transfer or execution.
- `recording-identity.describeRecordingSelection`: Copies browser-provided recording names/relative paths/sizes/times for demonstration selection only.
- `connected.state.actions.startExperiment`: Submits actual Experiment configuration/outputs and occurrence association without falsely treating a non-execution recording satisfaction as consumed scientific input.
- `InMemoryIngestor._application_progression_identity`: Validates Decision 460 explicit satisfaction input reference/provenance and exact retry identity, not prospective input selection or file compatibility.

The existing external operation `browse_scientific_inputs` requires a concrete
Session and node identity, with optional absolute path and nonnegative offset.
The corresponding node Core read requires existing Controller registration/claim
proof; it is not added to authority-independent read commands. No file data or
persistent browsing state is transported. Generated satisfaction input uses
`reference={node_id,path}` and `provenance={kind,name,size_bytes,modified_at}`.
These are selection metadata, not hashes or proof of future file consumption.

## Integrated Storage workflow correction (developer work; independent verification pending)

- `NatsStorageManagerCommunication._execute_owned`: Runs blocking storage owner work outside the event loop, shielding and joining admitted work before cancellation releases its delivery ownership.
- `PersistentStorageManager.collect_saved_artifacts`: Retains per-owner collection and cross-process Session serialization while limiting the global preservation lock to metadata validation and durable outcome publication.
- `NatsExternalSessionLaunchReceiver._reconcile_collection_outcome`: Resolves an uncertain retained request from its exact archived StorageManager evidence without dispatching another transfer or destructive continuation.
- `PersistentStorageManager.list_storage_sessions`: Includes the latest actual collection evidence identity and completion time for exact bucket reconciliation and the accepted history visibility window.
- `connected.controlBlocker` / `canControl`: Preserve scientific/lifecycle barriers while permitting separately authorized independent Storage requests despite another Storage request's uncertainty.
- `connected-storage.originalLabel` / `storageResult`: Present source-owner availability independently from collection, with archived outcomes superseding obsolete request uncertainty.
- `connected-storage.collected` / `unresolved` / `eligible`: Classify current readback and existing Activity History without new authoritative state or persistence.
- `connected-storage.bucketMarkup`: Renders the mutually exclusive collection/deletion selections and current disabled-action explanations.
- `connected-storage.reviewDeletion`: Captures explicit whole-Session authorization and loss acknowledgment before existing per-Session Controller deletion requests.
- `connected-storage.refreshConnectedStorage(reconcile=true)`: Reuses authoritative discovery and optional shared outcome reconciliation without another timer or transfer retry.
- `backend._storage_browser_result`: Omits owner-only deletion file-stat identities from Storage presentation responses, retaining exact owner records and unrelated configuration values.

The existing backend operation allowlist now exposes the already-authorized
`delete_original_artifacts` command; all admission and destructive confirmations
remain Controller/AcquisitionNode-owned. Browser projections omit deletion
file-stat identities (which can exceed JavaScript's exact integer range), not
scientific manifests, accepted configuration or authoritative owner records.

Public Python constructor and method signatures are unchanged. The existing
Session-summary representation gains `collection_summary.evidence_id` and
`finished_at`; no new NATS operation, lifecycle state, progress protocol or permanent
GUI store is added. Live byte progress, speed and ETA are not supplied by current
interfaces. Q034 remains open pending independent verification and deployment.

## GUI communication/destination correction (Decision 461; developer work, independent verification pending)

Accepted behavior: controlling-GUI readiness defaults to 60 seconds; View Only has
connection readback, explicit user reads and (December 9 clarification and bounded
developer correction) relevant-notice readback, without automatic polling
or service checks; takeover refreshes state/readiness and control loss stops
controlling periodic communication. Remove Session-level error-destination input
while retaining node installation destinations, writability checks and existing
failure preservation. Independent validation, accepted audit and bounded closure
are recorded in the December 10 canonical evidence section above.

The [December 9 focused assessment](gui_design_notes.md#decision-461-live-passive-observation-assessment-december-9-2026)
identifies the corrected frontend notice, queued-readback and outcome-display
guards. Existing backend forwarding/read authority is sufficient. Developer
verification did not replace the subsequent ICC validation and accepted audit.

- `Controller._notify_gui_change`: Signals an established authoritative change to the existing external receiver without retaining notification history.
- `NatsExternalSessionLaunchReceiver._notify_change`: Publishes minimal transient invalidations on Core NATS `controller_updates.<controller>.<client>`.
- `backend.controller_change`: Forwards validated context/control invalidations to existing browser WebSockets without copying Controller state.
- `backend.transport_restored`: Signals SDK reconnection on existing WebSockets so each browser reconstructs authoritative state without a monitoring timer.
- `backend.transport` / `subscribe_changes`: Establish the existing connection and a single transient subscription before authoritative browser readback, retrying failed subscription establishment on later requests.
- `NatsCommunicationBoundary._resume_acquisition_publication`: Preserves existing acquisition publication wakeup and optionally informs the GUI backend of SDK reconnection.
- `connected.refresh`: Reconstructs authoritative state on connection, explicit reads, relevant notifications and the controlling readiness cycle, preserving selective Protocol retrieval.
- `connected.reconcilePending` / `schedulePending`: Serialize event-triggered read-only outcomes for either control mode while retaining control-only bounded scheduling and navigation intent.
- `connected.pendingOutcomes`: Selects unresolved current-instance requests from existing Activity History without creating a second outcome store.
- `serviceActions.isControlling` / `reconcile`: Gate automatic Services work by current control and reuse authoritative refresh in the existing readiness cycle.
- `connected.readExperimentClock` / `changedExperiment`: Obtain a Session-time snapshot for a new/reconnected active Experiment estimate.
- `scientific-views.renderExperimentClock`: Interpolates estimated elapsed/remaining time locally without scientific transitions or network requests.
- `services-view.scheduleServicesRefresh` / `startServicesRefresh`: Maintain the single configurable controlling readiness/reconciliation schedule, defaulting to 60 seconds.
- `LiveObservationTests.test_observers_follow_lifecycle_without_control_or_idle_requests`: Exercises actual browsers, isolated authenticated NATS and production owners for passive observation, authority, coalescing, idle communication and lifecycle independence.
- `SessionConfig.error_evidence_location`: Optional historical roundtrip field; new Sessions need no destination and omit the absent field.

## Active Protocol reconstruction (Decision 460; implementation, independent verification pending)

The connected inventory correction hydrates the accepted Session's AcquisitionNodes
on attachment/reconnection and explicit takeover through existing bounded
`get_node_inventory` readback. It reuses `applyControllerSnapshot`'s exact accepted
declaration/reserved-node membership filter, not installed membership or readiness.
View Only performs this necessary reconstruction once, not general monitoring.
Connection, Controller instance, Session and control-generation fencing prevents
obsolete inventory from replacing current presentation. Missing/ambiguous ownership
remains unconfirmed; Controller admission is unchanged. Independent verification
and Decision 460 closure remain pending.

- `connected.refresh()`: Reconstructs current Session state and requests its missing initial node declarations through the existing inventory path without adding a polling cycle.
- `connected.refreshInventory(node)`: Hydrates declarations/parameter definitions within the current connection, Controller, Session and control generation, preserving owner-readiness separation.
- `protocol-setup.renderCapabilityPickers(step)`: Derives available capability identifiers from hydrated declarations at render time while preserving explicit saved Step requirements.

Accepted `SessionConfig.protocol_plan` retains the minimal ordered procedure;
Experiment descriptor `details.protocol_occurrence_id` associates actual executions.
Ingestor owns applicable non-execution decisions and compact retry fingerprints in
the existing recovery journal/checkpoint; Controller mediates NATS submission and
selective retrieval without retaining progression contents. Only applicable
decisions enter `SessionRecord.application_progression`; obsolete identities remain
only for Session-lifetime duplicate protection and are released with that binding.
Existing coordinated termination first fences progression intake; existing
preservation readback verifies inclusion before confirmation. These are developer
implementation descriptions, not independent validation, audit or closure.

- `InMemoryIngestor.submit_application_progression(session_id, decision, requester_id)`: Durably applies a new occurrence decision or confirms an exact prior identity without restoring superseded decisions.
- `InMemoryIngestor.read_application_progression(session_id, *, decision=None, requester_id=None)`: Returns current decisions after journal verification and optionally confirms an exact prior application submission without exposing superseded contents.
- `InMemoryIngestor.freeze_application_progression(session_id)`: Durably closes progression admission before coordinated Session termination.
- `InMemoryIngestor._replay_application_progression(record, session_id, current, identities)`: Validates/reduces recovery records into current decisions and compact duplicate fingerprints.
- `InMemoryIngestor._application_progression_identity(record, session_id)`: Shares exact decision validation and representation-sensitive identity fingerprints between intake and recovery.
- `Controller.submit_application_progression(decision, *, expected_session_id=None)`: Mediates owner acceptance under existing operation serialization and running/between-operations admission.
- `Controller.read_application_progression(*, expected_session_id=None, decision=None)`: Mediates current owner decisions or a selective retry lookup without Controller-owned progression state.
- `Controller._ingestor_participant()`: Resolves the Session's unique authoritative Ingestor for progression communication.
- `Controller.read_controller_state(*, instance_id, control, known_session_id=None)`: Returns authoritative current state, optionally omitting an already-known Session's fixed protocol plan.
- `session-context.activeProtocolPlan(state)`: Builds the minimal launch-time procedure without copying reusable catalog records.
- `session-context.applyApplicationProgression(state, readback)`: Applies an explicitly retrieved current progression projection to presentation without execution or advancement.
- `session-view.progressionMarkup(step, record)`: Presents authorized skip, scientific-reference satisfaction and clear controls for the selected occurrence.

`PersistentStorageManager.write_session_record(...)` and
`_session_record_from_evidence(...)` accept optional `application_progression=()`;
Ingestor supplies/verifies the applicable contents inside its existing preservation
boundary. Constructor signatures are unchanged.

## Communication payload simplification (implementation; verification pending)

Operational confirmations are projections of verified owner state, not archive
transfers. Initial/terminal preservation and closeout replies omit complete Session
Records, runtime evidence, compilation summaries and handoffs. Readback can compare
the Controller's expected configuration, terminal lifecycle and owned evidence at
the Ingestor; local rich readback and permanent scientific products are unchanged.
Request-content conflict checks reuse retained request keys without wire echoes.
Current timing/readiness and Controller projections omit unrelated accumulated
history. Saved-Session enumeration returns summaries; selected readback remains rich.
Collection replies carry one per-artifact representation in collection evidence.
Maintenance preservation retains its complete applicable request boundary for fresh
owner verification; replies confirm scoped accepted identities without echoing it.
Independent validation, audit and closure of this correction remain pending.

- InMemoryIngestor._closeout_confirmation(closeout, expected=None): Projects verified closeout and exact owner-side comparison of expected configuration, lifecycle and Controller evidence into a correlated operational confirmation.
- SynchronizationManager.read_synchronization_status(session_id): Returns current Session time and current per-node mapping/quality without accumulated scientific timing history.

**Decisions 456-457 software scope CLOSED:** Implementation, ICC independent
validation and Codex audit PASS at `6d304ba7ab3efa8f5df9d23d5e6aad623dc92318`;
see [evidence, correction history and limitations](validated_workflows.md#decisions-456-457-software-scope).
New streams use native InterestPolicy;
incompatible existing streams require a separate, unauthorized deployment transition.
Recipient-addressed shared result reception, transient owner reads, instance-scoped
collection rejection and durable actual collection outcomes are integrated with
checkpoint-qualified operational recovery. Checkpoint publication precedes crash-safe
journal replacement; ordinary continuation uses current required state rather than
reconstructing permanent archive history. Explicit archive integrity readback remains.
Existing-stream admission rejects expiry and evicting limits while retaining safe
native backpressure. No deployment conversion or historical-data migration is provided;
the older deployed server and actual distributed deployment remain unverified.

**Historical architecture synchronization (November 24, 2026):**
[Decision 456](architecture_decisions.md#decision-456-communication-retention-scientific-preservation-and-operational-recovery-have-distinct-lifetimes)
removes permanent Ingestor intake-audit requirements, qualifies universal journaling
and lifetime recovery reconstruction, and separates broker delivery retention from
scientific archives. Recovery journals/checkpoints/working state must retain what
is necessary for outstanding work and operational correctness, not completed
history solely for recovery. Descriptions below of existing audit compilation,
all-audit preservation checks, monthly-write verification and Decision 443
checkpoints describe current/historical implementation, not compliance with the
new amendment at that synchronization checkpoint; implementation status is above.
[Decision 457](architecture_decisions.md#decision-457-native-delivery-interests-and-selective-evidence-retention-bound-operational-recovery)
now settles the exact 14 persistent/six nonpersistent built-in assignments,
InterestPolicy, durable responsibility-scoped service consumers/non-durable GUI
consumers, recipient-addressed results, authoritative owner outcomes and removal
of historical broker-delivery/audit checks. Current recovery state and crash-safe
compaction use existing checkpoint boundaries; transient reads may use Core NATS.
Implementation planning and enforcement were pending at synchronization; the bounded
software implementation, validation and audit are now complete as recorded above.
Decision 457 Section 7 now clarifies that side-effect-free pre-admission collection
rejections use existing lifetime-scoped duplicate and instance protection, not
durable rejection history. Admitted collection outcomes remain durable.
Do not enable new retention before required interests and history-independent
operations exist; do not bypass current checks without an authorized correction.

**Current-status qualification (November 23, 2026):** Phase 16 operational
software scope is CLOSED as recorded in framework_milestones.md. M015, Q022,
Q024 and broader G5 remain OPEN. Earlier open-status statements within historical
implementation/closure notes describe those checkpoints, not the current phase status.

## gui/src/miceball_gui/static/ownership-presentation.js

- syncOwnershipPresentation(): Applies the existing confirmed browser ownership to editable controls while retaining independent disabled states and inspection/navigation access.

## GUI Integration Unit 2 (implementation; independent validation/audit pending)

- `ExternalControllerRequest` / `ExternalControllerResult`: Validate bounded Session Kill, service/timing reads, Stop/Kill/Cancel, framework shutdown and the six existing `SERVICE_RECOVERY_COMMAND_TYPES` with explicit target, administrator and owner authorization rather than arbitrary commands.
- `EXTERNAL_CONTROLLER_SESSIONLESS_OPERATIONS`: Shares request/result Session-scope validation so framework-scoped operations cannot diverge at their reply boundary.
- `Controller.kill_session(..., expected_session_id=None)`: Rechecks the selected Session under the existing closeout lock before forced closeout.
- `Controller.read_controller_state(...)`: Also projects existing timing interpretations and cleanup/preservation information without deriving new timing or release decisions.
- `NatsExternalSessionLaunchReceiver`: Projects configured membership and owner readiness, delegates exact-target maintenance and framework shutdown, and retains the existing browser fencing and request/outcome cache.
- `NatsExternalSessionLaunchReceiver.close(*, retiring_command_id=None)`: Joins admitted work except the exact self-retirement request or existing framework-shutdown task that is closing its own receiver.
- `NatsControllerCommunication.request_runtime_command(...)`: Also correlates the existing framework-scoped Stop/Kill/Cancel commands through the same fresh nonce and subscription teardown boundary.
- `NatsSynchronizationManagerCommunication`'s `read_session_time` response: Includes Session/source identity and retained `session_timing_evidence` for bounded external read-only projection.
- `ServiceMaintenanceInterface._diagnostic_payload()`: Also detaches operational-instance identity, the active maintenance attempt, dependency-release confirmation and existing durably accepted recovery authorizations for exact continuation selection; none proves OS exit.
- `_execute_maintenance_command(...)`: Preserves nonce and Controller-instance transport correlation for owner recovery results as well as ordinary maintenance replies.
- `services-view.serviceActions.refresh(id?, explicit=false)`, `maintain(operation, service, administrator_id, recovery=null)`, `canControl()` and `activityHistory()`: Bind existing Services controls and informative activity presentation to the shared connected request/outcome path without owning maintenance or control grants.
- `services-view.updateServices(services, notice)`: Repaints configured membership while retaining per-service Owner report disclosure choices and existing feedback unless explicitly replaced or invalidated.
- `services-view.startServicesRefresh()`: Enables the single configurable controlling-GUI readiness/reconciliation schedule with the Decision 461 default of 60 seconds.
- `connected.invalidateServiceConfirmation()`: Retains last-known reports while invalidating current confirmation and older in-flight projections after Controller/backend communication loss.
- `GUIIntegrationTests`: Adds public web/NATS coverage of status, Session Kill, blocked Stop/Cancel/Kill, takeover fencing, timing readback, self-retirement, receiver quiescence and complete framework shutdown with disk-backed simulated owners.
- `verifyMaintenanceBinding()`: Exercises production browser confirmation and exact-target Stop/Kill/Cancel dispatch with controlled transport, not live owner execution.
- `ExternalDependentRegistrationTransportTests.remote_retirement_workflow(...)`: Exercises disk-backed owner retirement over isolated real NATS, including delayed/lost confirmation, duplicates, preservation failure and transport interruption without replaying cleanup.

Developer verification: 28 targeted backend/schema/maintenance/recovery methods,
29 selected JavaScript tests, 17 GUI shell methods and two production-browser
workflows PASS. Final retirement and superseded-authorization checks were rerun
after their bounded changes. Two additional legacy authority-fixture failures
were reproduced against unchanged HEAD and are not repaired here. These are
developer checks, not ICC independent validation or audit.

Bounded retirement/diagnostic correction developer verification: five isolated
real-NATS transport methods, seven selected backend methods, four maintenance
methods, 17 GUI shell methods and one production-browser method PASS. The browser
checks persistent feedback, actual obligation snapshots, unknown-readiness
diagnostics and stale-owner response refusal. Five selected legacy tests still
fail (four authority-fixture errors and one retirement assertion); the same
failures reproduce with affected production modules and tests loaded from HEAD.
No independent validation, audit or closure is claimed for this correction.

Unit 1 remains CLOSED. Unit 2 is developer implementation, not independently
validated/audited or closed. Recovery selects existing durable owner authorizations;
actions without a supported exact scope remain visibly unavailable. No generic
recovery, abandonment or broker-claim clearing route is exposed. Q031 remains OPEN
for independent verification. Deployment and hardware validation remain deferred.

## GUI Integration Unit 1

**Status:** CLOSED within accepted software scope; independent full audit PASS at
`83ee000f885744e0486b5873acde5625a0d5b0d6`, no confirmed P0-P3 findings.
See [closure evidence and limits](validated_workflows.md#gui-integration-unit-1---software-scope-closure).
The developer results below retain their original evidence classification.

- `communication._validate_browser_context(context)`: Validates the optional connection identity, Controller instance and grant generation independently of cooperative human identity.
- `ExternalSessionLaunchRequest(..., browser_context=None)` and `ExternalControllerRequest(..., browser_context=None)`: Extend existing detached envelopes without changing legacy caller signatures; GUI mode requires connection context for every external request.
- `ExternalControllerRequest`: Also supports fixed Controller-state, non-executing outcome, Take Over/View Only and configured-node inventory operations without a selected Session.
- `Controller.browser_control(client_id, context, operation, *, instance_id)`: Owns the current browser holder/generation and admits new GUI work without cancelling already-admitted operations.
- `Controller.read_controller_state(*, instance_id, control)`: Projects detached accepted configuration, Session/Experiment state and lifecycle evidence without reconstructing live ownership from stored records.
- `NatsExternalSessionLaunchReceiver(..., browser_control_required=False)`: Reuses lifetime request/task/result ownership while enforcing configured GUI context, delegating grants to Controller and exposing non-executing outcome reads.
- `launch_independent_service(..., browser_control_required=False)`: Passes explicit GUI enforcement configuration to the original Controller receiver; the authoritative deployment loader validates the optional boolean and required external client.
- `miceball_gui.backend.create_gui_app(*, servers, controller_id, client_id, origin, timeout_s, catalog_path=None, max_request_bytes=1048576, **nats_auth)`: Serves the origin-checked shell, optional explicit durable GUI catalog and backend status separately from the shared external NATS command client.
- `miceball_gui.backend.main()`: Implements the separately packaged `miceball-gui` startup command with explicit deployment connection/binding settings.
- `miceball_gui.backend._ConnectedShell` and its HTMLParser callbacks: Preserve original presenter entry points, mark connected mode and append one connected binding entry without duplicating HTML or workspace construction.
- `static/connected.js`: Binds original controls to the existing backend, projects Controller readback, adapts actual node inventory and explicit preparation, and reconciles pending outcomes without lifecycle replay.
- `connected.recordActivity(operation, source, status, error)`: Adds one page-local informative action to the existing outcomes collection, without persistence or scientific authority.
- `connected.updateActivity(entry, changes)`: Updates that same action and browser-local observation time through submission and existing non-executing reconciliation.
- `connected.actionRefusal(entry, reason)`: Records an actual local admission refusal without sending a command or altering framework state.
- `connected.noteConnectionLoss(reason)`: Records a confirmed-to-unconfirmed connection transition once, without logging routine polls or changing reconnect policy.
- `connected.localAction(operation, action)`: Records preparation failures and passes the same activity entry to command submission.
- `connected.sessionLaunchParameters()`: Builds the existing launch payload from typed preparation controls and validates required identity, device, capability, storage and synchronization inputs for both Setup feedback and launch submission.
- `activity-history.recordExperimentCompletions(snapshot)`: Projects Controller-confirmed autonomous Experiment completion into existing page-local activity outcomes, deduplicated by Controller instance, Session and lifecycle sequence.
- `ConnectedFunctionalCorrectionTests.check_workflow(protocol)`: Uses existing disposable Controller, real NATS/backend and catalog fixtures to verify connected preparation, autonomous completion feedback, repeat editing, fixed configuration and Device Validation working-value authority through ordinary browser controls.
- `gui/tests/test_connected_functional_corrections.mjs`: Executes the connected Protocol/Free Mode correction workflows in both themes and desktop/narrow navigation without simulated successful transport.
- `activity-presentation.activityPresentation(entry)`: Produces concise readable feedback and local observation time without exposing correlation data or changing the retained result.
- `static/connected.css`: Adds narrowly scoped connection/inventory indicators and unavailable output contents without restyling the approved workspaces or controls.
- `session-context.applyControllerSnapshot(state, snapshot)`: Detaches authoritative Session/Experiment readback, fixes newly observed executed attempts even when first seen after completion, matches declarations to unique reserved-node inventory and reconciles monitoring independently of preparation selection and descriptor order.
- `protocol-demo.connectedMode`: Reads the shared shell marker once to select fixture data or empty connected preparation and supported operation categories.
- `protocol-setup.renderSetup()`, `session-view.renderSession()`, `parameters-view.renderParameters()`, `scientific-views.renderExperiment()`: Refresh the original shared workspaces from local preparation or Controller-derived context while keeping one set of operational handlers.
- `services-demo.createServicesDemo(connected=false)` and `storage-demo.createStorageDemo(connected=false)`: Supply unchanged demonstration fixtures or explicitly unknown/empty connected presentation data without executing unsupported operations.
- `ConnectedPresentationTests`: Reuses existing disposable Controller/NATS fixtures to run real browser interactions and compare the committed original demonstration with connected rendering in both themes and supported viewport sizes.
- `ConnectedPresentationTests.test_shared_presentation_and_controller_actions_in_browser()`: Exercises original controls for acquisition, canonical output readback, an outputless repeat, control takeover, Stop, expiry, release/reuse and reconnect, retaining optional screenshot/manifest evidence outside source files.
- `ConnectedFeedbackTests`: Renders the existing backend shell and disconnected demo on disposable web servers with controlled WebSocket outcomes, without contacting deployment services.
- `ConnectedFeedbackTests.test_services_and_inventory_feedback_in_browser()`: Checks Services/inventory feedback and request guards plus shared disabled-button appearance, readable contrast, fieldset inheritance, View Only controls and enabled-state restoration across themes.
- `ConnectedFeedbackTests.test_activity_history_in_browser()`: Runs the focused page-local activity workflow separately using the same disposable browser/backend fixture.
- `ConnectedFeedbackTests._check_feedback(activity_only)`: Reuses disposable public configuration/inventory inputs and server/browser setup for either bounded rendered workflow.
  It also checks framework-produced quoted/metacharacter device identities remain inert and unchanged through participant selection and outgoing Experiment configuration.
  Session summary checks cover populated/empty fallbacks in both modes, working/executed values and escaped parameter text without changing outgoing overrides.
  Its rendered `verifyRenderingSafety()` workflow checks all three external bound sources, hostile inventory/readback/error text, exact outgoing values, executed read-only controls and View Only across both themes and representative viewport sizes.
- `verifyConfigurationIntegrity(browser, origin, fixture, section)`: Exercises production Session/Experiment presenters against independently specified Python configuration models, checking exact key/value handoff, canonical scientific-output readback and repeat deselection, explicit defaults/nulls and refusal without replay of unsupported numbers.
- `verifyActivityHistory(browser, origin, fixture, section, directory)`: Exercises public GUI controls for readable page-local activity, local/backend/Controller failures, pending/uncertain reconciliation without replay, Session/Experiment authority, navigation, reload and theme rendering using controlled transport.
- `verifyExperimentReconnection(browser, origin, fixture, section)`: Checks framework-produced completed/running readback across disconnection and fresh observation, exact monitored duration/overrides and independent unsent preparation without lifecycle requests.
- `test_connected_state.mjs`: Exercises connected preparation, detached accepted/executed readback, unavailable associations and refusal of demonstration execution in connected context.
- `GUIIntegrationTests`: Uses actual web/WebSocket requests, restricted external NATS, authority-registered participant NATS, disk-backed owners and a simulated camera to exercise Unit 1 without production deployments.
- `GUIIntegrationTests.backend()/browser()/message()/completed()/take()/launch_parameters()`: Compose disposable browser-facing public workflows with explicit test deployment inputs and non-executing outcome polling.
- `GUIIntegrationTests.test_browser_session_workflow_and_takeover()`: Checks two-browser admission, immutable readback, Session start/Normal Stop/release and successive launch.
- `GUIIntegrationTests.test_identity_namespace_origin_and_nonexecuting_lookup()`: Checks origin/identity refusal, shared-client isolation, actual inventory, unsupported routes and unknown outcome readback without execution.
- `GUIIntegrationTests.test_backend_restart_does_not_restore_control_or_replay()`: Reconnects a new backend/browser to the same Controller and requires explicit takeover.
- `GUIIntegrationTests.test_admitted_experiment_survives_takeover_while_waiting_for_lifecycle_lock()`: Preserves an admitted Experiment across takeover/disconnect and checks artifacts and duplicate/conflicting requests.
- `GUIIntegrationTests.test_lost_reply_is_uncertain_and_lookup_does_not_repeat_launch()`: Drops an actual NATS reply and verifies non-executing outcome recovery and one launch execution.
- `GUIIntegrationTests.test_preservation_failure_blocks_release_and_explicit_retry_reuses_cleanup()`: Injects Stage A persistence failure through the GUI route and checks blocked release, explicit recovery and no repeated completed cleanup.
- `GUIIntegrationTests.test_controller_reconstruction_reports_new_lifetime_without_session_recovery()`: Reconstructs the Controller owner and verifies unknown old outcomes, lost live binding and retained initial metadata, not physical crash recovery.
- `GUIIntegrationTests.test_concurrent_takeovers_fence_new_work_and_explicit_view_only_relinquishes()`: Checks single-holder concurrency, explicit relinquishment and truthful failed launch.
- `BackendOfflineTests.test_page_and_bounded_uncertainty_without_operational_broker()`: Verifies the shell serves without a broker and initial transport admission returns bounded uncertainty rather than simulated readiness.
- `BackendOfflineTests`: Exercises real HTTP/WebSocket availability independently of the optional broker workflow fixtures.
- `DeploymentConfigurationTests.test_gui_browser_control_requirement_preserves_explicit_controller_client()`: Validates explicit guarded GUI deployment while rejecting nonboolean flags and missing external identities.
- `confirmStop(kind, initiateStop, description=..., labels={})`: Reuses one presentation-only confirmation gate for Stop or labeled Session release without owning execution state.

Existing CLI envelopes remain compatible; configuring `browser_control_required=true`
closes the unscoped route for the selected GUI backend client. Q029/Q030 remain OPEN.
New live state/outcome/inventory reads do not retain historical snapshot caches;
mutating operation identity, pending tasks and outcomes reuse the existing cache.
The following historical implementation report did not itself establish independent
validation, audit or closure; the subsequent closure is referenced above.
Presentation-preservation correction developer verification: 80 JavaScript tests,
26 backend/shell methods and one rendered browser workflow PASS. The browser workflow
captured 127 comparison screenshots at 1440x1000 and 800x900 in both themes, using
disposable owners and an isolated broker. These checks do not establish independent
validation, audit, hardware or deployment acceptance.
Developer verification: 41 focused Python methods PASS (backend workflows, request
models, deployment loader and GUI shell), plus one separately run targeted
preservation-failure regression PASS; five selected JavaScript Stop/navigation
tests PASS and connected-entry syntax check PASS. Developer browser checks used
disposable simulated-device owners over isolated real NATS for launch/start/Normal
Stop/release and reconnect/View Only, plus disconnected presentation in both themes.
No physical hardware, deployed broker, cross-machine or physical crash claim is made.

## src/lab_sync_acquisition/controller_authority.py

- OccupiedControllerClaim(snapshot): Carries an authoritatively inspected occupied claim after definitive failed CAS, remaining compatible with the SDK occupied-key exception type.
- NatsCommunicationBoundary._permit_recovered_controller_acquisition(snapshot): Reopens only the matching definitively refused acquisition after startup confirms existing authorized manual recovery; never resets uncertain acquisition.
- service_startup._recover_occupied_controller(boundary, snapshot, *, timeout_s, report, nats_auth): Obtains explicit terminal attestations and reuses existing conditional claim recovery before ordinary acquisition resumes.

- ControllerClaimSnapshot: Carries the exact inspected installation claim scope, Controller operational-instance ID and KV revision for conditional manual recovery.
- open_controller_claim_store: Reuses account and persistent non-expiring KV verification for acquisition, inspection and service registration.
- controller_independent_command: Identifies existing informational, explicitly administered and service-owned traffic that does not require Controller operational admission.
- ControllerCommandAdmission: Serializes volatile Controller recognition and receiving-side command admission under the service owner's existing admission lock.
- ControllerCommandAdmission.register: Verifies current claim and receiving-instance identities and rejects stale or conflicting registration commands.
- ControllerCommandAdmission.admit: Rejects unregistered or superseded Controller operations while preserving previously admitted work.

## Q024 Package 1 additions to existing interfaces

- NatsCommunicationBoundary.configure_controller_authority: Configures the explicit shared installation claim scope and bounded request window for a receiving service.
- NatsCommunicationBoundary.inspect_controller_claim: Returns an occupied exact owner/revision snapshot after account and durable-storage verification.
- NatsCommunicationBoundary.clear_controller_claim: Conditionally clears only the inspected claim after explicit operator authorization and independently verified termination attestation.
- NatsCommunicationBoundary.register_controller: Obtains fresh receiving-lifetime readback and current Controller registration acknowledgment before dependent dispatch.
- NatsCommunicationBoundary._receive_authorized_command: Admits addressed commands before existing handlers and duplicate-result caches, retaining admitted lifetime context across awaits.
- _logical_command: Removes delivery-lifetime metadata while retaining Controller ownership in logical command history.
- ServiceMaintenanceInterface._require_controller_dispatch: Applies existing closeout admission to dispatch while permitting the owning shutdown coordinator.
- RuntimeCommandMessage: Carries optional issuer, Controller-instance, claim-revision and receiving-lifetime metadata alongside the existing logical command.
- RuntimeCommandResultMessage: Preserves originating Controller-instance correlation so a replacement cannot accept an earlier owner's operational result.
- recover_controller_claim: Implements the terminal inspection/conditional-clear workflow without inferring process termination or automatically recovering authority.

## Q024 Slice 1 Controller Exclusivity - Bounded Closure

Decision 436 claim acquisition/admission and conditional post-retirement release
are CLOSED within software scope at audited commit
`acdf7a02613fea63df730da52ddf8aa12b1cf3a3`, after focused developer testing,
independent ICC manual validation and separate Codex audit PASS with no confirmed
P0-P3 findings. The [validation record](validated_workflows.md#q024-slice-1---controller-exclusivity-claim-and-operational-admission)
preserves the initial FAIL and corrected P1 coordinator quiescence/P2 deletion-proof
reconciliation. Existing entry points below implement these boundaries; this
closure changes no API. Persistent shared authority storage and verified durability
are deployment prerequisites; bounded KV proof retention can fail closed after
overwrite (depth two covers one replacement acquisition). This is not deployment
certification. Package 1 manual recovery and service-side registration/supersession
are now CLOSED at `994119f6ece36172c28456c51b4b6cd7565c9d8e`, after developer tests,
independent ICC live-JetStream validation and independent Codex re-audit PASS.
See the [validation record](validated_workflows.md#q024-package-1---controller-replacement-authority).
Package 2 is now CLOSED as recorded below. Q024 remains OPEN for deferred
Decision 435 and broader Decision 353 retirement beyond redundant working copies.

## Q024 Package 2 - Bounded Closure

Service-owned terminal disposal, redundant archive working-copy cleanup and
durable interrupted monthly-write recovery are CLOSED within audited software
scope at `509eab34248227eb565f9346c4c8cf12d9140ca1`. The filesystem-alias P2
was corrected and independently re-audited PASS with no confirmed P0-P3 findings.
Earlier ICC validation passed 64 local assertions; additional ICC correction
validation was explicitly **SKIPPED, not PASSED** by user authorization. The final
re-audit passed 51 assertions plus four W071 regression methods. See the
[closure/exception record](validated_workflows.md#q024-package-2---service-owned-disposition-and-monthly-recovery)
for scope, TOCTOU, symlink-privilege and deployment limitations. Q024 remains OPEN;
general maintenance-history/memory retirement is not implemented by this closure.

## gui/src/miceball_gui/static/storage-demo.mjs

- `createStorageDemo`: Creates explicitly fictional page-local Storage fixtures and independent selection sets.
- `visibleStorageSessions`: Filters Storage fixtures by exact cooperative owner or existing administrator mode.
- `selectCollection`: Adds or removes a visible whole Session from the collection bucket.
- `selectDeletion`: Selects original scientific-file scope for one Experiment or all Experiments of a Session.
- `storageSelection`: Resolves the current visible collection or deletion selection for review.
- `storageHistory`: Filters fixture history by ordinary terms or canonical/ISO Session dates, status and the completion-based 30-day default without changing stored records.
- `deletionReview`: Determines whether a deletion selection needs explicit loss acknowledgment before proceeding with its local preview.

## gui/src/miceball_gui/static/storage-view.js

- `sessionBrowser`: Presents expandable fictional Sessions and inspection-only recording information with workspace-specific selection controls.
- `collection`: Renders the Session bucket, conditional-deletion option and unavailable collection/capacity readback.
- `deletion`: Renders independent Experiment/Session original-file deletion selection and scope explanation.
- `history`: Renders searchable fictional collection history without authoritative query integration.
- `renderStorage`: Repaints the Storage workspace using current cooperative visibility and page-local selections.
- `openReview`: Opens selection confirmation without submitting collection or deletion requests.

## gui/src/miceball_gui/static/connected-storage.js — G5 integration (independent verification pending)

- `installConnectedStorage(operations)`: Binds existing Storage controls to Controller-owned readback and explicit whole-Session collection with an unchecked per-review optional deletion request, exact scope and risk acknowledgment, without a persistent GUI registry.
- `renderConnectedStorage()`: Presents historical Session records, owner-reported eligibility, artifact details, capacity and distinct request outcomes using existing Storage styles.
- `syncConnectedStorage()`: Invalidates projections and selections when Controller/control or cooperative operator context changes.
- `invalidateConnectedStorage()`: Marks last-known historical information unconfirmed after transport or Controller confirmation loss.
- `refreshConnectedStorage()`: Refreshes retained request outcomes separately from historical Sessions and capacity, without executing collection or using history as command-success proof (developer correction; independent validation and audit pending).
- `inspectSession(id)`: Requests existing Session/source-owner detail readback while retaining historical records when source detail is unavailable.
- `collectionLabel(row)`: Separates archived collection outcomes from per-artifact verification rather than treating Session completion as collection.
- `ConnectedStorageTests.test_historical_collection_in_browser`: Exercises production-browser discovery, inspection, selection, explicit collection, failures, uncertainty, authority and reconnect using controlled responses.
- `GUIIntegrationTests.test_historical_storage_readback_and_explicit_collection_use_existing_owners`: Exercises the GUI WebSocket, real isolated NATS owners, recorded ownership and durable saved-Session collection while preserving original Session Records.

The bounded Store presentation/optional-deletion batch reuses existing primary
button styling and the collection request's structured `deletion` field. Each
review defaults to preserving originals; final confirmation captures whole-Session
scope and a fresh deletion operation ID only after warning acknowledgment.
Controller, StorageManager and AcquisitionNode/LocalStorageManager retain all
verification, authorization, preservation and deletion ownership. Activity feedback
separates successful collection from confirmed or unconfirmed deletion; outcome
recovery retains original collection/evidence/deletion identities and never
executes either operation. Independent validation/audit and physical deployment
verification remain pending, separately from the earlier collection correction.
- `CollectedOriginalDeletionTests.collect_through_controller`: Exercises scoped collection and optional deletion through isolated real NATS, confirmed Controller authority and durable disposable scientific fixtures with simulated SSH/SFTP.
- `CollectedOriginalDeletionTests.deletion_request`: Supplies explicit whole-Session deletion scope and confirmations for the owner-workflow fixture.
- `CollectedOriginalDeletionTests.check_missing_deletion_confirmation`: Verifies that either absent authorization confirmation preserves the exact original despite successful collection.

## gui/src/miceball_gui/static/artifact-destinations.js

- `destinationManagementMarkup`: Presents StorageManager-provided destinations and Administrator management controls without owning their configuration.
- `installArtifactDestinations`: Replaces connected Setup's text declaration with an approved selector and binds management forms to existing Controller operations.
- `refreshArtifactDestinations(explicit = false)`: Obtains current approved choices through Controller readback, retains preparation selections and records one pending-to-result activity for each explicit refresh while background reads remain transition-deduplicated.
- `syncArtifactDestinations`: Synchronizes selection immutability and management availability with confirmed Controller context.
- `invalidateArtifactDestinations`: Marks retained destination information unconfirmed when Controller confirmation is lost.
- `selectedArtifactDestination`: Returns the selected approved identity for launch or reports missing, disabled or invalid selection without fallback.

## gui/tests/test_artifact_destinations.py and test_destination_initialization.mjs

- ArtifactDestinationGuiTests: Exercises destination transport and production-browser behavior, including delayed/failed catalog startup, explicit refresh outcomes, background deduplication and catalog hydration after reconnect.

## gui/src/miceball_gui/static/activity-history.mjs

- `activities`: The existing informative page-local outcome collection, shared by early catalog loading, local actions and connected commands.
- `recordActivity`: Retains a consequential attempt with its browser-local observation time and notifies the existing Services presentation.
- `updateActivity`: Updates the same retained outcome during submission and reconciliation without creating a second attempt.
- `recordLocalActivity`: Records local action success, failure or uncertainty using the existing GUI action signature.
- `recordActivityTransition`: Records readback loss/recovery transitions without repeated polling failures or routine successful-read noise.
- `recordInvalidControl`: Records a committed native form-validation failure without logging each keystroke or repeatedly reporting the same invalid value.

## gui/src/miceball_gui/static/services-view.js — Storage visibility reuse

- `servicesAdministrator`: Reports the existing client-wide Administrator mode shared by Services, Storage and Parameters.
- `servicesAdministratorName`: Returns the once-entered client-local administrator identity without granting Controller ownership or operation authorization.
- `renderAdministratorMode`: Synchronizes the single header selector, global mode indication and workspace tint with the existing mode state.
- `exitAdministratorMode`: Clears the client-wide mode and identity, dismisses administrative dialogs and updates applicable tabs.

## gui/src/miceball_gui/static/parameters-view.js — Administrator settings

- administrativeParameters(form): Reads and validates the existing typed administrator draft for submission or metadata reconciliation without changing its saved revision.

- `renderSynchronizationSettings`: Reuses the Parameters section for installation defaults, retaining the same form/draft and captured revision through refresh and scientific context changes.

## Decision 422 External Controller Lifecycle (Implementation; Independent Validation Pending)

The original launch-only boundary is preserved. The authorized bounded extension
adds seven lifecycle operations in `EXTERNAL_CONTROLLER_OPERATIONS`, delegating to the
same Controller without a CLI, combined recording command or physical G5
validation. Independent deployment validation and separate audit remain pending.
Controller startup enables reception only when deployment-local
`external_client_id` is explicitly configured. Existing configurations remain
disabled and valid without that optional Controller-only field.

Requests use Core NATS request/reply on
`controller_external.CONTROLLER_ID.CLIENT_ID.OPERATION`, disjoint from
participant/maintenance JetStream subjects. The deployment must authenticate
clients at the broker and permit only the designated testing client to publish
to the exact authorized operation subjects; the Controller subscribes and replies
to request inboxes. Broker ACLs must include the added operations explicitly.
Payload client IDs are routing/correlation data, not authentication. Configuring
`external_client_id` alone does not install or prove broker permissions.

The caller retains its request ID. The initial response can be `pending`; an
explicit identical request retrieves pending or the recorded terminal outcome.
Timeout/missing/malformed replies return `uncertain`, never automatic retry or
Controller cancellation. Request history is in-memory for this service lifetime
only, with no automatic cross-restart replay or outcome-recovery guarantee.
All operations share one request-ID namespace, including launch. After a recorded
failure, an explicit execution retry uses a new external request ID while
preserving existing owner command progress and collection evidence identities.
Session-bound operations validate the expected binding at existing admission
points, including after Experiment-lock waits. Saved collection instead targets
an explicit saved Session, even after release or while another Session is active.
New-work admission is distinct from cleanup/closeout admission.

**Collection/release correction (independent validation pending):** The initial
workflow exposed a full archive/intake equality comparison in Ingestor release
and maintenance that rejected valid Stage B evidence. Both now compare the
Ingestor-origin acquisition evidence and exact intake audit, retaining complete
StorageManager preservation validation and all journal/handoff/release guards.
Acquisition-only archives without provenance retain whole-archive equality.
Disk-backed tests cover both collection/release orders, subsequent Session reuse,
damaged products and interrupted Stage B persistence. No ordering change or
StorageManager persistence algorithm change is introduced.

- communication.ExternalSessionLaunchRequest(controller_id, client_id, request_id, selections, config_parameters, scientific_outputs): Validates a plain-data launch request without allocating a Session or changing runtime command models.
- ExternalSessionLaunchRequest.to_dict()/from_dict(data): Serialize detached request data and reject malformed envelopes.
- communication.ExternalSessionLaunchResult(controller_id, client_id, request_id, status, outcome=None, error=None): Carries pending, succeeded, failed, rejected or client-side uncertain outcomes; successful Session identity is in outcome.details.session_id.
- ExternalSessionLaunchResult.to_dict()/from_dict(data): Serialize detached results and validate outcome shape and successful launch proof.
- nats_communication.NatsExternalSessionLaunchClient(boundary): Uses an existing connected NATS boundary without constructing a Controller or owning lifecycle execution.
- NatsExternalSessionLaunchClient.request_launch(request, *, timeout_s): Submits one caller-identified request and checks response correlation without automatically retrying.
- communication.EXTERNAL_CONTROLLER_OPERATIONS: Lists the supported lifecycle, accepted-configuration and Q034 Storage operations and their Controller result names, without arbitrary remote method invocation.
- communication.ExternalControllerRequest(controller_id, client_id, request_id, operation, session_id, parameters): Validates explicit operation parameters, expected Session/Experiment identity and existing scientific configuration models without accepting service collaborators.
- ExternalControllerRequest.to_dict()/from_dict(data): Preserve detached operation parameters and reject extra fields or unsupported operations.
- communication.ExternalControllerResult(controller_id, client_id, request_id, operation, session_id, status, outcome=None, error=None): Associates the existing Controller outcome with its external operation and Session, preserving failed, rejected, pending and uncertain distinctions.
- ExternalControllerResult.to_dict()/from_dict(data): Serialize strict operation results and reject wrong-operation or false-success outcomes.
- NatsExternalSessionLaunchClient.request_operation(request, *, timeout_s): Requests one allowed operation and validates Controller/client/request/operation/Session correlation without replaying after timeout or restart.
- nats_communication._external_operation_result(request, status, outcome=None, error=None): Shares result construction while preserving the original launch wire format and distinct Session-operation envelope.
- nats_communication.NatsExternalSessionLaunchReceiver(boundary, controller, *, communication, maintenance, client_id, participants, result_window_s): Retains shared request identity, pending tasks and results while delegating the fixed operations to the existing Controller under operation-specific maintenance admission.
- NatsExternalSessionLaunchReceiver.start(): Owns the fixed external operation subscriptions, including partial/interrupted setup, independently of maintenance subscriptions.
- NatsExternalSessionLaunchReceiver.close(): Closes external admission, reconciles subscription teardown and joins owned operation work without cancelling it on client disconnection.
- tests.test_external_session_launch.ExternalLaunchModelTests: Checks invalid request envelopes and rejects unsupported successful outcomes.
- tests.test_external_session_launch.ExternalLaunchTests: Exercises real restricted local NATS, original-owner launch, duplicates, conflicts, pending outcomes, client interruption, rollback, production wiring and receiver cleanup with existing simulated participant transport and disk-backed owners.
- tests.test_external_controller_lifecycle.ExternalOperationModelsTests: Rejects unsupported operations, invalid parameters and wrong-operation successful results.
- tests.test_external_controller_lifecycle.ExternalLifecycleTests: Exercises external lifecycle requests over restricted local NATS with real HDF5/intake/preservation owners and controlled participant/SFTP transport, including expiry, early stop, failures, queued identities, release and repeated Sessions.
- Controller._require_session(*, expected_session_id=None): Reuses the binding guard to reject an explicitly mismatched Session at lifecycle admission, without changing callers that omit the optional constraint.

## Q034 Slice 2 Storage Backend (CLOSED Software Scope)

**Status: CLOSED within independently validated software scope**, at audited
commit `502686f726e6e13553e93ba01fb3173cab819175` under Decisions 431-434.
ICC accepted final-correction developer verification (11 passing methods), user-run
independent IPython validation (23 PASS, 0 FAIL across two runs), and separate
Codex adversarial audit PASS (86 assertions across eight workflows; no confirmed
P0-P3 findings). All four deletion proof/scope/replacement/path findings are
resolved. See the [validation and correction record](validated_workflows.md#q034-slice-2---storage-backend)
for evidence and limits. Q034 and Storage GUI integration remain OPEN/deferred.

Constructors of Controller, AcquisitionNode, LocalStorageManager,
PersistentStorageManager, ExternalControllerRequest/Result and the NATS
client/receivers are unchanged. The external operation allowlist adds
`read_storage_sessions`, `read_storage_session` and `delete_original_artifacts`.
Only enumeration uses `session_id=None`; all other Storage operations identify
the original Session. Request parameters carry `experimenter_name` and a boolean
`administrator_mode`; `client_id` remains routing data. Recorded ownership is
the accepted `session_parameters["experimenter"]` string; absent, non-string or
contradictory historical ownership requires administrator mode, not inference.

- Controller.read_storage_sessions(*, communication, storage_participant, result_window_s, experimenter_name, administrator_mode): Enumerates StorageManager-owned historical candidates with authoritative cooperative ownership filtering and capacity readback.
- Controller.read_storage_session(session_id, *, communication, storage_participant, participants, result_window_s, experimenter_name, administrator_mode): Combines authorized persisted Session/Experiment/collection/deletion history with scoped node inventories and current matching Controller context without rebinding a Session.
- Controller.delete_original_artifacts(session_id, *, communication, storage_participant, participants, result_window_s, experimenter_name, administrator_mode, operation_id, experiment_ids, confirmed, warning_acknowledged, retry_of=None, policy="manual"): Coordinates explicit Experiment-list or entire-Session original deletion under the existing operation lock and requires exact evidence preservation before success.
- Controller._require_storage_operator: Checks cooperative request context against the recorded Session owner without treating NATS routing identity as a person.
- Controller._read_storage_session_owner: Obtains fresh scoped authoritative metadata before ownership-sensitive work.
- Controller._read_original_owners: Reads registered original owners and explicitly reports missing/unconfirmed nodes without inventing inventories.
- Controller._delete_original_artifacts: Shares manual and optional post-collection deletion, rejects unconfirmed identities before filtering, and selects by authoritative manifest Experiment IDs without interpreting remote paths.
- Controller._collect_saved_session_artifacts_remote: Retains scoped StorageManager collection/proof validation and distinguishes unavailable or invalid confirmation from a confirmed owner failure, preserving stable Session/evidence/command identity (developer correction; independent validation and audit pending).
- AcquisitionNode.read_storage_history(*, session_id): Reads historical exact-original inventory, capacity and durable deletion operations without device preparation or Session rebinding.
- AcquisitionNode.delete_original_artifacts(*, operation_id, request): Applies current node participation/cleanup safety under its existing reservation lock and delegates physical deletion to LocalStorageManager.
- AcquisitionNode.deletion_evidence(*, session_id=None): Reconstructs stable persistent framework-scoped evidence from durable local operation records, including after restart.
- LocalStorageManager.read_deletion_operations(root_path, acquisition_node_id, *, session_id=None, required_filesystem=None): Checks optional backing identity before reading admitted per-file history and reconciling pending originals without automatic retries.
- LocalStorageManager.delete_original_artifacts(root_path, acquisition_node_id, *, operation_id, request, required_filesystem=None): Verifies concrete original and operation-record filesystems, preserves durable intent/outcomes and never repeats physical execution for a duplicate operation ID.
- local_storage._deletion_record_path(root, operation_id, required_filesystem=None): Validates operation identifiers and contains/verifies operation-record paths before access.
- local_storage._write_deletion_record(path, record, *, initial=False, required_filesystem=None): Verifies intent/temporary/outcome destinations before directory creation, preserving existing fsync, atomic replacement and readback.
- local_storage._sync_deletion_directories: Confirms local operation-file directory entries where supported, shared by writes and duplicate-outcome durability confirmation.
- local_storage._read_deletion_record(root, node_id, path, required_filesystem=None): Checks concrete backing identities while validating durable scope, file identities and outcomes without inventing success.
- local_storage._validate_deletion_request: Shares existing Session/Experiment selection, cooperative operator, confirmation and policy validation between admission and retained-record checks.
- local_storage._deletion_inventory_scope(root, node_id, request, required_filesystem=None): Uses guarded cross-Session inventory to establish the complete local subset and reject changed, unavailable or incomplete targets.
- local_storage.validate_deletion_operation(record, *, manifests=None): Checks complete admitted-target and per-file outcome coverage, optionally against an independently obtained exact inventory, without claiming physical success.
- local_storage.validate_deletion_evidence(message): Checks the complete operation payload, original producer/framework scope and existing content-derived evidence identity before intake, preservation or historical archive confirmation.
- PersistentStorageManager.list_storage_sessions(): Enumerates candidate identity, ownership, eligibility, collection summaries and capacity while leaving configuration and histories to selected Session readback.
- PersistentStorageManager.read_storage_session(session_id): Cross-checks accepted ownership/configuration and reads Experiment records, collection outcomes/progress and validated monthly deletion evidence without collection or recovery.
- PersistentStorageManager.confirm_collected_originals(session_id, manifests): Checks exact durable handoff coverage, archived collection outcomes and current verified global files before conditional deletion.
- NatsAcquisitionNodeCommunication._execute_storage_command: Routes scoped historical/deletion commands and confirms exact framework evidence through existing Ingestor preservation, retaining local outcomes on missing replies.
- tests.test_storage_backend.StorageBackendTests: Exercises actual disk-backed owners over existing controlled NATS transport for ownership, exact deletion, aliases, uncertainty, retries, restart history and maintenance retention.
- tests.test_storage_backend.StorageBackendTests.connect_storage_transport: Reuses the isolated broker fixture with the existing disk-backed owners for distributed scope, duplicate-proof and partial-retry regressions.
- tests.test_storage_backend.StorageBackendTests.test_experiment_selection_is_independent_of_remote_path_conventions: Exercises Windows/POSIX diagnostic paths under opposite Controller path semantics with single-, multi-Experiment and whole-Session requests over isolated NATS.
- tests.test_storage_backend.StorageBackendTests.test_unknown_or_inconsistent_experiment_scope_blocks_every_node: Ensures a missing, malformed or inconsistent manifest Experiment identity prevents deletion on both the affected and otherwise valid nodes.
- tests.test_storage_backend.CollectedOriginalDeletionTests: Exercises HDF5 collection proof, conditional deletion, corrupted copies and preservation of global copies and historical products.
- tests.test_storage_backend.StorageExternalModelsTests: Checks shared-client operator context and strict external Storage request/result identity.

Deletion records reside under the configured local root's `deletion_operations/`;
they are administrative metadata, never scientific deletion targets. Durable
per-file outcomes, current presence, publication, intake and monthly preservation
are separate. New linked retry IDs require fresh admission and cannot expand the
original targets. Session participation/cleanup and unresolved closeout remain
protected. Existing Slice 1 alias reconciliation is retained across Sessions.
All Controller-to-service operations use NATS; Ingestor/StorageManager retain
their existing shared process and independent persistence responsibilities.

The bounded post-audit correction keeps global `experiment_ids` unchanged and
adds each node's exact `artifact_manifests` to the existing internal deletion
request and durable intent. Standalone owner calls derive that list from the
same inventory. Every selected original has an outcome, including previously
confirmed deletions carried into a linked retry without another unlink.
Controller checks returned operation/request/producer identity, full local
coverage and physical-outcome durability separately from intake/archive flags.
Ingestor and StorageManager reuse the same payload/evidence checks at their
independent receiving and persistence boundaries. Records lacking complete
admitted-target proof remain unconfirmed; no migration, repair or destructive
reconciliation is performed. Public lifecycle signatures and external request
parameters are unchanged. Independent validation and the final audit have passed
within the software boundaries recorded above, not deployment certification.

Collection remains whole-Session. Optional `deletion` parameters explicitly select
its Experiment/Session scope, operation identity, confirmation and warning
acknowledgment; omission performs no deletion. Conditional deletion requires
`verified` exact-original collection proof, so `copied_unverified` artifacts do
not qualify. Manual deletion has no collection prerequisite. Readback exposes
existing pending requests and confirmed per-file outcomes, not fabricated live
transfer percentages. The 30-day collection-history presentation filter and
Storage GUI integration remain deferred; history is not discarded by the backend.

Slice 2 is CLOSED; broader Q034 remains OPEN for GUI integration and remaining
deployment validation. Cross-platform paths were emulated, not exercised on a
Linux Controller with Windows nodes. No hardware/cross-machine validation is
claimed; SSH transport was simulated and owner reconstruction does not establish
actual process-crash or power-loss recovery. No exhaustive concurrency or unrelated
lifecycle regression claim is made. Decisions 431-434 are not fully implemented
by this backend closure; their architecture and historical records are unchanged.

## Q008 Session Metadata (Decision 424; Implemented, Audit PASS, Deployment Validation Pending)

Session launch now requires scoped NATS confirmation of the complete accepted
configuration in the existing initial Session Record before success. Ingestor
delegates to its paired StorageManager; durable exact readback is distinct from
write acknowledgment, terminal preservation and release. Initial records remain
separate from final records/Evidence Archives. Failed launches retain existing
Decision 420 cleanup; interrupted writes require existing Decision 342 recovery.
No template provenance or automatic failed-Session recovery is introduced.

- SessionConfig(...): Keeps existing constructor/fields and serialization, detaching input values and exported dictionaries.
- Session(session_id, configuration): Keeps its constructor while retaining one fixed accepted configuration and exposing detached values; replacement/deletion is rejected.
- Controller.launch_session(...): Also requires initial-record preservation through the prepared Ingestor's paired StorageManager before reporting launch success; signature unchanged.
- Controller.read_session_configuration(*, expected_session_id=None): Returns a detached configuration for the currently bound launched Session, rejecting a mismatched expected identity.
- InMemoryIngestor.preserve_initial_session_record(session_id, session_record): Requires prepared matching intake and delegates initial-record durability to the paired StorageManager without adding runtime evidence.
- PersistentStorageManager.preserve_initial_session_record(session_id, session_record): Writes or verifies the existing initial Session Record with exact durable readback, rejecting conflicts and interrupted writes without implicit repair.
- PersistentStorageManager.write_session_record(...): Rejects changed accepted configuration for managed initial/final records, covering both specialized writers through their existing shared write boundary; signature unchanged.
- ExternalControllerRequest(...): Also accepts `read_session_configuration` with empty parameters, using existing expected Session identity, client/request correlation and deduplication; constructor unchanged.
- NatsControllerCommunication.request_persistence_command(...): Scopes response subscription to the requested participant/type/operation in addition to the existing nonce; signature unchanged.
- tests.test_session_metadata.SessionMetadataTests / SessionMetadataLaunchTests: Exercise fixed values, bounded read requests, disk-backed initial preservation, false confirmations, corruption, cancellation and cleanup/retry through actual owners.
- tests.test_session_launch._Broker.stream_info()/get_msg(): Expose independent command-result history needed for scoped persistence confirmation in existing transport-double workflows.

The external operation uses the existing client/receiver and requires broker ACL
permission for `controller_external.CONTROLLER_ID.CLIENT_ID.read_session_configuration`.
An identical request ID returns its original snapshot; use a new request ID for a
fresh read. Controller restart still does not restore active Sessions or replay
launches; accepted metadata survives in StorageManager-owned initial records.
The accepted ICC handoff records completed implementation at `5da9b35` and
separate independent Codex audit PASS with no confirmed P0-P3 findings. Q008
remains OPEN pending deployment validation, closure and remaining configuration
scope; this status update starts no implementation or repeat audit. Decision 425
reuses these interfaces without asserting broader GUI readiness.

Decision 427 qualifies protocol interpretation without changing these interfaces:
the selected protocol name belongs to fixed accepted Session configuration, not
a required complete ordered `protocol_plan` snapshot. Current fields accept
generic protocol values; no protocol resolver, version manager or editor is
implemented by that fact. Existing Session/Experiment configuration and evidence
preserve actual work. The reconciliation identified participation/readiness and
recorded-input execution gaps. The participation correction below is implemented
pending independent validation/audit; the general recorded-input execution contract
remains outside this slice.

## Decision 427 Slice 1: Experiment Participation (Implementation; Validation Pending)

- ExperimentConfiguration(duration_s, recording_budgets=None, preservation_budget_bytes=None, device_configurations=None, participating_devices=None): Carries explicit node-to-device-list participation independently of recordings; missing or empty participation cannot start an Experiment.
- Session.experiment_descriptors / ensure_experiment_descriptor(...): Return detached descriptors and retain detached accepted configurations so later caller mutation cannot change execution ownership or history.
- Controller.start_launched_experiment(...): Validates participating devices against fixed Session selections and reserved nodes, requires a declared scientific-product source, and scopes synchronization, capacity, preparation and activation without changing Session reservations.
- Controller.start_experiment(...): Applies explicit fixed-selection participation admission to the surviving local smoke-test composition; deployed Sessions still require NATS.
- Controller._experiment_nodes(session, experiment_id): Resolves finalization and expiry owners from the accepted Experiment configuration rather than all Session reservations.
- AcquisitionNode._experiment_adapters(configuration): Resolves only participating adapters within the node's accepted Session selection.
- AcquisitionNode._experiment_device_parameters(configuration): Reuses the fixed Session baseline while resolving overrides only for participating adapters.
- AcquisitionNode.activate_experiment_runtime(context, health_mapping, *, authorized_mapping=None): Rechecks participating adapter readiness/running state and an explicitly supplied activation mapping while preserving autonomous deadline ownership.
- DeviceManager.check_readiness(*, device_ids=None): Reports readiness for an explicit subset, or all owned adapters for existing Session-level callers.
- DeviceManager.collect_products(..., device_ids=None): Collects only explicitly participating adapters, including outputless participants, while preserving selected-product validation and partial-result reporting.
- tests.test_experiment_participation: Exercises NATS-driven subsets, required/nonrequired failures, outputless participants, empty/control-only rejection, expiry, cancellation, fixed reservations and detached accepted configuration using real owners and disk-backed artifacts.

The external Experiment-start operation already decodes/forwards the complete
ExperimentConfiguration; no new NATS operation, owner, cache, timer or reservation
mechanism is added. Installed scientific-product declarations establish the
data-acquisition source without inferring device types or requiring selected
recorded outputs. Session-level Stop/Kill still clean all reserved resources.
The manual OpenCV smoke script and existing test callers now supply explicit
participation. Constructor and public lifecycle method signatures otherwise
remain unchanged. Decisions 427/428 and Q008 are not closed here.

## G2 Experiment Capacity And Autonomous Expiry (Closed; Software Scope)

G2 is CLOSED after ICC independent validation and final separate Codex audit PASS,
with no remaining confirmed P0-P3 findings. See the
[G2 closure record](validated_workflows.md#g2---experiment-capacity-preflight-and-autonomous-duration-expiry)
for correction history, nonadditive verification counts and live/hardware limits.
Runtime duration extension remains deferred; broader milestones stay open.

- session.ExperimentConfiguration(duration_s, recording_budgets=None, preservation_budget_bytes=None, device_configurations=None): Carries explicit duration, inclusive destination budgets and validated node/device operating overrides; to_dict()/from_dict(data) preserve detached plain-data configuration.
- session.ExperimentDescriptor(..., configuration=None): Preserves duration, operating settings and budgets with canonical scientific identity while reading historical descriptors without configuration.
- Session.ensure_experiment_descriptor(..., configuration=None): Retains one exact configuration for each canonical Experiment identity.
- experiment_runtime.ActiveExperimentRuntimeContext(experiment_id, experiment_start_session_time_s, duration_s=None): Carries the common start and duration to nodes without owning canonical lifecycle.
- ScientificProductDeclaration.estimate_storage_bytes(duration_s, parameters): Uses explicit inclusive encoded-size bounds, selected rate/duration and a bounded in-flight collection without reinterpreting legacy expected-size/rate fields.
- local_storage._local_filesystem_identity(path): Identifies supported local backing and refuses unconfirmed remote/shared filesystem independence.
- local_storage.inspect_storage_capacity(root_path, required_bytes): Checks writable destination/free bytes and returns unconfirmed capacity on failure.
- local_storage.validate_storage_capacity(reports): Validates reports and sums distinct required writes against one shared filesystem's conservative free-space observation.
- LocalStorageManager.check_capacity(required_bytes): Adds capacity reporting while retaining local writability readiness; constructor unchanged.
- PersistentStorageManager.check_experiment_capacity(required_bytes, *, session_id=None): Returns capacity reports for the evidence root and the Session-bound scientific root (installation default for unscoped legacy checks), without asserting archival completion.
- local_storage._accumulate_storage_capacity(report, groups): Adds one concrete destination's required write budget to shared-filesystem accounting.
- AcquisitionNode.check_experiment_capacity(scientific_outputs, configuration): Resolves selected operating settings and checks declared estimates or an explicit node budget; constructor unchanged.
- AcquisitionNode.prepare_experiment_scientific_outputs(experiment_id, scientific_outputs, *, configuration=None): Requires capacity and ready/running devices, using explicit re-preparation to recover partial lifecycle transitions without replacing the Session baseline.
- AcquisitionNode.experiment_runtime_active: Includes timed idle Experiments in service-owned expiry enforcement.
- AcquisitionNode.experiment_deadline_remaining_s: Reports remaining captured local monotonic time independently of later mapping/communication availability.
- AcquisitionNode.expire_experiment_if_due(): Finalizes the affected Experiment and retains exact expiry/failure evidence without ending the Session.
- AcquisitionNode.read_experiment_expiry(experiment_id): Reads detached retained owner proof without fabricating missing outcomes.
- AcquisitionNode._experiment_device_parameters(configuration): Retains explicit Session settings or captures initialized local settings once, independently of preparation success, and resolves isolated Experiment overrides.
- AcquisitionNode.activate_experiment_runtime(context, health_mapping, *, authorized_mapping=None): Rechecks ready/running devices and returns a detached established deadline/mapping, including for identical activation retries; constructor unchanged, with an optional expected-map keyword added for distributed activation.
- SynchronizationManager.local_deadline_for_session_time(session_time_s): Translates a deadline for co-located users of its running authoritative clock; constructor unchanged.
- Controller.start_launched_experiment(..., configuration=None, storage_participant=None, expected_session_id=None): Requires the expected binding, per-Experiment capacity and synchronized common-deadline activation over existing NATS boundaries, rejecting resource work during active or interrupted closeout; constructor unchanged.
- Controller.start_experiment(..., configuration=None): Applies local capacity/preparation and resolves post-start activation errors as experiment_fail with explicit scientific-cleanup confirmation.
- Controller._end_experiment(experiment_id, event_type, details=None, *, end_time_unconfirmed=False): Requires local transition admission before canonical termination, context clearing and scientific finalization, optionally preserving an unconfirmed end time without another clock read.
- Controller.accept_experiment_expiry(message): Requires the exact captured activation mapping/deadline plus matching source/Session/Experiment/duration/finality before canonical reconciliation.
- Controller._remember_experiment_deadline(node_id, experiment_id, deadline): Validates and retains one activation deadline against canonical configuration, common start and synchronization mapping.
- Controller.reconcile_launched_experiment_expiry(experiment_id, *, expected_session_id=None): Reads missed owner expiry proof, checking the original binding before accepting asynchronous results without replaying acquisition or ending a Session.
- Controller.get_status(): Also exposes active_experiment_id and canonical experiment_lifecycle_evidence.
- Controller._reconcile_expiry_if_complete(experiment_id): Records one canonical end only after complete matching node proof and current lifecycle checks.
- Controller._experiment_expiry_proofs(experiment_id): Selects complete validated positive proof coverage for the accepted Experiment participants.
- Controller._resolve_experiment_end(experiment_id, *, cleanup_confirmed, event_type="experiment_stop", end_time=None, details=None): Shares proof, fatal-decision and cleanup-based canonical terminal resolution without equating unconfirmed execution with success.
- Controller._experiment_activation_outcome(experiment_id): Reads activation classification from existing Session/Experiment-scoped command diagnostics rather than parallel state or the last command alone.
- NatsControllerCommunication.subscribe_experiment_expiry_evidence(session_id, controller): Validates existing subject/body identity and delivers expiry evidence to Controller.
- NatsAcquisitionNodeCommunication: Also routes check_experiment_capacity/read_experiment_expiry and enforces deadlines within its existing owned G3 task; constructor unchanged.
- NatsAcquisitionNodeCommunication._publish_acquisition_evidence(): Reuses manifest/runtime publication and cursor ownership inside a deadline-bounded iteration.
- NatsStorageManagerCommunication.execute_command(command): Also routes correlated capacity inspection to the preservation owner; constructor unchanged.

### Expected size integration (Decision 394 clarification; independent verification pending)

The accepted [2026-11-23 clarification](architecture_decisions.md#accepted-expected-size-and-adjustable-budget-clarification-2026-11-23)
qualifies exhaustive encoded bounds with justified conservative planning. The
implementation reuses product estimation, adapter resolution, installation staging,
owner capacity checks and existing Controller/NATS/GUI boundaries. Independent
validation, audit and physical deployment verification remain pending; G2 and
Phase 16 remain CLOSED.

Changed implementation files for this batch: `src/lab_sync_acquisition/device.py`,
`local_storage.py`, `acquisition_node.py`, `storage.py`, `controller.py`,
`communication.py`, `nats_communication.py` (all under that source directory);
`scripts/install_framework.py`; `gui/src/miceball_gui/backend.py` and its
`static/connected.js`, `experiment-demo.mjs`, `parameters-view.js`,
`experiment-views.css`.
Focused test files: `tests/test_expected_size.py`, `test_experiment_capacity.py`,
`test_install_framework.py`, `test_sustained_acquisition.py`; `gui/tests/test_expected_size.py`,
`test_expected_size.mjs`, `test_backend.py`, `test_connected_state.mjs`,
`artifact_destination_fixture.mjs`. Existing seven synchronized architecture/status
documents are preserved and updated, together with `gui/README.md`.

- `local_storage.camera_storage_estimate(schema)`: Supplies the measured uncompressed HDF5 camera profile used by installation and estimation.
- `ScientificProductDeclaration.stored_schema(parameters)`: Resolves selected camera dimensions for the installed profile, shared by estimation and actual stream creation.
- `ScientificProductDeclaration.estimate_storage_bytes(duration_s, parameters)`: Applies existing explicit declarations or the installed profile without interpreting legacy size/rate fields.
- `AcquisitionNode.estimate_experiment_storage(scientific_outputs, configuration)`: Returns per-product/node automatic sizes or unavailable reasons without execution baseline capture, initialization, reservation or write probes.
- `AcquisitionNode.check_experiment_capacity(scientific_outputs, configuration)`: Enforces automatic recording minima and explicit fallback through existing local capacity checks.
- `PersistentStorageManager.estimate_experiment_storage(recording_estimates, *, session_id=None, storage_location=None)`: Resolves scientific-copy and ordinary evidence requirements per applicable destination without capacity probes.
- `PersistentStorageManager.check_experiment_capacity(required_bytes, *, session_id=None, recording_estimates=None)`: Enforces preservation minima/fallback and checks distinct writes through existing filesystem accounting.
- `PersistentStorageManager._destination_registry(*, initialize=True)`: Reuses strict registry/history checks while permitting a nonpublishing first-use default projection for preparation reads.
- `Controller.estimate_experiment_storage(configuration, scientific_outputs, storage_location, *, communication, participants, storage_participant, result_window_s, expected_session_id=None)`: Coordinates correlated owner readback and echoes the exact preparation; local/distributed start still rechecks capacity.
- `install_framework._device_parameter_plan(..., ask_advanced=True)`: Also stages available HDF5 metadata, including after deferred dependency installation, without replacing explicit declarations or unrelated settings.
- `experiment-demo.experimentEstimateKey(configuration)/experimentStorageEstimate(state, configuration)`: Match transient readback to the current working object and relevant scientific settings.
- `connected.frameworkExperimentConfiguration(configuration)`: Shares exact device/configuration translation between estimation and execution submission.
- `connected.participatingScientificOutputs(configuration)`: Filters retained working output choices to explicit Experiment participants for both estimation and actual submission without mutating those choices.
- `state.actions.refreshExpectedSize()`: Serializes preparation queries, coalesces changed working values and rejects obsolete connection/Session/Controller/configuration results.
- `state.actions.renderSetupReadiness()`: Presents existing control, inventory, capability, settings and destination checks separately from confirmed Session acceptance.
- `connected.refreshInventory(node)`: Refreshes scoped configured values, rejects reads superseded by a Session transition and obtains the new scope after an interrupted refresh.
- `parameters-view.renderStorageEstimate(configuration)`: Displays calculated budget values without creating overrides, preserves explicit edits and invalid drafts, and restores current calculated requirements beside each field.
- `tests/test_expected_size.py`: Exercises finalized writer measurements, read-only owners, recording/preservation minima and isolated broker workflows.
- `gui/tests/test_expected_size.py/.mjs`: Exercises production Parameters with software owner readback, overrides, stale responses, authority and reconnect.
- `gui/tests/test_backend.py`: Also exercises preparation readback through the real GUI WebSocket/backend and an isolated authenticated NATS broker before and after Session admission.
- `gui/tests/artifact_destination_fixture.mjs`: Supplies controlled destination and unavailable-estimation replies for existing presentation/configuration regressions.

## tests/test_experiment_capacity.py

- LocalActivationFailureTests.setUp()/cleanup(): Compose and clean local service owners, a software camera and temporary HDF5 scientific storage.
- LocalActivationFailureTests.start(identity, *, both=False): Starts a configured local Experiment with one or two selected camera products.
- LocalActivationFailureTests.assert_resolved(result, identity, *, confirmed=True): Checks canonical experiment_fail, cleared active context and honest cleanup confirmation after failed activation.
- LocalActivationFailureTests.record_next(): Verifies subsequent acquisition, scientific identities, frame contents and finalization without restarting the Session.
- test_local_readiness_loss_resolves_start_and_allows_recording: Resolves readiness lost between local preparation and activation and records a subsequent Experiment.
- test_local_mapping_failure_resolves_without_another_clock_read: Retains activation mapping failure while resolving canonical lifecycle with explicitly unconfirmed end time.
- test_failure_after_context_activation_clears_context_and_deadline: Clears already-established runtime context after failed activation confirmation.
- test_activation_cleanup_failure_retains_products_and_reports_unconfirmed: Reports partial scientific finalization failure, retains both artifacts and exercises explicit cleanup retry before later recording.

- ExperimentCapacityTests: Covers explicit configuration, encoded-size estimation, writability/unknown-capacity rejection and shared-volume accounting.
- ExperimentPreflightWorkflows.asyncSetUp()/asyncTearDown(): Compose/clean actual owners with simulated camera/NATS and temporary scientific storage.
- ExperimentPreflightWorkflows.start(name="experiment", configuration=None, outputs=None): Requests explicitly configured Controller preparation through NATS.
- test_configuration_requires_a_finite_duration_and_explicit_valid_budgets: Rejects invalid duration/budget inputs and checks serialization.
- test_encoded_estimate_uses_duration_selected_rate_and_inflight_batch: Varies the horizon/rate without changing legacy declaration meanings.
- test_capacity_preserves_writability_and_unknown_space_failures: Demonstrates sufficient/insufficient and indeterminate destination capacity.
- test_shared_filesystem_sums_writes_not_free_space: Distinguishes shared volume writes from independent capacity.
- test_sufficient_budgets_and_each_experiment_is_checked_again: Rechecks capacity for successive Experiments.
- test_missing_configuration_or_budget_never_begins_recording: Rejects absent required inputs before scientific reads.
- test_insufficient_recording_and_preservation_are_reported: Retains explicit failure evidence for either insufficient destination.
- test_unknown_capacity_and_failed_synchronization_block_start: Rejects unconfirmed capacity or timing readiness.
- test_operating_overrides_are_selected_per_experiment_and_do_not_leak: Reuses adapter validation and restores the Session baseline.
- test_failed_expiry_finalization_is_not_canonical_completion: Preserves failure proof and cleanup without false canonical success.
- test_expiry_finalizes_locally_and_controller_reconciles_only_experiment: Checks mapping, HDF5 finalization, duplicate/conflicting/stale proof and continuing Session state.
- test_bounded_iteration_enforces_the_same_prepared_deadline: Prevents reads past expiry through the bounded command API.
- test_offline_controller_and_degraded_sync_do_not_disable_captured_deadline: Checks autonomous expiry and delayed authoritative readback.
- test_publication_wait_cannot_extend_recording_deadline: Retains proof while bounding publication by the remaining duration.
- test_idle_experiment_expires_without_camera_reads: Enforces duration without scientific output selection.
- test_resolution_must_match_stored_representation_even_with_budget: Rejects selected dimensions incompatible with the declared HDF5 schema before reads.
- test_ended_preparation_cannot_reconfigure_a_device: Rejects ended Experiment preparation before device operating state can change.
- test_local_initialization_after_node_construction_supports_recording: Records and finalizes camera data after supported DeviceManager initialization following node construction.
- test_malformed_or_contradictory_expiry_cannot_end_recording: Rejects malformed mapping/deadline proof without ending the canonical Experiment or local recording.
- test_early_transport_timeout_followed_by_pending_publication_still_expires: Finalizes products at the captured deadline despite an early publication timeout and blocked retry.
- test_actual_scientific_preservation_destination_is_required: Checks sufficient, insufficient and indeterminate scientific-preservation capacity on a distinct filesystem.
- test_preservation_roots_on_one_filesystem_sum_distinct_writes: Sums evidence and scientific-preservation writes without multiplying shared free space.
- test_delayed_expiry_uses_activation_mapping_after_resynchronization: Reconciles delayed proof against the original captured deadline rather than a replacement mapping.
- test_activation_deadline_must_use_authorized_synchronization_mapping: Rejects internally consistent but unauthorized activation mapping readback and finalizes prepared products.
- ExperimentPreflightWorkflows.failed_preparation_then_record(phase, next_fps, identity): Exercises explicit recovery after injected initialization/readiness/start failures and verifies subsequent scientific recording and finalization.
- test_failed_first_override_cannot_replace_session_baseline: Rejects a first override preparation and records the next Experiment using the original Session settings.
- test_explicit_repreparation_recovers_device_transition_failures: Recovers with baseline or different overrides after partial device transitions, without accepting a start that leaves the adapter nonrunning.
- test_activation_rechecks_readiness_after_preparation: Rejects readiness lost between preparation and activation before any scientific reads occur.
- ScientificAcquisitionPersistenceTests.workflow(..., initialize_after_node=False): Supports the existing bounded-science fixture with optional DeviceManager initialization after node construction.

## DeviceAdapter Adjustable Parameters (Decision 370; W069 Closed)

Adapters expose plain-data Session parameter definitions through existing node
inventory and NATS `get_inventory`; Controller retrieves them without a Session or
device-specific controls. Session overrides are partial, validated before device
application and resolved against unchanged deployment defaults. W069 is CLOSED
after independent IPython validation (6/6 and 9/9 PASS) and architectural audit
PASS with no confirmed P0-P3 findings. An additional selected/unselected adapter
probe confirmed only that boundary, not full initialization because local-storage
configuration was missing. No live NATS, camera hardware or normal Windows
asynchronous scheduling validation is claimed. Q022 remains OPEN; see W069 in
validated_workflows.md for evidence and limitations.

- `tests/test_device_parameters.py::AdjustableAdapter`: Test-only event adapter exposing numeric, choice and boolean constraints independently of camera parameters.
- `tests/test_device_parameters.py::DeviceParameterTests`: Exercises adapter validation, installation-only rejection, detached inventory and successive Session configuration isolation through actual node preparation.
- `tests/test_device_parameters.py::DeviceParameterInventoryTests`: Exercises fresh Controller/NATS inventory retrieval, unavailable/stale replies and remote invalid-override rejection without hardware access.

## Manual Installation Integration (W067 Closed)

- `config_templates/manual_installation/`: Typed service/hardware examples with placeholder installation values, a selected-product-capable camera declaration and explicitly configured shared-storage external dependents under W068.
- `tests/test_manual_installation.py::ManualInstallationTests`: Exercises example loading through public configuration/startup interfaces, identity consistency, CLI dispatch and standalone retrieval configuration without network or hardware.

The installation guide integrates package/runtime preparation, manual SSH trust and
permissions, existing launch/verification commands, device checks and node changes.
Its historical shared-pair external-dependent gap is now addressed by W068 below;
examples are not an installer or deployment certification. Independent user-run
validation passed 4/4 tests; independent architectural audit PASS found no confirmed
P0-P3 findings. W068 is separately CLOSED; Q022 remains OPEN for remaining deployment
obligations. No runtime API changes. See W067 in validated_workflows.md.

## Shared-Storage Dependent Confirmation (Decisions 389-390; W068 Closed)

- `tests/test_external_dependent_maintenance.py::ExternalDependentConfigurationTests`: Validates shared-process configuration and public journal/preservation behavior for repeated envelopes, representation-sensitive damage and nested mutation verification.
- `tests/test_external_dependent_maintenance.py::ExternalDependentMaintenanceTests`: Exercises maintenance owners through a broker double with existing real test Controller claims, including retirement, restart, cancellation, retries and verification freshness after yields.

Decision 389's bounded implementation composes existing maintenance callbacks,
NATS command/results and launcher exit gating with instance/attempt-correlated authoritative retirement
confirmation available to Ingestor before dependent exit, or Controller's
specifically authorized final-checkpoint dependency release. Prepared Controller
is not retired. W068 is CLOSED after independent manual validation and audit PASS; isolated
and configured-external shared CLI paths are both supported. See architecture_decisions.md
and installation_and_deployment.md for the accepted contract and current limitation.

Decision 390 requires ordinary-startup historical-prefix verification and current
framework archival continuation before restoring eligible Decision 389 releases.
The paired startup now invokes the continuation methods listed below before
release restoration. The P2 maintenance-write bypass was corrected with a central
ordinary-write guard retaining rejected history; final audit found no remaining
confirmed P0-P3 findings. Independent manual validation passed 3/3 scenarios across
two executions after a harness correction. Failed
verification retains blockers. Interrupted-write repair retains its separate
authorization requirements. See W068 in validated_workflows.md for the separate
83-test implementation run, 41-test/two-probe audit and verification limitations.

Decision 442's accepted registration-evidence supplement reuses existing applicable
initialization/reconstruction and verification checks for history authority,
including permitted initially empty history at genuine first initialization.
Detectable failures remain fail-closed; undetectable catastrophic history loss
remains unresolved under Q022. The working-tree configured-only dependency
correction is implemented, with independent validation/audit pending; no new
external interface is introduced.

## Manual Service CLI (Decisions 383-388; W061-W063 Closed)

The common installed `lab-sync-acquisition` entry point exposes five logical roles.
W063 closes independent Controller, AcquisitionNode and SynchronizationManager
launching with service-specific NATS preservation, explicit dependencies and node
installation loading after independent IPython validation (60/60) and independent
architectural audit PASS with no confirmed P0-P3 findings.
`ingestor` and `storage-manager` still start the same shared pair, with explicit
owner identities and constructor settings. No hidden owners or configuration
provisioning are supplied. Remote administrative issuance below is CLOSED in W062
after independent IPython validation (42/42) and focused re-audit PASS following
the interrupted-Kill feedback P3 correction. W061 is
CLOSED after independent IPython validation (22/22) and focused re-audit PASS
following two P2 corrections. See validated_workflows.md for the audit history
and sandbox/runtime limitations; full five-role deployment remains unvalidated.

The existing validated CLI implementation reuses service initialization, NATS readiness and existing
maintenance Stop/authorized Kill/Cancel, preserving Decision 376's paired process.
Historical W061 automatically Cancelled blocked local Stop. The working-tree
Decision 442 correction offers explicit K/C, retains attempts on unavailable input
and uses verified registration history for AcquisitionNode dependency assessment.
Independent validation/audit remain pending. Forced repeated-Ctrl+C exit remains
prohibited. Separate
terminals address services directly without Controller. Confirmed maintenance and
required final command-result handling precede process exit. Existing identities,
temporary requesters, local OS administrator name and explicit remote administrator
identity are not authentication infrastructure. Terminal feedback uses existing
outcomes, with exit code 0 only for confirmed success. W064 closes explicit
deployment-local service-file inputs after independent validation and audit PASS;
W065 closes explicit installation dummy-file retrieval/exact comparison after
independent validation and audit PASS using simulated SSH/SFTP. W066 closes explicit
registered-node communication verification after independent validation and final
re-audit PASS, including partial-client ownership and cancellation-safe cleanup.
Applicable manual provisioning and broader deployment integration remain outstanding;
Q022 remains OPEN. See
installation_and_deployment.md and Decisions 383-388.

## src/lab_sync_acquisition/service_launcher.py

- ServiceLauncher._complete_retirement(owner, command, result): Completes the existing authoritative retirement and then retires native delivery interests before local process-exit confirmation.

Decision 445 adds validated `**nats_auth` (`nats_username`, `nats_password`) to
`launch_storage_services()` and forwards them to both existing owner boundaries.
`main()` accepts `--deployment-config` as the connection source for addressed
Stop/Kill/Cancel and claim commands while retaining their explicit authority and
target arguments; no password flags or credential-bearing commands are generated.

- `_enable_deployment_diagnostics()`: Installs one immediately flushed stderr handler for bounded deployment diagnostics without enabling global NATS logging or changing JSON stdout.
- service_startup.launch_independent_service.prepare_maintenance(): Reuses the retained owner command handler after stream/subscription interruption, requiring the exact Controller claim before installing Controller handlers and never rerunning scientific startup.
- services-view.showBlockedServiceStop(service): Opens the existing connected authorization dialog only for the confirmed exact blocked Stop, without authorizing an action on presentation or dismissal.
- services-view.authorizeMaintenance(operation, service): Shares row-button and blocked-dialog authorization, rechecking current control, owner instance and attempt identity before existing maintenance dispatch.
- ServiceLauncherTests.wait_for_exit(launcher): Waits for public exit eligibility after asynchronous confirmed retirement delivery rather than treating callback return as completion.
- ExternalDependentMaintenanceTests.backend(participants=None, *, result_window_s=0.02): Composes the existing disk-backed paired maintenance fixture with explicit participant/readback timing for public dependency and concurrency workflows.
- ExternalDependentRegistrationTransportTests.test_retained_controller_startup_recovers_maintenance_before_exact_claim_release(): Exercises real JetStream Controller/SynchronizationManager interruption at streams, SDK subscription creation and registration, then explicit local retirement, dependent confirmation and exact Controller claim release where applicable.
- ExternalDependentMaintenanceTests: Adds configured-unused/partially registered node, ordinary restart, detected history damage, pending new registration and registration-versus-Stop coverage through existing public maintenance interfaces.
- ExternalDependentMaintenanceTests.test_restart_before_maintenance_attachment_retains_unreleased_registration(): Preserves an offline registered node's blocker through pre-owner startup continuation without rereading qualified permanent archive history.
- ServiceLauncherTests: Adds exact K/C, EOF/non-interactive retention, paired preparation/cancellation/Kill and remote-resolution-during-input coverage without live operator input.
- ServiceStartupTests.test_partial_command_subscriptions_resume_without_duplicate_handlers(): Verifies resumable partial command installation with correlated operational-instance readback and no duplicate active handlers.

- ServiceLauncher(maintenance, boundaries, *, report=print, prepare_maintenance=None): Hosts existing maintenance owners with an optional async local maintenance-bootstrap callback, without acquiring authority or creating service owners.
- ServiceLauncher.exit_ready: Confirms every hosted owner has retired and its terminal maintenance result has been handled.
- ServiceLauncher.request_interrupt(): Queues local Stop without cancellation, Kill authorization or forced exit, including repeated Ctrl+C.
- ServiceLauncher.stop_locally(administrator_id): Serializes local maintenance bootstrap and explicit Stop/Kill/Cancel continuation with retained paired attempt identity and coalesced interrupts.
- ServiceLauncher._stop_locally(administrator_id): Executes the existing prepared-retirement plan, retaining exact blocked context on EOF or uncertainty instead of replaying Stop or implicitly cancelling preparation.
- ServiceLauncher._choose_blocked_attempt(owner, payload, *, preparation=False): Presents the exact blocked attempt and awaits an explicit terminal choice while detecting remote resolution and cancelling owned input tasks.
- _read_terminal_choice(*, raw=False): Reuses nonblocking console/terminal input for K/C or bounded startup text, returning no authorization on non-interactive input or EOF.
- _read_terminal_line(prompt, *, report): Reads bounded nonsecret startup attestations without blocking an executor thread, preserving Unicode and cancellation.
- ServiceLauncher.run(*, startup=None): Installs SIGINT protection before invoking an optional async startup callable, awaits interrupted initialization before local maintenance, retains cancelled/blocked/failed/unconfirmed processes, and drains communication only after confirmed retirement and result handling.
- ServiceLauncher._feedback: Reports existing maintenance outcomes, identities, blockers and outstanding obligations without creating lifecycle evidence or outcome states.
- ServiceLauncher._remote_handled: Validates request/result correlation using the exact published-and-acknowledged result and counts only confirmed retirement toward exit, never a cached success substituted by command ID.
- ServiceLauncher._local_retirements: Retains local completed command/results for explicit dependent-delivery retry without repeating cleanup or substituting an unpublished remote result.
- launch_storage_services(*, servers, ingestor_id, storage_id, storage_root, recovery_journal_root, framework_journal, preservation_window_s, operational_dependents, report=print, global_artifact_root=None, retrieval_endpoints=None, external_dependents=(), result_window_s=None, controller_claim_account=None, controller_claim_bucket=None, controller_claim_key=None, **nats_auth): Constructs the paired owners with optional exact NATS credentials and existing local callbacks or remote dependent confirmations through their shared process lifetime.
- main(argv=None): Parses explicit-role startup, addressed remote maintenance or installation-only verify-retrieval/verify-node actions, returning nonzero for unconfirmed or unsuccessful commands without merging configuration inputs.

## src/lab_sync_acquisition/installation_communication.py

- verify_node_communication(deployment_config, node_id, *, report=print): Uses the existing Controller configuration and NATS readiness command to verify one registered node with a fresh bounded correlated response, report technical readiness separately, and clean temporary communication without constructing a Controller owner.
- _valid_node_readiness(data, node_id): Validates the existing node readiness payload for identity, reservation and device/service field types without deciding readiness or changing state.

## tests/test_installation_communication.py

- controller_configuration(directory, **changes): Writes an explicit temporary Controller deployment file for installation-check examples.
- NodeVerificationCommandTests: Covers the common CLI's installation-check dispatch and rejection of missing settings or conflicting input modes.
- NodeCommunicationTests: Exercises the public installation check through real node handlers and a broker double for readiness/unreadiness, fresh correlation, timeout, malformed replies, transport failure, cancellation and resource cleanup without scientific lifecycle changes.
- NodeCommunicationTests.terminal(kind, identity, servers): Substitutes terminal connectivity while keeping the real command/result adapter.
- NodeCommunicationTests.serve(): Attaches the actual AcquisitionNode command receiver to the broker fixture.
- NodeCommunicationTests.verify(node="node", factory=None): Invokes the public verification operation with the temporary Controller file and captures terminal feedback.
- NodeCommunicationTests.assert_cleaned(): Checks that verification result subscriptions and terminal connections were released.

## tests/test_nats_connection.py

- HandshakeReader(mode): Supplies cancelled/invalid INFO or valid INFO/PONG handshake lines and queued stream input to real nats-py transport code without sockets.
- HandshakeReader.readline(), read(size), at_eof(): Provide the simulated stream reader protocol used by nats-py handshake and background reads.
- HandshakeWriter(reader): Records real transport close/wait-closed calls and supplies PONG replies for successful flush/drain checks.
- HandshakeWriter.write(content), writelines(contents), drain(): Model outbound stream I/O without replacing nats-py connection or cleanup methods.
- HandshakeWriter.close(), wait_closed(): Record whether partial and established transports were actually closed and awaited.
- NatsConnectionTests: Exercises real nats-py handshake and cleanup interruption, repeated installation attempts, unconfirmed cleanup failure, successful flush/drain and subsequent boundary reuse with simulated stream I/O.
- NatsConnectionTests.open_stream(**settings): Supplies a fresh simulated reader/writer pair for each real TCP transport connection attempt.
- NatsConnectionTests.assert_interrupted_verification(mode): Coordinates real verification and cleanup through explicit checkpoints, repeatedly cancels the caller and verifies underlying transport closure before a failed result is returned.

## src/lab_sync_acquisition/nats_configuration.py

Decision 445's bounded authentication scope is CLOSED after independent Ubuntu
manual validation and Windows audit PASS; see the [closure evidence and limits](validated_workflows.md#decision-445---nats-authentication-compatibility).
This does not certify complete deployment or close Q022; Decision 446 has its
own [bounded closure](validated_workflows.md#decision-446---guided-installer-software-scope).
No authentication mechanism or credential store is added.

- `nats_connect_options(servers, *, nats_username=UNSET, nats_password=UNSET)`: Validates all URLs and the exact optional credential pair before returning SDK options, preserving legacy URL-only inputs without transformation.
- `load_nats_configuration(path)`: Reads only connection fields from existing deployment JSON for GUI and maintenance clients, rejecting malformed/duplicate input without exposing values.
- `_unique_fields(pairs)`: Rejects duplicate connection-file keys without echoing configuration content.
- `report_nats_error(error)`: Reports SDK asynchronous error categories without credential-bearing exception text or tracebacks.

## src/lab_sync_acquisition/deployment_configuration.py

- load_service_configuration(path, role): Reads and validates deployment-local JSON including the optional exact NATS credential pair for an explicitly selected role without connecting, constructing owners or opening hardware.
- load_retrieval_configuration(path): Reads StorageManager identity/root and the existing endpoint mapping from the same deployment file for installation verification without launching services or making a no-dependents declaration.
- _parse_retrieval_endpoints(directory, endpoints): Shares strict endpoint/port/key-reference validation between service startup and installation retrieval, returning existing SshRetrievalEndpoint objects.
- _unique_object(pairs): Rejects duplicate JSON fields instead of silently selecting a value.
- _local_path(directory, value, field): Resolves an explicit local path relative to its configuration file without creating it.
- _identity(value, kind, field): Validates configured participant identities through the existing runtime subject contract.
- _validate_service_configuration(data, directory, role): Validates existing role-specific constructor settings, separate node installation references and local SSH/SFTP endpoint references.
- create_installed_adapter(name, declaration): Constructs an explicitly supported adapter for hardware configuration validation or startup without opening hardware.
- validate_acquisition_node_configuration(data, *, adapters=None, base_directory=None): Validates the complete hardware document and mounted-storage path relationships, interpreting relative paths against the supplied hardware directory (CWD for standalone document validation) and optionally confirming loaded adapters.
- read_acquisition_node_configuration(path): Reads hardware JSON with duplicate-field rejection and complete validation; re-exported by service_startup for compatibility.

## tests/test_deployment_configuration.py

- DeploymentConfigurationTests: Covers role-specific file loading, invalid configuration, node prevalidation, explicit input modes, Session separation and common CLI dispatch.
- DeploymentConfigurationTests.load(role, data=None): Supplies a temporary service file to the public configuration loader.
- ConfiguredStorageStartupTests: Exercises configured shared-owner startup/readiness and graceful maintenance with offline retrieval endpoints using existing broker fixtures.

## tests/test_installation_retrieval.py

- InstallationRetrievalTests: Exercises the public installation command through the existing simulated SSH/SFTP client for exact matching, failures, identity/configuration, bounded temporary cleanup and unchanged scientific/Session products.
- InstallationRetrievalTests.invoke(*, node="node", max_bytes=1024): Calls the common CLI using independent expected contents and the temporary deployment file, returning its exit code and JSON report.
- InstallationRetrievalTests.snapshot(): Captures fixture-file bytes and modification times to verify non-destructive installation checks.

## src/lab_sync_acquisition/service_startup.py

`launch_independent_service(..., **nats_auth)` validates and forwards the optional
Decision 445 credential pair before owner initialization without changing startup,
registration, authority or lifecycle contracts.

**Decision 444 implementation, independent verification pending:** Existing NATS
readiness observation precedes registration. Initial startup, announcements and
explicit checks share serialized authoritative registration and guarded startup
completion. The dedicated configurable registration budget defaults to 180 seconds;
preservation/release/result windows and Decision 443 remain unchanged.

- load_acquisition_node(path, synchronization_source_id): Uses shared complete validation, constructs supported adapters without opening hardware, and retains the actual absolute startup source path alongside detached loaded baselines.
- launch_independent_service(*, role, servers, service_id, ingestor_id, storage_id, preservation_window_s, result_window_s, synchronization_id=None, known_nodes=None, node_config=None, external_client_id=None, browser_control_required=False, controller_claim_account=None, controller_claim_bucket=None, controller_claim_key=None, registration_window_s=180.0, report=print, **nats_auth): Installs retained maintenance, client and readiness observation before registration with optional exact credentials, preserving Controller authority and automatic startup completion when Ingestor returns.

## tests/test_independent_service_startup.py

- NodeInstallationTests: Covers explicit adapter configuration, invalid installations and successive Session use of the deployment baseline without physical hardware.
- IndependentRoleCommandTests: Covers common CLI dispatch and explicit Controller node-registration requirements for the three independent roles.
- RetainedCommandsBroker: Extends the shared transport double with retained command delivery so restart exercises existing instance fencing rather than depending on fresh-only subscriptions.
- IndependentServiceTests: Covers authoritative remote producer preservation, unrelated intake, stale/incomplete confirmation, corruption, identity conflicts, idempotency, role composition, command freshness, startup interruption and remote retirement handling.
- IndependentServiceTests.backend(): Attaches real shared-process evidence owners to the broker double.
- IndependentServiceTests.service(kind, *, storage_id="storage"): Composes a real independent owner and launcher with an explicit expected remote StorageManager identity.

## src/lab_sync_acquisition/service_maintenance_cli.py

`request_service_maintenance(..., **nats_auth)` and
`recover_controller_claim(..., **nats_auth)` forward the exact optional credential
pair through the existing boundary without changing targets or authorization.

- request_service_maintenance(*, servers, participant, operation, administrator_id, result_window_s, stop_attempt_id=None, authorized=False, report=print, **nats_auth): Uses a temporary authenticated NATS issuer and fresh exact-owner/operation subscription for one maintenance operation, returning zero only for confirmed success without claiming OS process exit.
- recover_controller_claim(*, servers, account, bucket, key, timeout_s, clear=False, expected_owner=None, expected_revision=None, administrator_id=None, authorized=False, termination_verified=False, termination_evidence=None, report=print, **nats_auth): Inspects or conditionally clears the existing claim with optional exact transport credentials while retaining all independent termination and authorization prerequisites.

## tests/test_service_maintenance_cli.py

- MaintenanceCommandTests: Exercises common CLI dispatch, explicit identity/deadline/authorization requirements, continuation arguments and exit-code propagation.
- MaintenanceCommandTests.arguments(operation="stop"): Supplies explicit hardware-independent terminal arguments for command examples.
- RemoteMaintenanceTests: Exercises actual maintenance owners through broker-double NATS transport for Stop/Kill/Cancel, correlation, failure, operation-specific interruption feedback including executed Kill with an unconfirmed reply, and shared-process exit obligations.
- RemoteMaintenanceTests.maintenance(service, kind, identity): Composes an existing maintenance owner with explicit local evidence preservation for tests.
- RemoteMaintenanceTests.terminal(kind, identity, servers): Substitutes only terminal connectivity with the broker double while retaining real NATS communication adapters.
- RemoteMaintenanceTests.request(operation="stop", *, attempt=None, authorized=False, target=None, window=0.05): Executes the public remote maintenance API and returns its code and terminal feedback.
- RemoteMaintenanceTests.serve(): Attaches the existing command receiver to the authoritative test owner.

## tests/test_service_launcher.py

- LauncherCommandTests: Exercises role/help visibility, required independent-role settings, explicit paired-owner settings and invalid constructor arguments without starting services.
- ServiceLauncherTests: Exercises real maintenance owners for local Stop/Cancel, failure/retention, repeated interrupts, paired startup/retirement and remote result-publication-before-exit.
- ServiceLauncherTests.finish_task: Ends a deliberately retained test launcher through an injected reporter failure so fixture cleanup cannot hang on cancellation retention.
- ServiceLauncherTests.check_startup_interruption: Exercises SIGINT or task cancellation after Session/evidence admission, confirming maintenance, binding/journal retention and no premature connection closure.

## Accepted Q022-A Installation Contracts (Partially Implemented)

Decisions 367-378 accept one installed package with explicit role launching,
file-based local service/node configuration, explicit adapters and persistent node
registration, adapter-defined Session-adjustable parameters, and manual installation
verification. See [installation_and_deployment.md](installation_and_deployment.md).
Existing constructors, `AcquisitionNode.declared_devices`/readiness,
`SessionConfig.device_configurations`, adapter initialization, NATS inventory and
readiness commands, `NatsServiceMaintenanceCommunication.start()` with configured
participants, `Controller.reconcile_outcomes()`, and StorageManager endpoint/pull
interfaces are reusable. The paired-role CLI is closed in W061 and W063 closes
the remaining roles plus node hardware JSON loading. W064 closes general service
JSON loading/startup integration and local endpoint validation after independent
validation and audit PASS, retaining the shared CLI's explicit no-dependents restriction.
W065 closes the explicit installation dummy retrieval/exact-comparison command,
with independent expected bytes, bounded temporary storage and cleanup-before-PASS.
W066 closes Controller-to-node installation communication checks through existing
NATS readiness contracts; see validated_workflows.md for validation limitations.
Generic adjustable-parameter inventory, applicable manual provisioning/installation
integration and actual live
deployment verification remain outstanding. Configuration validity is not hardware readiness; device smoke tests are
recommended, not commissioning/runtime gates. Q019 remains CLOSED; Q022/Q024/Phase 16/M015
remain OPEN.

Decision 376 revises Decision 375: Ingestor and StorageManager share one process,
startup/shutdown/restart lifetime, and permitted local calls while retaining distinct
ownership. Controller, SynchronizationManager, and nodes remain independently
deployed; all process-crossing interactions, including Controller access to both
components, use NATS. Bounded remote single saved-Session collection is closed in
W058; distributed closeout and independent release are closed in W060.
Remaining remote enumeration/batch collection and broader maintenance/recovery
adaptation are not completed deployment interfaces. Reuse existing command/result envelopes,
participant identities, correlated requests, evidence publication, receipt proof,
and owner-local validation/persistence. See the cross-service dependency map and
recommended implementation order in
[installation_and_deployment.md](installation_and_deployment.md). NATS publication
alone is not acceptance, complete receipt, or archival. Historical Q019 validation
remains intact.

## Distributed Completion And Independent Release (Closed, W060)

Decision 382 resolves the cross-process preservation boundary: Controller publishes
the Normal Stop last-call marker after producer confirmations; Ingestor proves
complete durable receipt/journal consistency and finalizes acquisition intake;
StorageManager verifies corresponding complete Stage A products/handoff. Later
acquisition deliveries, including duplicates, cannot mutate finalized evidence,
audit or final Session Record. Remote `normal_stop_session()`, `kill_session()`,
`reconcile_session_closeout()` and `release_session()` use authoritative NATS
confirmations and owner readback without remote shared locks or a new reliability
subsystem. Existing local guards remain available for in-process workflows. Eligibility remains
restart-verifiable; Controller keeps lifecycle authority and each service retains
Decision 313 cleanup/preservation/safety and release obligations. Kill and later
Stage B/permanent closure remain separate. W060 records independent validation and
audited resolution of framework-routing, pre-marker health, current Controller
evidence coverage and non-idempotent unsubscribe retry defects. Confirmed
unsubscribe progress is retained across failed final readback; unresolved work
remains pending. Controlled nats-py 2.16.0 cancellation probes passed, but live
task-level verification was blocked by Windows asyncio startup. Q022 remains OPEN
and W001-W059 history is unchanged.

## Durable Operational Evidence Transport (Closed, W057)

AcquisitionNode-to-Ingestor NATS operational evidence intake and exact
`read_runtime_evidence_acceptance` readback are independently validated and audited
PASS in W057. Existing journal, durable consumer, deduplication and binding guards
remain authoritative. Publication, acceptance, W041 receipt and StorageManager
archival are distinct; scientific observations stay node-local and acceptance
does not authorize artifact release. Subject consistency is not authentication;
optional callbacks are not a durable retry queue. Broader Controller/recovery
and deployment integration remain open, as do Q022, Q006/Q018, Q024, Phase 16 and
M015. Q019 and W001-W056 closure records are unchanged.

## Remote Saved-Session Collection (Closed, W058)

`Controller.collect_saved_session_artifacts_remote()` uses
`NatsControllerCommunication.request_persistence_command()` and
`NatsStorageManagerCommunication.subscribe_commands()` for one explicitly selected
saved Session without local owner references. StorageManager's
`get_saved_session_collection_status()` and `collect_saved_artifacts()` retain
eligibility, preservation, locking and retrieval authority. Fresh-only commands,
complete scoped result-history checks and same-nonce identity conflict rejection
resolve all three P2 findings; exact durable outcomes permit retry/restart reuse
without refetch. Independent IPython validation and final audit PASS of d788d2e
are recorded in W058. This is not full remote closeout, enumeration/batch,
closure/release or maintenance/recovery. Scientific observations stay node-local;
Stage B evidence stays StorageManager-owned. Q022 remains OPEN.

## Remote Saved-Session Evidence Archive Closure (Closed, W059)

`Controller.close_saved_session_archive_remote()` requests one saved archive's
explicit permanent closure through existing NATS command/results without local
Ingestor/StorageManager references. `NatsStorageManagerCommunication` admits both
new and retained-success requests through complete scoped-history validation,
rejects identity/resolution conflicts, and requires current matching owner readback.
StorageManager's existing `close_session_evidence_archive()` retains locks,
consistency checks and durable summary publication. Repeated success does not
rewrite closed products; retained rejection is not readmitted after prerequisites
change. Closure does not terminate Sessions or release services/resources.
W059 records original developer 67 tests PASS, independent IPython 4/4 PASS,
the cached-history P2 correction, correction IPython 3/3 PASS and final focused
audit PASS of 31b2c7e. Corrective runtime attempts stalled in the sandbox without
results; no correction automated passes are claimed. Broader Q022 remains OPEN.

## Distributed Synchronization And Experiment NATS Integration (Complete, W056)

Decisions 379-381 resolve the minimum Q022 Slice 2 synchronization architecture:
SynchronizationManager measures cross-clock exchanges accounting for network
delay, variability and uncertainty, and alone determines mapping validity and
replacement. Initial clock-rate assumptions must be explicit and conservatively
bounded. AcquisitionNode applies the authorized affine mapping locally,
atomically and prospectively, preserving required scientific timing, mapping
history and node-local activation boundaries without per-observation mapping IDs.
Session acquisition readiness and each Experiment require acceptable
synchronization; periodic quality assessment is configurable and distinct from
complete resynchronization. Degradation preserves local timing/provenance and
explicit degraded status, with existing policy/Controller consequences.

The Slice 2 implementation now wires measured synchronization into launched
Session startup, local scientific timestamping and launched Experiment
preparation/context/finalization. Remote nodes use an explicit
`synchronization_source_id`, without a local SynchronizationManager or Ingestor
owner. Existing direct-owner workflows remain supported for in-process use.
Configuration is explicit in SessionConfig.synchronization_configuration; causal
exchange bounds include measured clock resolution, delay/variability and the
configured rate-error bound, without assuming symmetric delay. Periodic assessment
does not replace mappings; explicit resynchronization can replace them. The
supported degraded condition uses the configured interpretation label and records
a Controller-owned decision, not automatic termination. Independent validation
and final audit PASS are recorded in W056, including historical quality,
periodic publication recovery and rejected-stop admission corrections.
Advanced Q006/Q018 work remains open; W001-W055 and
Q019 CLOSED are preserved; Q022, Q024, Phase 16 and M015 remain OPEN.

W051/W052 remain historical validation of superseded NATS/local scientific-envelope
persistence. Slice 3B removes that intake, correlated persistence and dispatch,
without replacing scientific transport. Operational RuntimeEvidenceMessage
identity, journal-before-ACK, deduplication/reconstruction, receipt, compilation
and preservation readback remain active. Fresh-only results and per-attempt
nonce correlation protect the retained NATS readback operations. StorageManager
now takes an explicit directory `storage_root`; it owns Session Records,
Evidence Archives and scientific-artifact collection, not observation appends.
Lifecycle bootstrap, remaining cross-process Controller/maintenance adaptation,
configuration and role launching remain outstanding; Slice 2 timing/Experiment
runtime integration is described below.

The bounded product-acquisition replacement is complete with independent manual
validation and final re-audit PASS after the scientific-observation-loss correction
(W053). All completed scientific collections receive preservation attempts before
operational intake; independent errors remain failures without automatic replay.
`collect_products()` follows installed
declarations and Experiment selections; node scientific observations and their
metadata go only to LocalStorageManager. Node envelope forwarding/batching is
removed; lifecycle, health and failure RuntimeEvidenceMessages use retained,
serialized durable publication before command responses. Slice 3B reconciles owner
closeout against current operational evidence/audit and manifest coverage, retaining
plain historical Session Record validation without legacy writers. This bounded
replacement is complete after independent validation and corrective re-audit PASS
(W054). The combined Decision 377-378 replacement is implemented and accepted in
W055 after functional audit PASS and targeted correction of the sole residual P3.
No future streaming or deployment validation is claimed.

Decision 378 now requires clean replacement: installation declarations and
Experiment selections govern supported adapter scientific production and local
persistence, separately from operational evidence without content/size/name
heuristics. Legacy collection contracts, scientific-envelope transport/persistence/
audit/recovery/compatibility machinery, and dead functions/types/tests must be
removed when no accepted responsibility remains. Entries below map existing code,
not approved target APIs. Retain operational evidence and historical-readback
responsibilities; preserve Q019 guarantees. W055 records the combined functional
audit PASS, initial clean-replacement FAIL, and subsequent removal of the obsolete
HealthFakeAdapter constructor setting with nine targeted tests PASS. The user and
ICC determined that no further independent re-audit was needed for this test-only
cleanup; the completed replacement is accepted, not a new post-correction audit PASS.

W054 records initial developer verification (841 passed, seven optional skips),
independent validation, initial audit FAIL for the P2 release race and P3 obsolete
test configuration, both corrections, and final corrective re-audit PASS. Corrective
developer checks passed 32 focused tests and 847 full-regression tests with seven
optional skips; independent re-audit passed 25 tests and ten probes. These are
separate overlapping runs, not complete deployment; final Decision 377-378
implementation acceptance is recorded separately in W055.

Q019 is CLOSED following W041-W049 slice completion and W050 overall software
integration validation/audit PASS. The permanent sequential Normal Stop regression
uses Session-filtered test delivery; no production API changed during closure.
Q022, Q024, Phase 16, and M015 remain OPEN. Hardware, multi-host deployment,
external NATS deployment, and power-loss guarantees are not established by this closure.

## Accepted Q019 closeout architecture (W041-W049 bounded slices validated; overall software integration validated in W050)

Decisions 356-365 qualify historical Session closeout and collection-evidence
contracts. The accepted flow is producer publication confirmations, one
Controller Session-scoped completion marker, independently verified Ingestor
consumption, and Stage A acquisition evidence/audit/summary plus final Session
Record preservation. Stage A permits successful completion and applicable binding
release without waiting for scientific collection. StorageManager durably preserves
Ingestor's existing handoff for later operator-selected stopped-Session collection
without restoring original bindings; its own collection evidence is directly
appended in Stage B with distinct summary provenance. Permanent closure requires a
separate explicit operator request, all applicable collection outcomes durably
recorded, no unresolved evidence writes, and verified consistent durable archive
preservation. It does not require every artifact to be retrieved or verified;
confirmed closed archives are immutable, including after restart. W046 explicit
closure is complete with independent manual validation and targeted independent
re-audit PASS after correction. Closure is separate from collection outcomes and Session lifecycle.
Decision 361 requires restart-safe Session-specific receiving progress and verified
contiguous JetStream acknowledgment coverage of the full relevant publication
interval. Decision 362 records stages/closure in the existing summary, requiring
verified consistent durability rather than trusting a status field. Decision 363
requires temporary durable outcome/evidence-ID preservation before direct archival,
duplicate protection, and safe evidence-write recovery without transfer replay.
Decision 364 specifies a separate small JSON handoff in the existing Session
directory, validation after restart, and existing persistent Session information
for selection. No exact filename, new API, or registry schema is specified.
Decision 365 requires complete Normal Stop confirmations; authorized Kill Session
preserves explicitly partial information and existing safety without automatic
collection or permanent archive closure. Unknown outcomes remain unconfirmed.

W048's synchronized clarification in Decisions 113, 362, 364, and 365 uses canonical
`experiment_abort` for an active Experiment during Kill Session, separately records
unconfirmed cleanup, preserves available evidence without inventing completeness,
and permits later operator-requested collection from available verified artifact
information. Bounded W048 Kill and partial preservation are complete with independent manual validation and final re-audit PASS after corrections.
Decisions 034/365 permit Kill to transition the Session to `aborted` despite
unconfirmed participant cleanup. `cleanup_occurred=True` denotes the Session's
local cleanup procedure only; participant cleanup, hardware safety, and resource-
release obligations remain separately represented and protected by existing safety
and authorized recovery requirements. This does not weaken Normal Stop guarantees.
The complete-receipt Stage A writer retains its Normal Stop checks. A separate Kill
entry point preserves available journal-backed evidence, the intake audit, final
aborted Session Record, explicit uncertainty, and the existing handoff without
claiming complete receipt or releasing participant reservations. Persisted partial
baselines support later collection without original runtime bindings.
Decision 364 permits a partial handoff to incorporate additional verified manifest
evidence from authorized recovery only before the first Stage B collection attempt.
Refresh must preserve existing evidence, follow the Ingestor compiler, and confirm
durability. Beginning any collection attempt, including failed or incomplete
attempts, makes the handoff immutable; historical evidence, collection outcomes,
and permanent archive closure cannot be rewritten. Refresh checks existing durable
administrator/recovery evidence, appends new accepted evidence and audit without
changing historical bytes or the final record, and verifies handoff/summary readback.
The existing summary durably records collection start before partial-handoff
retrieval. Collection, refresh, closure, and archive repair serialize on the stable
final record using nonblocking OS file locks as well as the existing owner lock;
no lock file is introduced. Interrupted writes require explicit existing authorized
archive repair, including for an explicitly identified partial archive after restart.
W048 is complete with targeted developer testing, independent manual validation, and final re-audit PASS after corrections. No new lifecycle state, infrastructure,
automatic collection, or implicit archive closure is specified.

Admitted Kill obligations are retained before asynchronous shutdown, independently
of archive success. Ingestor release requires matching durable handoff and evidence
coverage even with empty intake or unavailable confirmation. Kill retry and
Controller release reject current operational evidence/audit not represented in
durable preservation; final Session identity/lifecycle and historical contents
remain protected. Repeated Kill reports verified durable closure state.
W048 records both failed audit rounds, their corrections, and the final PASS.

Decision 366's supported publication prerequisite is complete with automated
coverage, independent manual validation, and targeted independent re-audit PASS
after the cursor-race correction (W042): participating
AcquisitionNodes publish applicable evidence before existing successful completion
responses, regardless of selected-device optionality. Controller and
SynchronizationManager complete applicable closing-Session publication before the
single marker; Ingestor's locally journaled evidence needs no JetStream round trip.
AcquisitionNode command handlers now publish evidence before results and retain
unconfirmed publications for explicit later operations. No separate producer
confirmation message is added; W041's receiving foundation remains unchanged.
After existing stop orchestration, callers explicitly invoke
`Controller.publish_acquisition_evidence_completion(communication=..., result_window_s=...)`.
It requires a stopping Session, confirmed cleanup, correlated successful node stops,
and one configured synchronization participant. Active or unconsumed Controller
health inputs block publication without polling or replay; current retained broker
history is read back when a health subscription exists. Controller closes only its
own Session publication boundary and publishes retained decisions, rejection
evidence, and unconfirmed scoped publications before the stable marker. Interrupted
publication retains message identities; later explicit calls can republish identical
messages, while confirmed repeated calls do not emit another marker. No receipt,
archival, successful Normal Stop, or Session completion is claimed by this API.

The receiving foundation, producer/marker prerequisite, and bounded Stage A
archival are validated in W041-W043; bounded Normal Stop integration is complete
with independent validation and targeted re-audit PASS after correction (W047).
W048 Kill is complete with independent manual validation and final re-audit PASS after corrections;
overall Q019 software integration validation is complete in W050.
The function entries below also describe historical paths, including Ingestor-routed
collection evidence and stopping-Session collection before finalization. Do not
interpret those implementations as Stage A/Stage B or Kill Session support.
Session intake binds a durable explicit-ACK JetStream consumer to the existing
journal, preserving journal-before-server-confirmed-ACK and known-Session
deduplication/recovery. `verify_acquisition_evidence_receipt(marker)` checks exact
journal-backed marker acceptance, original stream/consumer identity, retained
history, and contiguous ACK progress, with asynchronous readback rechecks. It reads
Session-matching broker publications through the marker and reconciles their exact
identities/content against the current retained journal, not message-count equality.
Content and duplicate-ID comparisons reuse Ingestor's canonical serializer and
preserve JSON type distinctions, including both marker checks.
Ingestor holds its intake lock through the final synchronous confirmation, rejecting
missing, incomplete, conflicting, or unverifiable journal coverage without repair.
The minimal marker uses the existing RuntimeEvidenceMessage with evidence_type
`acquisition_evidence_completion`; this readback does not certify producer
confirmations, Normal Stop completeness, or archival preservation.
Without a trusted narrower Session interval, confirmation requires intact stream
history from sequence 1. Missing/truncated history (even unrelated history), unknown
original receiving position, consumer replacement/configuration drift, or broker
failure remains unconfirmed; a missing durable position is not silently repaired.
The receipt foundation and disjoint routing prerequisite are complete with automated
testing, independent manual IPython validation, and final independent re-audit PASS
after both corrections (W041), using isolated local JetStream and controlled doubles.
Verification has linear broker-history read cost; no external-cluster or hardware
validation is claimed. W042 separately closes the producer/marker prerequisite.
The bounded Stage A archival slice is complete with developer automated testing,
independent manual IPython validation, and independent audit PASS (W043).
After W042 publication, use
`await controller.archive_acquisition_evidence(communication=ingestor_communication)`.
It verifies W041 receipt, protects current journal/intake coverage, and passes the
existing persistent compilation and actual Session Record evidence to StorageManager.
The existing summary adds `stage_a_complete`, `archive_closed=False`, marker identity/
sequence, and Ingestor evidence-origin IDs. Current exact readback of all products
and the final Session Record is required; a status flag alone is not confirmation.
Intake, storage, and Controller admission locks cover synchronous persistence/commit
in that order, with no lock held during asynchronous receipt verification.
The Session remains stopping and bound; no handoff is written or resources released.
Interrupted writes require existing authorized recovery, not ordinary retry repair;
retry after incomplete receipt and repeated healthy Stage A writes remain supported.
The bounded Decision 364 handoff slice is complete with developer automated testing,
independent manual IPython validation, and independent audit PASS (W044). After Stage A, explicitly
call `controller.preserve_artifact_collection_handoff()`; protected journal/intake
compilation is persisted separately as `session_<session_id>/artifact_collection_handoff.json`.
StorageManager uses fsynced same-directory temporary contents, non-overwriting
hard-link publication, supported directory fsync, and exact readback. Identical
retries reconfirm durability without rewriting; conflicting/corrupt files are
refused. Unconfirmed writes remain visible in existing unfinished-record diagnostics.
`storage.read_artifact_collection_handoff(session_id)` validates known-Session
readback after restart without original runtime bindings. Applicable Q019 Controller
and Ingestor release guards require current handoff coverage. Legacy non-Q019 release
paths are unchanged. No lifecycle completion or release is performed by preservation.
Bounded Stage B collection/direct evidence persistence is complete with developer
automated testing, independent manual validation, and final targeted independent
re-audit PASS after correction (W045). The initial audit failed on two P2 findings;
corrections block inconsistent provenance from authorizing archive replacement and
reject cross-Session envelopes or incomplete intake audit as a trusted baseline.
`Controller.collect_saved_session_artifacts(session_id, evidence_id=...)` delegates
to StorageManager without restoring a Session binding. Persisted evidence, audit,
summary, final record, and handoff establish a known-Session baseline after restart
or another Session's archival; file/supported-directory fsync and reread reconfirm
durability without content replacement. Collection uses existing retrieval/light verification.
`artifact_collection_outcome.json` temporarily retains the existing collection
message and stable caller-supplied identity before direct append; summary origin
IDs distinguish Ingestor evidence from StorageManager evidence. Original acquisition
bytes, audit, final record, and handoff remain unchanged. Current readback, not a
status flag, confirms preservation; no JetStream publication or invented audit is used.
An identified pending append requires the existing authorized `recover_archive_write`
operation with `obligation={"session_id": ..., "evidence_id": ...}`. It can complete
only the matching append/summary, never refetch artifacts or rewrite confirmed
history. Unknown interruption outcomes are distinct from proven scientific loss.
The existing preservation lock serializes owner operations; known-Session lookup
does not discover all pending work. This does not support multiple simultaneously
authoritative StorageManagers sharing a directory. Explicit permanent closure is
available through `storage.close_session_evidence_archive(session_id)`; it validates
current products under the preservation lock, atomically publishes a fsynced summary,
and reconfirms all products before returning. Failed/unknown artifact outcomes do
not block closure when their evidence is durable. Pending writes or inconsistent
products do block it. Repeated/restarted requests reconfirm closed contents without
rewriting them. Generic final-record writing and authorized recovery honor closure;
record serialization/write is serialized with closure. W046 is complete: initial
developer tests 27/27 and independent manual validation 8/8 PASS; initial audit FAIL
for the unresolved-path guard; normalized target/root correction with developer
tests 6/6 and independent validation 2/2 PASS; final targeted re-audit PASS with no
remaining confirmed P0-P3 findings. Historical failure and correction are retained.
Bounded Normal Stop is complete in W047; W048 Kill is complete with independent validation and final re-audit PASS after corrections. W049 eligible-Session selection is complete with independent manual validation and final independent audit PASS after correction;
overall Q019 software integration validation is complete in W050.
W033/M013, W035, W039, and W040 retain
their validated scopes. Q019 is CLOSED in W050; Q024, Q022, Phase 16, and M015 remain OPEN. No
additional architectural API or storage schema is defined here.

## Phase 16 accepted responsibilities (binding release, maintenance, shutdown, and startup/return slices complete)

**Current status, November 23, 2026:** Phase 16 operational software scope is
CLOSED using W035-W038 independent validation/audits; see the
[closure assessment](framework_milestones.md#phase-16---operational-service-lifetime-and-framework-stopkill).
Reported Ubuntu-Jetson acquisition and sequential execution add bounded hardware
evidence, not new API behavior or an audit of every deployed path. M015, Q022,
Q024 and broader G5 remain OPEN. Historical open-status statements below retain
their original checkpoint context; deferred memory/recovery and later reliability
corrections are not closed by this entry.

The implemented historical Decision 323 uses the Evidence Archive's deployment-scoped
`framework/evidence/` partition for Session-independent runtime evidence with
`session_id=None`. It requires exact evidence/audit/summary preservation without
a Session Record. Individual-service stop/kill/cancel remains separate from
Session-binding release and coordinated framework shutdown; W036 records its
completed software validation and independent audit.

Decision 354 now supersedes that shared framework layout architecturally with
`framework/evidence/YYYY-MM/` partitions; bounded monthly implementation uses
StorageManager's UTC archival-write month and leaves older/shared-layout products
unchanged. This bounded slice is CLOSED in W071 after independent ICC IPython
validation (6/6 PASS) and implementation/source review PASS with no confirmed
P0-P3 findings; see validated_workflows.md for limitations. Bounded Decision 349/393 journal retirement is CLOSED in W070B after
independent ICC validation and source audit PASS. Decision 350's supported terminal
disposal and bounded working-copy/monthly recovery are now CLOSED in Package 2;
broader Decision 353/435 memory retirement remains deferred and Q024 remains OPEN.
Supported Decisions 351-352 startup reconciliation is complete, independently
manually validated and independently re-audited PASS after correction in W040.
Q024-B remains complete in W039 and Decision 336 remains partially implemented.

The existing `InMemoryIngestor.compile_framework_runtime_evidence()` and
`framework_preservation_guard()` operate on cumulative retained evidence/audit.
`PersistentStorageManager.write_framework_evidence_archive()` writes only new
evidence/audit suffixes into the current UTC month (updating only that month's
open products); `get_framework_preservation_confirmation()` verifies cumulative
coverage across retained partitions for existing callers. Maintenance and Controller
lookups still require those historical products, so no archive is declared safe
to delete and cumulative read/memory cost remains. Decision 437 does not require
historical deletion-independence certification; operators retain the evidence-loss
warning and no automatic historical deletion is introduced. Q019
is CLOSED; Q024, Q022, Phase 16 and M015 remain OPEN.

### Decisions 351-352 startup integration (complete, independently validated and audited)

W040 records ICC review, independent manual validation and correction revalidation,
the initial failed audit, and final independent re-audit PASS after both corrections.
This completes only the supported startup reconciliation/reservation-protection slice.

The existing `NatsServiceMaintenanceCommunication.start()` now invokes Controller
reconciliation automatically after startup subscriptions and announcements. Known
remote identities come from explicit `startup_participants`, or the existing
configured dependency participants when no broader scope is supplied; this is not
discovery or a registry. A nonempty scope requires explicit positive
`startup_result_window_s`, bounding publication and result waiting for each existing
`check_readiness` request. A bare Controller constructor performs no remote startup
or discovery, and an empty configured scope cannot identify omitted participants.

Startup evidence uses the already configured maintenance RuntimeParticipant identity
and Ingestor/StorageManager dependencies; ordinary Session orchestration still
requires its own explicit collaborators. Current correlated replies carry
existing service-owned diagnostics. Node reports
keep actual acquisition/failure, Session binding/reservation, local finalization,
manifest acceptance, and device cleanup separate. Controller reports active,
stopped, failed, or unknown observations and owner-reported Session identities,
not Session replicas or inferred participant completion. Node conditions derive
from actual running/failure flags; other service conditions use explicit operational
retirement confirmation, not technical readiness alone. Legacy readiness-only
replies lacking these conditions remain unknown. Each participant is
independent; missing/failed communication stays unknown without stopping acquisition
or releasing reservations. Repeated unchanged findings reuse reconciliation evidence
through the existing framework preservation path. Existing separately authorized
Q024-B preservation/cleanup and Session-keyed release remain owner-guarded; no new
coordinated recovery command or canonical Session restoration is implemented.

Startup/readiness announcements retain and journal new evidence before checking
existing archive safety under the preservation locks; damaged or unconfirmed
products remain untouched and generate preservation warnings, not automatic repair.
Optional malformed diagnostic collections do not prevent observing other participants.

Decisions 304-321 establish Session-independent and GUI-independent lifetime for
Controller, AcquisitionNode, Ingestor, StorageManager, and SynchronizationManager.
Session-specific collaborators remain subject to existing creation, binding,
cleanup, and bounded-memory contracts; DeviceManager and DeviceAdapters are not
new independently operating services. This is not a claim that all current
collaborators already implement successive-Session reuse.

Controller coordinates general framework shutdown through existing
distributed command/result boundaries; individual administrative service
maintenance may be independent through a local interface. Participants retain
closeout ownership and independently release confirmed Session bindings under
Decision 313. These responsibilities are distinct from implemented Session
stop/finalization and must not initiate collection, verification, transfer, or
export. Decision 325 accepts an explicit Session-independent `RuntimeParticipant`
scope, an informational local `check_stop_readiness` survey, and sequential
dependency-safe stops with blocker evaluation at each actual stop command.
SynchronizationManager retires before Ingestor, then StorageManager and Controller;
each blocked service requires separate kill authorization, without restarting
already stopped services. Controller preserves required coordination evidence
while Ingestor and StorageManager remain available. This coordinated shutdown
implementation is complete, manually software-validated, and independently
re-audited PASS (W037). Decision 326 accepts a coordinated
`prepare_stop` operation for StorageManager followed by Controller while Ingestor
is operational: actual cleanup results and the final preservation checkpoint are
archived before Ingestor retirement. Preparation is not operational retirement.
Prepared StorageManager and Controller then retire in the accepted order without
invoking retired evidence capabilities; later confirmations are retained through
existing command/results, not described as newly archived evidence. The
prepared-retirement guards require complete current Evidence Archive coverage of
Ingestor's retained final persistent evidence and all intake audit, including
rejected, duplicate, and nonpersistent-message intake. They check before and after
asynchronous callbacks and hold preservation/admission locks through commitment;
missing coverage prevents orderly retirement confirmation. No synchronous lock
spans an await and no new post-Ingestor archival obligation is introduced.
`Controller.shutdown_framework()` coordinates these stages; W036 remains unchanged outside
coordinated shutdown. Decisions 318-319 accept Session-independent
framework evidence through existing infrastructure, not a separate evidence system. Independent
startup/readiness and returning-service recognition do not resume interrupted
work. Q025 is resolved architecturally; Q019 is CLOSED in W050; Q024 remains open.
Individual-service maintenance now has a narrow implementation through the
target-owned ServiceMaintenanceInterface and existing participant commands.
It is manually software-validated and independently audited PASS (W036). Progressive
two-phase coordinated shutdown is separately validated in W037; independent
startup/returning-service integration is complete and separately validated in W038.
Phase 16/M015 remain open;
W035's Session-binding release validation is unchanged.

Decisions 327-331 now accept and synchronize startup/return announcements using
existing RuntimeParticipant/ServiceReadiness contracts, direct configured-dependency
updates, protected reuse, and framework evidence for unresolved work and explicit
administrator decisions. This narrow startup/return implementation slice is complete,
independently manually software-validated, and independently re-audited PASS (W038)
after correction of the two initial P2 readiness findings.
Existing service-owned administrative,
NATS, readiness, and framework evidence interfaces are extended below, without
a registry or another service-management component. Execution beyond supported
Q024-B cases remains Q024,
deployment/discovery details remain Q022, and Session-wide consumption remains Q019.

### Q024 narrow implementation (complete, independently validated and audited)

The narrow Decisions 332-338 implementation slice has automated coverage,
independent manual IPython validation PASS (10 scenarios), and independent read-only
source audit PASS with no blocking findings, as reported for documentation closure.
Decision 336 remains partially implemented: only guarded release of redundant
producer-owned evidence copies. No new validation was executed during closure.

Decisions 332-338 now have service-owned `maintenance_diagnostics(ingestor,
storage_manager)` readbacks on Controller, AcquisitionNode, InMemoryIngestor,
PersistentStorageManager, and SynchronizationManager. Existing `check_readiness`
results and changed readiness evidence carry these owner-specific diagnostics,
not a universal recovery schema. Actual completion, administrative abandonment,
recoverability assessments, and affected/broader restrictions remain distinct.

Explicit drop adds an abandoned obligation outcome to the existing administrator
decision evidence without executing recovery or claiming cleanup. After current
complete framework archival, exact journal-backed acceptance, and existing
resource/closeout/admission checks, a drop referencing an `evidence_id` or
`stop_attempt_id` may retire redundant interface-owned producer evidence copies.
Intake, archival, and admission locks protect that synchronous memory commitment;
no lock spans publication or an await. Administrative decisions, command/result
and attempt history, resource guards, scientific records, and journals remain.
The actual release checkpoint is retained before submission; failure to archive
that checkpoint leaves a visible preservation obligation, not an invented undo.

Reporting is informational and does not authorize unrelated work; existing owner
guards remain authoritative. Resource-specific abandonment/cleanup beyond the
supported Q024-B cases below, wider cache retirement with undefined idempotency
lifetimes, and application recovery remain deferred. W035-W038 are
unchanged; this narrow implementation slice is complete, independently validated,
and independently audited. Broader Q024 application recovery, journal lifecycle,
and execution/cleanup beyond supported Q024-B cases remain OPEN. Q019, Q022,
Q024, Phase 16, and M015 remain open.

### Q024-B supported implementation (complete, independently validated and audited)

Decisions 339-348 have completed supported service-owned recovery and informational
reconciliation with automated coverage, independent manual validation, and final
independent read-only re-audit PASS after correction (W039), not application restoration
or closure of broader Q024.
Existing `record_administrator_decision(administrator_id, "resume", details)`
records authorization with `details.operation`, `details.obligation`, and the
exact execution `details.command_id`. A concrete existing-envelope command
references `authorization_evidence_id` and the same `obligation`; the owner
rechecks journal acceptance, scope, dependencies, concurrency, and safety before
action. Duplicate command identities return their original result, not a retry;
cancellation before action retains failure, while cancellation after confirmed
action retains its actual outcome with an incomplete-preservation warning.

Supported actions are archive rewrites from current trusted Ingestor compilation,
Session Record rewrites from retained complete original inputs, fresh artifact
transfers through existing retrieval/verification, independent supported local
artifact finalization, and unfinished device cleanup. Authorization and attempt
must be journal-accepted before action. Actual success and subsequent outcome
archival remain distinct, with visible warnings and retained evidence on failure.
Fresh transfer also creates/submits the existing persistent global collection
evidence. Unproven temporary copies are not reclaimed, unexpected final copies
are not overwritten, uncertain scientific writes are not repaired, and resources
are not automatically released.

Controller `reconcile_outcomes` reads retained participant/command evidence and
current durable preservation without commands or lifecycle changes. Missing and
conflicting outcomes stay unresolved; unchanged findings add no redundant evidence.
Optional/non-mapping command details remain unassociated uncertainty; only explicit
matching Session identities establish Session-scoped command outcomes. Supported
artifact recovery resubmits retained identical finalized-manifest evidence only
on a separately authorized attempt when durable acceptance remains unconfirmed,
without refinalizing scientific records or claiming success without that acceptance.
SynchronizationManager `reconcile_timing` reads journal-backed historical mappings
and reports continuity/uncertainty using explicit active-Session context, without
activating old mappings or restoring a clock. Diagnosed ongoing lost-time scopes
cannot silently restart at zero. Informational evidence is retained but does not
implicitly repair an unconfirmed archive, including corruption during publication.
Ingestor known-Session reconstruction, W035-W038, and historical validation records
remain unchanged. W039 preserves the initial failed audit, correction, focused
revalidation, and final PASS. Decision 336 remains partial; broader Q024, Q019,
Q022, Phase 16, and M015 remain OPEN.

Decision 322 additionally makes every ControllerActionDecision persistent,
including no-mutation outcomes. Accepted ownership remains Controller-produced
RuntimeEvidenceMessage with is_persistent=True -> Ingestor compilation ->
StorageManager Evidence Archive writing. Controller binding release requires
confirmed archival of all its Session's decisions plus required cleanup and
Session Record obligations, not merely publication. The narrow follow-up now
implements decision-message packaging, submission to an attached Ingestor, and
owner-specific confirmation of the exact messages in the current successfully
written archive, held stable through binding-release commitment. Without an attached Ingestor, retained messages are available for
caller-managed publication through the existing boundary; publication alone
cannot confirm archival. Local Session start and finalization require an explicit
Ingestor reference and report its absence without using a node-owned fallback.
Controller Session Records retain Session context without scientific envelopes
or their obsolete audit; raw runtime evidence and runtime-evidence intake audit
are written through the Evidence Archive. The narrow Controller/Ingestor/
SynchronizationManager release slice is complete, manually software-validated,
and independently audited PASS (W035); Phase 16 remains incomplete and Q019/Q024
remain open.

## Slice 28 implementation (independent validation and audit pending)

Decisions 281-301 now have a Controller-owned pre-Session launch path over the
existing NATS command/result boundary. Controlled broker-double tests exercise
real message serialization, handlers, resource resolution, participant-local
preparation, cleanup-confirmed rollback, and local-finalization reservation
release. They are not live NATS, multi-process, hardware, manual IPython, or
independent audit validation. M015 remains pending; no new workflow is claimed.

**Implemented correction (Decision 302):** Successful device shutdown and required
device cleanup return retained adapters to DECLARED; failed cleanup retains FAILED.
DeviceAdapter completes adapter-specific resource cleanup before the generic state
transition, and DeviceManager coordinates it without device-specific resets.
AcquisitionNode retains instances and deployment configuration, applies each
Session's own configuration, and withholds safe-reuse readiness and reservation
release until all required local Session cleanup is confirmed. Declared readiness
does not initialize hardware or authorize acquisition. Controller only evaluates
readiness and orchestrates launch/release. Simulated and broker-double regression
tests cover sequential reuse; independent validation/audit and M015 closure remain
pending. No public reset operation or lifecycle state was added.

Controller may be constructed without local participant references. AcquisitionNode
still receives its existing deployment-local runtime collaborators and explicit
device declarations; no remote Python references or Session replicas are sent.
Missing/invalid reports remain unknown, and unconfirmed initialization or cleanup
never becomes assumed success. Node reservations remain protected without cleanup
confirmation. Session retains the initialization-completion and lifecycle boundary.

Participants independently connect to external NATS. Session-specific commands
use real identities; readiness/inventory commands may omit Session identity.
Ingestor prepares a deployment-local recovery journal before subscribing to Session
evidence. SynchronizationManager prepares Session state without new timing math.
Nodes create their own LocalStorageManagers using deployment roots. Historical
direct-object Session initialization still permits explicit local root overrides;
distributed launch rejects Controller-selected node roots.

Existing local Experiment orchestration and persistence/finalization APIs remain
available; Slice 28 does not add remote Experiment lifecycle activation or a new
remote evidence-compilation/persistence protocol. The narrow Session-binding
release slice under Decisions 313 and 322 is now complete (W035). Controller explicitly releases a terminal
reference after confirmed runtime cleanup and successful final persistence, retaining
a bounded last-release outcome and leaving durable files untouched. Ingestor and
SynchronizationManager can release empty bindings (synchronization also requires
stopped Session Time). Evidence-bearing Ingestor release now requires the exact
persistent-message and complete runtime-audit snapshot confirmed by StorageManager,
plus terminal lifecycle evidence in the existing final Session Record. Historical
scientific-envelope fields remain read-only saved data. Intake and release
commit share a lock; additional intake invalidates earlier archive coverage.
Ingestor also holds StorageManager's preservation guard through commitment,
with intake locked before storage. Archive/final-record writers never acquire
Ingestor intake. Controller rechecks current archival coverage after asynchronous
unsubscription and holds the same storage guard through its synchronous commit;
it never holds that guard across an await. Release captures the Session object
identity and its subscriptions, rechecks identity after each unsubscription await
and before retirement, and returns stale-operation failures without recording
them against a newer binding. Archive rewrites and release commits
are serialized, without freezing future archive writes or resolving Q019/Q024.
SynchronizationManager releases after active mappings retire, Session Time stops,
and every mapping update has confirmed journal-backed Ingestor acceptance, without
waiting for subsequent archival. Controller
decision-bearing release now requires exact decision-message inclusion in
successfully written archive input, with changes after compilation invalidating
that confirmation. Confirmed release retires temporary decisions and leaves
durable evidence intact. No Q019 drain protocol is implemented. Automated
broker-double tests exercise successive Sessions with empty central evidence-owner
bindings.
Follow-up tests additionally exercise Controller-specific evidence-bearing release,
subset/stale compilation, publication without archival confirmation, failure
retention, evidence-bearing service reuse, and concurrent intake/release. These
are automated implementation checks. W035 separately records manual IPython
validation and independent audit PASS, including overlapping/stale release,
preservation of the newer Session, continued acquisition, and cleanup. Independent
focused tests passed 152; full discovery ran 493 with 486 passed, 7 optional skips,
and zero failures. Negative controls reproduced the original concurrency defect
with identity checks disabled. These are prior validation results, not tests run
during documentation synchronization or real hardware/external NATS validation.
The existing local Controller release refreshes the terminal Session Record before
Ingestor release; synchronization handoff is confirmed while Ingestor retains its
accepted evidence. These checks do not establish Session-wide producer completeness.

Discovery, deployment configuration, scheduling, stale reservations/restart,
retention/deletion, durable pre-Session auditing, and Q019's evidence-consumption
guarantee remain deferred. M014/W034 retain completed Slice 27 scope and status.

## src/lab_sync_acquisition/__init__.py

- AcquisitionHealthPolicy: Public import for immutable plain-data acquisition-health policy definitions and observation-vocabulary validation.
- ActiveExperimentRuntimeContext: Public import for immutable runtime-only Experiment identity and start Session Time supplied to AcquisitionNode.
- AcquisitionNodeLocalTimeReport: Public import for immutable plain local-time samples reported to SynchronizationManager without becoming synchronization evidence.
- AcquisitionIterationSummary: Public import for the result of one bounded AcquisitionNode iteration.
- AcquisitionNode: Public import for bounded acquisition runtime execution, AcquisitionNode-owned runtime timestamping, separate active Experiment timing and health context, linked observation/interpretation evidence, configured batching, writable failure-evidence readiness, and sender-side failure handling.
- AcquisitionNodeReadiness: Public import for node-scoped required-service readiness, independent per-device reports, and Session-keyed reservation status.
- ARTIFACT_MANIFEST_EVIDENCE_TYPE: Public evidence-type vocabulary for artifact lifecycle manifests carried through RuntimeEvidenceMessage and LAB_EVIDENCE.
- Controller: Public import for local single-session orchestration or pre-Session distributed resource resolution, reservation, launch, and cleanup orchestration.
- ControllerActionDecision: Public import for one immutable Controller decision using the normalized local execution vocabulary and derived from explicitly presented HealthInterpretationEvidence.
- ControllerCommandResult: Public import for one Controller command outcome.
- COMMAND_RESULT_STATUSES: Public immutable vocabulary of accepted runtime command-result statuses.
- DeviceAdapter: Public import for the minimum live runtime control interface for one device adapter.
- DeviceAdapterLifecycleError: Public import for invalid live adapter lifecycle operations.
- DeviceAdapterState: Public import for minimum live adapter lifecycle states.
- DeviceDeclaration: Public import for persistent/config declarations of intended session devices.
- ScientificProductDeclaration: Public import for immutable available-product declarations containing schema, storage format, and optional known size/rate and storage requirements.
- ScientificOutputSelection: Public import for immutable Experiment selections referencing source device, AcquisitionNode, and declared product identities without format overrides.
- DeviceLifecycleResult: Public import for per-adapter Device Manager lifecycle call results.
- DeviceManager: Public import for coordinating already-created live Device Adapters.
- DeviceReadiness: Public import for the shared readiness record produced by DeviceManager and consumed by Session.
- DeviceReadinessNotImplementedError: Public import for base adapters without concrete readiness behavior.
- DeviceReadinessSummary: Public import for aggregated Device Manager readiness results.
- ExpectedParticipant: Public import for a plain-data declaration of expected contribution during one Experiment.
- ExperimentDescriptor: Public import for the persistent scientific identity of one Experiment within a Session.
- ExperimentLifecycleEvidence: Public import for canonical Session-owned Experiment start, normal-stop, and failure evidence.
- ExperimentRuntimeHealthMapping: Public import for one explicit live-source Experiment health assignment as plain runtime data.
- ExperimentScopedHealthObservation: Public import for an identified evidence-only Experiment health condition detected by AcquisitionNode.
- HealthInterpretationEvidence: Public import for immutable plain-data evidence explicitly linked to the Health Observation interpreted by AcquisitionHealthPolicy without executing framework action.
- LAB_COMMANDS: Public JetStream subject filter for durable runtime commands.
- LAB_COMMAND_RESULTS: Public JetStream subject filter for durable runtime command results.
- LAB_EVIDENCE: Public JetStream subject filter for durable runtime evidence.
- MESSAGE_CLASSES: Public immutable vocabulary of runtime message classes.
- MAPPING_UPDATE_EVIDENCE_TYPE: Public evidence-type vocabulary for MappingUpdateEvidence carried through RuntimeEvidenceMessage.
- MappingUpdateEvidence: Public import for immutable SynchronizationManager-owned active mapping lifecycle evidence.
- RUNTIME_CONTROL_COMMAND_RESULT_STATUSES: Public immutable final-status subset used by Phase 10 runtime-control commands.
- RuntimeCommandMessage: Public immutable plain-data runtime command message.
- RuntimeCommandResultMessage: Public immutable plain-data runtime command-result message.
- RuntimeEvidenceMessage: Public immutable plain-data durable evidence message carrying producer-supplied persistence intent.
- RuntimeParticipant: Public immutable component_type/component_id identity currently used in SessionConfig to declare expected runtime participation.
- UnresolvedCommandOutcome: Public immutable issuer evidence that one expected command target did not return a result within the issuer-defined window.
- GroupCommandOutcome: Public immutable issuer-owned aggregate of returned command results and unresolved expected targets for one component group.
- RuntimeTelemetryMessage: Public immutable plain-data transient telemetry message.
- DeviceStatus: Public import for live adapter status snapshots.
- DurablePublicationError: Public import for explicit durable publication failure context without buffering or retry behavior.
- InMemoryIngestor: Public import for operational evidence and manifest intake with optional explicit known-Session recovery journaling.
- RuntimeEvidenceAuditRecord: Public import for one Ingestor audit record associated with durable runtime evidence intake.
- NatsCommunicationBoundary: Public import for real NATS connection, JetStream stream setup, message serialization, publication, subscription, and transport acknowledgement mechanics.
- NatsControllerCommunication: Public import for Controller-side durable command publication and command-result consumption.
- NatsAcquisitionNodeCommunication: Public import for targeted AcquisitionNode command consumption, local duplicate detection, explicit command execution, command-result publication, and runtime evidence publication.
- NatsIngestorCommunication: Public import for durable runtime evidence consumption into the existing Ingestor ownership boundary.
- NatsStorageManagerCommunication: Public import for current owner preservation readback over existing NATS command/results.
- NatsSynchronizationManagerCommunication: Public import for measured synchronization, readiness, Session preparation and timing closeout through the authoritative timing owner.
- NatsServiceMaintenanceCommunication: Public import for service-owned startup/readiness announcements and participant-scoped administrative commands using existing NATS pathways.
- ServiceMaintenanceInterface: Public import for service-owned dependency readiness, framework evidence, correlated stop/kill/cancel, and evidence-confirmed operational retirement.
- PersistentStorageManager: Public import for durable Session Records, Evidence Archives and scientific-artifact collection.
- SshRetrievalEndpoint, ArtifactRetrievalResult, ArtifactCollectionResult: Public imports for deployment-local SSH configuration and StorageManager artifact collection results.
- LifecycleTransition: Public import for recorded lifecycle transitions.
- OpenCVCameraConfig: Public import for explicit OpenCV camera initialization and polling configuration.
- ReadinessCheck: Public import for recorded readiness checks.
- Session: Public import for the runtime session lifecycle model.
- SessionConfig: Public immutable accepted run configuration with Session-scoped AcquisitionHealthPolicy definitions; Decision 461 removes the error-destination requirement while retaining explicit historical values for roundtrip compatibility.
- SeeedIMX219OpenCVCameraAdapter: Public import for the OpenCV-backed adapter producing explicitly selected frames with their local scientific metadata.
- SessionLifecycleError: Public import for lifecycle operation failures.
- SessionState: Public import for accepted Phase 1 session lifecycle states.
- ServiceReadiness: Public import for readiness records produced by framework services and consumed by Session initialization.
- SynchronizationManager: Public import for the minimal Phase 1 Session Time owner.
- SynchronizationMapping: Public import for one immutable SynchronizationManager-owned local-to-Session timing relationship.
- build_runtime_subject: Public helper that constructs concrete Session-scoped or accepted participant/framework-scoped runtime routing subjects.
- build_group_command_messages: Public helper that fans one command intent out to configured members of one component group.
- aggregate_group_command_results: Public issuer-side helper that combines per-target results and records absent expected targets as unresolved.
- parse_runtime_subject: Public helper that parses one concrete runtime routing subject into plain routing fields.

## src/lab_sync_acquisition/communication.py

- ARTIFACT_MANIFEST_EVIDENCE_TYPE: Identifies artifact-level lifecycle manifests as durable runtime evidence without defining transfer or storage schemas.
- MAPPING_UPDATE_EVIDENCE_TYPE: Identifies MappingUpdateEvidence carried as durable runtime evidence without changing timing ownership.
- RuntimeParticipant: Stores one plain component type and identifier, currently referenced by Session configuration, without transport addresses or a second identity system.
- UnresolvedCommandOutcome: Stores inspectable plain-data evidence for one expected target whose command result was absent from the issuer-defined result window.
- GroupCommandOutcome: Stores the issuer-owned aggregate outcome, individual results, and unresolved target evidence for one group command intent.
- RuntimeCommandMessage: Stores one immutable plain-data command intent with explicit source, target, Session, command identity, type, and payload, allowing Session-independent check_stop_readiness and prepare_stop alongside existing administrative commands.
- SERVICE_RECOVERY_COMMAND_TYPES: Lists concrete owner-specific administrative commands, including separately authorized temporary-evidence disposal, accepted by the existing message envelope and NATS routes, without a new message schema or universal recovery command.
- RuntimeCommandResultMessage: Stores one immutable plain-data command result and validates its shared status vocabulary.
- RuntimeEvidenceMessage: Stores one immutable plain-data evidence message with real Session identity or framework session_id=None plus producer-supplied persistence intent without interpreting meaning.
- RuntimeTelemetryMessage: Stores one immutable plain-data transient telemetry message without making it authoritative evidence.
- build_runtime_subject: Builds and validates Session-scoped routing or participant-scoped commands/results and framework evidence with session_id=None, without adding Session-independent telemetry.
- parse_runtime_subject: Parses an accepted concrete routing subject into plain routing fields.
- build_group_command_messages: Creates one targeted RuntimeCommandMessage per configured participant in an explicitly selected component group.
- aggregate_group_command_results: Computes the issuer-owned group outcome without broker or target-side aggregation and keeps missing results unresolved rather than failed.
- MESSAGE_CLASSES: Lists the accepted command, command-result, evidence, and telemetry message classes.
- COMMAND_RESULT_STATUSES: Lists the shared accepted, progress, succeeded, and failed status vocabulary.
- RUNTIME_CONTROL_COMMAND_RESULT_STATUSES: Lists the succeeded and failed subset for Phase 10 runtime-control commands.
- LAB_COMMANDS: Defines the durable command stream subject filter `messages.*.command.>`.
- LAB_COMMAND_RESULTS: Defines the durable command-result stream subject filter `messages.*.command_result.>`.
- LAB_EVIDENCE: Defines the durable evidence stream subject filter `messages.*.evidence.>`; telemetry intentionally has no JetStream filter constant.

## src/lab_sync_acquisition/acquisition_node_readiness.py

- AcquisitionNodeReadiness(node_id, reserved_for_session_id, role, device_readiness, service_readiness): Holds node-scoped readiness with reservation identity and computes ready from required services only, while retaining independent per-device results.

## src/lab_sync_acquisition/acquisition_health.py

- AcquisitionHealthPolicy: Stores named rule-specific evaluation substructures and observation-to-interpretation vocabulary, supports plain-data round trips, and validates interpretation keys against supplied supported observations.
- HealthInterpretationEvidence: Records the assigned policy's interpretation of one explicitly referenced Experiment-scoped Health Observation as immutable plain data without executing framework action.

## src/lab_sync_acquisition/acquisition_node.py

- AcquisitionIterationSummary(iteration_index, collections_seen, scientific_observations): Reports device collections and scientific observations accepted by LocalStorageManager, without envelope counters or per-iteration durability claims.
- AcquisitionNode: Owns bounded acquisition runtime execution and timestamping, stores separate active Experiment timing and health context, and emits explicitly linked ExperimentScopedHealthObservation and HealthInterpretationEvidence records without executing framework actions.
- AcquisitionNode.status(): Includes existing local cleanup confirmation as `cleanup_confirmed` for safe Session-binding release, alongside runtime, reservation, and active-context status.
- AcquisitionNode.scientific_acquisition_active: Reports a healthy running node with an active Experiment selecting scientific outputs, without claiming that hardware has delivered a frame.
- AcquisitionNode.__init__(session_id=None, device_manager=None, synchronization_manager=None, ingestor=None, node_id=None, role=None, acquisition_health_policies=(), error_evidence_location=None, *, default_local_storage_root=None, device_declarations=None, synchronization_source_id=None, deployment_device_configurations=None, configuration_source_path=None, required_filesystem=None): Configures runtime collaborators and optional mounted-storage protection, attempting only an absent authorized standard mount during construction and retaining failure as Not Ready.
- AcquisitionNode._require_storage_filesystem(*paths): Verifies optional mounted identity before node-owned storage access without mounting during reassessment/preparation.
- AcquisitionNode.maintenance_evidence(): Returns retained node operational, health and manifest evidence required at service retirement.
- AcquisitionNode.declared_devices: Returns the node's declared DeviceDeclaration/ScientificProductDeclaration inventory independently of Session selection and device availability.
- AcquisitionNode.get_inventory(): Returns declarations, classified definitions, scoped configured values and filtered administrative saved/loaded readback, without measured hardware properties.
- AcquisitionNode.update_device_configuration(device_id, parameters, *, expected_revision, administrator_id, authorized): Validates and durably publishes permitted settings under existing operation/reservation synchronization without changing loaded or accepted execution configuration.
- AcquisitionNode._configuration_blockers(own_operation=False): Derives persistence and lifecycle restrictions from existing owner state.
- AcquisitionNode._read_saved_configuration(): Validates safe file identity, complete hardware content and loaded declaration correspondence, returning content-derived revision.
- AcquisitionNode._administrative_configuration(definitions, own_operation=False): Projects current saved/loaded administrative values, availability and blockers without a separate configuration cache.
- AcquisitionNode.read_historical_artifacts(*, session_id=None): Delegates read-only manifest/metadata inventory to LocalStorageManager using the configured node root and identity without attaching historical storage, touching devices or changing the current reservation.
- AcquisitionNode.reserved_for_session_id: Returns the current exclusive Session reservation or None under the node-owned lock.
- AcquisitionNode.reserve(session_id): Atomically acquires an unreserved node, confirms the same owner's reservation idempotently, or rejects another owner without changing state.
- AcquisitionNode.release_reservation(session_id): Clears only the owner's confirmed-clean, nonrunning, locally finalized binding without deleting artifacts or waiting for global retrieval.
- AcquisitionNode.initialize_session(session_id, selected_devices, device_configurations=None, scientific_outputs=()): Checks the reservation and prepares selected adapters/storage/outputs using that Session's overrides or retained deployment configuration, retaining partial binding for cleanup and returning ServiceReadiness without a Session replica.
- AcquisitionNode.abort_session_initialization(session_id): Clears acquisition eligibility and confirms matching local device/storage cleanup only when every required stage succeeds, preserving reservation protection on failure and permitting later explicit completion without deleting evidence or finalized artifacts.
- AcquisitionNode.prepare_local_storage(session_id, declarations, root_path=None): Physically creates and attaches Session-authorized local storage using the node deployment root or an explicit historical local-workflow override.
- AcquisitionNode.check_node_readiness(additional_service_readiness=()): Reports every enabled declared device, including missing adapters, with service-only aggregate readiness and separate reservation state.
- AcquisitionNode._inventory_readiness: Completes deployment inventory readiness using DeviceManager results or explicit missing-adapter diagnostics without Session requiredness.
- AcquisitionNode.activate_experiment_runtime_context: Stores immutable active Experiment identity and start Session Time for Experiment Time derivation without owning lifecycle evidence.
- AcquisitionNode.clear_experiment_runtime_context: Clears active Experiment timing context without stopping Acquisition Runtime or changing health mapping.
- AcquisitionNode.receive_active_synchronization_mapping: Passively replaces AcquisitionNode's stored reference to the SynchronizationManager-owned active mapping without applying mapping mathematics.
- AcquisitionNode.synchronization_source_id: Exposes the configured remote synchronization identity, or None for a local development owner.
- AcquisitionNode.mapping_activation_history: Returns detached snapshots of Session-scoped mappings and node-local activation boundaries.
- AcquisitionNode.accept_synchronization_quality(session_id, source_id, quality): Checks authority/schema scope and assessment sequencing, derives trusted measurement ordering from existing quality history without promoting rejected anomalies, and atomically retains owner-issued mapping/quality at local application boundaries.
- AcquisitionNode.activate_experiment_runtime(context, health_mapping, *, authorized_mapping=None): Applies prepared timing and health context after acceptable synchronization, rejecting a supplied mapping mismatch before activation and preserving idempotent context/health scope.
- AcquisitionNode._synchronization_readiness: Reports current or acquisition-time validity using prospective quality application history and owner-issued expiry without owning mapping-quality decisions.
- AcquisitionNode._session_time(local_time_s=None): Applies the active authorized affine mapping locally, or reads the explicit in-process development owner.
- AcquisitionNode._collect_iteration: Holds the node reservation lock through collection/preservation so mapping activation is prospective and atomic.
- AcquisitionNode._record_degraded_timing: Retains one supported degraded-condition policy interpretation per assessment without executing a stop policy.
- AcquisitionNode.default_local_storage_root: Exposes the explicitly configured persistent root without mutation by Session overrides.
- AcquisitionNode.node_id: Exposes the configured AcquisitionNode identity used by scientific output selections.
- AcquisitionNode.local_storage_manager: Exposes the Session-attached local persistence collaborator without transferring persistence ownership.
- AcquisitionNode.attach_local_storage_manager: Checks Session/node/product identity, binds the existing mounted-storage requirement to the storage owner and prevents manager replacement.
- AcquisitionNode.prepare_experiment_scientific_outputs: Serializes preparation with cleanup under the existing reservation lock, rejects a stopped Session runtime, and returns ServiceReadiness after preparing explicit products without replacing the Session baseline.
- AcquisitionNode._prepare_experiment_scientific_outputs: Performs admitted device and scientific-stream preparation while its public caller holds the reservation lock, retaining partial products and cleanup failures.
- AcquisitionNode.scientific_output_storage_ids: Returns a readback copy of Experiment/device/product associations with LocalStorageManager runtime write handles.
- AcquisitionNode.finalize_experiment_scientific_outputs: Retires the Experiment's runtime identity and attempts LocalStorageManager finalization of every associated stream, returning finalized manifests or raising an error containing all failures without affecting other Experiments.
- AcquisitionNode.start_runtime(): Requires binding, preparation and acceptable synchronization, retains Session-start evidence and starts devices without resetting the remote clock on retries.
- AcquisitionNode.stop_runtime: Serializes cleanup with preparation and acquisition under the reservation lock, closes runtime admission and retains persistent Session-stop evidence and explicit cleanup uncertainty.
- AcquisitionNode._stop_runtime: Stops only currently running adapters and retries existing shutdown/finalization obligations from authoritative adapter and stream states without repeating completed device Stop transitions.
- AcquisitionNode.run_one_iteration(): Attempts local preservation of all completed scientific collections before operational intake, aggregating collection, persistence and evidence failures without replay or scientific-envelope intake.
- AcquisitionNode._persist_product_collection: Validates selected product and observation provenance and returns saved-row counts plus identified recording errors while continuing other writable rows and products.
- AcquisitionNode._failed_scientific_devices: Derives isolated devices from retained Session/Experiment-scoped confirmed scientific collection/recording failure evidence, never from a configurable policy identifier alone.
- AcquisitionNode._record_scientific_failure: Stops and cleans up an identified failed participant, preserves available partial artifacts and cleanup uncertainty, and retains mandatory/optional observation and interpretation evidence through existing publication mechanisms.
- AcquisitionNode.runtime_evidence: Returns the retained append-order operational messages for durable publication and retry.
- AcquisitionNode._retain_runtime_evidence: Retains an immutable producer snapshot with identity/conflict checks before optional local operational-evidence acceptance.
- AcquisitionNode._record_acquisition_failure: Records the actual acquisition error as persistent operational evidence and prevents further iterations until existing recovery/preparation permits reuse.
- AcquisitionNode._with_session_time: Converts remote-mode observation local time through its applicable activation boundary, preserves native timing, rejects conflicting supplied Session Time, derives Experiment Time and marks degraded timing without rewriting historical rows.
- AcquisitionNode._evaluate_acquisition_health: Retains linked operational observations and interpretations once per active source without creating scientific envelopes.
- AcquisitionNode._preserve_scientific_artifact: Finalizes one identified supported unfinished local artifact or reuses its finalized manifest, permitting success only after durable manifest acceptance while preserving local success separately and never reopening acquisition.
- AcquisitionNode._cleanup_device_resources: Attempts shutdown only for identified devices in the original retained Session participation, recording partial confirmations without releasing reservations or finalizing scientific artifacts implicitly.
- AcquisitionNode._confirm_recovered_cleanup: Confirms existing local cleanup only when all relevant adapters are safely declared and all local artifacts are finalized, without releasing the Session binding.

Scientific camera timestamps are assigned per record after collection by
AcquisitionNode, not precise hardware exposure timestamps. Available
device-native timing remains separate and unchanged; unknown values are not
fabricated. Existing timestamped records retain their timing, and conflicting
scientific/runtime timing is rejected rather than silently rewritten.

## src/lab_sync_acquisition/device.py

- ScientificProductDeclaration: Holds available scientific product identity, type, complete plain-data schema, declared storage format, and optional known characteristics with `to_dict()`/`from_dict()` round trips.
- DeviceDeclaration: Holds persistent Session participation intent, immutable capabilities, and ordered scientific product declarations with unique per-device product identities, without acquisition-health policy assignment.
- DeviceDeclaration.from_dict: Reconstructs device declarations and their scientific products, treating absent products in older representations as an empty collection.

## src/lab_sync_acquisition/controller.py

- Controller.list_artifact_destinations(*, communication, storage_participant, result_window_s): Reads approved destination choices from StorageManager through existing correlated NATS requests.
- Controller.register_artifact_destination(destination_id, name, root, *, experimenter_name, administrator_mode, communication, storage_participant, result_window_s): Requires explicit administrator context and forwards registration to StorageManager.
- Controller.update_artifact_destination(destination_id, *, enabled, remove=False, experimenter_name, administrator_mode, communication, storage_participant, result_window_s): Requests authorized destination enablement, disablement or safe removal without changing Session bindings.
- Controller._artifact_destination_request(operation, parameters, *, communication, storage_participant, result_window_s): Confirms correlated destination results from the configured StorageManager, retaining authoritative rejection reasons while distinguishing missing or invalid confirmation.

**Architecture/implementation distinction:** Decision 407 partially supersedes
Decision 406's mandatory FAILED outcome during already-admitted Normal Stop and
clarifies independent fatal accounting and originating-Session outcome isolation.
The Decision 407/408 restructuring and final deployed-lifecycle isolation
correction are CLOSED within G4-A's validated software scope at `2672879`.
Historical matrices below retain their original
pre-407 context. The previous Alternative B audit returned FAIL (P2
distinct-decision context loss; P3 replacement diagnostics).
See [Q013](open_questions.md#q013-what-further-framework-behavior-follows-controlleractiondecision-execution)
for accepted direction, implementation tracking and history, and the
[G4-A closure record](validated_workflows.md#g4-a---deployed-lifecycle-isolation-and-fatal-health-accounting)
for accepted validation and audit evidence. Public signatures are unchanged.
Earlier pending/FAIL handoff headings below are historical, not current status.

- _session_command(method): Captures the original Controller/Session binding for nested asynchronous command reporting and returns late outcomes detached from replacement-Session history.
- _HealthAdmissionClosed: Distinguishes rejected new health admission from an accepted decision whose handoff or processing remains unresolved.

- Controller.maintenance_evidence(): Collects retained framework reconciliation and owned Session decisions, rejection evidence and completion markers for service retirement.

Slice 21 implementation note (Decision 239): the preparation gate produces
persistent rejection evidence through existing Ingestor intake, with the same
message available in failed command-result details for explicit publication to
independent brokered consumers through caller-managed orchestration. Slice 21
is complete; W030 records manual validation, focused tests, and audit reassessment.

- ControllerCommandResult: Records one command outcome and exposes its command, success, details, and error as plain evidence.
- ControllerActionDecision: Records one health-derived Controller decision with Session, Experiment, source, policy, interpretation, and originating-observation provenance using the normalized local decision vocabulary.
- Controller.controller_action_decision_evidence: Returns retained persistent RuntimeEvidenceMessages for Controller decisions, using existing evidence identities and plain decision payloads for caller-managed publication.
- Controller.process_health_interpretation(evidence: HealthInterpretationEvidence | RuntimeEvidenceMessage): Retains the complete direct interpretation or transport envelope in decision evidence, reuses only exact input replay, and rejects conflicting identities or new post-cutoff admission.
- Controller.process_timing_quality_interpretation(message): Validates Session/participant scope, idempotently records the configured timing-policy decision and retains its evidence for completion-marker publication without autonomous lifecycle action.
- Controller._record_action_decision(decision): Delegates object-based decisions to shared applicability/cutoff enforcement and retries exact retained evidence handoff without changing identity.
- Controller._controller_decision_evidence_snapshot(session_id): Copies Session-specific owned message identities and contents for exact compilation and archival confirmation.
- Controller._controller_owned_session_evidence_snapshot(session_id): Copies persistent decisions, retained preparation-rejection messages, and any produced completion marker for exact Session-scoped preservation checks.
- Controller._require_controller_owned_evidence(session_id, confirmation): Requires exact authoritative runtime-evidence coverage of all currently retained Controller-owned Session messages before retirement.
- Controller: Sequentially coordinates one Session with optional keyword-only `component_id="controller"` for producer identity, preserves existing ownership, and orchestrates preparation, lifecycle, runtime cleanup, and final persistence.
- Controller.__init__(acquisition_node=None, ingestor=None, storage_manager=None, session_record_path=None, synchronization_manager=None, *, component_id="controller"): Supports Controller creation before Session and without remote participant references while retaining existing local collaborators.
- Controller.launch_session(selections, *, communication, participants, config_parameters, result_window_s, scientific_outputs=()): Serializes admission and leftover original-attempt cleanup before allocating a new Session, rejecting unresolved resources before any new reservation and never resuming failed scientific initialization.
- Controller.get_node_inventory(participant, *, communication, result_window_s): Retrieves fresh nonce-correlated inventory, validates optional configured-value scope/identity and adapter constraints, and retains compatibility with definitions-only responses.
- Controller.shutdown_framework(participants, *, communication, stop_attempt_id, administrator_id, result_window_s, authorize_kill=None): Surveys an explicit Session-independent scope and coordinates progressive W036 retirement with StorageManager/Controller preparation, exact pre-Ingestor archival, separately bounded per-service authorization, and retained later confirmations in ControllerCommandResult.details.
- Controller._coordinated_maintenance_matches(): Recognizes the active coordinator's own Controller maintenance attempt by framework, requester and participant-attempt identities so unrelated retirement must quiesce its owned task.
- Controller.start_launched_session(*, expected_session_id=None): Checks the requested binding under existing transition admission, establishes remote synchronization and starts reserved nodes through correlated NATS commands, retaining existing rollback on failure.
- Controller.stop_launched_session(reason=None): Stops and locally finalizes all reserved nodes through NATS, releases only confirmed-clean reservations, records the Controller-owned end of any active Experiment without refinalizing node files, and stops the Session without waiting for global collection.
- Controller.start_launched_experiment(experiment_id, *, scientific_outputs=(), runtime_health_mapping=None, details=None, configuration=None, storage_participant=None, expected_session_id=None): Rechecks the requested binding after lock acquisition before existing synchronization, preparation, canonical start and node activation, preserving failure/cleanup semantics.
- Controller._end_launched_experiment(experiment_id, details, event_type, expected_session_id=None): Shares expected-binding validation, the retained closeout fence and owner finalization for manual Experiment Stop and remote experiment_fail.
- Controller._finalize_launched_experiment_outputs(session, experiment_id): Resumes/verifies every reserved scientific owner exclusively through scoped bounded NATS commands, retaining original-Session attribution and reporting any missing confirmation.
- Controller._retire_experiment_measurements(node_id, start_time): Shortens the matching measurement interval after confirmed scientific cessation, retaining bounded expiry if shortening is unavailable without declaring cleanup unconfirmed.
- Controller.stop_launched_experiment(experiment_id, details=None, *, expected_session_id=None): Rechecks the requested binding after lock acquisition, then confirms node finalization/publication before recording Experiment stop with authoritative Session Time.
- Controller._start_launched_session: Starts configured remote synchronization and nodes through scoped NATS requests, retaining the successfully launched Session's failure/evidence obligations if runtime startup fails or is cancelled.
- Controller._launch_session: Resolves a new Session's configuration and prepares remote owners while recording possible resource side effects before dispatch; failed attempts retain cleanup only, not a Session to resume.
- Controller._rollback_initialization(progress, communication, window): Shares original-attempt abort/release sequencing across failed launch and runtime startup, using scoped confirmations and current owner-reported availability while retaining incomplete progress.
- Controller._finish_launch_subscriptions(progress): Reuses SDK-aware subscription teardown and removes only confirmed failed-launch handles from retained cleanup progress.
- Controller._stop_launched_session(reason, *, failure=None): Coordinates shared launched Session cleanup with retained participant identities/progress, re-evaluating Normal Stop ownership for fatal callers while keeping orderly reservation release and standalone fatal binding retention distinct.
- Controller._cleanup_step(session, participant, initial_command_id=None): Owns bounded participant cleanup identities and progress for an established Session or an original pre-Session launch identity, without reconstructing a failed Session.
- Controller._request_cleanup_stop(session, participant, window, *, initial_command_id=None): Reuses confirmed work and uncertain command identities, allowing a new explicit command only after a current authoritative failed resolution.
- Controller._resume_normal_stop_runtime(session, reason): Resumes unfinished node cleanup or Experiment-end accounting using retained release progress, requiring current node proof rather than refreshing an invalidated completed phase implicitly.
- Controller._request_cleanup_release(session, participant, window, payload=None): Shares confirmed reservation/binding release and uncertain command identity/payload across Normal Stop and Kill, allocating a new identity only after a definitive failed response.
- Controller._synchronization_participant: Resolves exactly one explicitly configured synchronization authority for the bound Session.
- Controller._request_launched_runtime: Requires fresh owner success, validates timing/readiness readback and rechecks Session binding after network suspension.
- Controller.publish_acquisition_evidence_completion(*, communication, result_window_s): Verifies producer and health prerequisites before marker admission and verifies the same producer confirmations after awaited publication, retaining an unconfirmed published marker for explicit retry if prerequisites change.
- Controller.archive_acquisition_evidence(*, communication): Verifies receipt of its confirmed W042 marker through the matching NatsIngestorCommunication, archives current protected Ingestor compilation and existing Session Record evidence, and returns confirmed Stage A paths without lifecycle completion, collection, or binding release.
- Controller.preserve_artifact_collection_handoff(): Compiles journal-backed artifact information after current Stage A confirmation and returns verified durable handoff preservation without changing lifecycle or releasing bindings.
- Controller.normal_stop_session(*, communication, receiving=None, result_window_s, reason=None, storage_participant=None, expected_session_id=None): Validates the requested binding before existing sole-owner NATS cleanup, preservation and terminal reporting; receiving remains signature compatibility only.
- Controller.kill_session(*, communication, result_window_s, operator_authorized, reason=None, storage_participant=None): Uses launched NATS owners and explicit authorization for forced closeout, retaining partial preservation, cleanup uncertainty and independent release obligations.
- Controller.reconcile_session_closeout(session_id, *, communication, ingestor_participant, storage_participant, result_window_s): Reads authoritative known-Session preservation over NATS without restoring a Session or transitioning its lifecycle.
- Controller._closeout_owner_request: Requires a current correlated closeout result and unchanged Controller binding after each owner request.
- Controller._require_remote_preservation: Checks receiving/storage identity, accepted configuration and applicable finalized-marker provenance before using remote preservation.
- Controller._require_producer_confirmations(session, expected=None): Requires current scoped producer Stop proof and rejects changes to an active closeout's snapshot without imposing volatile proof on historical readback.
- Controller._require_runtime_cleanup(session): Derives current cleanup eligibility from scoped producer proof and applicable local owner state at completion, release and maintenance consumers rather than trusting a cached aggregate.
- Controller._refresh_kill_cleanup(session, outcomes): Revalidates exact current participant Stop receipts for health and Kill reporting, retaining partial preservation and unresolved obligations when proof changes.
- Controller._close_session_remote: Validates retained owner/mode before admission, captures Normal Stop Experiment context once per attempt, and coordinates remote Normal Stop or Kill, durable preservation and terminal lifecycle publication without shared owner objects.
- Controller._release_session_remote: Revalidates terminal preservation and independent participant release, retaining confirmed unsubscribe progress and unresolved obligations across explicit retries before retiring Controller state.
- Controller._retire_session_binding: Retires only a confirmed Controller binding while preserving its terminal outcome and service lifetime.
- Controller.get_status(): Returns Session/command status, the bounded last released terminal outcome, and the local AcquisitionNode snapshot or None, without fabricating remote runtime status.
- Controller.reconcile_outcomes(*, session_id=None, participants=None, communication=None, result_window_s=None): Reads existing scoped outcomes or bounded current observations of explicit remote participants, retaining unassociated uncertainty and changed informational evidence without operational replay or lifecycle mutation.
- Controller._validate_participant_reconciliation(participants, result_window_s): Checks explicit unique remote principal-service identities and the issuer-defined bounded observation window without discovering participants.
- Controller._observe_known_participants(participants, communication, result_window_s): Reads correlated readiness/owner diagnostics independently, ignoring malformed optional collections without inventing Session identities or performing recovery.
- Controller.reconciliation_evidence: Returns detached retained persistent informational findings for existing publication and preservation paths.
- Controller._reconcile_framework_attempt: Correlates confirmed final participant results against the original framework attempt and archived evidence without treating missing results or intent as completion.
- Controller.check_ready(): Returns Session-independent readiness requiring confirmed Controller claim ownership and configured dependency readiness, reporting unclaimed or retired owners as unavailable.
- Controller.release_session(*, communication=None, result_window_s=None, expected_session_id=None): Releases only the requested launched terminal binding after existing NATS cleanup, preservation and owner release, rejecting unsupported local release without mutation.
- Controller._session_ingest_state(): Snapshots accepted operational evidence and complete intake audit for current acquisition-stage verification without performing Controller completion.
- Controller.start_experiment: Accepts keyword-only `scientific_outputs=()`, `preparation_readiness=()`, and `preparation_outcomes=()`, gates start on required readiness and correlated final remote successes, and reports preparation rejection once as persistent runtime evidence in failed result details without lifecycle activation.
- Controller._record_failed_command: Records an unsuccessful command with optional plain diagnostic details, including the produced rejection message for a pre-start preparation failure.
- Controller.stop_experiment: Records canonical normal-stop evidence, clears active runtime context and health mapping, and requests finalization of only that Experiment's streams without stopping the Session or acquisition runtime.
- Controller.execute_controller_action_decision(decision): Independently accounts for accepted local fatal decisions using durable Ingestor acceptance without displacing admitted Normal Stop or repeating terminal events.
- Controller.execute_launched_controller_action_decision(decision): Reuses accepted applicability, checks closeout ownership before and after Experiment-lock waiting, and confirms durable accounting without requiring FAILED during Normal Stop.
- Controller._normal_stop_owns_cleanup(session): Reads formal Normal Stop ownership from retained Session cleanup progress while excluding local and distributed Kill.
- Controller._require_local_runtime_transition(session): Rejects absent local AcquisitionNode ownership and local runtime work during another Experiment transition or admitted/interrupted closeout before lifecycle/resource mutation.
- Controller._require_in_process_workflow(): Rejects historical direct-owner commands against an established launched Session before lifecycle, evidence or resource mutation.
- Controller._require_launched_workflow(): Requires the existing Session communication binding before brokered lifecycle or closeout side effects.
- Controller._accept_action_payload(session, payload, *, identity=None, decision=None): Atomically orders health/timing input identity, original-context applicability, first decision time and evidence acceptance against the cutoff, reusing exact accepted input without a replay registry.
- Controller._session_closeout_progress(session): Reuses one identity-scoped participant progress envelope for a live Session or a failed launch's allocated identity, retaining live-Session matching guards and separate closeout ownership/cutoff obligations.
- Controller._admit_session_closeout(session, owner): Retains the first formally admitted physical closeout owner without treating fatal acceptance as closeout admission.
- Controller._account_accepted_decision(session, payload): Obtains authoritative Ingestor acceptance and, outside Normal Stop ownership, verifies all launched Experiment scientific owners before confirming Experiment-failure accounting even when canonical termination already exists.
- Controller._confirm_decision_accounting(session, evidence): Requires original-Session durable accounting and the applicable consequence, resuming/verifying local Experiment scientific finalization through its owner rather than treating a terminal event as proof, without claiming Stage A preservation or binding release.
- Controller._accounted_decision_ids(session): Derives confirmed decision accounting from existing retained command results instead of maintaining a parallel proof cache.
- Controller._health_processing_confirmed(session, payload, details): Validates a health callback's affirmative proof against retained accepted evidence and accounted results before acknowledgment.
- Controller._health_admission_closed(session): Reads the authoritative cutoff for the original binding without admitting or processing new evidence.
- Controller._require_health_accounting(session): Prevents completion-marker publication while any accepted fatal decision lacks confirmed accounting.
- Controller._record_command_result(result): Records current-origin outcomes and returns late original-Session outcomes without modifying a replacement binding's command history or diagnostics.
- Controller._mark_session_failed(reason, details=None): Records canonical Session/Experiment failure with explicitly unconfirmed time when optional timing acquisition fails, retaining Normal Stop retry association without repeating resource cleanup or scientific finalization.
- Controller._attempt_runtime_stop(): Attempts local owner cleanup only while the existing local transition guard permits it, retaining actual node cleanup status and failures.
- Controller._stop_local_session_runtime(session): Shares synchronous local Stop/failure cleanup, reusing authoritative completed node cleanup rather than repeating physical Stop.
- Controller.stop_session: Stops runtime and scientific persistence, records normal-stop evidence for any active Experiment, and then stops the Session through its existing lifecycle.
- Controller.initialize_session: Retains the historical direct-object workflow, with Session-authorized local storage now physically created by AcquisitionNode and criticality evaluated from selected DeviceDeclarations.
- Controller.start_session(): Requires local transition admission, initialized canonical state and an explicit Ingestor before runtime startup, then starts the Session and writes its initial record.
- Controller.run_one_iteration(): Rejects non-running or closeout-owned local iteration requests before collection and preserves the existing cleanup/failure path for actual acquisition errors.
- Controller._session_record_evidence(): Gathers Session configuration, lifecycle, readiness, cleanup, command failures and Experiment evidence without duplicating the operational Evidence Archive or scientific observations in the Session Record.

**G4-B / Decision 419 (CLOSED within validated software scope):** Removed
the historical Controller completion API, tuple-based local release and final
record-writing helper, plus the finalizer-only decision snapshot cache. Supported
NATS closeout/release retain their owner proofs and deployed confirmation.
Maintenance checks current exact owned-evidence coverage and applicable handoff
readback; absent deployed final persistence still blocks retirement. Shared
record construction, Ingestor compilation and StorageManager APIs remain intact.
Regression coverage migrates former hybrid release tests to the existing launched
closeout fixtures and preserves owner-level archival/recovery tests. See Q013
for implementation verification and environment limitations; G4-A stays CLOSED.
The inherited SDK subscription teardown retry P2 is corrected and independently
confirmed resolved. ICC focused validation passed 4/4; independent Codex re-audit
passed 14 distinct checks with no confirmed remaining P0-P3 findings. See
[G4-B closure](validated_workflows.md#g4-b---historical-controller-completion-retirement-and-release-retry).
G4-C and G4/Q013 are now CLOSED within the accepted software scope; see
[G4-C closure](validated_workflows.md#g4-c---scoped-startup-and-failed-launch-resource-cleanup).
Decision 420 retains cleanup obligations, not recoverable failed Sessions. ICC
validation passed 12/12 scenarios; independent re-audit at `9f6f73b` passed 16/16
scenarios plus four selected regression checks, with no confirmed P0-P3 findings.
Live NATS, hardware, OS-signals, power-loss, normal Windows asyncio, initial
hard-link promotion and nine blocked integration checks remain unverified.
G5 is not started here; Q022, Q024, M015 and Phase 16 remain open.

### G4-A Local Entry-Point Coverage (Implementation, Not Validation Or Closure)

The local admission guard reuses the existing closeout association and Experiment
lock. Interrupted closeout remains fenced without another cache or lifecycle flag.
The failure recorder changes canonical evidence only; callers remain responsible
for runtime cleanup. Both health executors share Normal Stop context validation
and canonical accounting, while local journal acceptance and remote acceptance
readback remain independent confirmation boundaries.

| Local entry point / indirect caller | Existing invariant enforcement | Public-behavior coverage |
| --- | --- | --- |
| `create_session` | Existing binding rejects another Session; no physical work | `test_controller` bounded Session workflow; binding remains retained in local overlap tests |
| `initialize_session`, `start_session` | Shared local transition guard; start also checks initialized state before side effects | `test_local_experiment_transitions_and_initialization_cannot_escape_closeout`, `test_repeated_local_start_does_not_take_over_cleanup`, `test_repeated_start_preserves_recording_and_a_subsequent_experiment` |
| `run_one_iteration` | Shared admission/state checks precede collection and error cleanup | `test_late_iteration_after_owner_cleanup_does_not_stop_again`, `test_iteration_failure_request_during_cleanup_is_rejected_before_collection`, `test_iteration_failure_still_cleans_up_when_no_closeout_is_admitted` |
| `start_experiment` preparation/activation and activation-error cleanup | Admission precedes preparation; existing activation-failure handling remains; `_end_experiment` enforces ownership at finalization | `test_cancelled_normal_stop_retains_admission_and_fatal_accounting`; existing `LocalActivationFailureTests` |
| `stop_experiment`, `_end_experiment`, local `experiment_fail` | Finalization cannot take over an admitted closeout | `test_local_experiment_transitions_and_initialization_cannot_escape_closeout`, `test_experiment_failure_decision_cannot_finalize_for_the_stop_owner` |
| Local `session_fail` | Shared Normal Stop context/canonical accounting; exact durable local acceptance before processing success | `test_local_fatal_uses_normal_stop_owner_and_durable_failure`, `test_mismatched_fatal_context_never_takes_cleanup_ownership`, `test_unconfirmed_durable_acceptance_cannot_confirm_health_processing` |
| Retried fatal decision after journal failure or cancellation | Retained decision identity and closeout association; explicit acceptance retry, no duplicate cleanup | `test_fatal_acceptance_failure_retains_consequence_and_allows_explicit_retry`, `test_cancelled_normal_stop_retains_admission_and_fatal_accounting` |
| Non-mutating local decisions | Existing evidence-only/no-cleanup behavior | `test_controller_action_decision` |
| `stop_session`, `_attempt_runtime_stop` from start/iteration/session-failure errors | Shared admission guard at public transition and error-cleanup boundaries; Node owns resumable physical cleanup | Repeated-start/iteration overlap tests; `test_owner_finalization_failure_retains_science_and_retry_progress` |
| `_mark_session_failed`, including launched startup/Stop and persistence-error callers | Canonical failure only; optional timing failure cannot prevent Experiment/Session failure; Normal Stop association survives retry | `LocalFailureTimingTests`, launched Stop timing-loss and interrupted Normal Stop details tests; selected startup, persistence-error and partial-owner-cleanup tests |
| `accept_experiment_expiry`, expiry reconciliation | Existing exact owner proof and deferred reconciliation during runtime transition; no competing cleanup | `test_expiry_and_fatal_decision_preserve_one_canonical_experiment_end`; selected G2 expiry regressions |
| Local entry points versus launched Experiment transitions, Normal Stop and Kill | Existing Experiment lock and closeout ownership remain authoritative | Selected G2/G3, remote-health, fatal-overlap and interrupted Stop regressions |
| Local/remote Normal Stop retry and launched resource work after cancellation | Original admission context, including None, survives retry; owner/mode rejection cannot replace it; retained closeout fences launched start and shared termination | `NormalStopAdmissionTests`, including successful preservation, permitted Kill conversion and fresh context after verified retirement |
| Experiment transitions before versus after Normal Stop/Kill admission | Existing Experiment lock excludes closeout before admission mutation; retained closeout excludes subsequent resource work after lock release or cancellation | `ExperimentCloseoutAdmissionTests`, existing local-transition and Kill-admission controls; matrix below |
| Historical completion, release, maintenance and preservation consumers | Historical G4-A boundary; Decision 419 removes the obsolete completion/local release pipeline in G4-B | G4-B CLOSED after independent validation and re-audit; shared owner proof remains required |
| Launch/start rollback response consumption | Decision 420 scoped startup and retained original-attempt resource cleanup | G4-C CLOSED; ICC 12/12 and independent re-audit 16/16 plus four regression checks PASS |

New tests are in `tests/test_local_closeout_ownership.py`. Evidence here is
implementation verification, not independent validation or an audit. Initial
hard-link publication, live infrastructure and arbitrary cross-thread Controller
scheduling are not established by controlled event-loop tests.

### tests/test_local_closeout_ownership.py: Failure Timing Coverage

- LocalFailureTimingTests.setUp(): Reuses the local camera/HDF5 fixture with explicitly prepared, journal-backed Ingestor intake.
- LocalFailureTimingTests.fail_after_cleanup(operation, *, action_confirmed=False, timing_available=False, canonical_before_cleanup=False): Exercises post-cleanup timing loss or already-captured canonical timing, unchanged scientific data, independent preservation failure/retry and single-owner cleanup.
- test_acquisition_failure_is_canonical_when_time_is_lost_after_cleanup: Retains the acquisition error and records one Experiment/Session failure despite unavailable time.
- test_local_fatal_is_canonical_when_time_is_lost_after_cleanup: Retains fatal timing captured before physical cleanup and exact durable FAILED accounting despite subsequent clock loss.
- test_local_stop_failure_is_canonical_when_time_is_lost_after_cleanup: Resolves failed Experiment-end timing through shared failure accounting rather than leaving a running Session.
- test_failure_retains_available_session_time: Preserves confirmed end timing and the original failure when the clock remains available.
- test_failure_without_active_experiment_does_not_require_session_time: Fails the Session without inventing Experiment evidence or requiring a timestamp.
- test_unconfirmed_cleanup_remains_separate_from_canonical_failure: Retains open scientific products and cleanup uncertainty despite canonical FAILED.
- test_canonical_evidence_failure_is_not_suppressed_as_a_timing_failure: Reports evidence-recording failure without falsely clearing the active Experiment.
- test_canonical_transition_failure_is_not_suppressed_as_a_timing_failure: Reports failed lifecycle transition without claiming successful fatal-action execution.
- test_launched_stop_failure_accounts_for_failure_without_local_time: Preserves launched release uncertainty and binding while recording canonical failure after owner cleanup and local clock loss.
- test_interrupted_normal_stop_preserves_fatal_details_without_time: Retains fatal context, durable processing and sole cleanup ownership across cancelled Normal Stop and explicit retry.

### tests/test_local_closeout_ownership.py: Normal Stop Admission Coverage

- NormalStopAdmissionTests.running(remote=False, active=True, preserve=False): Reuses local and distributed owner fixtures with selected active context and either injected archival failure or existing-identical-handoff preservation.
- NormalStopAdmissionTests.holding(component_type, operation, *, interruptions=0): Pauses existing scoped runtime dispatch, cancels selected attempts and joins the owned closeout task on exit.
- NormalStopAdmissionTests.cancel_closeout(): Cancels and awaits the current closeout without discarding retained obligations.
- NormalStopAdmissionTests.decision(experiment_id="experiment", action="session_fail"): Builds an explicitly scoped health decision for the current Session.
- NormalStopAdmissionTests.execute(decision): Invokes the fixture's local or launched public health executor.
- NormalStopAdmissionTests.assert_failed_closeout(): Checks FAILED, retained binding, unconfirmed preservation and exactly one cleanup/finalization without duplicate Experiment termination.
- test_local_retry_retains_original_experiment_for_fatal_accounting: Preserves local context after termination/cancellation, rejects unrelated fatal identity and retains FAILED through preservation retries.
- test_remote_repeated_retry_retains_original_experiment_for_fatal_accounting: Preserves remote context and durable fatal accounting across repeated interruptions and preservation failure.
- test_rejected_remote_owner_retry_cannot_replace_original_context: Rejects a different storage owner without preventing subsequent fatal accounting for the original context.
- test_interrupted_closeout_fences_launched_start_without_active_experiment: Rejects new preparation/activation after early cancellation with an originally empty context.
- test_interrupted_closeout_fences_manual_launched_termination: Rejects competing manual finalization while interrupted Normal Stop owns cleanup.
- test_interrupted_closeout_fences_remote_experiment_failure: Applies the same no-competing-finalization fence to remote experiment_fail.
- test_cancellation_between_cleanup_and_canonical_end_retains_context: Accounts for fatal failure before the resumed end-time read without duplicate cleanup or termination.
- test_fatal_before_cancellation_keeps_its_failure_and_cleanup_owner: Retains canonical failure established before interruption and resumes the sole cleanup owner.
- test_fatal_after_cancellation_before_retry_keeps_original_context: Uses the retained local/remote context before starting an explicit retry.
- test_original_none_context_survives_retries_without_authorizing_old_experiments: Preserves a valid empty admission context and rejects historical Experiment identities.
- test_retry_requires_durable_acceptance_separately_from_canonical_failure: Keeps missing acceptance confirmation unsuccessful, then confirms the same retained decision on explicit retry.
- test_verified_retirement_allows_a_new_session_with_fresh_context: Verifies failed-terminal preservation, immutable retry, independent release and a distinct Session's newly captured Experiment context.
- test_permitted_kill_conversion_does_not_reopen_normal_closeout: Preserves allowed Normal Stop-to-Kill conversion and prevents returning to Normal Stop or repeating cleanup.
- test_kill_association_does_not_admit_a_local_normal_stop: Retains incomplete Kill ownership rather than mistaking its marker association for Normal Stop admission.
- test_auxiliary_marker_publication_preserves_existing_closeout_contracts: Completes a normally stopped Session after auxiliary marker publication without replacing the marker or repeating cleanup.

### tests/test_local_closeout_ownership.py: Experiment/Closeout Ordering Coverage

- ExperimentCloseoutAdmissionTests: Exercises both transition/closeout orderings with actual owners, simulated NATS and disk-backed scientific products.
- ExperimentCloseoutAdmissionTests.workflow(remote=False, active=False): Reuses existing local/remote workflows with explicit result windows, a storage command adapter and optional launched Experiment activation.
- ExperimentCloseoutAdmissionTests.assert_finalized_once(case): Requires one authoritative stream-finalized event per scientific product, distinguishing idempotent readback calls from repeated finalization.
- ExperimentCloseoutAdmissionTests.paused(case, operation, after=False): Holds scoped dispatch before an owner operation or after its result to expose deterministic transition boundaries.
- ExperimentCloseoutAdmissionTests.start(case): Starts the next Experiment through the existing launched API and accepted output/configuration contracts.
- ExperimentCloseoutAdmissionTests.reject_closeout(case, kill=False): Checks rejection without ownership mutation, cleanup commands, physical Stop or lifecycle transition.
- ExperimentCloseoutAdmissionTests.start_first(remote, boundary, after=False, kill=False): Verifies continued legitimate activation and durable fatal accounting after a rejected closeout, followed by single-owner cleanup and explicit archival failure.
- test_local_normal_stop_cannot_admit_during_experiment_preparation: Reproduces local Normal Stop admission mutation while preparation owns the Experiment lock.
- test_start_first_excludes_closeout_through_activation_and_time_readback: Exercises reverse-order admission at synchronization readback and activation boundaries for both owner compositions.
- test_kill_rejection_during_local_and_remote_start_does_not_take_ownership: Retains existing Kill exclusion without mutating rejected ownership.
- test_experiment_termination_first_excludes_normal_stop_and_kill: Protects manual/failure termination through finalization and time readback before orderly cleanup.
- test_fatal_about_unstarted_experiment_is_rejected_then_active_context_is_accepted: Rejects future Experiment context at acceptance and later accepts the genuinely active context without rejected-closeout ownership mutation.
- test_cancelled_preparation_leaves_no_rejected_closeout_ownership: Preserves scientific products through cancelled preparation and subsequent interrupted Normal Stop/fatal retry.
- test_normal_stop_first_fences_queued_transitions_and_interrupted_retries: Rejects queued start, manual termination and experiment_fail after active or interrupted local/remote closeout.

| Conflict / boundary | Transition first | Closeout first / retry |
| --- | --- | --- |
| Experiment start / Normal Stop | Preparation, time readback and activation; rejected admission leaves context unchanged | New queued-transition matrix and existing retained-admission tests |
| Experiment stop or experiment_fail / Normal Stop | Finalization and time readback with local/remote owners | Queued-transition matrix, local transition guard and interrupted termination tests |
| Experiment transitions / Kill | New local/remote start and termination controls; existing preparation-boundary tests | Existing admitted-Kill fence and permitted-conversion tests |
| Fatal Session decision / Normal Stop | Queued fatal action survives rejected competing admission | Existing shared canonical accounting, durable acceptance and timing-loss tests |
| Cancellation / preservation / retirement | Cancelled preparation and stable rejected admission | Existing repeated closeout retry, successful/failed preservation, verified release and successive-Session tests |

These are implementation regressions, not independent validation or an audit.
The new seven methods cover 31 parametrized workflows; successful archival
controls reuse existing-identical-handoff readback, not initial hard-link promotion.

### G4-A Decision 407/408 Restructuring (Pending Independent Validation/Audit)

| Entry point / boundary | Authoritative enforcement | Regression coverage |
| --- | --- | --- |
| Local/launched health and timing acceptance | Shared payload acceptance under the existing Controller lock; original context and evidence survive termination/redelivery | Independent decisions, mismatched/future context, late admission and redelivery |
| Local-owner and distributed Normal Stop | First admitted owner retained in existing cleanup progress; producer, intake and preservation guards unchanged | Both admission orders, interrupted retries and verified existing-handoff completion |
| Standalone fatal Session execution | Existing Experiment lock plus shared admission and participant cleanup; FAILED remains distinct from Normal Stop archival/release | Lock handover, lost results, cancellation and single physical cleanup |
| Health during Normal Stop | Durable per-decision accounting, no competing cleanup or mandatory FAILED transition | Local/launched overlap, timing health, multiple decisions and preservation failure |
| Marker and final-intake boundary | Locked health cutoff before marker, with accounted accepted decisions and confirmed processing; later new decisions rejected | Cutoff/redelivery, publication failures and explicit retry |
| Receiver acknowledgment | Exact identity/applicability, durable acceptance and retained accounting proof; rejection is not processed success | Missing proof, pending duplicates, cancellation and redelivery |
| Async command reporting and replacement | Original binding captured once; stale results detached at the shared recording boundary | Late success, error and cancellation; verified retirement/replacement |
| Experiment-only failure and Kill | Existing scientific finalization, emergency authorization and partial preservation retained | Experiment termination/expiry, Kill conversion and selected G2/G3 controls |

Removed superseded exact-termination-payload accounting, FAILED-only receiver
proof, per-decision Session failure during Normal Stop, and the redundant retained
Normal Stop Experiment-context field. Accepted decision evidence now retains
applicability; cleanup progress retains admission and uncertain owner commands;
command results retain accounting proof. Scoped producer confirmation, actual
resource cleanup, journal acceptance and preservation checks protect distinct
boundaries and remain required. No public signatures changed.

#### Post-Audit Shared Proof And Identity Correction (Pending ICC Validation)

The subsequent audit found that local terminal Experiment evidence could mask
unfinished scientific finalization and that partial interpretation provenance
could alias a new late envelope to an accepted decision. Shared accounting now
invokes the existing AcquisitionNode finalizer for Experiment-only consequences
outside Normal Stop ownership. LocalStorageManager idempotently returns confirmed
manifests without repeating disk finalization, or raises while leaving unfinished
work unconfirmed. Launched-only termination already confirms scoped owner
finalization before recording the canonical terminal event. Normal Stop still
owns its cleanup and independently checks scientific preservation and release.

Health and timing replay enforcement is consolidated in locked payload acceptance.
Health decisions retain the complete input in `details.interpretation`; enveloped
inputs use a stable `health-decision-{evidence_id}` decision-evidence identity.
Timing decisions retain their complete envelope and existing identity. Exact replay
preserves the original decision time; changed input or envelope identity cannot
reuse acceptance. `process_health_interpretation` now also accepts the complete
RuntimeEvidenceMessage, which the receiver passes without discarding provenance.
Direct payload-only callers remain supported but cannot attest to a later envelope
they never supplied; they must accept the original envelope for transport replay
across the cutoff. No constructor, parameter count or return type changed.

### tests/test_health_proof_integrity.py

- ScientificFinalizationProofTests: Uses pure in-process node/storage owners and disk-backed products to verify failed/interrupted finalization, rejection of launched execution, independent decisions, idempotent local retry and retained cleanup/release obligations.
- HealthInputIdentityTests: Verifies complete health/timing input identity, concurrent exact acceptance, direct/enveloped replay, cutoff rejection without ACK, immutable completed archives and launched finalization retry before canonical termination.

### G4-A Remote Scientific-Finalization Proof Correction (Pending ICC Validation)

Historical correction report: the mixed direct-object/NATS composition described
below is superseded by deployed lifecycle isolation. It is not a supported
deployment mode; its prior audit/validation history is retained.

The next independent audit reproduced affirmative Experiment accounting with open
remote streams after failed Session cleanup. It also reproduced local-only
termination mutating a remote-only Controller before failing. The existing
launched finalization loop is now shared by termination and later accounting;
canonical Experiment termination alone is never scientific-owner proof. Explicit
local references use existing owner calls; other reserved owners require scoped
`finalize_experiment_scientific_outputs` responses with matching Experiment identity.
Failures, timeout, cancellation and lost/mismatched replies cannot authorize ACK.
Retries verify idempotent owner finalizers, without a new finalization cache or
repeating confirmed disk flush/write work. Normal Stop retains separate accounting
and physical cleanup obligations. See Q013 for regression-first evidence and limits.

| Caller / composition | Scientific proof and admission boundary |
| --- | --- |
| Synchronous local Experiment Stop/failure | Existing local-transition guard requires an actual local owner before canonical mutation; local accounting resumes/verifies owner finalization |
| Initial launched Experiment Stop/failure | Shared finalization helper confirms every scientific owner before recording the terminal event |
| Previously terminal launched Experiment failure | Shared accounting obtains durable decision acceptance and requires the same owner helper before affirmative processing |
| Mixed local/launched execution | Explicit local owner is verified directly; remaining reserved owners use scoped NATS; synchronous local accounting retains its owner verification |
| Fatal Session cleanup followed by Experiment accounting | Failed Session outcome and cleanup obligations remain retained; Experiment accounting independently requires owner finalization |
| Already-admitted Normal Stop | Existing durable accounting delegates cleanup to Normal Stop; producer, intake, preservation and release guards remain independent |

### tests/test_remote_finalization_proof.py

- RemoteFinalizationProofTests: Verifies the actual failed-Session/open-stream reproduction, independent decisions, owner recovery, unavailable/cancelled/lost/misrouted replies without ACK, pre-mutation local rejection, later-Experiment isolation and successful owner confirmation with no selected products.
- RemoteFinalizationProofTests.fail_session_with_unfinished_science(): Constructs the supported launched failure sequence with real owners, retained decisions, disk-backed streams and explicit unconfirmed node cleanup.

### G4-A Deployed Lifecycle Isolation (Closed; Software Scope)

Closed at `2672879` after 142 controlled implementation methods, independent ICC
IPython validation (3/3 PASS), and separate Codex audit PASS with no confirmed
P0-P3 findings and five additional two-node adversarial workflows. See the
[closure record](validated_workflows.md#g4-a---deployed-lifecycle-isolation-and-fatal-health-accounting)
for independent-check scope, existing-identical-handoff limitations and unverified
live infrastructure, hardware, OS-signal, power-loss and normal Windows scheduling.
Broader cancellation/replacement and G2/G3 were not exhaustively revalidated.

Decisions 375/376 distinguish independent NATS orchestration from pure in-process
development, not supported hybrid deployment modes. Controller launch rejects
direct AcquisitionNode/Ingestor/StorageManager/SynchronizationManager collaborators
before reservation or Session creation. Historical synchronous lifecycle,
finalization and direct-owner collection APIs reject a launched binding; launched
APIs likewise cannot acquire a development Session's cleanup ownership.
Normal Stop, Kill and release select the NATS owner path from the established
binding, never optional service-object presence. The duplicate direct-owner
Normal Stop/Kill orchestration and its private archive/completion helpers were
removed; pure in-process development finalization remains separate.

Scientific finalization, fatal accounting, scoped confirmation, cutoff/redelivery,
stable cleanup identities and originating-Session guards retain their independent
trust/concurrency obligations. No public signatures, accepted decisions or
deployment topology changed. Historical hybrid test compositions are migrated to
object-free Controller fixtures or pure development fixtures, not supported with
new fallback behavior. At G4-A closure, G4-B/G4-C remained deferred. G4-B is now
CLOSED as recorded above; G4-C and G4/Q013 are now CLOSED in the accepted software scope.
This does not close Q022, Q024, M015 or Phase 16.

### tests/test_deployed_lifecycle_isolation.py

- DeploymentCompositionTests: Verifies rejection of direct collaborators before distributed admission, reservation or command dispatch.
- LaunchedEntryPointIsolationTests: Verifies historical lifecycle, preservation and collection calls cannot mutate a running launched Session or its scientific products.
- MultipleScientificOwnerTests: Requires scoped NATS finalization from every actual scientific owner, retaining open products/unconfirmed accounting until explicit successful retry.
- InProcessCompatibilityTests: Exercises legitimate direct-owner acquisition, Experiment finalization and Session completion.
- InProcessAdmissionTests: Verifies launched closeout cannot claim an in-process Session or mutate its canonical Experiment.

### tests/test_health_closeout_accounting.py

- LocalDecisionAccountingTests: Verifies independent durable local fatal decisions with one canonical termination and cleanup.
- HealthCloseoutAccountingTests: Exercises admission order, cutoff and verified redelivery, pending/cancelled processing, disk-backed completion with existing-identical handoff, and original-Session isolation using real owners and simulated transport.
- HealthCloseoutAccountingTests.delivery(identity): Builds a scoped simulated incoming delivery and acknowledgment probe for the production health subscription.
- NormalStopAdmissionTests.accept_fatal(experiment_id="experiment"): Uses public health interpretation acceptance before closeout to test retained applicability across termination and retry.

### Historical G4-A Alternative B: Shared Session Failure Coordination

The following implementation report predates Decisions 407/408 and is retained
as history, not the current FAILED-only accounting contract.

Normal Stop and fatal Session execution use the existing Controller cleanup
progress, scoped Stop proof and Experiment lock; synchronous local cleanup uses
one Node-status-aware helper. Applicable fatal consequences are canonical-only
before cancellable waiting. Ownership is re-evaluated after lock handover, and
the health receiver requires affirmative bound Session/evidence/durable/FAILED
proof before ACK or processed status. Standalone fatal execution does not acquire
Normal Stop archival or release obligations. Kill and Experiment-only termination
remain outside the refactor.

| Entry point / boundary | Shared enforcement and retained distinction | Coverage |
| --- | --- | --- |
| Launched Normal Stop and standalone session_fail | One participant cleanup traversal, retained command identities and current scoped proof; only orderly Stop releases reservations | New standalone/lost-result/stalled-owner tests and existing interrupted multi-node controls |
| Synchronous local Stop and failure cleanup | Shared Node-status-aware cleanup under existing admission guard | Local ownership, timing and Controller action workflows |
| Fatal decision during Experiment start/end or lock handover | Applicable canonical accounting before waiting; revalidation inside the existing lock and shared coordinator | New start/termination handover tests with local/remote owners |
| Fatal during admitted/interrupted Normal Stop | Existing retained original context, canonical failure and durable accounting without competing cleanup | New cancellation/preservation test and existing Normal Stop admission tests |
| Health callback completion, duplicate and redelivery | Exact affirmative processing proof; pending duplicates cannot ACK; confirmed replay cannot repeat cleanup | New missing-proof, missing-acceptance and pending-duplicate tests |
| Preservation and retirement | Existing producer, intake, Stage A, terminal readback and independent-release guards remain authoritative | Failed-terminal preservation/retry plus existing verified-retirement/replacement workflow |
| Kill and experiment_fail | Existing separate emergency and Experiment-only paths unchanged | Selected Kill conversion/admission, remote Experiment failure and G2/G3 controls |

### tests/test_session_failure_coordination.py

The regression descriptions below reflect their Decision 407/408 updates, not
the historical FAILED-only expectations in the preceding Alternative B report.

- SessionFailureCoordinationTests: Exercises shared fatal/Normal Stop ownership and affirmative health processing using actual owners, simulated NATS and disk persistence.
- SessionFailureCoordinationTests.workflow(remote=False, active=False): Reuses existing local/remote owner compositions and teardown ownership.
- SessionFailureCoordinationTests.health(case, identity="fatal", experiment="next"): Builds explicitly scoped authoritative fatal interpretation input.
- SessionFailureCoordinationTests.deliver(case, message): Delivers through the production health subscription callback via the existing simulated broker.
- SessionFailureCoordinationTests.handover(remote, ending=False, before_start=False): Exposes preparation/activation/end-time suspension and actual lock handover, verifying admitted Normal Stop ownership, independent accounting and single cleanup.
- SessionFailureCoordinationTests.preserve_normal(case): Verifies completed Normal Stop with preserved fatal evidence using production Stage A/readback and existing-identical-handoff publication.
- test_fatal_at_start_lock_handover_cannot_lose_its_consequence: Retains fatal consequence and confirmed processing across activation handover for both owner compositions.
- test_fatal_at_termination_handover_retains_original_context: Retains acceptance-time Experiment applicability across termination and Normal Stop admission without duplicate terminal events.
- test_fatal_waiting_before_canonical_start_rechecks_new_normal_stop_owner: Queues an applicable Session-level decision before Experiment start and verifies Normal Stop admission wins independently of earlier decision acceptance.
- test_receiver_requires_affirmative_fatal_accounting_proof: Rejects missing/incomplete callback proof without ACK or false canonical failure.
- test_unrelated_local_fatal_context_cannot_stop_the_active_experiment: Rejects unrelated Experiment context before local physical cleanup or canonical mutation.
- test_standalone_fatal_keeps_bindings_and_does_not_archive_or_release: Confirms standalone cleanup without Normal Stop archival, reservation release or replayed physical work.
- test_missing_acceptance_prevents_ack_and_redelivery_reuses_cleanup: Retains unconfirmed processing until fresh authoritative acceptance readback without repeated cleanup.
- test_cancelled_queued_fatal_cannot_be_acknowledged_or_allow_completion: Keeps cancelled pending health input unprocessed and accounts for it on redelivery during Normal Stop.
- test_normal_stop_owner_preserves_fatal_evidence_and_completes_after_retry: Preserves independently accounted fatal evidence through cancellation, archival failure and successful Normal Stop completion.
- test_partial_cleanup_is_distinct_from_confirmed_fatal_processing: Reports lost cleanup confirmation separately from durable fatal accounting and reuses owner work on retry.
- test_stalled_cleanup_retains_obligations_and_allows_explicit_retry: Bounds standalone fatal owner waiting without inventing cleanup confirmation or preventing retry.
- test_pending_duplicate_is_not_acknowledged_before_accounting: Rejects premature duplicate ACK while permitting confirmed redelivery without duplicate cleanup.

## src/lab_sync_acquisition/device_adapter.py

- DeviceAdapterState: Enumerates the minimum lifecycle states for a live device adapter.
- DeviceReadiness(device_id, ready, reason, capabilities_available): Records technical device readiness without requiredness, which is evaluated from selected DeviceDeclaration.required.
- DeviceStatus: Reports the current live adapter lifecycle status without scientific data.
- DeviceAdapterLifecycleError: Signals invalid live adapter lifecycle operations.
- DeviceReadinessNotImplementedError: Signals that a live adapter has no concrete readiness implementation.
- DeviceAdapter: Provides device-owned lifecycle/readiness and explicit product collection, keeping scientific rows separate from operational messages.
- DeviceAdapter.collect_products(products, *, session_id, experiment_id, acquisition_node_id): Produces selected declaration-keyed scientific row collections separately from operational RuntimeEvidenceMessages, rejecting unsupported selections and doing no scientific work for an empty selection.
- DeviceAdapter.shutdown: Completes adapter-specific cleanup after initialization/readiness/failure or normal stop, then returns to DECLARED; failed cleanup retains FAILED and completed shutdown is idempotent.
- DeviceAdapter._shutdown_resources: Adapter-specific resource-release hook executed before the generic successful-cleanup transition.
- DeviceAdapter.initialize(config): Requires DECLARED and applies fresh configuration for the next initialization without a reset operation.
- DeviceAdapter.get_session_parameter_definitions(): Returns adapter-defined plain-data constraints for operator-adjustable Session parameters; the base adapter explicitly exposes none.
- DeviceAdapter.validate_session_parameters(parameters): Rejects unsupported keys, wrong types/nonfinite values and violations of adapter-defined choices or numeric bounds without coercion.
- device_adapter.validate_device_parameter_values(parameters, definitions): Shares the adapter-owned partial-value checks between adapter application and Controller inventory validation without changing override policy.
- device_adapter.validate_administrative_readback(report, definitions): Validates filtered saved/loaded administrative values, revision and unavailable-diagnostic contracts at Controller consumer boundaries.
- DeviceAdapter.validate_configuration(configuration): Validates complete declared configured values independently of ordinary override permission, with concrete adapters retaining full connection validation.
- DeviceAdapter.resolve_session_configuration(deployment_config, overrides=None): Validates partial overrides and returns a detached mapping or dataclass configuration without changing the installation baseline; adapters with other configuration types own their resolution.
- DeviceAdapter.check_ready: Reports declared eligibility without opening hardware or changing state, while initialized acquisition readiness remains concrete-adapter-owned.
- DeviceStatus.shutdown: Reports completed device cleanup even when the reusable adapter state is DECLARED, resetting on subsequent initialization.
- _PartialScientificCollectionError: Retains completed product rows and separate operational messages alongside the original acquisition exception.

## src/lab_sync_acquisition/device_manager.py

- DeviceLifecycleResult: Records the result of one Device Manager lifecycle call against one adapter.
- DeviceCollectionResult(source_device_id, scientific_products, operational_evidence): Carries source-identified product-keyed row tuples separately from operational messages, without envelopes.
- DeviceReadinessSummary: Aggregates shared readiness records across already-created adapters and can be passed to Session initialization.
- DeviceManager: Coordinates already-created adapters and their lifecycle, readiness, status and explicit product selections without creating adapters or envelopes.
- DeviceManager.collect_products(products_by_device, *, session_id, experiment_id, acquisition_node_id): Calls each adapter once with explicit declarations or an empty selection and retains completed partial results when a later device fails.
- _PartialDeviceCollectionError: Retains valid source-identified collections and every identified collection failure while permitting all participating adapters to be collected.
- DeviceManager._product_collection_result: Checks the explicit product/operational result structure and rejects unselected products before source-identified collection results reach the node.

## src/lab_sync_acquisition/experiment_runtime.py

- ActiveExperimentRuntimeContext: Stores immutable runtime-only Experiment identity and canonical start Session Time with a plain-data round trip.
- ExperimentRuntimeHealthMapping: Records one immutable live-source-to-Expected-Participant mapping and the authoritative Experiment-scoped acquisition-health policy assignment, with plain-data round trips but no evaluation behavior.
- ExperimentScopedHealthObservation: Records a runtime-unique observation identity, Experiment-scoped health condition, source and participant identity, policy context, Session Time, and audit details as plain evidence without operational consequence.

## src/lab_sync_acquisition/ingestor.py

**Decision 443 implementation, CLOSED within the D456-D457-qualified scope:** Ingestor writes
an atomic operational `.checkpoint.json` sidecar after confirmed framework archival,
Session closeout archival or successful finalized Session completion. Normal
recovery restores verified snapshot state and replays the suffix; ordinary
framework continuation may reuse checkpoint-covered products. Explicit journal
verification and archive-confirmation calls retain physical integrity checks.
The snapshot retains current deduplication, finality, authority and outstanding-write
proofs, not permanent intake auditing or copies of archive products. Existing
D456-D457 validation/audit support this closure; no new standalone verification is claimed.

- InMemoryIngestor._require_checkpoint_boundary(journal, checkpoint): Checks exact journal identity, safe ancestry, complete offset and a bounded boundary-content anchor without reading the historical prefix.
- InMemoryIngestor._load_recovery_checkpoint(): Validates snapshot integrity, scope, recovery-state coverage and qualifying durable completion, falling back to ordinary journal recovery when invalid.
- InMemoryIngestor._validate_recovery_finality(checkpoint, content): Reconciles Session finality with the exact accepted marker and durable receipt during replay and checkpoint restoration.
- InMemoryIngestor._write_recovery_checkpoint(qualification): Durably publishes a qualified snapshot before replacing its journal with a self-contained recovery snapshot, preserving both interruption boundaries.
- InMemoryIngestor._checkpoint_framework_recovery(partitions): Captures just-verified framework archival coverage linked to a durable monthly-write completion.

- InMemoryIngestor.preserve_service_evidence(messages, source_id, acceptance_window_s): Confirms durable acceptance of a mixed producer boundary and permanent preservation of only its persistent evidence through the paired storage owner.

- InMemoryIngestor: Receives operational runtime evidence and manifests, journals/reconstructs the evidence view for a known Session, deduplicates evidence_id content, and compiles persistent evidence without scientific-observation intake.
- InMemoryIngestor.__init__(storage_manager=None, *, session_id=None, recovery_journal_path=None, component_id="ingestor", recovery_journal_root=None, framework_recovery_journal_path=None, evidence_scope="session"): Checks deployment-local durable closed-Session admission before known-Session reconstruction and optionally creates a separate framework partition without a Session binding.
- InMemoryIngestor.prepare_framework_evidence(recovery_journal_path): Configures framework journal-backed operational intake independently of Session release.
- InMemoryIngestor.compile_framework_runtime_evidence(): Returns currently retained producer-marked persistent framework messages without permanent intake auditing.
- InMemoryIngestor.continue_framework_evidence_archive(): Verifies recovered framework compilation and paired historical-prefix continuation under one journal/preservation boundary, reusing the returned exact archive coverage before release restoration.
- InMemoryIngestor.await_durable_runtime_evidence(evidence, timeout_s): Boundedly observes exact local journal-backed acceptance using futures, without polling, retrying, or equating JetStream publication with acceptance.
- InMemoryIngestor.framework_preservation_guard(storage_manager, *, verify_journal=False): Holds intake and storage steady while confirming current persistent obligations, optionally verifying the current journal suffix.
- InMemoryIngestor._verify_framework_journal(): Reconciles the qualified snapshot and physical journal suffix with exact current evidence and outstanding typed writes.
- InMemoryIngestor.framework_journal_guard(*, checkpoint_prefix=False): Holds paired intake locks and shares protected nested verification, permitting verified-prefix reuse only within ordinary continuation scopes while explicit default checks retain full physical verification.
- InMemoryIngestor.read_framework_write_records(): Returns detached, verified typed monthly-write intent/completion records outside evidence and intake-audit compilation.
- InMemoryIngestor.accept_framework_write_record(record): Validates and durably accepts a typed intent or exact correlated completion through the existing framework journal, with idempotent exact retries.
- InMemoryIngestor._validate_framework_write_record(records, record): Validates typed write-proof identities, boundaries, product fingerprints and unique intent/completion relationships.
- InMemoryIngestor._dispose_temporary_evidence(command, authorization, attempt): Disposes only an exactly identified corrupt inactive Session journal under explicit permanent-loss authorization, durable audit prerequisites and existing owner/root guards.
- InMemoryIngestor.maintenance_blockers(ingestor, storage_manager): Reports unresolved journal integrity or incompletely preserved Session intake without deciding lifecycle or inferring dependencies.
- InMemoryIngestor.prepare_session(session_id): Rejects durably closed or uncertain Session identities before creating/reconstructing the intended recovery journal and confirming intake preparation.
- InMemoryIngestor.abort_session_initialization(session_id): Disables prepared intake while preserving durable journal entries and accepted evidence, clearing empty preparation bindings without deleting files.
- InMemoryIngestor.release_session(session_id, *, storage_manager=None): Releases terminal intake only after exact archive/terminal-record preservation, applicable Q019 handoff and journal coverage, and independently durable Session closure; empty initialization release stays distinct and journals are never deleted.
- InMemoryIngestor._initialize_closed_sessions: Initializes deployment-local durable admission records once, rejecting missing or inconsistent initialized stores rather than recreating empty history.
- InMemoryIngestor._read_closed_sessions: Validates the independent initialization marker, strict closure payload and content checksum before admission or closure publication.
- InMemoryIngestor._write_closed_sessions: Flushes/fsyncs and atomically replaces the closure records with POSIX directory synchronization and current readback.
- InMemoryIngestor._sync_closed_session_directory: Applies existing POSIX directory durability conventions to closure-store publication.
- InMemoryIngestor._validate_session_identity: Rejects identities unsafe for deployment-local journal filenames before Session admission.
- InMemoryIngestor._session_admission_guard: Holds intake locking and the existing root-local exclusive publication file through constructor recovery, preparation, journal acceptance/checkpoints or release, with same-instance reentrancy and fail-closed contention/stale-lock handling.
- InMemoryIngestor._require_open_session: Validates identity and rejects closed Sessions while the caller retains root exclusion through actual admission, rather than treating a separate lock-file check as synchronization.
- InMemoryIngestor._close_session_admission: Publishes independently durable terminal Session closure under the same root exclusion held through release preservation checks and binding retirement.
- InMemoryIngestor.admit_kill_closeout(session_id): Journals an admitted Kill obligation before asynchronous shutdown, including empty intake.
- InMemoryIngestor.finalize_acquisition_intake(marker, receipt): Durably freezes exact accepted evidence identities and intake audit after matching owner-verified complete receipt.
- InMemoryIngestor.finalized_acquisition_intake(session_id): Returns detached finality only when the existing journal still matches the frozen interval.
- InMemoryIngestor.preserve_session_closeout(session_id, *, mode, session_record, controller_evidence, uncertainties): Connects verified complete or admitted partial intake to the paired StorageManager's existing Stage A and handoff writers.
- InMemoryIngestor.read_session_closeout(session_id): Verifies active journal-backed intake or post-release permanent evidence/finality/record/handoff coverage for Controller reconciliation without restoring a Session or relying on cached success.
- InMemoryIngestor._read_saved_closeout: Selects permanent verification for closed Sessions with sufficient provenance, retaining the existing journal verifier for scopes still requiring it without rewriting archives.
- InMemoryIngestor._read_permanent_closeout: Requires durable released closure and current StorageManager confirmation of terminal permanent products, reconstructing normal response provenance or explicit partial-Kill readback without opening a temporary journal.
- InMemoryIngestor._read_journal_closeout: Verifies known saved journal evidence/checkpoints against current durable products without restoring a binding, preserving this verification for unclosed scopes and intact-journal retirement checks.
- InMemoryIngestor.retire_recovery_journal(session_id) -> bool: Retires a released terminal Session's isolated journal and checkpoint sidecar only after permanent verification and matching current closeout proof, retaining safe explicit retries.
- InMemoryIngestor.preserve_terminal_session_record(session_id, session_record): Preserves Controller terminal lifecycle following verified acquisition preservation without changing acquisition evidence or replacing terminal history.
- InMemoryIngestor._require_kill_handoff(session_id): Retains the matching binding's admitted Kill handoff obligation before shutdown suspension, independently of archival success.
- InMemoryIngestor.has_durable_runtime_evidence(evidence): Confirms exact journal-backed message acceptance for a producer handoff, returning False for memory-only intake or uncertain journal state without claiming final archival.
- InMemoryIngestor.durable_runtime_evidence_history_guard(session_id, journal_path, evidence): Read-only context manager yielding exact retained Session-journal coverage confirmation while holding intake/binding steady through synchronous receipt-result commitment; it permits additional local recovery evidence and performs no reconstruction or archival.
- InMemoryIngestor._initialize_recovery_journal: Reuses journal creation/reconstruction and ordinary recovery-evidence intake for constructor and distributed preparation paths.
- InMemoryIngestor.session_id: Returns the configured known Session identity or None for legacy in-memory use.
- InMemoryIngestor.recovery_journal_path: Returns the caller-supplied journal Path or None for legacy in-memory use.
- RuntimeEvidenceAuditRecord: Records intake order, receive time, evidence identity, acceptance, and reason for one durable RuntimeEvidenceMessage.
- InMemoryIngestor.receive_runtime_evidence: Rejects durably closed or uncertain Session admission, journals valid new messages before acceptance, audits intake, deduplicates exact identities and rejects conflicting content while keeping framework routing independent.
- InMemoryIngestor._sync_journal_directory: Durably records initial journal creation in its parent directory on POSIX systems.
- InMemoryIngestor._evidence_content: Validates message identity and configured Session scope and serializes full content for journal storage and deduplication.
- InMemoryIngestor._append_runtime_evidence: Appends one complete UTF-8 JSONL message and flushes/fsyncs before acceptance, refusing further new intake after a failed append until restart.
- InMemoryIngestor._restore_runtime_evidence: Stages valid journal entries before restoring the normal evidence view, repairs only an interrupted final append, and rejects completed corruption or conflicting identities.
- InMemoryIngestor._is_interrupted_json: Recognizes incomplete final JSON tokens without treating completed malformed lines as interrupted writes.
- InMemoryIngestor.compile_persistent_runtime_evidence: Returns a detached, consistent snapshot of accepted persistent runtime messages and all runtime-evidence audit records under the intake lock without inferring persistence from evidence meaning.
- InMemoryIngestor.compile_durable_session_evidence(session_id): Returns detached journal-verified operational evidence, its complete intake audit and the existing artifact handoff without claiming receipt completeness or archival.

Slice 27 (Decisions 276-280) is complete (M014, W034) after independent manual
software validation and corrected targeted re-audit PASS. W034 preserves the
uncertain-durability clarification and initial audit FAIL/correction history.
Supply session_id and
recovery_journal_path together; the caller chooses the exact file location and
its parent directory must already exist. Legacy local in-memory use remains
available without these arguments; broker evidence subscriptions require a
matching journal, either constructor-configured or prepared through
prepare_session(session_id) with recovery_journal_root.
Session journal entries preserve messages, not original ingest audit timestamps: startup
generates intake audit records marked recovered at reconstruction time. The
framework partition journals original intake audit alongside accepted messages,
including duplicate and rejected intake, using the same Ingestor recovery path. The
existing Slice 22 compiler is unchanged. No journal cleanup or Session discovery
is implemented (Q024); acceptance deduplication is not Controller action
deduplication, and Session-wide consumption/finalization remains open (Q019).

## src/lab_sync_acquisition/nats_communication.py

- _CoreCommandDelivery(message): Presents a transient request to existing admission and owner dispatch without a consumer acknowledgment obligation.
- _ResultInterest(boundary, callback): Owns one logical observer of a shared service result receiver and joins its active callback on unsubscribe.
- _SharedResultDelivery(message): Defers transport acknowledgment until all applicable logical result observers have completed.
- NatsCommunicationBoundary._subscribe_results(callback): Reuses one recipient-filtered result receiver, durable for framework services and ephemeral for GUI/terminal observers.
- NatsCommunicationBoundary._subscribe_session_evidence(session_id, purpose, subject, callback, *, durable=None): Installs a stable explicit-ACK evidence interest and associates Session consumers with their release responsibility.
- NatsCommunicationBoundary._request_read(command, participant, timeout_s): Uses Core NATS for replaceable owner reads without publishing into durable streams.
- NatsCommunicationBoundary._retire_delivery_interests(): Retires service consumers at confirmed operational retirement only when native outstanding deliveries are absent.
- NatsControllerCommunication._retire_session_state(session_id): Retires a verified released Session's communication snapshots while refusing to discard unpublished evidence.

- DurablePublicationError: Reports failed JetStream publication with message class, message identity, subject, intended stream, and reason while leaving the original message caller-owned.
- NatsCommunicationBoundary(component_type, component_id, servers=("nats://127.0.0.1:4222",), *, nats_username=UNSET, nats_password=UNSET): Owns a validated real nats-py connection with optional exact credentials, credential-safe connection/cleanup errors and existing readiness, JetStream, serialization and acknowledgement mechanics.
- NatsCommunicationBoundary.controller_claim_owner: Reports the confirmed unreleased claim's operational-instance identity independently of transport connectivity.
- NatsCommunicationBoundary.acquire_controller_claim(*, operational_instance_id, account, bucket, key, timeout_s): Verifies the connected account and existing persistent non-expiring KV bucket before one atomic claim attempt, retaining the positive revision only after confirmed acquisition.
- NatsCommunicationBoundary.release_controller_claim(*, operational_instance_id): Requires the matching retired owner, reconciles exact retained conditional-deletion evidence or publishes an owner-bearing KV DEL conditional on the acquired revision, and fails closed if proof is insufficient.
- _unsubscribe_session_subscription(subscription): Reconciles locally closed SDK subscriptions through UNSUB, connected transport flush and task completion before Controller release or Ingestor initialization-abort removes its owned handle; errors and cancellation retain the obligation.
- NatsCommunicationBoundary.connect(): Preserves initial handshake failure/cancellation cleanup, then enables Decision 423 SDK-managed runtime reconnection with unlimited attempts and the existing SDK reconnect wait, retaining the same client, JetStream context and subscription handlers without lifecycle replay.
- NatsCommunicationBoundary.close(): Drains owned framework callbacks and refuses unresolved deliveries before disabling reconnection and joining shielded SDK cleanup through caller cancellation; references retire only on successful cleanup.
- NatsCommunicationBoundary._subscribe_jetstream(subject, callback, **options): Shares manual-ACK subscription construction and exact SDK-local partial-installation cleanup between command results and participant command handlers.
- NatsCommunicationBoundary._finish_partial_result_subscriptions(): Joins cancellation-protected partial-setup cleanup, removes local routing and callback tasks, and retains unresolved handles for retry.
- NatsCommunicationBoundary.maintenance_command_handled(command, result): Optional synchronous lifetime observer receiving the exact request and actual result only after publication and delivery ACK; it does not imply requester receipt, execute maintenance or authorize operational retirement.
- NatsControllerCommunication: Publishes unicast or issuer-fanned group commands, consumes and aggregates addressed per-target command results over an issuer-defined window, records missing results as unresolved, and independently presents HealthInterpretationEvidence without relaying evidence.
- NatsControllerCommunication.check_ready(): Returns required NATS communication readiness for launch gating.
- NatsControllerCommunication.request_command(participant, command_type, session_id, payload, result_window_s, *, command_id=None): Requires a newly observed matching reply for each submission, supplies a Stop nonce when absent, and checks all retained resolutions without inferring success from cached replies or missing results.
- NatsControllerCommunication.request_runtime_command(participant, command_type, session_id, payload, result_window_s, *, command_id=None): Issues isolated participant/type/operation/command/nonce-scoped requests, permits None only for pre-Session readiness/inventory, and preserves Stop attempt integrity and owned subscription setup/teardown.
- NatsControllerCommunication._admit_runtime_stop(participant, command): Establishes the current scoped Stop owner synchronously without erasing complete-identity invalidation retained across supersession for the communication object's command-history lifetime.
- NatsControllerCommunication._runtime_stop_attempt_identity(key, command): Identifies a Stop by Session, participant type/ID, operation, requester, target, command ID and nonce.
- _RuntimeStopAttempt: Groups one completely identified admitted Stop's canonical resolution, observation, confirmation and sticky invalidation for the existing communication-object history lifetime.
- _RuntimeStopAttempt.invalidate(): Clears usable receipts and permanently vetoes that admitted identity without changing another attempt's state.
- NatsControllerCommunication._find_runtime_stop_attempt(subject, envelope): Resolves an exactly correlated current or historical admitted Stop before full result decoding without allowing unrelated traffic to create history.
- NatsControllerCommunication.runtime_stop_resolution(participant, session_id): Returns a detached current valid final owner receipt for retry classification, never replacing producer-completion or preservation confirmation.
- NatsControllerCommunication._request_command(..., admitted_stop=None): Uses a request-local snapshot of previously received objects to await a new matching delivery while preserving full resolution-conflict checks and Stop ownership before promotion and return.
- NatsControllerCommunication._join_runtime_request_step(task, *, propagate_cancellation=True): Joins owned runtime result-subscription setup or teardown through repeated caller cancellation, propagating cancellation after cleanup where required.
- NatsControllerCommunication._observe_runtime_stop_result(subject, result): Retains canonical current or historical Stop resolutions and sticky conflict invalidation before temporary-request filtering, using the actual subject and complete admitted identity.
- NatsControllerCommunication.subscribe_command_results(session_id, callback=None, *, new_only=False, result_filter=None, participant=None, command_type=None, invalid_result_callback=None): Shares recipient-addressed result reception and applies current request/owner filters without retrieving acknowledged broker history.
- NatsControllerCommunication.session_acquisition_completion(participant, session_id): Returns the retained scoped Stop confirmation unless a received same-attempt contradiction or identifiable malformed resolution invalidated it, never selecting a broad-history result or allowing duplicate or stale replies to restore confirmation.
- NatsControllerCommunication._reject_malformed_stop_result(subject, envelope): Uses exact routing and request identity before full decoding to invalidate known current or historical malformed Stop resolutions while isolating unrelated or uncorrelatable traffic.
- NatsControllerCommunication.confirm_session_health_processing(session_id, controller): Reads retained Session health publications against completed bound subscription callbacks, refusing unknown history or unfinished inputs without processing/replaying them.
- NatsControllerCommunication.subscribe_health_interpretation_evidence(session_id, controller, callback=None): Requires affirmative original-decision/durable/accounting proof before fatal ACK, retaining verified replay while rejecting pending duplicates and new post-cutoff admission without requiring FAILED during Normal Stop.
- NatsControllerCommunication.publish_evidence(message): Retains Controller-owned publication failures and requires the existing durable stream acknowledgment, rejecting conflicting retained identities.
- NatsControllerCommunication.unpublished_session_evidence(session_id): Returns detached unconfirmed publication messages for only the requested Session.
- NatsCommunicationBoundary.ensure_streams(): Creates file-backed InterestPolicy streams with unchanged defaults and validates existing subjects, storage and lossless retention limits without reconfiguration; expiry and evicting limits require explicit transition, while discard-new backpressure remains compatible.
- NatsCommunicationBoundary.subscribe_readiness_announcements(participant, callback): Observes current announcements on the existing Core NATS evidence subject without adding a broker-retention obligation.
- NatsAcquisitionNodeCommunication.subscribe_commands(): Returns two addressed command subscriptions, publishing generated and retained scoped evidence before results so successful runtime completion confirms publication while keeping the handler reusable across bindings.
- NatsAcquisitionNodeCommunication: Consumes targeted readiness, scientific-output preparation, or runtime commands, deduplicates by command_id, and publishes explicit outcomes without owning Experiment lifecycle.
- NatsAcquisitionNodeCommunication.execute_command: Executes existing node commands and includes available owner diagnostics in readiness results while preserving readiness-only compatibility and scientific-output preparation behavior.
- NatsAcquisitionNodeCommunication.start_acquisition_execution(): Enables the service-owned sustained task and idempotently schedules existing bounded iterations when scientific acquisition becomes active through NATS commands.
- NatsAcquisitionNodeCommunication.stop_acquisition_execution(): Disables scheduling and cancels/joins the owned execution task without claiming device cleanup or scientific finalization.
- NatsAcquisitionNodeCommunication.acquisition_execution_active: Reports whether an unfinished sustained execution task is still owned by the adapter.

**Bounded software scope CLOSED:** ICC independent validation and separate audit
PASS at `c182587cebee3e62d93659db7dd0ed8fc9c3cfa1`; see the
[evidence and limitations](validated_workflows.md#decision-395---publication-independent-acquisition-software-closure).
Decision 395's
[acquisition-independence clarification](architecture_decisions.md#accepted-clarification-scientific-acquisition-does-not-await-evidence-publication)
separates scientific iteration from remote publication using one adapter-owned
publisher, a coalesced notification and existing evidence/cursors. Explicit flushes
share publication serialization and retain existing producer-completion barriers.
This is finite-Experiment RAM retention, not a bounded or restart-durable outbox;
existing resource-exhaustion failure is accepted. G2/G3 and Phase 16 closures remain
unchanged; physical outage continuity is not yet validated.

- NatsCommunicationBoundary._resume_acquisition_publication(): Wakes the existing node publisher after SDK reconnection without replaying lifecycle commands.
- NatsAcquisitionNodeCommunication._request_evidence_publication(): Coalesces publication work and starts at most one service-owned publisher.
- NatsAcquisitionNodeCommunication._run_evidence_publication(): Publishes independently of scientific collection and retains failed work for existing retry/reconnect opportunities.
- NatsAcquisitionNodeCommunication._finish_evidence_publication(): Flushes outstanding producer evidence before cancelling and joining publication execution during service cleanup.
- NatsAcquisitionNodeCommunication._publish_acquisition_evidence(): Uses the existing manifest-then-runtime publication paths without involving the collection task.
- NatsAcquisitionNodeCommunication._publish_evidence_prefix(artifacts): Publishes a finite retained prefix under one lock, advancing only acknowledged cursors and adjusting them after safe prefix retirement.
- NatsAcquisitionNodeCommunication._publish_retained_evidence(message): Retains one exact attempted message until acknowledged publication, including uncertain outcomes.
- AcquisitionNode._retire_publication_prefix(messages, confirmed): Removes published producer copies only when Session/reservation bindings are absent and existing exact preservation checks confirm coverage.

- NatsIngestorCommunication: Consumes durable RuntimeEvidenceMessage records and passes them to InMemoryIngestor for separate evidence intake and audit.
- NatsIngestorCommunication.subscribe_commands(): Admits fresh readiness/preparation, evidence readback and serialized closeout commands, validating complete scoped resolution history and publishing owner results before command ACK.
- NatsIngestorCommunication._execute_closeout_command(command): Coordinates optional bounded exact-marker acceptance before complete Normal Stop proof, and executes existing partial preservation, terminal persistence, restart reconciliation and guarded intake release.
- NatsIngestorCommunication._execute_evidence_readback(command): Delegates scoped compilation, exact journal-backed runtime-evidence acceptance and W041 marker-receipt verification to the Ingestor owner with current-request reply correlation and explicit failed/unconfirmed results.
- NatsStorageManagerCommunication(boundary, storage_manager): Binds one existing authoritative StorageManager to matching NATS participant identity without constructing another owner.
- NatsStorageManagerCommunication.subscribe_commands(): Admits fresh StorageManager commands, serializes collection attempt resolution through durable result publication before ACK, and keeps administrative execution within the configured owner maintenance interface.
- NatsStorageManagerCommunication.execute_command(command): Routes scoped preservation/status readback, eligible saved-Session collection and separately explicit permanent archive closure to the authoritative storage owner without arbitrary remote methods or recovery/release bypasses.
- NatsStorageManagerCommunication._validate_saved_session_request(command): Checks the exact collection or explicit archive-closure payload, nonce and canonical Session/evidence or Session/operation command identity.
- NatsStorageManagerCommunication._reconfirm_archive_closure(command, result, summary): Compares current verified closed-archive preservation with the locally retained summary before reconfirming the compact outcome.
- _subscribe_participant_commands(boundary, receive): Resumes boundary-owned fresh-only command subscriptions without duplicate handlers, retaining asynchronous retirement delivery after exact result publication and delivery ACK.
- _complete_maintenance_delivery(boundary, command, result): Retains the exact published/ACKed retirement in an owned, coalesced completion task so the command subscription can answer Ingestor readback; only confirmed completion notifies launcher exit gating, and close joins/cancels tasks without clearing unresolved deliveries.
- NatsControllerCommunication.request_maintenance_readback(participant, operation, payload, result_window_s): Reuses existing Session-independent commands with fresh owner/operation-scoped nonce correlation, bounded waiting and temporary-subscription cleanup for dependent registration and confirmation.
- _validate_owner_request(boundary, command): Validates target, requester, command, Session, connectivity, and transient reply correlation for the bounded owner operations.
- NatsControllerCommunication.request_persistence_command(participant, command_type, session_id, payload, result_window_s, *, command_id): Makes a scoped owner request with fresh-only nonce-correlated results, including Session-independent preserve_service_evidence; Session operations still require their real Session identity.
- Controller.collect_saved_session_artifacts_remote(session_id, *, evidence_id, communication, storage_participant, result_window_s, experimenter_name, administrator_mode, deletion=None, participants=()): Authorizes and serializes whole-Session NATS collection with existing durable proofs and optional explicitly selected post-collection deletion through the shared Q034 mechanism.
- Controller.close_saved_session_archive_remote(session_id, *, communication, storage_participant, result_window_s): Explicitly requests permanent closure of one saved Evidence Archive through NATS, requiring matching owner-verified closure and summary without Session completion or resource release.
- NatsSynchronizationManagerCommunication(boundary, synchronization_manager): Routes measured synchronization, readiness, Session preparation and timing closeout over existing command/result streams while retaining timing authority in SynchronizationManager.
- NatsSynchronizationManagerCommunication.subscribe_commands(): Serializes command admission and rejects conflicting identities or mismatched stop Sessions before cancelling periodic work outside the runtime lock, then routes owner operations with existing correlated results and idempotency.
- NatsSynchronizationManagerCommunication.close(): Cancels periodic assessment and unsubscribes transport callbacks without terminating acquisition or changing Session lifecycle.
- NatsSynchronizationManagerCommunication._measure_node: Collects causal NATS exchanges for owner-side assessment and confirmed mapping delivery, retaining partial exchanges on failure/cancellation or bounded interval expiry without initiating subsequent reads after that bound.
- NatsSynchronizationManagerCommunication._deliver_quality: Requires correlated node acceptance of owner-issued mapping/quality state.
- NatsSynchronizationManagerCommunication._publish_timing_message(message): Tracks Session-scoped durably confirmed evidence identities under the existing runtime serialization; uncertain publications remain retryable and confirmed release retires the progress.
- NatsSynchronizationManagerCommunication._publish_timing: Selects finite unpublished mapping/quality tails under existing runtime serialization and advances volatile per-history cursors only after durable publication, sharing confirmed identities with final producer flush.

The bounded synchronization republication correction is developer implementation,
pending independent validation and audit. A fresh communication handler replays
retained stable owner evidence without trusting a persisted publication cache;
existing Ingestor deduplication remains authoritative. This does not establish
physical crash recovery or resolve the G5 Normal Stop/Kill incidents.
- DistributedSynchronizationTests.test_timing_publication_preserves_each_confirmed_observation_once: Mirrors public assessment/remapping and final flush through real JetStream, verifying unique stable timing publications and durable intake.
- DistributedSynchronizationTests.test_uncertain_timing_publication_and_fresh_transport_replay_stable_history: Verifies stored-but-unacknowledged publication retry and fresh-handler stable-history replay without duplicate logical intake.
- DistributedSynchronizationTests.test_assessment_detaches_only_new_timing_evidence: Exercises public assessment requests and durable intake while counting detached envelopes, including an all-confirmed pass and four pending observations after publication failures.

The subsequent bounded historical-processing correction is developer implementation;
independent validation and audit remain pending. Ordinary publication uses two
volatile cursors over the existing owner histories, not another evidence store.
Confirmed prefixes are not revisited or detached; failed/cancelled publication
leaves the affected position retryable, and fresh communication replays history.
Successful owner-confirmed release clears the transport progress. Complete detached
readback and the one-time final flush remain available; final retirement records
share existing stable identities and publication confirmation. Broker PubAck is
not Ingestor acceptance or archival confirmation. No bounded total Session memory,
deployment closeout resolution or explanation of KeyboardInterrupt is claimed.

Historical exchange matching remains unchanged: current exact retries return their
retained assessment, while an older measurement cannot replace current evidence.
The latest-node estimator is not an index of every previously retained valid
measurement, including unacceptable observations; avoiding that scan safely would
require separate indexing/retirement consideration. Final preservation/release
history scans and receiving-owner acceptance checks are also unchanged.
- NatsSynchronizationManagerCommunication._periodic_assessment: Measures only nodes with unexpired authorized intervals and independently retries pending timing publication on the existing configured cadence, without idle queries or stopping Session Time.
- _participant_result: Builds an existing correlated service-owned result while echoing an explicitly supplied request nonce.
- _execute_service_command: Delegates readiness/preparation/abort to the owner, reports existing resource diagnostics and maintenance identity, and retains command-ID deduplication while refreshing only the reply nonce on redelivery.
- NatsIngestorCommunication.subscribe_evidence(session_id, callback=None): Validates subject identity before intake and ACK, retains framework callback/subscription obligations through cleanup, and permits retired framework ACK only for complete-content duplicates verified against the physical journal; Session binding and durable-consumer checks remain unchanged.
- NatsIngestorCommunication.subscribe_evidence.receive_evidence(message): Applies existing intake-before-ACK or retired exact-journal-duplicate handling while the enclosing callback retains failed or cancelled framework deliveries and yields cooperatively only after successful framework delivery bookkeeping.

Framework intake scheduling fairness is implemented; independent validation and
audit remain pending. The post-completion yield changes neither journal durability,
Session-scoped intake, publication timeouts nor maintenance semantics. It addresses
the reproduced scheduling mechanism, not confirmed attribution or resolution of the
Ubuntu deployment incident.

- tests.test_framework_intake_scheduling.FrameworkIntakeSchedulingTests: Exercises sequential framework intake with real journal durability, peer scheduling, duplicate/conflict handling and cancellation accounting.
- FrameworkIntakeSchedulingTests.test_backlog_yields_after_durable_ack_without_reordering: Verifies peer scheduling between completed durable deliveries without reappending identical evidence.
- FrameworkIntakeSchedulingTests.test_conflict_and_durability_failure_remain_unacknowledged_and_pending: Preserves failed delivery accounting and fail-closed journal behavior.
- FrameworkIntakeSchedulingTests.test_cancellation_during_ack_retains_durable_delivery_for_cleanup: Retains an incomplete delivery and verifies durable restart readback.
- FrameworkIntakeSchedulingTests.test_cancellation_after_ack_does_not_retain_completed_delivery: Verifies cancellation at the new scheduling boundary cannot resurrect an already completed obligation.
- FrameworkIntakeSchedulingTests.test_paired_startup_puback_is_processed_before_historical_replay_finishes: Exercises real isolated JetStream, SDK callback dispatch, paired readiness publication and subscription shutdown with controlled synchronous durability delays.
- NatsIngestorCommunication.verify_acquisition_evidence_receipt(marker): Reconciles Session-filtered publications through the marker with exact retained journal evidence under the Ingestor guard, plus receiving-origin/history and contiguous ACK checks; returns receipt confirmation/reason and broker sequences without repair, Session completion, or archival confirmation.
- NatsIngestorCommunication._marker_acceptance_failure(marker): Separates invalid scope/identity, unavailable or failed journals and conflicting content from pending exact durable acceptance without waiting or proving completeness.
- NatsIngestorCommunication._session_consumer_name(session_id): Derives a stable broker-safe durable consumer name from the Session identity without changing evidence identities.
- NatsIngestorCommunication._receiving_history_intact(stream): Checks retained stream-origin coverage and missing/lost history using broker metadata, not producer evidence-count expectations.
- NatsControllerCommunication.maintenance_requests: Returns detached administrative command intent (including survey and preparation), attempt identity, and authorization retained by the existing command issuer independently of received command results.
- NatsServiceMaintenanceCommunication(boundary, maintenance, *, startup_participants=None, startup_result_window_s=None): Integrates existing startup/readiness communication, with Controller-only explicit remote observation scope (defaulting to configured dependencies) and an explicit positive result window for nonempty scopes.
- NatsServiceMaintenanceCommunication.start(): Requires connected NATS, subscribes dependencies, announces startup/return, and automatically obtains Controller participant reconciliation through bounded readiness requests; fresh announcements still do not trigger redundant checks and no process is launched.
- NatsServiceMaintenanceCommunication._registration_completed(): Completes readiness and Controller reconciliation once per confirmed binding, suppressing reentrant completion and rejecting superseded bindings or shutdown.
- NatsServiceMaintenanceCommunication._resume_registration(participant, payload): Uses fresh Ingestor announcements and correlated checks to invalidate stale admission and resume the existing serialized registration path without polling.
- NatsServiceMaintenanceCommunication.close(): Removes its subscriptions and invalidates current dependency reports while preserving last-known reports, service state, and producer evidence obligations.
- NatsServiceMaintenanceCommunication.publish_readiness(): Publishes only meaningful readiness/obligation changes and creates no new archival work after resource closeout begins.
- NatsServiceMaintenanceCommunication.request_dependency_command(participant, command_type, session_id, payload, result_window_s): Reuses the existing bounded correlated command issuer, invalidating current availability on unconfirmed communication without interpreting a confirmed command failure as technical unreadiness or allowing an older communication binding to alter a newer one.
- NatsServiceMaintenanceCommunication.check_dependency_readiness(participant, result_window_s): Performs an explicit operational check and returns ServiceReadiness or None for unknown, preserving historical readiness separately.
- NatsServiceMaintenanceCommunication._observe_dependency_result(participant, command_type, result, observation_version): Updates configured service-owned dependency readiness from existing command outcomes, rejecting confirmed readiness results superseded by subsequent observations within the same communication binding.
- NatsControllerCommunication._notify_dependency_result(observation, command_type, result): Notifies the existing service-owned observer for single requests, unresolved group outcomes, or failed group publications without masking the original result or publication failure.
- NatsControllerCommunication.publish_group_command(...): Preserves existing fan-out behavior and invalidates only the dependency whose attempted publication fails, leaving successful or unattempted peers unaffected.
- NatsControllerCommunication.await_group_command_outcome(...): Preserves issuer aggregation and informs the existing dependency observer of unresolved targets without fabricating technical unreadiness.
- NatsServiceMaintenanceCommunication.subscribe_commands(): Routes maintenance and check_readiness requests through existing JetStream command/result subscriptions without changing cleanup, kill authorization, or lifecycle ownership.
- _execute_maintenance_command: Connects existing service handlers to their configured administrative interface and brokered evidence publisher without a local publication fallback.

## src/lab_sync_acquisition/service_maintenance.py

**Decision 435 retention assessment:** All five principal services share this
interface's `_commands`, `_results`, `_attempts` and authorization evidence.
Operational duplicate/conflict, authorization and recovery guarantees still need
the principal command/result/evidence collections. Controller-only cancelled-attempt
compaction was investigated and deferred for insufficient benefit relative to its
preservation/concurrency complexity; no general retirement or bounded-memory
guarantee is implemented. The controlled measurement and future duplicate/recovery
boundary requirement are recorded in [Q024](open_questions.md#q024-what-is-the-application-restart-and-recovery-journal-lifecycle).
Decision 435 remains accepted; Q024 remains OPEN.

**Implemented scope; independent validation and audit pending:** Reuses the
private diagnostic helper and launcher logger configuration for default operational
outcomes versus opt-in DEBUG detail (`LAB_SYNC_DEPLOYMENT_DEBUG=1`). Classifies
Controller operational dependencies in `dependency_reports()` before aggregating
unknown reports, excluding AcquisitionNodes only from Controller-wide readiness.
Keeps the full configured observation map, reconciliation, selected-participant
admission and other service roles unchanged.

- `_deployment_diagnostic(stage, **fields)`: Emits allowlisted bounded operational identifiers, outcomes and monotonic durations without payloads, credential-bearing strings or exception text.
- ServiceMaintenanceInterface(service, participant, *, ingestor, storage_manager, preservation_window_s, close_resources, operational_dependents=None, evidence_publisher=None, retire_resources=None, dependency_participants=(), framework_communication=None, framework_ingestor=None, framework_storage=None, registration_window_s=180.0): Attaches service-owned maintenance with local or remote preservation and a separate configurable overall registration deadline.
- ServiceMaintenanceInterface.controller_authority_confirmed: Reports whether the current unretired Controller maintenance lifetime owns its confirmed claim.
- ServiceMaintenanceInterface.acquire_controller_authority(boundary, *, account, bucket, key, timeout_s): Serializes explicit claim acquisition and binds verified authority to the existing maintenance operational-instance identity.
- ServiceMaintenanceInterface.complete_retirement(command, result): Requires the exact successful Stop/Kill retirement, completes dependent confirmation and conditional Controller release, and reports release-phase failures with their original exception cause.
- ServiceMaintenanceInterface.operational_instance_id: Read-only identity for one owner lifetime, separate from persistent RuntimeParticipant identity.
- ServiceMaintenanceInterface.configure_external_dependents(participants, communication, result_window_s): Composes explicit Ingestor callback blockers from current owner confirmations and existing verified framework history.
- ServiceMaintenanceInterface.register_ingestor_dependency(*, retirement=False, refresh=True): Serializes current-instance discovery and exact registration under one deadline, preserving explicit refresh and the separate retirement-delivery budget.
- ServiceMaintenanceInterface.observe_ingestor_instance(identity): Invalidates stale registration admission and supersedes pending registration waits when fresh Ingestor identity evidence changes.
- ServiceMaintenanceInterface._registration_readback(operation, payload, window): Owns a cancellable existing correlated readback so fresh owner evidence can supersede an undeliverable wait without cancelling service lifetime.
- ServiceMaintenanceInterface._require_registration_admission(retirement): Preserves Controller claims and maintenance/retirement restrictions before registration and before accepting its confirmation.
- ServiceMaintenanceInterface.deliver_dependency_release(command, result): Delivers exact authoritative retirement to Ingestor before launcher exit, with explicit retry retaining original command/result identity.
- ServiceMaintenanceInterface.release_ingestor_dependency(framework_attempt_id): Confirms only a prepared Controller's final preserved coordinated-shutdown boundary, prohibiting further Ingestor-dependent work without claiming retirement.
- ServiceMaintenanceInterface._restore_dependent_confirmations(): Preserves verified fresh-owner empty dependency history across unrelated unarchived intake, supersedes it on registration, and reconstructs verified history while retaining detected failures and publication uncertainty.
- ServiceMaintenanceInterface._dependent_is_operational(participant): Distinguishes verified unused AcquisitionNodes from registered unresolved owners and exact preserved releases without treating configuration or instance absence alone as authority.
- ServiceMaintenanceInterface._dependent_history(compiled, archived): Reconstructs dependent instances, confirmations, conflicts and ordered history from exact accepted and archived evidence, rejecting returns to superseded instances without changing live state.
- ServiceMaintenanceInterface._require_dependent_instance_authority(participant, instance): Shares one synchronous journal-verification scope across historical-prefix continuation and exact current-history assessment while rejecting superseded dependent identities.
- ServiceMaintenanceInterface._validate_dependent_state(state, *, prior_registration=None): Validates dependent identities, confirmation envelopes, matching preserved Controller registration and exact preservation of release proof before recording or reconstructing authority.
- ServiceMaintenanceInterface._validate_controller_release(registration, release, ingestor): Validates the existing coordinated-shutdown scope, final checkpoint, correlated preparation/retirement results and Controller cleanup evidence for both the producer and historical reconstruction.
- ServiceMaintenanceInterface._validate_dependent_retirement(participant, instance, confirmation): Checks the existing correlated Stop/Kill confirmation contract for receipt and orderly-Stop history selection.
- ServiceMaintenanceInterface.retire_dependent_maintenance_history(): Explicitly retires only superseded Ingestor orderly-Stop producer copies after physical-journal, archive, reconstruction, pending-work and resource-safety checks; uncertainty retains all copies.
- ServiceMaintenanceInterface._producer_copy_retirement_guard(*, verify_journal=False): Reuses intake, preservation and admission serialization plus active-operation and resource blockers for producer-copy retirement and existing administrator abandonment.
- ServiceMaintenanceInterface._record_dependent_state(registration, confirmation=None, *, conflicting=False): Persists callback acceptance/conflict state through existing framework evidence and archive ownership before confirmation.
- ServiceMaintenanceInterface._receive_dependent_command(command): Preserves uncertain dependent state before cancellable owner readback and accepts release authority only from semantically valid, correlated current-owner proof.
- ServiceMaintenanceInterface._read_operational_instance(command): Returns current owner identity and exact retained retirement or authorized Controller-release readback without admitting new work.
- ServiceMaintenanceInterface.required_evidence(): Selects the producer's mixed persistent/operational boundary while retaining unconfirmed inputs, active attempt/authorization proof and current dependency release evidence.
- ServiceMaintenanceInterface.evidence_preserved(message): Checks exact current local acceptance or authoritative remote coverage for one retained producer message, never a transport ACK.
- ServiceMaintenanceInterface.execute_command(command): Serializes/deduplicates existing maintenance and concrete owner-specific recovery commands; prepared retirement still requires complete retained Ingestor evidence/all-audit coverage through commitment without invoking retired intake or repeating cleanup.
- ServiceMaintenanceInterface._require_recovery_authorization: Requires exact obligation/operation/command/participant correlation and durable journal acceptance of an existing resume decision, rejecting a later matching drop.
- ServiceMaintenanceInterface._execute_authorized_recovery: Journals a specific attempt before owner execution under intake/persistence/admission guards and records actual succeeded/failed/refused outcomes separately from archival confirmation.
- ServiceMaintenanceInterface.prepared: Reports confirmed ordinary cleanup awaiting final retirement, not a lifecycle state or completed stop; only StorageManager and Controller support preparation with an explicit framework attempt identity.
- ServiceMaintenanceInterface.command_results: Returns detached correlated last-confirmed results with separate completed/blocked/failed outcomes and termination confirmation.
- ServiceMaintenanceInterface.evidence: Returns retained producer-owned persistent framework evidence, including startup/readiness, administrator choices, maintenance attempts, and preservation failures.
- ServiceMaintenanceInterface.dependency_readiness: Returns a detached mapping of configured RuntimeParticipants to current ServiceReadiness or None for unknown.
- ServiceMaintenanceInterface.last_known_dependency_readiness: Returns historical confirmed reports, never substituted for missing current operational readiness.
- ServiceMaintenanceInterface.receive_dependency_readiness(participant, readiness): Updates or invalidates only a configured dependency's current report and advances private ordering counters so earlier checks cannot overwrite subsequent observations, without changing Session lifecycle, reservations, or cleanup obligations.
- ServiceMaintenanceInterface.dependency_reports(): Returns current operational dependency records or raises RuntimeError for missing current evidence, excluding AcquisitionNodes only from Controller-wide aggregation while retaining full configured observation.
- ServiceMaintenanceInterface.announce_readiness(*, startup=False): Creates persistent startup/return or changed-readiness evidence with journal acceptance and guarded archival that never repairs unconfirmed existing products, while suppressing unchanged snapshots.
- ServiceMaintenanceInterface.record_administrator_decision(administrator_id, decision, details): Records persistent resume/drop choices with a separate unresolved/abandoned obligation outcome, returning guarded temporary-producer-copy release and its preservation observations without executing recovery, deleting durable data, or clearing safety obligations.
- ServiceMaintenanceInterface.terminated: Reports confirmed operational-service retirement rather than OS process death.
- ServiceMaintenanceInterface._retirement_guard(force=False): Commits retirement under intake/storage/admission locks as applicable and retains final Ingestor compilation without imposing orderly preservation prerequisites on authorized kill.
- ServiceMaintenanceInterface._preserve_message(message, status=None, *, archive=True, require_existing_archive=False): Reuses publication, journal acceptance, and archival while permitting journal-only repair admission and rechecking protected archive validity after asynchronous publication.
- ServiceMaintenanceInterface._readiness_payload(): Packages participant, readiness, actual operational retirement confirmation, dependency reports, and owner diagnostics without guessing technical unreadiness or acquisition state.
- ServiceMaintenanceInterface._diagnostic_payload(): Projects current owner diagnostics, active/unresolved attempts and usable recovery authorization into readiness responses without transmitting completed histories.
- ServiceMaintenanceInterface._administrative_outcome(reference): Projects explicit abandonment from retained administrator choices matching existing service-owned references, without a registry or mutation of original outcomes.
- ServiceMaintenanceInterface._release_abandoned_evidence(decision): Retires only unnecessary producer copies under existing complete-preservation/resource/admission guards and retains abandonment markers plus actual release evidence.
- ServiceMaintenanceInterface._record_framework_evidence(message, status=None, *, archive=True, require_existing_archive=False): Retains producer evidence and exposes separate publication/acceptance/archival observations and warnings, including informational findings and authorized recovery outcomes.
- service_operation(new_work=False): Requires confirmed authority for Controller operational calls, tracks admitted service operations against retirement, and rejects unrelated new work during pending maintenance while preserving same-task/thread nested admission.

Startup and administrator-decision APIs return detached evidence plus separate
`publication_confirmed`, `acceptance_confirmed`, and `archival_confirmed` submission
observations; an unchanged snapshot returns its previous submission result, not a
new current archival confirmation. `preservation_warning` and logging expose unconfirmed archival
without blocking independent startup. Producers retain the original evidence in
the existing evidence readback; orderly closeout still checks every outstanding
persistent record. No unpublished-message queue, retry, replay, or second archive
is created. Known obligations come from existing owner diagnostics, not discovery
of abandoned applications. Delivery loss is detected only by existing operations
or explicit checks; there is no proactive detection guarantee. Startup/readiness
is independently validated and audited in W038; the supported Q024-B extensions
are complete with automated coverage, independent manual validation, and final
independent re-audit PASS after correction in W039.

Maintenance must be configured with an explicit service-owned resource closeout
callback and preservation window. Local callers may use attached intake;
configured NATS handlers publish evidence through JetStream and boundedly await
actual acceptance through the configured Ingestor confirmation interface.
Publication acknowledgment alone cannot complete stop.

Decision 324 closeout ordering is implemented, manually software-validated, and
independently audited PASS (W036). `close_resources(force)` confirms ordinary cleanup and must
leave required evidence intake, journaling, archival, and result capabilities
available. Optional `retire_resources(force)` closes the remaining capabilities
after durable readiness preservation. Both callbacks must return exactly `True`;
without the optional callback, final retirement closes operational admission only,
not an OS process or caller-owned transport connection.

Orderly maintenance preserves `initial`, `cleanup_confirmed`, and
`ready_for_retirement` checkpoints using the existing runtime evidence pathway.
Pending checkpoints use `outcome=None`, not a new attempt or lifecycle state;
they never claim completed retirement. The initiating interface retains the final
`completed` result only after confirmed retirement, and the existing command/result
path delivers it where available. Missing delivery is not success. No post-retirement
self-preservation through unavailable Ingestor/StorageManager infrastructure is
required. Preservation failure before cleanup blocks stop; failure after cleanup
begins produces `failed`. Authorized kill semantics remain separate and unchanged.

Authorized kill best-effort preserves a `cleanup_confirmed` checkpoint with
`outcome=None` before final retirement. Active-operation checking and operational
retirement commitment occur together under the admission lock, without an await;
only confirmed retirement produces a retained `completed` command result. Active
operations instead produce `failed` evidence with confirmed cleanup actions and
remaining obligations. No completed evidence is published before confirmation,
and retired evidence services need not archive their own final event.

Orderly preservation guards require exact journal-backed acceptance and current
archival of every retained persistent maintenance message, including prior failed
publications. Explicit producer-managed submission through the existing pathway
may fulfill an outstanding obligation; maintenance does not replay old messages.
Configured Ingestor dependency predicates and service-owned obligations are
rechecked before final resource retirement and at operational-admission commitment.
The synchronous commitment uses intake, storage-preservation, then admission
locking; no such lock is held across an awaited callback. No new supervisor,
evidence subsystem, shutdown coordinator, lifecycle state, automatic replay, or
recovery is introduced. Phase 16 and M015 remain open.

## src/lab_sync_acquisition/service_readiness.py

- ServiceReadiness: Holds the shared framework-service readiness fields consumed by Session initialization and exposes them as plain data for Session Record evidence.
- dependency_readiness_reports(service): Reads the attached service-owned dependency records, preserving unknown as missing current evidence instead of a fabricated boolean report.
- apply_dependency_readiness(service, readiness): Combines confirmed required framework prerequisites with local readiness without substituting last-known historical reports.

## src/lab_sync_acquisition/opencv_camera.py

- OpenCVCameraConfig: Holds explicit OpenCV camera source, backend, frame polling count, and optional requested capture properties.
- SeeedIMX219OpenCVCameraAdapter: Opens a camera, reports readiness, acquires selected scientific frame products only, and releases the capture during shutdown.
- SeeedIMX219OpenCVCameraAdapter.shutdown(): Uses generic shutdown to report FAILED and retain the capture after release failure, returning to DECLARED only after successful release with idempotent subsequent shutdown.
- SeeedIMX219OpenCVCameraAdapter.initialize(config): Accepts OpenCVCameraConfig or its plain-data mapping through the existing DECLARED lifecycle, owning each capture before fallible setup and retaining FAILED plus the capture if initialization cleanup cannot release it.
- SeeedIMX219OpenCVCameraAdapter.get_session_parameter_definitions(): Exposes frame-count, optional positive integer dimensions and optional positive finite FPS, excluding installation-only camera source/backend selection.
- SeeedIMX219OpenCVCameraAdapter.check_ready(): Reports declared eligibility without opening capture, and checks initialized capture readiness separately.
- SeeedIMX219OpenCVCameraAdapter.collect_products(products, *, session_id, experiment_id, acquisition_node_id): Reads selected camera products only, retaining ordered NumPy frames with their available per-frame metadata and completed partial rows without repeated reads or fabricated timestamps.

## src/lab_sync_acquisition/storage.py

**Decision 450 Package A:** Framework implementation is present; independent
validation and audit remain pending. The registry lives beneath the operational
storage root, while immutable Session bindings route only scientific artifacts.
GUI integration is not part of Package A.

- PersistentStorageManager.list_artifact_destinations(): Lists approved configuration and read-only filesystem observations, never claiming current writability from cached approval.
- PersistentStorageManager.register_artifact_destination(destination_id, name, root, *, experimenter_name, administrator_mode): Validates an existing separate directory and durably registers a stable administrator-approved identity.
- PersistentStorageManager.update_artifact_destination(destination_id, *, enabled, remove=False, experimenter_name, administrator_mode): Updates alternatives, refusing removal of identities with retained Session bindings.
- PersistentStorageManager.admit_session_artifact_destination(session_id, destination_id): Revalidates suitability and exclusively publishes an immutable durable Session binding, accepting only matching retries.
- PersistentStorageManager.read_session_artifact_destination(session_id): Reads a strict binding or historical installation-default semantics, refusing missing bindings required by new Session records.
- PersistentStorageManager.resolve_session_artifact_root(session_id): Resolves scientific storage without redirecting an unavailable bound destination.
- PersistentStorageManager._destination_guard(): Serializes registry updates and binding admissions using the preservation lock and an owner-local cross-process file lock.
- PersistentStorageManager._destination_registry(): Strictly loads persistent approved destinations and refuses detected retained configuration loss or inconsistency.
- PersistentStorageManager._validate_destination(entry): Checks destination identity, path representation and registry-entry structure.
- PersistentStorageManager._write_destination_record(path, data, *, replace): Publishes registry replacements or exclusive binding records with file sync, directory sync and exact readback.
- PersistentStorageManager._destination_validation(root): Reuses filesystem capacity/writability inspection at explicit validation boundaries.
- PersistentStorageManager._require_destination_administrator(experimenter_name, administrator_mode): Requires explicit cooperative administrator identity for registry changes.
- PersistentStorageManager._session_destination_path(session_id): Reuses existing safe Session identity rules for the binding record location.

## tests/test_session_artifact_destinations.py

- SessionArtifactDestinationTests: Exercises approved registry persistence, filesystem admission, immutable bindings, compatibility and disk-backed artifact consumers through public owners.
- SessionArtifactDestinationTests.test_default_listing_does_not_probe_scientific_directory(): Confirms listing never performs a writable scientific-storage probe.
- SessionArtifactDestinationTests.test_registration_persistence_idempotence_and_conflicts(): Confirms restart persistence and exact registration identity reuse.
- SessionArtifactDestinationTests.test_administrator_and_directory_validation(): Refuses unauthorized administration and missing directories without provisioning them.
- SessionArtifactDestinationTests.test_binding_restart_immutability_and_disabled_obligations(): Preserves bound destinations across restart and disablement while refusing conflicting admissions and referenced removal.
- SessionArtifactDestinationTests.test_unused_destination_removal(): Removes only an unreferenced alternative.
- SessionArtifactDestinationTests.test_interrupted_registry_replace_preserves_complete_configuration_and_allows_retry(): Retains complete previous configuration after interrupted replacement and supports explicit registration retry.
- SessionArtifactDestinationTests.test_corrupt_or_missing_retained_registry_refuses_restart(): Refuses malformed, duplicate-field or missing retained registry contents.
- SessionArtifactDestinationTests.test_unavailable_bound_directory_never_falls_back(): Keeps missing bound scientific storage unavailable without default redirection.
- SessionArtifactDestinationTests.test_transfer_all_experiments_and_sessions_resolve_their_binding(): Confirms deterministic routing across Experiments and differently bound Sessions.
- SessionArtifactDestinationTests.test_legacy_free_text_is_not_reinterpreted_as_a_destination(): Keeps unbound historical Session resolution on the installation default.
- SessionArtifactDestinationTests.test_capacity_uses_bound_root_and_preserves_shared_filesystem_accounting(): Checks evidence and bound-artifact capacity through existing aggregate validation.
- SessionArtifactDestinationTests.test_interrupted_binding_publication_is_not_confirmed(): Retains uncertainty until explicit identical admission retry confirms durable publication.
- SessionArtifactDestinationTests.test_separate_owners_serialize_registry_updates_and_binding_conflicts(): Serializes separate owner instances without permitting conflicting Session bindings.
- SessionArtifactDestinationTests.test_lost_or_contradictory_binding_does_not_reinterpret_new_session_as_legacy(): Refuses contradictory roots and missing bindings required by accepted configuration.
- SessionArtifactDestinationTests.test_bound_saved_collection_restart_verification_and_deletion_proof(): Exercises failed transfer, explicit retry, restart and exact original-deletion proof without mutating originals.
- SessionArtifactDestinationTests.test_bound_jsonl_hdf5_reconstruction_uses_preserved_destination(): Reconstructs both scientific formats from a disabled but retained bound root without original-node access.
- DestinationLaunchTests: Uses isolated real JetStream authority and service command handlers to verify destination operations and launch admission.
- DestinationLaunchTests.test_controller_launch_admission_and_exact_initial_record(): Requires durable matching admission and exact accepted configuration preservation.
- DestinationLaunchTests.test_missing_or_conflicting_admission_confirmation_refuses_launch(): Refuses altered confirmation while retaining the actual owner binding.
- DestinationLaunchTests.test_controller_administrator_management_through_nats(): Enforces administrator context and discovers owner-approved choices through NATS.
- DestinationLaunchTests.test_failure_after_admission_retains_binding(): Preserves recoverable destination evidence after later initialization failure.

## src/lab_sync_acquisition/storage.py (continued)

- PersistentStorageManager.read_timing_reconstruction_inputs(session_id): Returns a detached, validated historical Stage A/B snapshot, origin-filtered collection evidence and archive-product digests without attaching a Session.
- PersistentStorageManager.write_timing_reconstruction(result): Fsyncs, non-overwritingly publishes and reads back one immutable derived version, accepting identical retries and refusing conflicts or aliases without changing raw/archival products.
- PersistentStorageManager.read_timing_reconstruction(session_id, version): Reconfirms a derived version's identity, digest, file/directory durability and unchanged readback independently of Session bindings.
- PersistentStorageManager._timing_reconstruction_path(session_id, version=None): Validates the derived directory or a specific version's safe identity, ancestry and exclusive regular-file ownership outside closed archival products.
- PersistentStorageManager._validate_timing_result(result): Checks derived structure, shared artifact coverage, scope/evidence links, numerical bounds and quality summaries at publication/readback, requiring complete products to match the authoritative finalized handoff without recomputing scientific results.
- PersistentStorageManager: Owns durable Session Records, Evidence Archives, saved-Session selection, recovery and global scientific-artifact collection without scientific-envelope persistence.
- PersistentStorageManager(storage_root, *, global_artifact_root=None, retrieval_endpoints=None, evidence_publisher=None, component_id="storage"): Uses an explicit directory root for existing Session/framework products, retaining node-keyed retrieval settings and collection-evidence publication.
- PersistentStorageManager.verify_installation_retrieval(node_id, source_path, expected_content, *, max_bytes): Retrieves one explicitly designated dummy file through existing SSH/SFTP into a bounded auto-cleaned temporary destination and reports exact comparison with independent expected bytes without creating Session or artifact evidence.
- _BoundedVerificationWriter(output, max_bytes): Limits installation-only temporary file writes while retaining the existing SFTP copy implementation.
- _BoundedVerificationWriter.write(content): Rejects oversized or incomplete local writes instead of allowing a false successful comparison.
- PersistentStorageManager.storage_root: Returns the configured directory root, not a scientific-envelope record file.
- PersistentStorageManager._require_historical_session_intake(record, session_id): Validates any historical envelope/audit fields as plain saved data without recreating legacy writers or accepting incomplete/cross-Session history.
- PersistentStorageManager.write_session_record: Serializes and durably writes caller-supplied Session Record evidence under the preservation lock, refusing managed final-record mutation after archive closure.
- SshRetrievalEndpoint(host, username, port=22, key_filename=None, known_hosts_path=None): Immutable deployment-local SSH configuration keyed by logical AcquisitionNode ID, using trusted host keys and optional explicit private-key/known-hosts files.
- ArtifactRetrievalResult(artifact_manifest_id, outcome, global_destination=None, failure_information=None, verification_outcome=None, verification_information=None): Immutable per-artifact result whose `to_dict()` preserves retrieval success/failure separately from verification information, absent when retrieval failed.
- ArtifactCollectionResult(artifact_results): Immutable aggregate whose `succeeded` requires every requested artifact to have retrieval success and verified status, with `to_dict()` retaining ordered per-artifact details without lifecycle interpretation; empty collections remain successful.
- PersistentStorageManager.collect_artifacts(handoff): Independently retrieves one file per manifest through SSH/SFTP, including missing-finalization candidates, then lightly verifies completed global copies without changing authoritative sources or Session products.
- PersistentStorageManager.collect_artifacts_with_evidence(handoff): Awaits publication of one persistent global_artifact_collection_evidence message after a completed pass, preserving separate per-artifact retrieval/verification outcomes and operational wall-clock bounds.
- PersistentStorageManager._record_collection_evidence: Creates and retains the same compiled global collection message for ordinary collection and an explicitly authorized fresh transfer.
- PersistentStorageManager.collect_saved_artifacts(session_id, *, evidence_id, require_eligible=True): Requires terminal eligibility and safe preservation under collection guards by default; explicit False preserves existing internal Stage B/recovery preconditions and idempotent outcome readback without automatic refetch.
- PersistentStorageManager._read_saved_session_eligibility(session_id): Confirms persisted Session identity, lifecycle/final-status agreement, and record durability independently of collection preservation information.
- PersistentStorageManager.get_saved_session_collection_status(session_id): Reports current persisted lifecycle, eligibility, collection availability, and separate blockage reasons without transfer or recovery.
- PersistentStorageManager.list_saved_sessions(): Enumerates existing Session directories and independently assesses each, retaining incomplete or unavailable candidates in readback without a registry.
- PersistentStorageManager.get_persisted_session_preservation_confirmation(session_id): Validates existing Stage A/B products, coverage, identities, provenance, and handoff after restart without cached Session bindings, returning detached products or None for uncertainty.
- PersistentStorageManager.close_session_evidence_archive(session_id): Handles a separate explicit closure request by validating current durable coverage, refusing unresolved writes, atomically recording closure in the existing summary, and readback-confirming immutable contents without requiring artifact success.
- PersistentStorageManager._require_open_session_archive(session_id): Refuses ordinary or authorized mutation of a closed or unconfirmed Session archive using current persisted summary information.
- PersistentStorageManager._require_session_record_writable(path): Resolves the complete target and configured storage root before identifying and protecting a managed final Session Record from generic or recovery writes after closure.
- PersistentStorageManager._collection_outcome_path(session_id): Locates the temporary outcome message in the existing known-Session directory.
- PersistentStorageManager._read_preservation_json(contents): Reads preservation JSON while rejecting duplicate fields and non-finite values.
- PersistentStorageManager._read_stage_b_baseline(session_id, pending=None, *, allow_handoff_refresh=False): Validates complete or explicitly partial Kill preservation, intake audit, Session associations, product coverage, manifests and available permanent receipt/acknowledgment provenance, with the refresh-only mismatch allowance unavailable to collection or closure.
- PersistentStorageManager._handoff_collection_guard(session_id): Uses the unchanged final Session Record for nonblocking OS serialization of handoff refresh, collection, closure, and archive repair across StorageManager instances.
- PersistentStorageManager._validate_collection_outcome(session_id, message): Validates the retained owner/Session/evidence identity and separate success, failure, or unknown collection outcomes.
- PersistentStorageManager._collection_evidence_line(message): Serializes one stable collection message with type-sensitive JSON identity for append and retry checks.
- PersistentStorageManager._write_collection_outcome(message): Non-overwritingly publishes and fsync/readback-confirms the temporary actual outcome before any direct archival append.
- PersistentStorageManager._append_collection_evidence(message, *, expected_baseline=None): Preserves confirmed historical bytes, completes only the matching outcome append and provenance update, verifies current durable products, and safely retires the temporary outcome.
- PersistentStorageManager._saved_collection_result(message): Reconstructs existing ArtifactCollectionResult objects from retained outcome evidence without reexecuting collection.
- PersistentStorageManager._require_rewritable_session_archive(session_id, *, recovery_compilation=None): Checks actual archive coverage, provenance, and intake before ordinary replacement, refusing direct collection evidence despite missing origin metadata and permitting only identified trusted acquisition prefixes during authorized repair.
- Configured evidence publication requires the awaited collection method; collect_artifacts rejects that configuration rather than silently bypassing publication, while legacy unconfigured synchronous collection remains supported.
- PersistentStorageManager._verify_artifact: Selects the current framework-managed HDF5 contract from existing manifest format metadata and checks read-only structure, identity, and counts without reading scientific datasets or altering copies.
- _VerificationReader: Private read-only HDF5 file-access wrapper tracking actual I/O failure without retaining callback tracebacks, so format rejection is classified independently of diagnostic wording.
- PersistentStorageManager._retrieve_artifact: Selects the existing manifest source, captures copied size from the temporary file position when available, and returns the deterministic destination/size after closed-file non-overwriting promotion and best-effort temporary removal.
- PersistentStorageManager._pull_sftp_file: Uses Paramiko to open the source directly and copy bounded chunks through SFTP without a source existence/stat pre-probe.
- PersistentStorageManager.write_initial_session_record: Writes caller-supplied initial Session Record evidence to `session_<session_id>/session_record_initial.json`.
- PersistentStorageManager.write_evidence_archive: Writes compiled persistent runtime evidence, runtime-evidence audit, and compilation summary to the unchanged Phase 13 files, retaining exact successful write input and invalidating prior confirmation on a failed rewrite.
- PersistentStorageManager._write_session_evidence_archive(session_id, compiled_runtime_evidence, *, authorized_recovery=False): Reuses the existing locked/fsynced Session archive writer with ordinary replacement checks or the already-authorized acquisition-repair path, without changing public signatures.
- PersistentStorageManager.write_final_session_record: Writes caller-supplied final Session Record evidence to `session_<session_id>/session_record_final.json`, confirming its path only after successful writing.
- PersistentStorageManager.write_acquisition_stage(session_id, compiled_runtime_evidence, *, receipt, **session_record_evidence): Reuses archive/record writers and fsync/readback, adds Stage A/open/provenance metadata to the existing summary only after required products are confirmed, and refuses implicit repair of interrupted or unconfirmed existing persistence.
- PersistentStorageManager.write_kill_acquisition_stage(session_id, compiled_runtime_evidence, *, uncertainties, **session_record_evidence): Reuses acquisition persistence with explicitly partial Kill metadata, preserving uncertainty without fabricating receipt or completion-marker provenance.
- PersistentStorageManager._write_acquisition_stage: Shares durable Normal Stop/partial-Kill product writing while retaining the original verified Normal Stop receipt in the existing compilation summary for journal-independent closeout readback.
- PersistentStorageManager._publish_preservation_summary(path, summary): Atomically publishes fsynced existing-summary metadata and verifies directory durability and exact readback.
- PersistentStorageManager.get_acquisition_stage_preservation_confirmation(session_id): Requires exact current evidence/audit/summary and final-record preservation plus Stage A complete/open metadata, rather than trusting a stored flag or historical success.
- PersistentStorageManager.write_artifact_collection_handoff(session_id, handoff): Durably publishes the existing compiled handoff in the Session directory with non-overwriting publication, exact readback, and identical-content retries.
- PersistentStorageManager.refresh_partial_artifact_collection_handoff(session_id, *, ingestor): Verifies journal-backed authorized manifest recovery, appends accepted evidence and audit, and refreshes an open partial handoff only before collection starts.
- PersistentStorageManager.read_artifact_collection_handoff(session_id): Validates saved handoff identities, structure, and finalization uncertainty without any original Session binding, refusing missing/corrupt/unconfirmed contents.
- PersistentStorageManager._validate_artifact_collection_handoff(session_id, handoff): Checks the existing portable handoff structure and consistent Session/artifact identities without interpreting scientific contents.
- PersistentStorageManager._artifact_collection_handoff_path(session_id): Locates the separate handoff JSON using a validated single-component Session identity.
- PersistentStorageManager._sync_artifact_handoff_directory(path): Confirms supported directory durability after handoff publication or identical retry.
- PersistentStorageManager._read_artifact_collection_handoff_contents(session_id, path): Reads and validates handoff JSON while refusing duplicate fields instead of silently selecting conflicting values.
- PersistentStorageManager.get_session_preservation_confirmation(session_id): Canonically compares current archive products, including the retained complete compilation summary, and final Session Record with successful write inputs, returning detached confirmation including the summary or None; the snapshot alone does not guard commitment.
- PersistentStorageManager._write_record_contents(path, serialized, *, newline=None): Writes serialized owner products with flush/fsync and directory durability, supporting explicit LF monthly serialization without changing existing Session newline behavior.
- PersistentStorageManager._read_archive_products: Reads the existing evidence/audit/summary products for exact current-write confirmation, without interpreting evidence meaning.
- PersistentStorageManager._framework_summary(evidence): Describes exact persistent scientific framework coverage without intake-audit products.
- PersistentStorageManager._read_framework_archive_history(*, excluded_target=None): Physically validates permanent monthly scientific products and coverage for explicit integrity readback, new archival writes and interrupted-write recovery.
- PersistentStorageManager._framework_evidence_write_safe: Allows ordinary framework archival only for a pristine target with no rejected continuation or a currently confirmed archive, never implicit repair of unfinished or rejected history.
- PersistentStorageManager._recover_archive_write: Uses existing journal-backed authorization/attempt admission to recover either legacy compiled archival or an identified durable Stage B outcome append without refetching scientific artifacts or requiring the old Session intake.
- PersistentStorageManager._recover_archive_write_contents: Retains the existing repair contracts and partial Kill provenance for explicit interrupted-write recovery without refreshing a handoff or executing artifact transfer.
- PersistentStorageManager._recover_session_record_write: Repeats an interrupted initial/final record write only from complete retained original inputs, confirming actual contents without advancing Session lifecycle.
- PersistentStorageManager._recover_artifact_transfer: Makes one authorized fresh complete transfer from the original failed collection and authoritative handoff through existing destination/source/verification mechanisms, retaining normal global collection evidence.
- PersistentStorageManager.session_preservation_guard(session_id): Synchronous context manager yielding current confirmation while holding the archive/final-record write lock through the caller's release commit; callers must not await or acquire a new Ingestor intake lock while holding it.
- PersistentStorageManager.write_framework_evidence_archive(compiled_runtime_evidence): Enforces framework write safety for every ordinary caller before writing and flushing/fsyncing existing products, without granting repair authority.
- PersistentStorageManager._write_framework_evidence_archive(compiled_runtime_evidence): Appends journal-confirmed scientific suffixes between durable intent/completion and exact product readback, reusing qualified unchanged coverage when no new scientific write is required.
- PersistentStorageManager._framework_journal_guard(*, checkpoint_prefix=False): Obtains the paired Ingestor journal guard before storage locking, retaining physical default checks and permitting verified-prefix reuse for ordinary continuation.
- PersistentStorageManager._framework_fingerprint(value): Computes a SHA-256 commitment to exact product bytes or canonical structured readback, avoiding a redundant retained full compilation cache.
- PersistentStorageManager._framework_product_texts(products): Serializes monthly scientific evidence and summary bytes consistently with the existing binary append and platform text writer for exact fingerprint verification.
- PersistentStorageManager._complete_framework_write(intent): Verifies exact product fingerprints and directory durability before requesting durable correlated completion.
- PersistentStorageManager._pending_framework_write(identity=None): Selects one uniquely identified incomplete durable write for this StorageManager/root, refusing completed or ambiguous attempts.
- PersistentStorageManager._require_framework_product_paths(directory): Validates archive directory ancestry without following aliases and requires exclusively owned regular product files before monthly readback, writing, recovery or completion.
- PersistentStorageManager._recover_monthly_write(intent, *, allow_incomplete): Reconstructs and verifies an identified write against journal boundaries, alias-safe paths and target bytes before authorized partial recovery or complete-but-unconfirmed reconciliation.
- PersistentStorageManager._continue_framework_evidence_archive(compiled_runtime_evidence): Restores qualified current coverage without historical archive reads, or reconciles outstanding writes through existing physical verification before checkpointing.
- PersistentStorageManager.continue_framework_evidence_archive(compiled_runtime_evidence): Verifies intact historical evidence/audit prefixes and summary consistency before ordinary continuation, reconciling only exact complete-but-unconfirmed writes before returning current readback.
- PersistentStorageManager.get_framework_preservation_confirmation(*, checkpoint_prefix=False): Explicitly verifies permanent archive products by default, or returns the qualified current operational projection and checkpoint coverage without a completed-prefix reread.
- PersistentStorageManager.framework_preservation_guard(*, require_closeout=False): Holds the existing storage lock through a synchronous preservation check and retirement commit, optionally requiring exact final Ingestor evidence/all-audit coverage retained before its retirement; archive rewrites do not replace that requirement.
- PersistentStorageManager._retain_framework_closeout_compilation(compilation): Retains detached final Ingestor coverage within the existing confirmation mechanism without writing new archive products or interpreting evidence.
- PersistentStorageManager.maintenance_blockers(ingestor, storage_manager): Reports failed persistence or unpreserved owned collection evidence, while active operations are separately tracked and future collections are not blockers.
- PersistentStorageManager.maintenance_diagnostics(ingestor, storage_manager): Reports unfinished archive/path scopes and original collection-result preservation using existing identities without repairing persistence or releasing artifacts.
- Controller.maintenance_blockers(ingestor, storage_manager): Reports outstanding failed-launch resources and active Session, cleanup, final-record and decision-archive obligations without requiring other idle services to stop.
- Controller.maintenance_diagnostics(ingestor, storage_manager): Reports owned bindings, confirmed previous release, framework-attempt outcomes, and the last informational reconciliation separately from administrative abandonment without coordinating recovery.
- AcquisitionNode.maintenance_blockers(ingestor, storage_manager): Reports owned Session participation, reservations, unfinished acquisition/streams, unpreserved manifests, and unreleased devices.
- AcquisitionNode.maintenance_diagnostics(ingestor, storage_manager): Reports participation/reservation, actual running/failure flags, device shutdown, stream finalization, and durable manifest handoffs without weakening node-owned safety guards.
- SynchronizationManager.maintenance_blockers(ingestor, storage_manager): Reports running Session Time, active mappings, and mapping evidence without confirmed durable Ingestor acceptance.
- SynchronizationManager.maintenance_diagnostics(ingestor, storage_manager): Reports clock/mapping obligations and journal-backed handoff confirmation, retaining broader timing restrictions when Session scope cannot be established.
- InMemoryIngestor.maintenance_diagnostics(ingestor, storage_manager): Reports retained Session intake, journal failures, and supported known-journal recoverability without claiming recovery or deleting evidence/journals.
- Principal-service _close_maintenance_resources(force): Reuses each target's existing resource cleanup without clearing evidence, deleting journals, or cascading closeout to other services.

## src/lab_sync_acquisition/reconstruction.py

**Implementation status:** CLOSED within validated software scope at
`e192ebf454b40276381365f6c3e37218eadbd321`, independent audit PASS with no confirmed
P0-P3 findings. See the [authoritative closure, evidence and limits](validated_workflows.md#q006-q018---offline-timing-software-closure).
Q006/Q018 remain OPEN for deployment validation; hardware synchronization remains
DEFERRED. The prior adaptive-runtime closure and historical correction reports
below are unchanged; their then-pending statements do not override this closure.

- ReconstructionManager(storage_manager, *, local_storage_roots=None): Owns offline timing computation from confirmed archives and exact collected or inventoried original scientific files, without live services, reservations or clock restoration.
- ReconstructionManager.reconstruct_session(session_id, *, version): Reads JSONL/HDF5 timing, reconstructs applicable runtime uncertainty, computes separate bounded offline timestamps and quality, links exact observations/mappings/evidence, and preserves the explicit derived version through StorageManager.
- ReconstructionManager._timing_contexts(session_id, evidence, issues): Joins owner assessments, uniquely complete predecessor-linked lifecycle chains within equal-owner-time groups and node applications while checking authority and measurement chronology and retaining rejected/partial evidence diagnostics.
- ReconstructionManager._artifact_source(manifest, evidence, inventories): Selects only an exact inventoried original or origin-confirmed archived collection destination, refusing unsupported external associations and unsafe aliases.
- ReconstructionManager._read_observations(path, manifest, metadata): Reads JSONL rows or aligned HDF5 timing/metadata without pixels, checking scope, completion and source stability without writing inputs.
- ReconstructionManager._reconstruct_observation(manifest, position, row, context): Links a row to its applicable activation and quality, reconstructs runtime uncertainty and reports bracketed offline bounds or explicit unavailability.
- _number(value): Recognizes finite plain numeric timing values without accepting booleans.
- _object(value, label): Requires decoded objects without coercing arrays or scalars into mappings.
- _quality(value, session_id, node_id): Validates assessment scope, configuration, mapping, estimator and numeric bounds consistently for owner evidence and node activation/application snapshots.
- _mapped(mapping, local): Applies the preserved affine mapping to an original local timestamp.
- _measurement(quality): Validates complete chronological exchanges and recovers their conservative preserved measured bound, rejecting contradictions rather than substituting the offline host's clock precision.
- _project_measurement(bound, local): Uses the shared explicit rate-envelope projection with conservative outward floating-point bounds.
- _checked_observation(row): Checks representable original timing/index fields without validating scientific payload suitability.

The numerical method is `bounded_clock_envelopes_v1`: intersect propagated measured
intervals within confirmed chronological segments using the original explicit rate
envelope, not an assumed constant learned drift. Rejected refinements are preserved
and excluded from support; missing/partial assessments remain visible. Results
outside a bracketed measured segment are unavailable, not extrapolated refinement.
Runtime uncertainty can still be reconstructed with explicit degraded status.
Output identities use existing Session/Experiment/node/source/manifest/storage IDs,
exact JSONL line or HDF5 dataset/index, mapping values and evidence IDs, plus input
archive digests. No per-frame uncertainty/mapping field is added to raw products.

**Structural P2 correction (developer implementation, not independent closure):**
The numerical audit failures reflected partial duplication of runtime validation;
the later structural failures reflected treating preserved plain JSON as a typed
domain record. Ingestor guarantees journal-backed identity/deduplication and
StorageManager verifies archive coverage/provenance/handoff shapes; neither
guarantees arbitrary nested timing-payload or scientific-metadata schemas.
Reconstruction now validates consumed assessment/snapshot objects through one
shared assessment boundary, and validates HDF5 metadata, dataset types and decoded
rows before accessing their fields. JSONL uses the same observation check. Malformed
scientific artifacts retain per-artifact diagnostics and do not discard valid
results from other artifacts. Unconfirmed input archives still produce existing
unavailable-input diagnostics; invalid requests/derived versions are refused.
Derived result publication/readback share their envelope check. Oversized numeric
values are rejected explicitly rather than escaping as conversion overflow.
No broad AttributeError/Exception catch, new validation framework, lifecycle or
evidence pipeline is introduced. The prior quantization/individual-feasibility and
adaptive-ordering safeguards remain authoritative.

Developer regression-first reproduction found ten uncaught errors across the two
new malformed-record methods before production correction. Final focused result:
52 methods PASS (31 reconstruction, 17 adaptive, four measurement-bound), including
72 structural cases covering HDF5 row/embedded metadata, estimator objects,
activation/application snapshots, configuration/exchanges/mapping details, JSONL,
HDF5 object kinds and derived-output envelopes. These results do not supersede
audit FAIL or constitute ICC validation; Q006/Q018 remain OPEN pending independent
validation and separate audit. Physical deployment/crash/concurrency limitations
listed below remain unchanged.

Developer verification: 44 distinct focused methods PASS (23 new reconstruction workflows,
17 existing adaptive methods and four measurement-bound methods), plus five of
eight selected regression methods PASS, including isolated real NATS future-anomaly
recovery/Experiment start-stop and archive/handoff preservation. Three historical
buffered-observation methods fail before timing measurement at the unchanged
Controller confirmed-claim prerequisite; all three fail identically when unchanged
HEAD synchronization code is loaded in memory. They are not counted as passes.
Initial developer runs exposed and corrected fixture errors and a temporary-link
publication-order issue. Cross-owner overlap may truthfully refuse a transient
second link; an explicit retry after publication confirms the unchanged version.

Validation uses synthetic clocks/devices, disk-backed owners and simulated SSH
collection; it is not physical accuracy, cross-machine, Linux, power-loss or
exhaustive concurrency validation. No automatic repair of damaged versions or
uncertain filesystem aliases is added. Process death between link promotion and
temporary-link removal can require existing explicit investigation/recovery; no
false confirmation is returned. Large-recording performance is not established.

## tests/test_timing_reconstruction.py

- TimingReconstructionTests: Exercises public disk-backed reconstruction, real owner-produced timing evidence, release/replacement isolation, collection, exact provenance, failures/cancellation/retries, conflicting inputs and unchanged originals/archives.
- TimingReconstructionTests.setUp(): Creates disposable scientific owners with explicit synthetic clock bounds and JSONL/HDF5 records spanning multiple mapping activations.
- TimingReconstructionTests.quality(local, session, *, rate=1.002, apply=True): Produces bounded exchanges through SynchronizationManager and optionally applies the returned quality through AcquisitionNode.
- TimingReconstructionTests.stream(storage_format, *, observations=None, data_product_id=None): Writes and finalizes selected synthetic observations/products using the public LocalStorageManager API.
- TimingReconstructionTests.archive(mutate=None, *, release=True, partial=False): Preserves complete or partial owner evidence through Ingestor/StorageManager and optionally releases original node/intake bindings, with explicit test-only mutation for failure injection.
- TimingReconstructionTests.reconstruct(version="v1", storage=None): Invokes the public offline workflow against accessible original node storage.
- TimingReconstructionTests.snapshot(): Captures original and historical product bytes independently of derived outputs.
- TimingReconstructionTests.observations(result): Flattens public reconstruction observations for behavioral assertions.
- TimingReconstructionTests.test_fractional_hdf5_indices_and_matching_metadata_are_not_confirmed(): Reproduces fractional dataset/metadata indices and verifies artifact isolation and immutable originals.
- TimingReconstructionTests.test_estimator_semantic_contradictions_cannot_confirm_reconstruction(): Rejects inconsistent estimator scale, configured rate bounds and disposition through archived owner evidence.
- TimingReconstructionTests.test_finalized_hdf5_counts_bounds_and_schema_must_agree(): Checks dataset indices, timing endpoints, count types and frame schema against preserved metadata.
- TimingReconstructionTests.test_missing_and_contradictory_finalized_metadata_is_unavailable(): Rejects missing/contradictory final counts and endpoints without invalidating independent artifacts.
- TimingReconstructionTests.test_hdf5_full_integer_boundaries_and_empty_stream_remain_readable(): Preserves valid signed-int64 boundary indices and finalized empty frame streams.
- TimingReconstructionTests.test_fixed_rate_estimator_and_assessment_only_mapping_are_valid_offline(): Preserves zero-width nonunit rate envelopes and assessment-only estimates distinct from active mappings.
- TimingReconstructionTests.test_jsonl_optional_indices_use_the_same_integer_contract(): Applies canonical optional frame-index semantics to JSONL while accepting valid boundary indices.
- TimingReconstructionTests.test_mapping_update_details_must_match_the_preserved_assessment(): Rejects contradictory measured mapping configuration, exchanges, estimator and uncertainty.
- TimingReconstructionTests.test_quality_validity_cannot_outlast_its_preserved_uncertainty_budget(): Refuses an applied quality snapshot whose claimed expiry exceeds its explicit uncertainty allowance.
- TimingReconstructionTests.test_derived_result_semantics_are_checked_on_publication_and_readback(): Rejects inconsistent derived summaries, uncertainty and evidence links even with a matching content digest.
- TimingReconstructionTests.test_derived_coverage_reconciles_manifests_positions_and_complete_scope(): Rejects omitted rows/artifacts and invalid positions at publication/readback while accepting explicitly partial coverage and artifact reordering.
- TimingReconstructionTests.test_mapping_history_rejects_broken_links_retirement_authority_and_forks(): Preserves contradictory lifecycle evidence through disk-backed intake/archive closure and verifies unavailable reconstruction rather than false completeness.
- TimingReconstructionTests.test_mapping_history_uses_links_not_delivery_order_or_unique_event_times(): Accepts legitimate predecessor-linked mapping transitions despite reordered delivery and equal owner timestamps.
- TimingReconstructionTests.test_equal_timestamp_remapping_reconstructs_both_formats_in_any_delivery_order(): Reconstructs measured remapping after tied creation/retirement through disk-backed preservation in different delivery orders without changing originals or active bindings.
- TimingReconstructionTests.test_equal_timestamp_replacement_chain_requires_complete_ordering(): Accepts a uniquely complete tied replacement chain whose initially eligible retirement would dead-end.
- TimingReconstructionTests.test_equal_timestamp_multiple_complete_histories_and_impossible_chains_are_refused(): Refuses genuinely ambiguous tied epochs and impossible predecessor chains without changing original or archived bytes.
- TimingReconstructionTests.test_trusted_measurement_boundaries_remain_reconstructable_after_rejection(): Confirms runtime rejection/recovery and touching-window admission produce chronological archived offline support.

## src/lab_sync_acquisition/synchronization.py

- clock_exchange_interval(values, local_resolution_s, session_resolution_s, rate_min, rate_max): Validates finite timestamps/resolutions/rate bounds, endpoint order and quantization-inclusive individual feasibility before either runtime or offline projection.
- validate_clock_estimate(estimator, configuration): Checks finite positive polygon rate bounds, scale/envelope containment with floating-point roundoff allowance, and refinement/disposition consistency for production and offline consumers.
- validate_mapping_snapshot(value, session_id, node_id): Checks preserved affine mapping scope, finite values and positive scale for reconstruction evidence and derived readback, replacing the offline-only `_mapping` helper without changing runtime ownership.

Q006/Q018 producer/consumer reconciliation correction is implemented for developer
verification, not independently validated or audited. It also checks HDF5 embedded
identity/schema, finalized endpoints/counts, measured mapping/assessment agreement
and decoded derived-result consistency. Existing exchange feasibility/quantization
and trusted/pending ordering safeguards remain in place. Reconstruction diagnostics
isolate damaged artifacts; collection light-verification is not promoted into full
timing validation. Q006/Q018 remain OPEN; prior audit histories are unchanged.

Offline quantization P2 correction: runtime assessments now retain the measured
`session_clock_resolution_s`; offline validation reuses the exact exchange-bound
calculation with recorded local and Session resolutions, never the offline host's
clock. Legacy assessments use zero only as a lower bound for the unavailable
Session resolution; if that cannot establish a consistent interval, verification
is explicitly unavailable rather than inventing precision. The preserved applied
uncertainty remains the output bound. Independent correction validation/audit are
pending; Q006/Q018 remain OPEN.

Correction developer verification: 45 methods PASS (24 offline reconstruction,
17 adaptive-estimation and four measurement-bound regressions); the expanded exact
audited-value regression also passed separately. This is not independent ICC
validation or audit and does not supersede the recorded audit FAIL.

Subsequent audit of `d2cc4efa39be21f41f6834c4b1bae956f713f2b1` found a second
P2: an individually impossible exchange could appear feasible after projection.
The shared exchange helper now owns the complete individual validation boundary;
superseded caller checks were removed while batch chronology, preserved-bound
consistency, trusted watermarks and pending-candidate checks remain distinct.
Nonfinite computed intervals are rejected before projection as well. Correction
developer verification: 47 methods PASS (26 reconstruction, 17 adaptive and four
measurement-bound methods), including authentic owner evidence with the first
send timestamp damaged by 0.1 seconds and related malformed-boundary cases.
Independent ICC validation and separate re-audit of this correction remain pending;
neither prior failed audit is superseded by developer tests. Q006/Q018 remain OPEN.

Bounded adaptive-drift software is CLOSED at audited commit `321009d64043cf9e14d7400341197f22c970fb57`; see the [validation and limits](validated_workflows.md#q006-q018---adaptive-synchronization-software). Broader Q006/Q018 remain OPEN.

- project_clock_interval(local_time_s, anchor_s, lower_s, upper_s, rate_min, rate_max): Projects an explicit measured interval forward or backward using the existing rate-envelope arithmetic shared by runtime assessment and offline reconstruction.
- SynchronizationManager.maintenance_evidence(): Returns retained timing/mapping and framework evidence with stable producer identities for service retirement.

- SynchronizationMapping: Stores the accepted immutable local-to-Session mapping fields with a plain-data round trip.
- AcquisitionNodeLocalTimeReport: Stores one immutable AcquisitionNode local-time report as plain data without representing SynchronizationObservation evidence.
- MappingUpdateEvidence: Stores immutable created, replaced, or retired mapping evidence with optional previous/new mappings and a plain-data round trip.
- MappingUpdateEvidence.to_runtime_evidence_message: Wraps mapping update plain data in the existing RuntimeEvidenceMessage boundary using evidence type `mapping_update_evidence`.
- SynchronizationManager: Owns Session Time, adaptive bounded affine clock estimation, independently assessed applied-mapping quality, mapping lifecycle and stable timing-evidence publication identities.
- SynchronizationConfiguration(exchanges, initial_scale, clock_rate_error_bound, max_uncertainty_s, max_mapping_age_s, assessment_interval_s, result_window_s, quality_interpretation): Requires explicit finite measurement/rate/age/cadence bounds and a supported degraded-condition policy label, with to_dict/from_dict round trips.
- SynchronizationManager.configure_distributed_session(session_id, configuration): Validates and binds explicit immutable Session synchronization configuration under the mapping lock.
- SynchronizationManager.distributed_configuration: Exposes the immutable configured distributed measurement contract.
- SynchronizationManager.start_distributed_session(session_id): Starts the prepared single Session clock once, refusing stopped-clock restoration and preserving its epoch on retries.
- SynchronizationManager.assess_cross_clock_exchanges(session_id, node_id, exchanges, *, replace_mapping, source_id): Accumulates bounded affine constraints with refinement-only trusted admission and complete Session/node-local pending-candidate boundaries, assessing applied quality separately while preserving prospective replacement and rejected evidence.
- SynchronizationManager._mapping_renewal_due(node_id): Requests guarded renewal for absent mappings, unacceptable latest quality or mapping age reaching its limit by the next configured assessment, without additional state.
- SynchronizationManager._deadline_crossing_bound(node_id, session_deadline_s): Uses the accepted map, measured uncertainty and configured rate envelope with outward rounding to bound crossing of the exact captured local deadline, independently of acquisition completion.

- SynchronizationManager._constrain_clock_estimate(fit, point): Intersects the existing node estimate's joint offset/rate polygon with one bounded observation at a common local anchor.
- SynchronizationManager._retain_timing_quality(source_id, quality): Assigns a stable evidence identity and sequence once, retaining detached quality snapshots through the existing timing-evidence path.
- SynchronizationManager.session_timing_evidence(session_id, source_id): Returns complete detached mapping-update and quality history with stable identities without archival claims.
- SynchronizationManager._timing_publication_batch(session_id, source_id, *, mapping_start, quality_start, published_ids): Captures finite append-only history boundaries under the mapping lock and detaches only selected unconfirmed evidence with its next cursor position.
- SynchronizationManager.mark_synchronization_unavailable(session_id, node_id, source_id, reason, *, exchanges=None): Retains failed or partial measurement evidence and unavailable quality without fabricating a mapping or absent exchange timestamps.
- SynchronizationManager.prepare_session(session_id): Confirms Session-specific preparation independently of pre-Session service readiness, rejecting a different active preparation binding.
- SynchronizationManager.abort_session_initialization(session_id): Clears only matching preparation state without altering mapping or established timing evidence.
- SynchronizationManager.complete_session_evidence_publication(session_id, *, source_id, publisher): Stops prepared Session Time, retires only that Session's mappings, retains stable message identities and publishes its timing evidence before confirmation, guarding further timing changes without service retirement or archival claims.
- SynchronizationManager.release_session(session_id, *, ingestor=None, accepted_evidence=None): Releases stopped preparation only after exact local or NATS-adapter-verified durable acceptance of retained timing evidence, without terminating the service.
- SynchronizationManager.create_and_activate_mapping: Creates and atomically activates one initial immutable mapping for an AcquisitionNode.
- SynchronizationManager.replace_active_mapping: Atomically replaces one active mapping and records replacement evidence.
- SynchronizationManager.retire_active_mapping: Retires one active mapping and records retirement evidence.
- SynchronizationManager.get_active_mapping: Returns the currently active mapping for one Session and AcquisitionNode.
- SynchronizationManager.reconcile_timing(session_id, *, active_session, ingestor): Asynchronously reads journal-backed historical mapping updates and reports current-reference confirmation, continuity gaps, scope, and uncertainty without restoring a clock or activating old mappings.
- SynchronizationManager.timing_reconciliation_evidence: Returns detached retained persistent timing findings for existing evidence preservation.
- SynchronizationManager._lost_time_scopes: Derives diagnosed ongoing lost-time restrictions from retained findings, preventing zero-based restart/current-time fabrication without a recovery registry.

Package A deployment corrections add bounded marker-acceptance coordination and
periodic owner-directed renewal; independent validation and audit remain pending.
Normal Controller closeout passes `acceptance_window_s = result_window_s / 2`,
reserving response time for subsequent proof/handling without an end-to-end timing
guarantee. Omitted acceptance windows retain immediate legacy verification; Kill
does not accept the new field. No defaults or Experiment admission policy change.

## tests/test_closeout_coordination.py

- CloseoutCoordinationTests: Uses independent real-NATS command/evidence consumers and disposable records to close and release a Session after rejected Experiment preparation and delayed completion-marker intake.

## src/lab_sync_acquisition/session.py

- SessionState: Enumerates the accepted Phase 1 session lifecycle states.
- SessionConfig: Holds the immutable accepted run configuration, including expected runtime participants, error evidence location, and current historical `local_storage_roots` overrides; Decision 298 does not authorize Controller-selected remote roots.
- ReadinessCheck: Records the result of a readiness condition checked during lifecycle transitions and exposes it as plain data for Session Record evidence.
- LifecycleTransition: Records an allowed lifecycle state transition in sequence order and exposes it as plain data for Session Record evidence.
- ExpectedParticipant: Records participant identity, type, expected contribution, and required status as an inert plain-data declaration.
- ScientificOutputSelection: References `source_device_id`, `source_node_id`, and `data_product_id` with plain-data round trips, without duplicating schema or storage requirements.
- ExperimentDescriptor: Records persistent Experiment identity, details, ordered Expected Participants, and unique ordered scientific output selections through plain-data round trips, without resolving selections against live devices.
- Session.ensure_experiment_descriptor: Creates one descriptor with keyword-only `scientific_outputs=()` or returns the existing descriptor, rejecting conflicting nonempty selections rather than silently discarding them.
- ExperimentLifecycleEvidence: Records canonical `experiment_start`, `experiment_stop`, or `experiment_fail` evidence in the Session timeline as plain data.
- SessionLifecycleError: Signals invalid lifecycle operations or failed readiness requirements.
- Session: Owns lifecycle, readiness, Experiment descriptors, canonical Experiment lifecycle evidence, cleanup status, and final status in memory.
- Session.initialize: Accepts confirmed readiness from distributed preparation or historical `acquisition_nodes=()` authorization, delegates physical local storage creation to nodes, and owns the initialization-completion transition without remote Session replicas.
- Session.record_service_readiness: Preserves preparation/service results in the existing Session-owned readiness evidence without introducing another readiness mechanism.
- Session.check_experiment_can_start: Checks canonical lifecycle evidence and rejects terminal Experiment identity reuse, including metadata-only executions.
- Session.record_experiment_lifecycle: Records canonical Experiment lifecycle evidence and applies the terminal-identity check to every `experiment_start`, including direct callers.

## src/lab_sync_acquisition/local_storage.py

- validate_frame_index(index): Returns an integer signed-int64 scientific frame index without accepting booleans or lossy numeric coercion, shared by the HDF5 writer and offline readers.
- validate_observation_coverage(details, rows, positions, *, complete): Reconciles format-specific positions, final counts and timing/index endpoints for scientific readback and derived persistence, allowing explicitly diagnosed partial coverage and replacing the offline-only `_check_completion` helper.

**Q034 Slice 1: CLOSED within validated read-only owner scope.** Historical
inventory through LocalStorageManager and AcquisitionNode has completed
implementation, independent IPython validation and independent Codex re-audit;
both source-conflict P2 findings are resolved. See the
[accepted validation record](validated_workflows.md#q034-slice-1---historical-scientific-artifact-inventory)
for evidence and environmental limits. This owner slice adds no collection,
deletion, authorization or GUI integration. Its then-planned remaining Storage
backend is now CLOSED separately in Slice 2 above; broader Q034 remains OPEN for
Storage GUI integration and remaining deployment validation.

- ArtifactManifest: Immutable plain-data authoritative local discovery record for one LocalStorageManager-owned scientific artifact.
- LocalStorageEvidence: Immutable plain-data evidence for local stream, manifest, write, finalization, and cleanup operations.
- LocalStorageCompletionSummary: Immutable plain-data summary of local finalization without implying global Session Record completion.
- LocalStorageManager: Owns explicitly selected JSONL or fixed-shape HDF5 incremental local stream persistence with bounded buffering, append-time flush intervals, manifests, evidence, readiness, cleanup, and finalization for one Session and co-located AcquisitionNode.
- LocalStorageManager.require_filesystem(declaration): Binds a copied optional node requirement for future concrete file operations without allowing its replacement or removal; the constructor is unchanged.
- LocalStorageManager.check_ready: Verifies that the configured local persistence root is writable using the shared ServiceReadiness contract.
- LocalStorageManager.read_historical_artifacts(root_path, acquisition_node_id, *, session_id=None, required_filesystem=None): Prunes unverified filesystem subtrees before descent and verifies concrete records/sources while retaining existing identity reconciliation before Session filtering.
- _historical_path(path, root, required_filesystem=None): Checks configured-root containment, aliases and optional backing identity before historical path access.
- _read_inventory_record: Reads an inventory JSON object while rejecting duplicate fields and nonfinite values.
- _register_historical_source(entry, manifest_path, root, node_id, sources, required_filesystem=None): Verifies concrete source backing before registering safe source claims independently of auxiliary fields.
- _read_historical_artifact(entry, root, node_id, claims, sources, required_filesystem=None): Guards concrete manifest/sidecar/managed/source paths while preserving existing scientific identity reconciliation.
- LocalStorageManager.create_stream: Creates one framework scientific file and manifest using keyword-only `storage_format="jsonl"` or `"hdf5"` (explicit HDF5 shape/dtype), with `external_artifact_path=None`; the obsolete combined external-file argument is removed and external files/timing files require separate manifests.
- LocalStorageManager.append_rows: Validates scientific timing/context and appends JSONL plain-data rows or HDF5 rows containing a NumPy `frame`, integer `frame_index`, and plain per-frame metadata by storage ID.
- LocalStorageManager.flush: Flushes current writes without finalizing, counting complete JSONL file writes separately from rows whose durability is confirmed by successful file flush and `fsync`.
- LocalStorageManager.finalize_stream: Flushes and closes one stream and records manifest/evidence with JSONL accepted/buffered/written/durable counts or HDF5 accepted/persisted frame counts, rejecting successful finalization when a partial write leaves an uncertain tail.
- LocalStorageManager.finalize_all: Finalizes all created streams and returns a local-only completion summary.
- LocalStorageManager.cleanup: Flushes and closes open local stream resources without deletion and records cleanup completion or failure evidence.
- LocalStorageManager._jsonl_completion_details: Reports JSONL row accounting and write status for failure evidence, manifests, and summaries, leaving `row_count` unknown when a write or file flush leaves an uncertain tail.
- LocalStorageManager._write_manifest: Verifies the concrete manifest destination before path-based manifest publication, independently of the open scientific handle.
- LocalStorageManager._record_evidence: Retains evidence in memory and verifies the concrete local evidence-file destination before opening it, including failure reporting.

Decision 459 concrete-destination correction: stream directories and JSONL/HDF5,
metadata, manifest and local evidence paths use the existing shared verifier before
creation/opening. Appends/flushes use verified open handles without per-observation
inspection. The separate configured failure directory retains node readiness/start
checks; historical traversal and deletion propagate the same optional requirement.
Storage ownership and lifecycle contracts remain unchanged; closure is bounded
to the software evidence referenced below, not deployment certification.

## src/lab_sync_acquisition/acquisition_filesystem.py

- `validate_required_filesystem(declaration)`: Validates optional required/UUID/absolute mount-point hardware fields without filesystem probes.
- `validate_required_filesystem_paths(declaration, *protected_paths, base_directory=None)`: Resolves configuration paths without creating them and rejects protected roots outside or strictly containing the required mount, returning the resolved mount and destinations when enabled.
- `required_filesystem_fstab(contents, declaration)`: Preserves a matching UUID mount entry or proposes an additive ordinary-user entry, rejecting conflicting/duplicate targets.
- `verify_required_filesystem(declaration, *protected_paths)`: Confirms the declared Linux mount UUID, resolved path containment and each destination's backing UUID through its nearest existing ancestor without creating directories.
- `startup_required_filesystem(declaration, *protected_paths)`: Attempts an absent fstab-authorized mount once at node construction and verifies actual identity before storage use.
- `_fstab_fields(line)` / `_fstab_entry(contents, declaration)`: Decode standard fstab escapes and identify a single compatible stable-UUID target entry.
- `_mounted_uuid(declaration, *, backing_path=None)`: Uses findmnt for exact mount-point identity or a protected ancestor's backing filesystem, rejecting invalid/unconfirmed inspection.

Decision 459 software scope is CLOSED at
`6dba3af1e79857cbd2cb0bbdad1276742702e183` after independent validation and re-audit
PASS; see the [canonical evidence and limitations](validated_workflows.md#decision-459-software-scope).
OS responses were simulated; actual Linux/Jetson and distributed deployment remain
unverified, as do the three blocked Controller-level deletion regressions.

## scripts/install_framework.py

- `_node_mount_plan(hardware_source)`: Validates source-relative storage relationships before reviewing a declared Linux node filesystem and obtaining administrator approval for an additive fstab proposal.
- `_apply_node_mount_plan(plan)`: Revalidates path relationships and current OS configuration before mount-point preparation and protected publication, never creating a mount point that is itself an absent protected storage root.
- `_prepare_node_directories(hardware, settings)`: Verifies declared mount identity before directory creation and, when already elevated, requires approval for ordinary-account access to only the configured roots.

**Deferred planned boundary (Decision 453; no implementation yet):** Technical
investigation, implementation design review and preliminary Windows packaging
assessment are complete. GI-A/C, GI-B, GI-D, GI-E and GI-F functionality, further
packaging checks and initialization-default selection are deferred while framework
and operational GUI contracts stabilize and receive operational validation. The
CLI remains the deployment mechanism. Preserve the
[retained design/evidence](installation_and_deployment.md#retained-graphical-installer-design-and-preliminary-feasibility);
resume through ICC without reopening the accepted architecture. Extract only reusable
installation operations from CLI prompting for a shared CLI/Tkinter frontend,
retaining authoritative configuration validators and durable publication. Add a
non-secret shared connection-file adapter, explicit software-only/configuration-
completion orchestration and bounded local NATS provisioning in their own
installation responsibilities, not framework/GUI runtime owners. Managed runtime
and platform packages require early feasibility verification. Reuse Decision 451
defaults/initialization and Decision 452 catalog preservation unchanged. The
functions below describe existing code, not these planned additions.

- Decision 447: Scientific-storage selection (447-A) and optional separate GUI setup (447-B) are implemented with developer verification; independent validation/audit remain pending.
- `_gui_plan(checkout, directory, existing, configured, installed, preflight_python)`: Discovers optional GUI package/configuration, confirms credential-isolated settings and exact local Controller field changes, and reports remote/declined setup as pending.
- `_validate_gui(python, checkout, settings, *, source, allow_unavailable=False)`: Uses production GUI app construction and routing validation in a private-input child without starting the GUI or contacting Controller, with mandatory installed-package validation before publication.
- `_publish_controller_gui_update(path, expected, contents)`: Stages only an approved local Controller update, rechecks complete contents/identity, and delegates replacement without weakening exclusive creation of ordinary configuration files.
- `_device_parameter_plan(python, checkout, directory, existing, configured)`: Uses isolated adapter-owned validation for optional initialization/Advanced hardware proposals, preserving unchanged bytes and staging changes until existing installation confirmations.
- `_render_command(arguments)`: Quotes nonsecret service and GUI launch arguments for PowerShell on Windows or the native POSIX shell.
- `_local_storage_destinations()`: Uses native Windows drive metadata or Ubuntu local mount metadata to list visible candidate volumes without mounting, creating directories or probing writes.
- `_inspect_storage_destination(path)`: Reads accessibility, backing identity and available filesystem bytes while keeping missing-target capacity and operational suitability unverified.
- `_scientific_storage(directory, existing, *, select)`: Presents protected existing paths and explicitly selects a new pair's primary data location, with a labelled configuration-filesystem fallback and no automatic largest-disk choice.
- `_require_storage_destination(facts)`: Revalidates the selected destination and backing identity after operator selection and across installation boundaries without persistent state or runtime admission changes.
- Decision 446: Bounded guided-installer software scope is CLOSED after Ubuntu existing-laboratory validation and Windows re-audit PASS of HEAD plus the four-file correction overlay; corrected-scenario live Ubuntu validation is deferred, not passed. See the [closure evidence and limitations](validated_workflows.md#decision-446---guided-installer-software-scope); Q022 remains OPEN, with no network scanning or broker provisioning.
- `_endpoint(server, *, include_route=False)`: Removes URL userinfo, canonicalizes hostname/default-port/root-path representations for endpoint discovery, and hides routing details in operator-visible labels without modifying retained connection settings.
- `_read_shared_configuration(path, *, contents=None)`: Validates and selects shared declarations from an explicitly selected file or retained local snapshot, excluding credentials and foreign computer paths.
- `_choose_discovered(label, candidates)`: Confirms a single local candidate or requires explicit selection among several without silently adopting discoveries.
- `_hidden_input(label)`: Reads connection URLs and explicit credentials without echo or normalization, refusing insecure terminal fallback.
- Decision 445: `_configuration_plan()` optionally collects per-role credentials without rewriting existing files; `CONNECT` loads the shared standard-library validator and consumes credentials only through stdin.

- main(argv=None): Requires local nats-py, collects and validates configuration, reports minimal broker verification failures as pending without blocking confirmed installation, and prints existing launch commands without claiming operational readiness or replacing existing configuration/data.
- _run(arguments, timeout=60, input=None): Runs a bounded accountable setup child without shell interpretation, optionally passing private connection inputs through stdin rather than command arguments.
- _ask(label, default=None, allow_empty=False): Collects a required or explicitly optional installation value with an operator-visible proposed value.
- _confirm(label): Requires an explicit affirmative response before maintenance-sensitive installation changes.
- _comma(value): Splits explicitly supplied deployment lists for existing configuration fields.
- _inspect_environment(python, environment): Confirms the selected interpreter is an isolated Python 3.12 environment and reports core/GUI package versions before reuse.
- _configuration_plan(roles, directory, existing, preflight_python): Reuses applicable declarations/timing, confirms storage/endpoints/hardware/SSH/authority candidates, returns generated configuration plus deferred items and an ephemeral storage snapshot, and preserves existing paths, authentication isolation and offline handling.
- _validate(python, checkout, path, role, allow_unavailable=False): Uses the selected checkout's authoritative loader in an isolated child, allowing only missing import dependencies to defer pre-install validation and blocking unresolved validation after installation.
- _publish(path, contents): Exclusively creates a validated new configuration and removes its own incomplete write after a handled failure or interruption without replacing existing files.

## tests/test_install_framework.py

- FrameworkInstallerTests: Exercises local-prerequisite gating, pending versus verified broker outcomes, installation without connectivity, interpreter selection, defaults, SDK-mocked cleanup, cancellation, preservation and real child-process import/loader validation with simulated package, Git and broker operations.
- FrameworkInstallerTests.shared_source: Builds a disposable shared deployment source for public installer import, conflict and confidentiality workflows.
- FrameworkInstallerTests.gui_package: Supplies optional GUI package metadata and explicit choices for public installer/package/configuration workflows without starting an app.
- InstallerAccountDiscoveryTests: Exercises the production connectivity child against isolated authenticated brokers with successful/denied account readback and confirms that no JetStream resources are created.

## scripts/manual_opencv_camera_smoke.py

- main(argv=None): Checks camera readiness without scientific reads, explicitly selects scientific acquisition with optional post-validation visualization, or inspects existing HDF5 recordings read-only.
- view_hdf5_frames(path): Reads up to six evenly spaced camera frames read-only, labels recorded indices, converts BGR/BGRA for Matplotlib display, and returns a saved PNG path when graphical display is unavailable.
- _inspect_frames: Reports visualization errors as nonzero CLI exits without changing the recording or acquisition behavior.
- verify_scientific_artifact(manifest, experiment_start_session_time_s, frame_shape, frame_dtype): Reopens a finalized camera HDF5 artifact read-only and verifies manifest counts, declared shape/dtype, ordered indices, aligned runtime timing, and per-frame metadata.
- _camera_source: Converts a CLI camera index to an integer while preserving backend source strings.
- _run_scientific: Orchestrates the existing Controller/AcquisitionNode scientific acquisition and local persistence path using explicit camera-product declarations and selections.
- _require_success: Reports an unsuccessful Controller command without replacing its original error text.
- _cleanup: Attempts camera/runtime and local storage resource cleanup independently and reports cleanup errors without hiding acquisition errors.

## scripts/demo_nats_runtime.py

- DemoOperationalAdapter: Provides a ready demo adapter whose empty scientific selection performs no reads.
- main: Manually validates Controller command, AcquisitionNode execution/result/evidence, Ingestor evidence intake, and Core NATS telemetry against a real JetStream-enabled NATS server.

## Phase 14 / Slice 22 Integration - Completed

Decisions 240-244 are implemented through these existing components:

M010 is complete following manual IPython validation and independent audit PASS;
W031 records results and limitations. Slice 22 implements no artifact-byte retrieval;
the separate Slice 23 implementation below still awaits real Jetson/SSH-SFTP
deployment validation (M011), distinct from W032's software validation.

- LocalStorageManager retains artifact and manifest ownership; existing manifests and finalization results supply complete discovery information.
- AcquisitionNode.artifact_manifest_evidence: Returns produced persistent RuntimeEvidenceMessage snapshots containing complete initial and finalized manifests, also submitted to the attached local Ingestor at the scientific lifecycle boundaries.
- AcquisitionNode.health_runtime_evidence: Returns health messages retained at production with original Session/node-scoped identities, preventing interrupted publication or later reuse from relabeling them.
- AcquisitionNode._record_artifact_manifest(manifest, *, resubmit_unconfirmed=False): Packages each manifest lifecycle state once and permits explicitly authorized recovery to resubmit its identical retained message only while durable Ingestor acceptance is unconfirmed, without changing normal finalization or local ownership.
- NatsAcquisitionNodeCommunication.publish_new_artifact_manifest_evidence(): Serializes overlapping publication passes through an asynchronous lock and advances the manifest cursor only after each entry's durable acknowledgment, retaining failed/cancelled entries for later publication before command results.
- NatsAcquisitionNodeCommunication.publish_new_runtime_evidence(): Serializes retained lifecycle/health/failure publication without changing original identities and advances progress only after durable acknowledgment.
- NatsAcquisitionNodeCommunication.publish_evidence(message): Retains unconfirmed node-owned messages for explicit later publication and requires durable acknowledgment before removing the obligation.
- InMemoryIngestor.compile_artifact_collection_handoff(session_id): Groups retained Session-scoped artifact_manifest messages by manifest identity, selects complete finalized or initial manifests, and returns session_id plus artifacts entries containing artifact_manifest and missing_finalization_evidence.
- Historical Controller completion is removed under Decision 419; existing Ingestor compilation and StorageManager archival/handoff APIs remain independently available without completing a Session.
- StorageManager owns Artifact Plane retrieval and global storage; byte retrieval was outside Slice 22 and is now implemented separately in Slice 23, with real Jetson/SSH-SFTP deployment validation still pending under M011.

The historical implemented persistent-evidence compilation and Evidence Archive
writing paths remain unchanged. Accepted Decisions 357-359 require subsequent
two-stage persistence and durable handoff integration; those changes are not
implemented. Slice 27 adds known-Session restart reconstruction without modifying
this compiler; diagnostics compilation and application-wide restart remain deferred.

## Phase 14 / Slice 23 Integration - Bounded Retrieval Complete

M011's pending physical success-path prerequisite was met by the reported December 8
Jetson-to-Ubuntu transfer with exact SHA-256 agreement. Existing W032/W058/Q034
software validation and audits retain their scopes; see
[bounded closure](validated_workflows.md#m011-bounded-physical-retrieval-closure).

- Controller.collect_session_artifacts(): Explicitly initiates collection after the Session ends, compiles the existing handoff, and returns aggregate results in ControllerCommandResult.details without changing Session lifecycle or persistent Session products.
- Controller.collect_session_artifacts_with_evidence(): Requires a stopping Session and stopped acquisition runtime, guards active collection/publication against overlapping collection or finalization, and releases the guard on success, failure, or cancellation without translating evidence or changing lifecycle.
- Controller.collect_saved_session_artifacts(session_id, *, evidence_id): Coordinates explicit eligible/available known-Session collection with under-lock StorageManager enforcement and returns results plus archival confirmation without restoring bindings or changing Session lifecycle.
- Controller.collect_selected_session_artifacts(selections): Independently assesses a Session-ID-to-stable-evidence-ID mapping, blocks unavailable candidates, reuses per-Session collection, and reports individual outcomes plus complete_success, partial_success, or failure without automatic retries.

Install the optional SSH dependency with `pip install -e ".[artifact-retrieval]"`.
PersistentStorageManager maps logical node IDs to SshRetrievalEndpoint objects;
Paramiko uses trusted known-hosts and explicit keys or existing agent/local keys.
No endpoint configuration is added to portable evidence. External manifests are
consumed as supplied; no new external acquisition/registration workflow is introduced.
Promotion requires hard-link support in the global destination filesystem; lack of
support is a retrieval failure, not an overwrite fallback. This closure does not
establish complete Q034/Storage GUI, interruption or crash-recovery validation.

## Phase 14 / Slice 24 Responsibility - Completed

Decisions 261-270 assign StorageManager bounded, non-destructive light verification
after a global copy is successfully transferred, closed, and published. Retrieval
and verification outcomes remain separate, with per-artifact information and
aggregate reporting. The first contract applies to the existing LocalStorageManager
HDF5 layout, not a device type or all HDF5. The contract applies when existing
manifest details declare `storage_format="hdf5"` and `external_artifact_path` is
absent; other copies are copied_unverified. Checks use shapes and small attributes,
including finalized manifest persisted counts only when available. Controller
does not interpret verification checks or choose new Session lifecycle policy.
M012 is complete. W032 records automated results, six independent manual IPython
scenarios, the initial audit failure, and corrected targeted re-audit PASS.
Classification follows underlying operational file-access failure provenance,
not an HDF5 diagnostic-text whitelist. No public API changed during closure.

## Phase 14 / Slice 25 Responsibility - Complete (M013, W033)

Decisions 271-275 assign StorageManager one compiled persistent
`global_artifact_collection_evidence` record per completed global collection pass.
It contains operational wall-clock bounds and actual attempted-artifact outcomes
from the authoritative manifest/handoff; collection and verification remain
separate, and no aggregate evidence status or duplicate manifest is introduced.

Existing reusable surfaces are RuntimeEvidenceMessage,
NatsCommunicationBoundary.publish_evidence(),
InMemoryIngestor.receive_runtime_evidence()/compile_persistent_runtime_evidence(),
and PersistentStorageManager.write_evidence_archive(). StorageManager receives
the existing async publication callable, for example boundary.publish_evidence,
without owning the boundary, interpreting transport, or adding an evidence queue.

Controller coordinates Session processing finalization after acquisition end
and required post-session processing; ending one Experiment does not trigger
Session-wide collection. The historical direct-owner completion sequence is
retired under Decision 419. Supported completion uses launched normal_stop_session()
with authoritative NATS owner proof; release_session() requires that launched
binding and confirmed cleanup/preservation. Existing Ingestor compilation and
archive writing remain available to their owners without Controller completion.
Unavailable copied-size metadata is null and does not change retrieval/verification
outcomes or prevent later artifact attempts. Durable publication alone
does not guarantee Ingestor consumption before finalization; that Session-wide
closeout guarantee remains OPEN in Q019. Decision 361's new transport ACK
confirmation/receipt readback does not implement Controller closeout orchestration.
M013 is complete. W033 records manual software validation, the initial audit FAIL,
P1/P2 corrections, and final independent re-audit PASS. M011 remains open and
M012 remains complete; Q019 is not resolved by software closure.

Decision 303 resolves the former Q017 without changing these APIs or result
vocabularies: later global collection, verification, transfer, or export failure
cannot retroactively change a completed Session's lifecycle. Required
pre-completion failure handling remains unchanged. Q019's Session-wide consumption/
staged archive coordination is accepted in Decisions 356-365; the receiving
foundation and Decision 366 producer/marker prerequisite do not provide full
staged closeout. W042 records independent validation and targeted re-audit PASS
for the latter prerequisite after correction. Explicit Stage A archival is complete
with developer tests, independent manual validation, and independent audit PASS
(W043); bounded Stage B collection/evidence persistence is complete with independent
manual validation and final targeted independent re-audit PASS after correction
(W045); W046 explicit permanent closure is complete with independent manual
validation and targeted independent re-audit PASS after correction. Bounded W047
Normal Stop orchestration is complete with independent manual validation and
targeted independent re-audit PASS after both P2 corrections. Initial developer
tests 19/19 and manual checks 6/6 passed; initial audit FAIL exposed pre-marker
cancellation enabling legacy completion and late acquisition intake omitted from
the final record. Correction tests 12/12 and independent checks 3/3 passed, followed
by re-audit PASS with no remaining confirmed P0-P3 findings. It uses the launched
command/result boundary and a
matching W041 Ingestor receiver; incomplete preservation retains the stopping
binding, while node cleanup failures use the existing failed-Session path.
Cancellation propagates, releases operation admission, and retains obligations.
Explicit retry resumes closeout without repeating confirmed node shutdown or
automatically repairing unsafe products. Successful repeated completion rechecks
current coverage without rewriting products. The existing independent release
workflow still refreshes the pre-completion final record with the terminal outcome;
Stage B collection remains a later explicit request and permanent closure is never
automatic. Kill integration and overall closeout validation remain deferred.

## tests/test_normal_stop.py

- NormalStopTests: Exercises independent NATS Normal Stop ordering, multiple/optional nodes, verified receipt, persistence/handoff failures, current-archive corruption, cancellation/retry and rejection of legacy finalization through actual paired storage owners.
- NormalStopTests.connect_receipt(): Connects the existing broker-double durable receipt callback and controlled marker-time delivery without substituting framework owners or receipt verification.

## tests/test_acquisition_stage_archival.py

- AcquisitionStageArchivalTests: Exercises W041/W042-to-Stage-A persistence, full persistent evidence/all-audit coverage, receipt uncertainty, journal loss, write failures, cancellation, scope isolation, and safe explicit repetition through public APIs and existing broker doubles.

## tests/test_durable_artifact_handoff.py

- DurableArtifactHandoffTests: Exercises durable manifest handoff readback, missing finalization, malformed data, interruption, concurrent publication, safe retry, and known-Session restart lookup through real persistence.
- CloseoutArtifactHandoffTests: Exercises the explicit post-Stage-A Controller step, protected journal/archival prerequisites, failure retention, unchanged Stage A products, and applicable release protection with later binding-independent readback.

## tests/test_stage_b_collection.py

- StageBCollectionTests: Exercises known-Session Stage B using real persistence and SSH-only doubles, including W043/W044 integration, restart/other-Session baselines, independent failure/unknown outcomes, direct evidence provenance, concurrent idempotency, corruption, interruption, authorized evidence-only recovery, and unchanged historical products.
- StageBCollectionTests.test_cross_session_historical_intake_cannot_confirm_baseline(): Checks historical saved-record validation without legacy writers, retaining conflicting bytes and blocking collection.
- StageBCollectionTests.test_incomplete_historical_intake_cannot_confirm_preservation(): Checks missing historical audit fields block confirmation and collection without modifying saved data.

## tests/test_ingestor_checkpoints.py

- IngestorCheckpointTests: Exercises qualified framework archival, compact recovery, suffix replay, malformed snapshots, interrupted publication/replacement, exact conflicts and 100/1000-record startup measurements.
- FrameworkOwnerPreservationTests: Confirms previously compacted persistent producer boundaries from exact permanent owner records without republishing evidence or weakening conflict detection.
- SessionCheckpointTests: Exercises normal/partial Session preservation, checkpointed finality and safe journal/checkpoint retirement without permanent intake auditing.

## tests/test_delivery_responsibilities.py

- DeliveryResponsibilityTests: Exercises native retention, shared recipient reception, durable reconnection, ephemeral GUI interest, transient reads and real-owner registration/release consumer retirement on isolated brokers.
- DeliveryResponsibilityTests.test_existing_stream_limits_preserve_outstanding_delivery(): Checks existing stream compatibility and unchanged configuration across expiry, global/per-subject eviction, unlimited retention and lossless backpressure settings on all three streams.
- DeliveryResponsibilityTests.test_bounded_result_capacity_refuses_publication_without_losing_old_result(): Exhausts message, byte and per-subject discard-new capacity with an offline durable recipient, checks truthful publication failure and recovers the unchanged first result.
- DeliveryResponsibilityTests.test_per_message_expiry_is_not_compatible(): Checks that native per-message TTL enablement is rejected without altering existing streams when the SDK and broker support the feature.
- DeliveryResponsibilityTests.test_registered_dependency_release_retires_consumers_not_disconnect(): Registers an independent synchronization owner, completes dependent release and paired retirement, and verifies native consumers are retired only at resolved lifecycle boundaries.
- DeliveryResponsibilityTests.test_coordinated_controller_release_uses_current_owner_proof(): Exercises real-claim coordinated Controller release with a preserved administrator decision, native owner confirmation and resolved-consumer retirement.

## tests/test_evidence_receipt_progress.py

- EvidenceReceiptProgressTests: Exercises native Session delivery, receipt after acknowledged broker history disappears, restart from durable intake, pending deliveries, exact duplicates and fail-closed journal damage/write failure on isolated NATS.
- EvidenceReceiptProgressTests.connect(kind, identity): Connects an isolated test participant with owned transport cleanup.
- EvidenceReceiptProgressTests.evidence(identity, *, marker=False, payload=None): Produces persistent test events or nonpersistent completion markers through the public evidence contract.
- EvidenceReceiptProgressTests.publish(message): Publishes evidence and observes durable intake plus native ACK completion independently of producer PubAck.

## tests/test_remote_saved_collection.py

- RemoteSavedCollectionTests: Exercises collection through isolated authenticated JetStream with real Controller claims, instance registration and disk-backed StorageManager outcomes.
- RemoteSavedCollectionTests.new_boundary(kind, identity): Connects a test participant to its disposable broker with owned cleanup.
- RemoteSavedCollectionTests.subscribe(storage): Replaces the test storage owner and installs existing authorization and command handlers.
- RemoteSavedCollectionTests.collect(identity="collection"): Invokes the Controller's explicit public saved-Session collection workflow.
- RemoteSavedCollectionTests.redeliver(command): Republishes the exact original addressed envelope to exercise real transport redelivery without assigning new authority.
- RemoteSavedCollectionTests.test_rejected_attempt_is_lifetime_scoped_and_fresh_retry_can_collect(): Distinguishes same-lifetime rejection replay, previous-instance refusal and fresh authorized collection.
- RemoteSavedCollectionTests.test_changed_same_lifetime_attempt_cannot_execute(): Rejects changed request contents using an existing attempt nonce.
- RemoteSavedCollectionTests.test_unavailable_broker_history_is_not_a_collection_dependency(): Proves current collection does not retrieve historical broker results.
- RemoteSavedCollectionTests.test_reply_loss_and_owner_replacement_do_not_repeat_transfer(): Recovers an uncertain reply through durable owner outcomes without retransferring scientific files.
- RemoteSavedCollectionTests.test_duplicate_success_uses_durable_owner_outcome(): Reuses actual preserved collection outcomes after owner replacement.
- RemoteSavedCollectionTests.test_failed_transfer_retains_durable_outcome(): Preserves unsuccessful transfer outcomes across owner replacement.
- RemoteSavedCollectionTests.test_closed_or_ineligible_session_does_not_transfer(): Preserves scientific products and rejects inadmissible collection.

## tests/test_nats_evidence_readback.py

- EvidenceReadbackBroker: Reuses controlled command/result and evidence delivery for authoritative operational readback without scientific-envelope transport.
- NatsEvidenceReadbackTests: Exercises current journal-verified compilation, W041 receipt, restart/corruption readback, authorization boundaries and missing/stale/mismatched replies through public NATS adapters.
- NatsEvidenceReadbackTests.request(peer, operation, payload=None, *, session="session", identity="read"): Issues a current scoped owner request with the existing per-attempt correlation mechanism.
- NatsEvidenceReadbackTests.preserve_session(): Creates real Stage A and handoff products for current owner-readback tests without scientific observation intake.
- NatsEvidenceReadbackTests.test_exact_acceptance_requires_journal_intake_not_publication(): Separates publication from exact durable acceptance and rejects conflicting content or damaged journal readback.
- NatsEvidenceReadbackTests.test_misrouted_evidence_is_not_accepted_or_acknowledged(): Rejects Session/source/type mismatches between evidence and its delivered subject before intake or ACK.
- NatsEvidenceReadbackTests.test_failed_journal_delivery_recovers_after_restart_without_duplicate(): Leaves failed journal delivery unacknowledged and deduplicates stable evidence identity after restart.
- NatsEvidenceReadbackTests.test_acceptance_readback_rejects_wrong_session_and_stale_replies(): Keeps wrong-Session, stale and missing confirmations unconfirmed through the public requester.
- NatsEvidenceReadbackTests.test_cancelled_intake_callback_redelivers_without_duplicate_acceptance(): Preserves journal-before-ACK and avoids repeated callback side effects after cancellation and redelivery.

## tests/test_operational_evidence_transport.py

- run_evidence_receiver(url, journal, ready, stop): Runs the authoritative Ingestor and its NATS subscriptions in a spawned process with explicit test startup/shutdown coordination.
- OperationalEvidenceTransportTests: Exercises operational evidence publication and exact intake readback across a real local JetStream process boundary.
- OperationalEvidenceTransportTests.test_publication_retry_and_receiver_restart_preserve_exact_intake(): Checks offline publication, lost publication confirmation, stable retry and receiver restart without duplicate accepted evidence or scientific intake.

## tests/test_kill_session.py

- KillSessionTests._exercise_late_kill_operational_intake(accepted): Checks late accepted evidence or rejected audit blocks Kill reconfirmation/release while preserving the immutable historical products and retained journal.
- KillSessionTests.test_empty_kill_retains_binding_when_summary_write_fails(): Exercises admitted Kill with broker evidence delivery unavailable, proving empty intake cannot bypass a failed preservation obligation.

## tests/test_permanent_archive_closure.py

- PermanentArchiveClosureTests: Exercises explicit closure, durable failed/unknown collection outcomes, pending writes and authorized recovery, corruption, interruption/restart, concurrent requests, and immutable Session archive products through public StorageManager interfaces.

## tests/test_producer_publication_completion.py

- PublicationBroker: Reuses existing transport doubles to record publication ordering and inject controlled acknowledgment failures or pauses without substituting framework owners.
- HealthNode: Test-only AcquisitionNode fixture with explicit missing-frame policy for real health-evidence production.
- interpretation(identity="observation"): Constructs valid health interpretation input for public Controller/communication workflows.
- ProducerPublicationCompletionTests: Exercises producer publication, overlapping command callbacks and health passes, failed/cancelled publication retry, correlation, pending health work, stable marker interruption/repetition, and scope isolation through public APIs.
- RealProducerPublicationTests: Exercises overlapping Session-scoped preparation and Session-independent inventory callbacks plus two-node evidence publication through isolated JetStream, followed by actual W041 receipt verification.

## tests/evidence_receipt_fixtures.py

- EvidenceReceiptBroker: Test-only JetStream state double for deterministic receipt, redelivery, missing-history, and invalid-progress workflows, reused by existing transport fixtures.
- EvidenceReceiptBroker.get_msg(stream, seq=None, subject=None, next=False): Supplies sequence/subject-filtered test history readback for public receipt reconciliation workflows.

## tests/nats_server_fixture.py

- temporary_jetstream_server(*, authorization=None): Starts an optional isolated local NATS test process with optional real broker authorization rules and temporary storage; it is not framework deployment supervision.
- JetStreamServer(arguments, url): Owns one isolated test broker process and preserves its address and disk store across interruptions.
- JetStreamServer.start()/stop(): Starts and awaits broker readiness or stops the owned test process without deleting retained JetStream data.
- restartable_jetstream_server(*, authorization=None, server_configuration=None): Supplies an isolated persistent broker with explicit restart control and optional account configuration while keeping existing callers unchanged.
- acquire_test_controller_authority(test_case, maintenance): Acquires a real isolated Controller claim for existing public workflow tests and registers broker/connection cleanup with the test case.

## tests/test_controller_authority.py

- ControllerAdmissionTests: Demonstrates that direct construction cannot initiate operational work or report operational readiness.
- ControllerClaimTests: Exercises real JetStream authority workflows, including suspended coordination versus unrelated Kill, lost-deletion acknowledgment reconciliation, missing/overwritten proof, stale conditional release, admission, restart and launcher completion.
- ControllerClaimTests.new_owner(identity): Constructs a Controller, existing local maintenance owners and a connected boundary for an isolated public workflow.
- ControllerClaimTests.acquire(owner=None, boundary=None, **changes): Calls public maintenance authority acquisition with explicit test-installation settings.
- ControllerClaimTests.command(operation="stop", *, attempt="attempt", authorized=False): Builds explicit administrative maintenance requests for the tested owner.
- ControllerClaimTests.stop(): Executes public orderly Stop and checks confirmed operational retirement without assuming claim release.

## tests/test_nats_reconnection.py

- NatsReconnectionTests: Exercises real nats-py reconnection with production shared-owner startup, Core/JetStream subscription restoration, durable Session receipt, independent boundaries, uncertain publication, explicit maintenance retry and intentional-close/cancellation safety.
- NatsReconnectionTests.until(predicate), outage(), restored(): Bound test observations and interrupt/restart only the isolated broker while retaining the existing service owners and storage.

## tests/test_product_acquisition.py

- ProductAdapter: Supplies explicit selected non-frame observations and separately identified operational messages for public workflow tests.
- ProductAcquisitionTests: Covers installed-product authority, local scientific preservation despite independent write/intake failures, aggregated errors, lifecycle/health evidence, publication retry and journal reconstruction.
- ProductAcquisitionTests.node: Prepares installed declarations, selected Experiment outputs and owner-cleaned local storage through public interfaces.
- ProductAcquisitionTests.two_device_node: Prepares two selected device/product collections with real local storage and Ingestor intake for independent failure-preservation workflows.
- ProductAcquisitionTests.finalized_rows: Finalizes scientific artifacts and reads their rows using the node's public product-to-storage associations.

## tests/test_scientific_acquisition_persistence.py

- ScientificEventAdapter: Supplies explicitly keyed non-frame products, including controlled invalid scope for rejection workflows.
- ScientificAcquisitionPersistenceTests.workflow: Provides a scoped Controller/node/local-storage workflow with explicit installed declarations and Experiment selection, reused by collection-failure tests.
- ScientificAcquisitionPersistenceTests.saved_metadata: Reads finalized per-observation HDF5 metadata for public preservation assertions.

## tests/test_scientific_collection_failures.py

- FailingCollectionAdapter: Injects a later device's acquisition failure without producing unselected scientific observations.
- ScientificCollectionFailureTests: Verifies preservation of earlier complete observations through later reads, device failures, invalid partial results and combined persistence errors.
- ScientificCollectionFailureTests.assert_preserved_frame: Checks finalized bytes, provenance, timing and absence of scientific-envelope intake through actual owner readback.

## tests/test_distributed_synchronization.py

- configuration(**changes): Supplies explicit test synchronization bounds and a degraded-condition interpretation without production defaults.
- declaration(): Supplies one registered non-frame scientific product for transport and local-preservation workflows.
- DistributedSynchronizationTests: Exercises measured startup, Experiment lifecycle, affine mapping/provenance, scoped health context, degraded quality, cancellation, retries, publication failures and release safety through real owners and broker adapters.
- DistributedSynchronizationTests.collect_buffered: Delivers controlled buffered scientific observations through the public iteration command for acquisition-time mapping/quality and local artifact checks.
- DistributedSynchronizationTests.advance_local_clock: Waits for a strictly later representable local clock tick so buffered-observation transition tests do not depend on platform timer granularity.
- DistributedSynchronizationTests._use_authorized_transport: Reuses disk-backed fixture owners with a disposable authority-configured JetStream broker, retaining its actual AcquisitionNode transport handler for sustained-execution workflows alongside existing fixture references.
- MeasuredClockBoundsTests: Verifies causal offset bounds under asymmetric delay/variability, explicit configuration rejection and detached stable timing evidence readback.
- run_participant(role, url, directory, ready, stop): Runs a test node or synchronization owner in a spawned process, with harness-only startup/shutdown signaling and NATS-only framework communication.
- CrossProcessTimingTests: Exercises independent node/clock processes against optional real local JetStream, checking scientific timing and finalized local output without shared service owners.

## tests/test_adaptive_synchronization.py

- AdaptiveSynchronizationTests: Exercises bounded adaptive estimation, quality independence, future-anomaly recovery, pending-change independence, replay/overlap protection, uncertainty and evidence-confirmed retirement through public timing APIs.
- AdaptiveSynchronizationTests.samples(local, session, rate=1.0, delay=.002): Builds deterministic causal exchanges from an explicit synthetic clock relationship and delay.
- AdaptiveSynchronizationTests.assess(local, session, rate=1., *, replace=True, node='node', delay=.002): Advances the controlled test clock and submits a synthetic bounded measurement through the public assessment API.
- AdaptiveSynchronizationTests.test_trusted_batches_require_complete_nonoverlapping_windows(): Rejects trusted local/Session exchange overlap, preserves rejected evidence/recovery, and accepts touching or coarse-clock endpoints with genuine midpoint progress.
- AdaptivePublicationTests: Exercises cancelled closeout and explicit retry with unchanged retained evidence identities and a single mapping retirement.

## tests/test_remote_archive_closure.py

- RemoteArchiveClosureTests: Exercises explicit single saved-Session permanent closure through real Controller, NATS adapters and StorageManager guards without local Controller owner references.
- RemoteArchiveClosureTests.asyncSetUp(): Reuses saved-Session collection fixtures with all cleanup owned by the active test case.
- RemoteArchiveClosureTests.close(session="session", window=2): Requests explicit permanent closure through the Controller public NATS API.
- RemoteArchiveClosureTests.test_explicit_closure_preserves_products_and_does_not_release_services(): Confirms collection alone leaves the archive open and explicit closure preserves history without Session completion or service release.
- RemoteArchiveClosureTests.test_failed_collection_does_not_prevent_verified_closure(): Closes an archive containing durably preserved unsuccessful retrieval outcomes.
- RemoteArchiveClosureTests.test_missing_or_corrupt_preservation_prevents_closure_without_repair(): Refuses absent or physically damaged current owner products.
- RemoteArchiveClosureTests.test_replacement_reads_durable_closure_without_broker_result_history(): Confirms replacement and overlapping explicit requests from durable owner products without historical result retrieval or archive rewrite.
- RemoteArchiveClosureTests.test_mismatched_reply_is_unconfirmed_but_does_not_undo_owner_completion(): Separates invalid requester confirmation from actual durable closure and subsequent explicit readback.
- RemoteArchiveClosureTests.test_closed_owner_outcome_cannot_hide_current_physical_corruption(): Refuses current corruption despite an earlier successful owner outcome.

## tests/test_finalized_intake.py

- FinalizedIntakeTests: Exercises durable finality, exact audit restart, immutable late intake, write failure, corrupted history, Kill admission and saved complete/partial preservation through owner APIs.

## tests/test_distributed_session_closeout.py

- CloseoutBroker: Combines existing evidence-receipt and command-result-history doubles while executing real service-owned operations.
- DistributedSessionCloseoutTests: Exercises remote Normal Stop/Kill, scientific persistence, finalized-intake discard, restart, incomplete receipt, preservation failure, cancellation, retry and independent release.
- DistributedSessionCloseoutTests.running: Starts a real-owner distributed workflow and connects Session-specific contiguous receiving progress.
- DistributedSessionCloseoutTests.acknowledge: Delivers the retained publication interval through the existing evidence consumer.
- DistributedSessionCloseoutTests.stop: Requests Normal Stop through the public remote Controller API.
- DistributedSessionCloseoutTests.archive: Snapshots saved archive bytes to verify preservation and retry immutability.
- ReleaseSubscription: Wraps broker subscriptions with non-idempotent unsubscribe and deterministic failure/cancellation coordination.
- ReleaseSubscription.unsubscribe: Removes broker interest once, rejecting duplicate removal and retaining unfinished operations for retry.
- DistributedSessionCloseoutTests.release_subscriptions: Installs strict subscription behavior for public Controller release workflows.
- DistributedSessionCloseoutTests.check_interrupted_unsubscribe: Verifies failed or cancelled unsubscribe retains pending work without repeating completed removals or changing archive products.
- DistributedSessionCloseoutTests.test_missing_final_readback_retries_without_repeating_unsubscribe: Retries release after missing final preservation confirmation without repeating successful subscription removal.
- DistributedSessionCloseoutTests.test_failed_unsubscribe_retries_only_pending_release_work: Retries unresolved subscription failure while preserving completed release progress.
- DistributedSessionCloseoutTests.test_cancelled_unsubscribe_retries_only_pending_release_work: Retains unfinished unsubscribe obligations across cancellation and explicit retry.
- run_closeout_owner(url, directory, lost_reply, ready, stop): Runs one shared Ingestor/StorageManager process against real JetStream with an optional single lost terminal-preservation result.
- JetStreamSessionCloseoutTests: Exercises Normal Stop, late/duplicate discard, independent release, uncertain Kill and lost-confirmation/restart reconciliation across real participant processes.
- JetStreamSessionCloseoutTests.start_worker: Starts an existing spawn-compatible participant worker and waits for its readiness handshake.
- JetStreamSessionCloseoutTests.stop_worker: Requests bounded process-fixture shutdown and makes unsuccessful cleanup observable.
- JetStreamSessionCloseoutTests.stop_workers: Stops and closes every registered worker before temporary server and directory cleanup.
- JetStreamSessionCloseoutTests.running: Launches separate node/clock/shared-intake processes and acquires one scientific observation through Controller NATS APIs.
- JetStreamSessionCloseoutTests.wait_for_receipt: Waits for Session-specific server-confirmed evidence acknowledgment before immutable-product assertions.
- JetStreamSessionCloseoutTests.normal_stop: Requests Normal Stop and permits an explicit retry only when complete receipt is not yet confirmed.
- JetStreamSessionCloseoutTests.products: Snapshots all saved archive products for byte-for-byte comparison.
- JetStreamSessionCloseoutTests.reconcile: Requires successful authoritative saved preservation readback from an explicitly supplied or active Controller.

- FinalizedIntakeTests.test_framework_evidence_remains_independent_of_finalized_session_intake: Preserves independent durable framework intake before and after Session finality without changing the frozen Session journal or audit.
- DistributedSessionCloseoutTests.test_health_during_normal_stop_is_preserved_before_last_call: Preserves in-flight acquisition/timing health decisions during paused shutdown and rejects new health after the marker.
- DistributedSessionCloseoutTests.test_new_health_during_publication_requires_retry_before_marker: Refuses marker creation when additional Controller evidence arrives during publication, then preserves it on explicit retry.
- DistributedSessionCloseoutTests.test_post_completion_rejection_blocks_remote_release: Retains a completed binding and newly rejected Experiment evidence when the immutable archive lacks coverage.
- DistributedSessionCloseoutTests.test_evidence_created_during_participant_release_retains_controller_binding: Detects uncovered evidence created during a remote participant release without discarding the Controller binding.
- DistributedSessionCloseoutTests.test_new_evidence_during_final_readback_blocks_retirement: Rechecks the current Controller evidence set after the final asynchronous owner readback.
- DistributedSessionCloseoutTests.test_unconfirmed_release_readback_allows_explicit_verified_retry: Requires a fresh confirmed readback after a missing response and releases without rewriting archive products.
- DistributedSessionCloseoutTests.test_cancelled_release_retries_with_fresh_verified_preservation: Retains Controller state after cancellation at final readback and verifies preservation again on explicit retry.
- DistributedSessionCloseoutTests.test_normal_stop_quiesces_sustained_recording_before_finalized_intake: Requires sustained local collection to stop before complete Stage A preservation and independent Session release.
- DistributedSessionCloseoutTests._normal_stop_with_delayed_controller_ack: Reuses real closeout owners and the controlled broker to exercise immediate or explicitly continued Normal Stop while Controller-only evidence ACK accounting is deferred.
- DistributedSessionCloseoutTests.test_normal_stop_does_not_wait_for_its_own_nonhealth_ack: Requires complete preserved closeout without mistaking its own non-health delivery obligation for unfinished health processing.
- DistributedSessionCloseoutTests.test_health_processing_then_explicit_stop_continuation_preserves_science: Refuses unfinished health processing, then verifies explicit continuation preserves finalized scientific bytes and accepted evidence.
- DistributedSessionCloseoutTests.test_release_retains_native_consumer_until_controller_evidence_ack: Uses a real JetStream recipient to verify public Session release refuses an outstanding ACK and retires the consumer only after confirmation.

### Bounded Normal Stop race correction (2026-11-28)

Against baseline `7762abab87a27e1c6cce34e2620034f7c86bebe1`,
`Controller.publish_acquisition_evidence_completion()` removes only its second
native health-processing check, after Controller-owned evidence publication.
Initial producer/health confirmation, locked admission cutoff, fatal accounting,
exact evidence coverage, stable marker, owner preservation and native consumer
retirement checks remain. No public API, subscription, wait or retry is added.
Subsequent ICC independent validation and separate audit PASS at
`c182587cebee3e62d93659db7dd0ed8fc9c3cfa1` complete the bounded Decision 395 software
closure; [the closure record](validated_workflows.md#decision-395---publication-independent-acquisition-software-closure)
distinguishes retained earlier checks, final-revision executions and limitations.

Both deterministic race/continuation regressions failed with the exact health
processing error before the production correction and passed afterward. The new
real-JetStream release regression also passed. The reused distributed timing
fixture now routes transient Core requests through the same controlled broker as
its JetStream workflow traffic (real KV authority remains unchanged), and
`CloseoutBroker.publish()` accepts/forwards existing Core reply arguments.

Selected developer verification: 22 tests, 12 passed and 10 existing tests failed
(17 failing assertions/subtests). All 10 failing tests reproduced their failures
with the original Controller implementation and the same fixtures: six producer
publication tests lack a configured StorageManager; one receipt test expects an
unconfirmed result but receives success; two integrity tests have unreached
injection/cancellation hooks; one synchronization-operation test expects Stopping
but remains Running. These are not passing coverage and were not repaired here.
Passing checks cover all three new workflows, fatal publication/acceptance and
cleanup accounting, cutoff/redelivery, preservation failure, late-health rejection
and contradictory producer confirmation. No full suite or acquisition rerun.

Environment: Windows, Python 3.12.14, nats-py 2.16.0, NATS Server 2.14.3.
Set `PYTHONPATH` to this checkout's `src` before execution: the shared Python
runtime otherwise resolves an unrelated editable checkout. New regressions:

```text
python -B -m unittest -v tests.test_distributed_session_closeout.DistributedSessionCloseoutTests.test_normal_stop_does_not_wait_for_its_own_nonhealth_ack tests.test_distributed_session_closeout.DistributedSessionCloseoutTests.test_health_processing_then_explicit_stop_continuation_preserves_science tests.test_distributed_session_closeout.DistributedSessionCloseoutTests.test_release_retains_native_consumer_until_controller_evidence_ack
```

## tests/test_sustained_acquisition.py

- SustainedAcquisitionTests: Exercises remotely activated sustained recording with the actual camera adapter, simulated camera/NATS I/O and temporary scientific HDF5 storage.
- SustainedAcquisitionTests.asyncSetUp: Prepares real node, clock and intake owners through existing Controller launch commands.
- SustainedAcquisitionTests.asyncTearDown: Joins execution and closes devices, local streams and synchronization before removing temporary files.
- SustainedAcquisitionTests.until: Waits a bounded number of cooperative turns for observable workflow progress.
- SustainedAcquisitionTests.experiment: Activates selected camera output through the Controller's existing distributed Experiment API.
- SustainedAcquisitionTests.request: Sends correlated Session-scoped commands through existing NATS request/result handling.
- SustainedAcquisitionTests.saved: Reads finalized HDF5 frames and aligned scientific metadata through authoritative local manifests.
- SustainedAcquisitionTests.test_single_activation_records_sequential_frames_without_iteration_commands: Preserves ordered frames, identities and timing after one remote Experiment activation.
- SustainedAcquisitionTests.test_pc_disconnection_does_not_terminate_recording: Continues local recording while PC command publication is unavailable and finalizes after reconnection.
- SustainedAcquisitionTests.test_identical_activation_and_repeated_enable_have_one_recording_writer: Reuses one recording writer across repeated enable and duplicate activation requests.
- SustainedAcquisitionTests.test_experiment_gap_is_idle_and_next_experiment_resumes: Keeps acquisition idle between scientific Experiments and resumes with the next identity.
- SustainedAcquisitionTests.test_rejected_runtime_stop_leaves_recording_active: Rejects another Session's stop without interrupting the active recording.
- SustainedAcquisitionTests.test_experiment_without_selected_products_keeps_expiry_without_reads: Keeps idle deadline enforcement without reading the camera.
- SustainedAcquisitionTests.test_publication_failure_retains_timing_evidence_without_stopping_frames: Preserves degraded timing evidence across publication failure while recording continues and later intake deduplicates it.
- SustainedAcquisitionTests.test_cancelled_flush_retains_publication_without_background_reads: Stops collection independently while cancelled flush admission leaves the owned publisher and required evidence intact.
- SustainedAcquisitionTests.test_acquisition_failure_preserves_partial_frames_and_cleans_devices: Finalizes completed frames and records failure without inventing a Controller lifecycle transition.
- SustainedAcquisitionTests.test_blocked_stop_cancel_and_authorized_kill_preserve_existing_semantics: Continues existing acquisition during blocked maintenance/Cancel and joins execution after explicitly authorized Kill.
- SustainedAcquisitionTests.test_pending_ack_does_not_pause_scientific_recording: Confirms successive persisted frames and timestamps before releasing a blocked publication acknowledgment.
- SustainedAcquisitionTests.test_expiry_finalizes_before_pending_ack_and_later_publishes: Verifies local expiry/finalization and later evidence delivery without premature Controller completion.
- SustainedAcquisitionTests.test_ack_timeouts_after_expiry_retry_without_another_command: Confirms connected-but-unconfirmed publication retries the identical retained message after collection ends.
- SustainedAcquisitionTests.test_manual_stop_finalizes_while_ack_is_pending_without_completion_proof: Checks local Stop/finalization before publication and withholds producer-completion proof until flush succeeds.
- SustainedAcquisitionTests.test_camera_failure_finalizes_partial_products_before_pending_ack: Preserves partial camera products locally and later delivers retained failure evidence.
- SustainedAcquisitionTests.test_uncertain_ack_retries_identical_content_and_deduplicates_intake: Exercises lost acknowledgment after durable intake and exact idempotent retry.
- SustainedAcquisitionTests.test_unbound_preserved_evidence_retires_without_republishing_or_losing_conflict_protection: Confirms safe producer retirement with independent durable duplicate/conflict protection.
- SustainedAcquisitionTests._record_through_broker_restart(expire): Records through an isolated real broker outage and verifies restored durable publication during recording or after expiry.
- SustainedAcquisitionTests.test_broker_restart_resumes_publication_while_scientific_recording_continues: Verifies continued local recording and publication after actual isolated SDK reconnection.
- SustainedAcquisitionTests.test_broker_restart_resumes_publication_after_local_expiry: Verifies reconnect notification publishes retained terminal evidence without further collection iterations.
- SustainedAcquisitionTests.test_publication_ack_alone_does_not_retire_unpreserved_evidence: Retains acknowledged messages until existing preservation confirmation permits retirement.
- SustainedAcquisitionTests.test_successive_sessions_publish_after_retirement_without_changing_first_archive: Exercises complete closeout/release and recording in another Session while retaining original archive bytes.

Developer verification for the Decision 395 publication-independence correction:
The final main batch passed 34 tests with zero failures/errors/skips (20
sustained-acquisition tests, six deadline/finalization checks, four closeout
barriers, one manifest-transport check and three authentication/connection checks).
A final four-test connected-timeout retry batch also passed, including three
overlapping controls: 35 distinct passing checks, not 38. Both gated-publication
regressions failed before correction. With ACK blocked, eight additional frames
and their timestamps persisted; observed maximum local interval was 0.016 seconds
in the synthetic-camera fixture, not a physical acquisition-rate guarantee.
Two isolated real-NATS restart workflows covered publication during acquisition
and after expiry. Environment: Windows, Python 3.12.13, nats-py 2.15.0, h5py 3.16.0.
Expanded legacy checks retain 19 unrelated errors reproduced against an untouched
HEAD archive (authority/configuration fixtures and obsolete test doubles); they
are not passing or skipped coverage. Two directly affected baseline fixture
problems were corrected to exercise Controller disconnection and maintenance.
At that developer handoff, independent validation/audit and SDK 2.16.0 verification
were pending. They have since completed within the bounded software closure linked
above. Physical Ubuntu-Jetson outage continuity remains unverified; no
indefinite-disconnection guarantee is claimed.

Exact developer commands (the first ran before the final retry test was added;
the second covers that addition and its three directly affected controls):

```text
C:\Users\Nuria\anaconda3\envs\miceball_setup\python.exe -B -m unittest -v tests.test_sustained_acquisition tests.test_experiment_capacity.ExperimentPreflightWorkflows.test_expiry_finalizes_locally_and_controller_reconciles_only_experiment tests.test_experiment_capacity.ExperimentPreflightWorkflows.test_offline_controller_and_degraded_sync_do_not_disable_captured_deadline tests.test_experiment_capacity.ExperimentPreflightWorkflows.test_publication_wait_cannot_extend_recording_deadline tests.test_experiment_capacity.ExperimentPreflightWorkflows.test_early_transport_timeout_followed_by_pending_publication_still_expires tests.test_experiment_capacity.ExperimentPreflightWorkflows.test_failed_expiry_finalization_is_not_canonical_completion tests.test_experiment_capacity.ExperimentPreflightWorkflows.test_delayed_expiry_uses_activation_mapping_after_resynchronization tests.test_distributed_session_closeout.DistributedSessionCloseoutTests.test_normal_stop_quiesces_sustained_recording_before_finalized_intake tests.test_distributed_session_closeout.DistributedSessionCloseoutTests.test_preservation_failure_retains_finality_and_blocks_release tests.test_distributed_session_closeout.DistributedSessionCloseoutTests.test_acceptance_timeout_and_cancel_retain_explicit_retry tests.test_distributed_session_closeout.DistributedSessionCloseoutTests.test_kill_preserves_partial_evidence_without_confirming_missing_cleanup tests.test_nats_communication.NatsCommunicationUnitTests.test_artifact_manifest_uses_evidence_stream_and_ingestor_intake tests.test_nats_authentication.NatsAuthenticationTests.test_runtime_exact_strings_and_legacy_urls tests.test_nats_authentication.NatsAuthenticationTests.test_connection_errors_and_callbacks_do_not_disclose_credentials tests.test_nats_authentication.NatsAuthenticationTests.test_real_authenticated_connection_reconnect_and_legacy_control
C:\Users\Nuria\anaconda3\envs\miceball_setup\python.exe -B -m unittest -v tests.test_sustained_acquisition.SustainedAcquisitionTests.test_ack_timeouts_after_expiry_retry_without_another_command tests.test_sustained_acquisition.SustainedAcquisitionTests.test_uncertain_ack_retries_identical_content_and_deduplicates_intake tests.test_sustained_acquisition.SustainedAcquisitionTests.test_publication_failure_retains_timing_evidence_without_stopping_frames tests.test_sustained_acquisition.SustainedAcquisitionTests.test_cancelled_flush_retains_publication_without_background_reads
```

## tests/test_launch_cleanup.py

- LaunchCleanupTests: Exercises Decision 420 through real handlers and simulated NATS, covering scoped correlation, serialized admission, original-owner cleanup, invalid optional confirmations, SDK-backed Ingestor abort recovery and protected journal/evidence obligations.

## gui/src/miceball_gui/static/protocol-demo.mjs

- createDemo(): Constructs demonstration state or empty connected collection projections, including Experiment templates, without marking the persistent catalog available before hydration.

- clone(value): Detaches JSON-like GUI state through the shared numeric-safe configuration serialization boundary rather than silently changing unsupported numbers.

- preparedSteps: Lists shared and current-experimenter saved demonstration definitions for the existing step selector.
- savedOccurrence: Creates an independently identified occurrence referencing an immutable saved demonstration definition.
- copyStepToEdit: Copies a step into an editable working occurrence with a suggested unique name.
- saveReusableStep: Prepares a globally uniquely named immutable personal Step with a stable UUID independently of protocol saving.
- declaredCoverage: Matches exact capability identifiers to selected demonstration device declarations for both Setup and Session.

## gui/src/miceball_gui/static/protocol-setup.js

- renderPreparedSteps: Refreshes the existing Add step selector for the selected demonstration experimenter.
- coverageRows: Renders the same selected-device coverage columns for required and optional capabilities.

## gui/src/miceball_gui/static/session-demo.mjs

- sessionProgress: Initializes and retrieves shared page-memory progress for fixed protocol or independently prepared Free Mode occurrences.
- freeOperationChoices: Matches existing application operation fixtures against the fixed Session device pool without equating capability compatibility with readiness.
- prepareFreeOperation: Creates a stable independent Free Mode occurrence for the shared configuration, execution and history mechanisms without creating a protocol.
- sessionStepView: Derives display status, declaration coverage and permitted illustrative actions for one protocol step.
- actOnSessionStep: Applies a browser-local run/repeat/review/validate/skip/result scenario while retaining earlier mock results and history.
- selectedStepContext: Resolves the single Session-selected protocol or Free Mode occurrence and record for contextual GUI views.
- selectRecording: Stages detached browser-provided recording metadata for one supported occurrence without executing it or changing history.
- clearRecordingSelection: Discards the current staged input without altering execution state or retained input decisions.
- monitoredExperiment: Resolves the last simulated Experiment and shared record independently of the currently selected Session step.
- requestExperimentStop: Marks a running mock Experiment's Normal Stop preview pending without confirming cleanup or changing its executed configuration.
- finishExperimentStop: Reuses local completion for the monitored mock Experiment while retaining results/history and explicitly leaving real preservation unverified.

## gui/src/miceball_gui/static/services-demo.mjs

- createServicesDemo(): Creates page-memory service reports and obligation fixtures, with Experimenter mode and 10-second refresh defaults.
- setServicesAdministrator(model, enabled, confirmed=false): Requires explicit Danger Zone confirmation on administrator entry but permits immediate exit.
- refreshServicesPreview(model, at): Records a local refresh time without changing fixture confirmation, readiness or obligations.
- serviceReadinessLabel(service): Distinguishes fixture-confirmed, last-known and unknown availability.
- sessionStopPreview(outcome): Returns explicit fictional Stop outcomes, excluding Kill escalation for unknown results.
- beginShutdownPreview(model, serviceId=null): Creates an administrator-only single-service or framework presentation attempt without changing service reports.
- finishShutdownPreview(attempt, outcome='blocked'): Applies an explicit identity-independent fixture outcome, with alternative branches available to tests rather than ordinary GUI selectors.
- notificationHistoryView(history, expanded=false): Returns the latest three or full timestamp-sorted notification history without mutating or filtering acknowledged entries.
- authorizeKillPreview(attempt, serviceId, authorized=false): Requires explicit authorization for one blocked fixture participant while retaining all other outcomes.

## gui/src/miceball_gui/static/services-view.js

- serviceRows(): Renders compact wrapping service rows with readiness and detail actions, including unavailable/unknown examples.
- serviceDetails(service): Renders inline service status, dependencies, history, obligations and mode-gated orderly Stop previews.
- notificationRows(): Renders the latest three or expanded retained history in page flow with individual acknowledgment controls.
- administrativeOperations(): Renders the separate whole-framework shutdown control only in Administrator mode.
- bindAdministratorName(submitSelector, nameSelector, matches): Requires fresh nonblank name entry for each administrative confirmation, with exact durable-authorization matching for recovery.
- renderActivityHistory(): Projects consequential GUI outcomes into the single informative Services disclosure, retaining normal-page scrolling and navigation state.
- serviceActions.activityHistory(): Supplies the existing in-memory outcome collection to Services without a parallel history store.
- serviceActions.recordActivity(operation, error): Reuses local activity recording for an explicitly confirmed administrative action refused before command dispatch.
- selectService(id): Selects/toggles one expanded service from whole-row pointer or keyboard interaction.
- openShutdownConfirmation(serviceId): Shows scoped single-service or whole-framework confirmation before a local orderly-stop preview.
- renderShutdownPreview(): Shows participant-level local progress/outcomes and offers only scoped blocked-service Kill escalation.
- renderServices(): Presents Services fixtures, mode-dependent administrative previews and obligations within the existing shell.
- scheduleServicesRefresh(): Repaints visible idle Services on the selected interval without authoritative polling.

## gui/src/miceball_gui/static/app.js — shared notification presentation

- notificationHistory(): Returns fictional notifications with their local acknowledgment state, including historical entries.
- acknowledgeNotification(id): Updates the existing indicator and notifies Services without deleting history or resolving conditions.

## gui/src/miceball_gui/static/session-view.js

- statusBadge: Renders a text-labeled Session status with distinct fulfillment, reassessment and prerequisite-blocking icons.
- readinessRows: Renders selected-provider declaration coverage without asserting framework readiness.
- renderSession: Renders Session identity, Protocol steps, selected-step preview and included-Step completion feedback from existing shared context and progression.
- selectedStepMarkup: Renders state-dependent step information, simulated actions, mock outputs and history.
- experimentConfigurationMarkup: Renders optional Experiment template loading, the current configuration summary and Session-only simulated launch controls.
- experimentDeviceOption: Renders a checkbox backed by the shared physical-device participation list.
- experimentHistoryMarkup: Renders retained Experiment mock results/history in a compact disclosure without empty output cards.

## gui/src/miceball_gui/static/experiment-demo.mjs

- freezeConfiguration: Independently copies and recursively freezes an execution or template configuration.
- experimentTemplates: Lists laboratory and current-owner reusable Experiment configurations from the application catalog without changing execution snapshots.
- experimentView: Resolves the single current editable occurrence/Free configuration; execution history is held separately.
- updateExperiment: Updates working demonstration values while rejecting edits to executed configurations.
- loadExperimentTemplate: Copies an available Experiment template into editable working values, requiring confirmation before replacing modified values.
- saveExperimentTemplate: Prepares an independent personal Experiment template or connected owner overwrite while preserving immutable laboratory references.
- prepareExperimentRepeat: Prepares repeat naming without replacing current values or changing historical snapshots.
- experimentIssues: Reports explicitly simulated duration, participation, availability, parameter and capability checks.
- captureExperiment: Freezes a separate mock attempt configuration and identifies the latest simulated Experiment for monitoring.
- experimentDeviceGroups: Lists every eligible Session device per required/optional capability and derives coverage from the shared participant selection.

## gui/src/miceball_gui/static/navigation-menu.mjs

- createNavigationMenu: Owns explicit navigation expansion, outside/Escape dismissal and pinned-state synchronization without hover/focus reopening; returns close and syncPinned controls.

## gui/src/miceball_gui/static/protocol-demo.mjs — category presentation

- operationCategoryAvailability: Reports supplied definition counts for the four accepted categories without populating missing scientific procedures or outcomes.

## gui/src/miceball_gui/static/animal-demo.mjs

- createAnimalCatalog: Creates independent fictional page-memory metadata for the existing animal options.
- saveAnimalDemo: Retains a copy of entered animal metadata under an ephemeral selector key without overwriting same-label examples.

## gui/src/miceball_gui/static/stop-confirmation.mjs

- confirmStop: Opens a shared pre-Stop dialog and invokes the existing caller workflow once only on explicit confirmation.

## gui/src/miceball_gui/static/gui-presentation.js

- escapeText: Escapes data inserted into HTML text or quoted attributes (not JavaScript, CSS or URL contexts), shared by Setup and the other Unit 1 presenters.
- navigate: Uses the existing GUI section-navigation event without changing operation state.
- sessionIdentity: Reads the existing Setup identity fields for presentation without creating a second configuration model.
- executionIdentity: Resolves the captured active Session identity, falling back to Setup only before launch.
- renderAcceptedCatalogIdentity(metadata): Selects a recorded identity projection without removing current catalog/New choices and preserves recorded animal details independently of catalog availability.
- configurationStringEditor(control, value=control.value, automatic=false): Creates lossless text entry, optionally choosing exceptional representation automatically without a mode control, while retaining attributes and form placement.
- setConfigurationString(control, value): Projects a typed string into ordinary text or a lossless escaped representation when native normalization would change code units.
- needsExactCharacters(value): Identifies native-normalization-sensitive string values for the shared input projection and pre-insertion transfer guard.
- readConfigurationString(control): Reads ordinary text literally or validates the explicitly selected exact-character representation without trimming or coercion.

## gui/src/miceball_gui/static/configuration-values.mjs

- configurationIdentity(...coordinates): Encodes internal node/device/parameter coordinates as collision-free JSON tuples without altering framework identifiers.
- scientificOutputIdentity(output): Reuses tuple identity for the exact source node, source device and data product, independently of record property order.
- configurationStringText(value): Produces a lossless ASCII JSON-string representation, or retains the raw text of an invalid unsent string draft.
- parseConfigurationString(text): Reuses the configuration JSON parser and admits only a string value without coercion or character normalization.
- configurationEqual(left, right): Compares JSON-like declaration values recursively without object-key-order sensitivity, preserving own keys, types, array ordering and complete declaration agreement.
- configurationNumber(text, integer=false): Establishes exact decimal/exponent integrality from the original token before conversion when required, and refuses unsupported or fraction-to-integer rounding in GUI input and JSON boundaries.
- parseConfigurationJSON(text): Parses configuration/readback JSON with source-token numeric verification before values enter GUI state.
- stringifyConfiguration(value): Serializes configuration while rejecting unsupported numerical values before request submission or JSON cloning.

## gui/src/miceball_gui/static/session-context.mjs

- freezeSnapshot: Recursively freezes detached browser-local launch values and executed configuration snapshots.
- executionContext: Resolves the single active demonstration Session or the existing pre-launch preview.
- executionProtocol: Resolves the fixed active protocol or the absent protocol in Free Mode.
- executionSteps: Resolves fixed protocol occurrences or independently prepared Free Mode occurrences for the shared execution consumers.
- launchSessionDemo: Captures a detached fixed protocol or protocol absence, inclusion, device pool, identity and Session values without starting an Experiment or contacting the framework.

## gui/src/miceball_gui/static/parameters-view.js

- stringField(attributes, value): Stages a safely escaped typed string for the shared ordinary/exact-character editor while preserving invalid draft markers.
- parameterField(field, value, present, inherited={available:false}, administrative=false): Renders escaped typed fields with inherited readback, numeric-clear omission and a distinct adapter-described empty-value choice, preserving administrative enforcement and demonstration controls.

### Bounded deployment preparation/recovery correction (developer implementation)

- connected.controlBlocker(except=null): Supplies both existing control eligibility and visible Launch reasons for connection, ownership, busy and unresolved operations without duplicating service admission.
- connected.waitForPendingOutcome(entry, connection): Reuses existing operation readback events to await an admitted pending action only while its original connection remains open, without reconnect replay.
- connected.releaseSessionBinding(sid): Submits the existing Controller release operation and confirms an unbound authoritative state without changing Session lifecycle or clearing bindings locally.
- connected.state.actions.stopSession: Uses one confirmation to request Normal Stop once and conditionally release only after matching successful outcome, Session, Controller instance and controlling generation.
- StopReleaseTests.test_stop_and_release_in_browser: Exercises production Stop/release presenters with controlled success, pending, uncertainty, failure, identity fencing, reconnect and explicit release-only retry scenarios.
- SessionPreparationTests.test_free_mode_stop_releases_binding_through_real_owners: Launches a typed Free Mode Session and confirms one browser Stop action completes preservation and binding release through the real backend, Controller and isolated NATS owners.
- connected.state.actions.launchSession: Builds required Session configuration from typed controls and existing preparation, with an empty legacy plan and optional protocol-name association, then reuses guarded launch/start without starting an Experiment.
- gui/tests/test_session_preparation.SessionPreparationTests: Exercises JSON-free Free/Protocol preparation through production browser, actual backend, Controller and isolated NATS, confirming running Session and no automatic Experiment.

The obsolete framework-JSON textarea and its parsing/assignment paths are removed.
Adapter `null_description` is optional presentation metadata; nullable constraints
and ordinary/administrative permissions remain authoritative and unchanged.
Independent validation/audit remain pending; live inventory/classification
discrepancies C/D remain evidence-gated, not speculatively corrected.
- renderParameters: Renders Experiment information, independently preparable device settings and Scientific outputs, and participant-scoped Storage budgets with existing template saving and read-only guards.
- updateParameterWorking: Applies typed parameter input to shared working values while leaving participation selection in Session.

## gui/src/miceball_gui/static/output-panels.js

- restoreOutputPanel: Restores the original expanded output node and its button state without replacing contents.

## gui/src/miceball_gui/static/scientific-views.js

- outputPanel: Renders a generic scientific-output surface with the shared expansion control.
- tracePlot: Renders fixed illustrative traces with theme-aware axes and local legend controls.
- distributionPlot: Renders a fixed illustrative distribution without scientific computation.
- imageMarkup: Presents a theme-independent synthetic image with optional local example-selection controls.
- renderExperiment: Updates latest simulated Experiment monitoring information while preserving scientific-output DOM state.
- renderDeviceValidation: Presents transient device-function activity and fixture output with a browser timer while preserving the normal Experiment output nodes.
- renderAnalysis: Updates the selected Analysis context above persistent generic demonstration output panels.

## gui/src/miceball_gui/static/session-view.js — attempt history

- attemptHistoryMarkup: Renders stable browser-local attempt identities and statuses within the existing result/history components.
- recordingSelectionMarkup: Displays occurrence-scoped recording metadata and simulated input-outcome history without claiming real processing.

## gui/src/miceball_gui/static/recording-identity.mjs

- describeRecordingSelection: Copies native file/folder selection metadata without reading File contents or inventing absolute paths.

## gui/src/miceball_gui/static/recording-picker.js

- openRecordingPicker: Opens native file/folder controls in the shared dialog styling and delivers metadata only after Use selection, leaving cancellation inert.

## gui/src/miceball_gui/static/device-validation-demo.mjs

Decision 425's accepted 2026-11-23 clarification is implemented in the bounded GUI
usability batch: `createDemo()` initializes the page-local working maximum to 5
seconds; Parameters editing is separate from immutable scientific configuration;
each demonstration captures its limit at admission. Existing eligibility,
Stop/tick and ownership presentation remain authoritative; connected Validation
is unavailable. Independent validation and audit remain pending, separately from
the StorageManager collection correction above.

- parameters-view.renderDeviceValidationSettings(): Renders the general next-Validation working maximum independently of read-only Experiment fields and without persistence.
- gui/tests/parameter_navigation.returnFromParameters(page): Exercises existing sidebar navigation to the originating workspace instead of the removed heading button.

The same batch compacts numeric Parameters controls with wider budgets and
content sizing where supported, simplifies working/executed/template and accepted
destination labels, removes redundant success copy, and uses the shared automatic
lossless editor for Error evidence location. No framework API or live Validation
integration is introduced; the existing shell's 720px minimum width is unchanged.

- deviceValidationEligibility: Explains fixed-pool/participation, fixture, configured-maximum and unverified concurrent-use constraints without claiming real readiness or authorization.
- startDeviceValidation: Creates only a transient browser-local device activity or honest non-started presentation, separate from scientific execution records.
- stopDeviceValidation: Clears device activity and retains transient manual/deadline feedback without invoking scientific or lifecycle Stop handling.
- tickDeviceValidation: Advances simulated elapsed/update counters and ends activity at the captured configured maximum.

## tests/test_service_disposition.py

- ServiceDispositionTests: Exercises authorized terminal loss, refusal and uncertain audit paths, duplicate/pending-publication retention, typed monthly proof, fresh-owner recovery and alias refusal, immutable completed history and administrator command routing through public owners.


## gui/src/miceball_gui/static/calendar-date.mjs

- formatCalendarDate(value): Presents ISO calendar-only dates as YYYYMMDD, retaining timestamp strings and underlying model values.
- localCalendarDate(now=new Date()): Produces an ISO calendar date from local components for fresh Session preparation without UTC day conversion.

## gui/src/miceball_gui/static/setup-usability.js

- attachDateReadout(input): Adds a canonical YYYYMMDD readout beside a native calendar input without altering its ISO value or validation.

## gui/tests/test_gui_usability.mjs

- verifyGuiUsability(browser, origin, configuration, section, directory): Exercises Project membership, confirmed ownership presentation/history, ordinary string payloads and local-date preparation/release behavior through rendered GUI interactions with controlled transport.

## gui/tests/test_parameter_context.mjs

- Parameter/monitor regressions: Exercise one workspace across launch, immutable executing captures and calendar-date presentation.


## gui/src/miceball_gui/static/parameter-constraints.mjs

- deviceParameterFields(node, device, definitions): Projects the adapter's supported primitive definitions, exact identities, typed allowed values and inclusive/exclusive constraints into existing controls without manufacturing defaults.
- parameterIssue(field, value): Reuses typed numeric validation and declared adapter constraints for working-field feedback and Experiment submission checks.
- configuredParameterValue(state, device, field, sessionId=null): Projects matching-scope configured values and explains omitted fields, distinguishing inherited null from absent or unavailable readback without creating overrides.

### Package B deployment corrections (developer implementation)

`connected.js` sequences existing launch/start requests only within the original
connected user action, checking definitive launch completion, fresh matching
Controller/Session identity and browser generation; its original response status
prevents an uncertain launch from authorizing later automatic continuation.
Separate Start remains available for initialized Sessions. `refreshInventory(node)`
reuses the existing inventory request for manual refresh and accepted-Session
transitions; configured projections invalidate on communication/Controller change.
The shared Parameters renderer displays inherited requested values separately from
overrides without modifying working, saved or executed configuration. Session
preparation labels distinguish incomplete configuration from unconfirmed inventory;
existing issue feedback, admission and Activity History remain authoritative.
The shared header persistently identifies connected versus demonstration mode.
Package B originally omitted `frames_per_collect` inherited values while its
classification was deferred. Package C replaces that temporary name-specific rule
with Decisions 454-455 adapter classification, authoritative ordinary-override
rejection, filtered saved/loaded readback and durable administrative publication.
No GUI device store or live reload is introduced.

Decision 454 assessment: `service_startup.load_acquisition_node()` reads the hardware
JSON once and passes detached per-device settings, not its source path, to the node.
No existing device-configuration write operation is exposed by Controller/NATS or
maintenance. The CLI reads an existing hardware file; its existing replacement
helper is specific to approved Controller GUI-access updates. Decision 368 retains
file-change/restart semantics. That historical blocker is now resolved by Decision
455: Package C retains the actual startup path, adds an adapter-driven
Controller/NATS node-owned durable update of the same hardware file, rejects
reserved/Session-bound/conflicting work, and exposes saved versus loaded values.
Use saved readback after uncertain writes and apply changes only on normal node
restart. No GUI device-settings store, live reload or automatic restart is implied.
Decision 455 accepts the OpenCV-only initialization value `1`; generic consumers
must not hard-code it. Package C is developer-implemented; Package A/B and their
existing verification status are unchanged.
Independent validation/audit and live reset reproduction remain pending.

### Package C developer implementation (Decision 455; independent verification pending)

Retain one optional hardware source path on AcquisitionNode; reuse loaded deployment
and fixed Session settings, without caching another authoritative configuration.
Consolidate complete hardware-data validation with existing deployment loading;
keep the existing startup reader name compatible. Adapter definitions carry the
adjustment classification, with distinct full-initialization and ordinary-override
validation. Remove Package B's temporary parameter-name exclusion only with that
central enforcement. Keep adapter-specific initial values outside generic consumers.

`update_device_configuration` uses the existing external Controller and
runtime command/result envelopes, with no selected Session, exact node/device,
partial administrative values, administrator intent and an expected saved-content
revision. Existing inventory gains optional filtered saved/loaded administrative
readback; revisions and restart-required feedback derive from current authoritative
values, not another persistent registry. Controller validates both inventory and
save confirmations, including unchanged loaded and unrelated saved values.

Reuse the installer replacement/access-control checks and established file-lock,
fsync, atomic replacement and exact-readback patterns through a small configuration
publication boundary; do not import installer scripts into runtime or borrow
scientific-storage ownership. Validate the whole candidate and guard current file
identity/content through publication. A pre-commit failure remains a failure;
possible publication without complete durability/confirmation remains unconfirmed.
Use existing service-operation admission and reservation serialization with final
owner-side condition checks; the decorator alone does not hold a mutex through I/O.

Reuse Administrator Parameters, draft handling and Activity History, keeping saved
and loaded values separate and reconciling uncertainty before explicit resubmission.
Existing catalog records remain readable; refuse prohibited future overrides without
rewriting old entries. CLI Advanced proposals stage and validate per-device settings
under existing retirement/confirmation/publication controls. No graphical installer,
automatic retry/restart, live reload, scientific schema or Package A/B behavior
change is part of this boundary. The directly necessary `experiment-demo.mjs`
consumer refuses retained administrative overrides without rewriting templates.

- Controller.update_device_configuration(participant, device_id, parameters, *, expected_revision, administrator_id, authorized, communication, result_window_s): Validates current definitions/revision and conveys an authorized session-independent save to the owning node, distinguishing refusal from unconfirmed publication.
- parameters-view.renderAdministrativeSettings(): Uses the existing Parameters controls and Administrator identity for saved/loaded readback, revision-bound dirty drafts and explicit save/reload.
- connected.state.actions.updateDeviceConfiguration(node, device, parameters, revision, administrator): Submits one existing correlated Controller operation and obtains fresh inventory without replaying uncertain writes.
- gui/tests/test_package_c.mjs.verifyPackageC(browser, origin, initial, section, directory): Exercises production Administrator Parameters with framework-produced inventory and controlled transport outcomes.
- tests/test_device_configuration.py: Covers owner persistence, restart separation, second-adapter classification, protected publication and independently scheduled real-NATS reservation races.

## src/lab_sync_acquisition/configuration_publication.py

- ConfigurationPublicationUnconfirmed: Identifies possible replacement without complete durable confirmation.
- configuration_revision(contents): Computes an exact-byte content revision without another persistent revision store.
- read_configuration_bytes(path): Verifies a regular unaliased file and stable identity through readback.
- configuration_guard(path): Serializes cooperating publishers through a stable sibling lock file.
- preserve_configuration_access(path, temporary): Prepares POSIX ownership/mode/security metadata; Windows replacement retains target access controls.
- replace_configuration_file(path, temporary): Uses native Windows ReplaceFile or POSIX atomic replacement.
- publish_configuration(path, expected_revision, contents): Stages, synchronizes, checks identity/content, replaces and confirms exact durable readback under the shared guard; does not claim atomic content-CAS against noncooperating external writers.

- tests.test_device_parameters.DeviceParameterInventoryTests.authorized_transport(node, broker, real=False): Supplies isolated real Controller authority to controlled or real-NATS inventory workflows without bypassing production authorization.
- gui/tests/test_package_b.mjs.verifyPackageB(browser, origin, fixture, inventories, section, directory): Exercises guarded launch/start, interruption, scoped inherited values, draft retention and mode identity through production browser controls.

## Protocol preparation additions in gui/src/miceball_gui/static/protocol-demo.mjs

- preparedProtocol(state): Detaches selected procedural structure and notes without inserting execution parameters into catalog definitions.

## gui/tests/test_unified_parameters.mjs and test_parameters_browser.py

- Unified-parameter workflows: Exercise Setup/Step/Session/Experiment context isolation, immutable Step copies, declared typed constraints, permanent navigation, return navigation and responsive themed rendering through the existing working model and real GUI/catalog interfaces.
- ParametersBrowserTests: Runs the unified browser workflow with real catalog HTTP persistence and public adapter inventory, using controlled Controller replies rather than claiming live transport.

## gui/src/miceball_gui/catalog_store.py

- CatalogConflict: Reports a stale catalog revision without changing the committed document.
- INITIAL_SYNCHRONIZATION_CONFIGURATION: Defines the eight user-approved initial software settings once using the existing immutable framework configuration type.
- CatalogStore(path, *, initial_synchronization=None): Owns the existing SQLite document and initializes/migrates absent installation settings without overwriting saved values or invalid stores.
- CatalogStore.read(): Returns a detached validated committed catalog and revision.
- CatalogStore.put_synchronization(configuration, *, expected_revision, administrator_id, authorized): Durably saves validated installation defaults using cooperative authorization and the existing shared revision.
- CatalogStore.put(collection, record, *, expected_revision, actor): Commits one validated reusable record with transactional revision, project, cooperative ownership and immutability checks.
- CatalogStore.remove(collection, identity, *, expected_revision, actor, administrator=False, authorized=False): Removes an explicitly authorized exact entry and project-local dependents transactionally without touching scientific storage.
- CatalogStore._name_key / _validate_mutation: Apply normalized ownership-scoped names and current-reference checks to new or changed catalog values while retaining unchanged deleted references.

## gui/src/miceball_gui/static/catalog-client.mjs

- catalogClient: Holds only the current reusable catalog snapshot and request-pending flag, separate from execution state.
- catalogId(): Allocates a stable UUID for a new independent reusable record or occurrence.
- loadCatalog(): Refreshes shared catalog readback without overwriting working drafts.
- putCatalog(collection, record, actor, expectedRevision): Sends one revision-checked mutation, retaining an editor's captured revision across background refresh and updating readback only after success.
- responseSnapshot(response): Parses typed configuration JSON and distributes accepted catalog readback through existing DOM notification conventions.
- removeCatalog(collection, identity, actor, administrator, expectedRevision): Uses the existing catalog mutation transport for an explicitly confirmed removal.
- mutateCatalog(mutation): Shares pending-request, serialization, uncertainty and snapshot handling between catalog save and removal.
- putSynchronization(configuration, administratorId, expectedRevision): Uses the same typed catalog mutation transport for explicit revision-checked administrative settings saves.

## scripts/install_framework.py — GUI synchronization initialization

- GUI_SYNCHRONIZATION: Uses the installed GUI's authoritative defaults, framework validator and existing durable store through the installer's subprocess boundary.
- _initialize_gui_synchronization(python, path): Collects optional Advanced initialization overrides and preserves already-saved backend settings during installation/update.

## gui/tests/test_synchronization_settings.py and test_synchronization_browser.py

- SynchronizationSettingsTests / SynchronizationSettingsHttpTests: Exercise initialization, legacy migration, saved-value preservation, validation, authorization, shared revisions and backend-authoritative Session configuration through public interfaces.
- SynchronizationBrowserTests: Exercises administrator-only Parameters settings, retained unsaved drafts, conflict refusal, accepted Session isolation, Activity History and themed responsive rendering.

## gui/src/miceball_gui/static/catalog-removal.js

- confirmCatalogRemoval(collection, identity, actor, administrator=False): Confirms an exact revision-bound catalog target and records its real HTTP outcome through Activity History.
- initializeCatalogManagement(): Adds the approved initially collapsed Administrator-only Setup disclosure using existing catalog readback and mode events.
- parameters-view.removableExperimentTemplate / updateTemplateRemoval: Resolve the existing personal-template name within its owner/operation context and enable removal only for an identified editable entry.

## gui/tests/test_catalog_removal.py and test_catalog_removal_browser.py

- CatalogRemovalTests / CatalogRemovalHttpTests: Exercise normalized scoped names, ownership, revision races, retained references, failed commits and exact authorized removal through public store and HTTP interfaces.
- CatalogRemovalBrowserTests: Exercises real catalog persistence and rendered removal, cancellation, project deletion and accepted historical identity isolation with controlled Controller readback.

## GUI catalog integration in existing presenters

- backend.read_catalog / write_catalog: Serve bounded HTTP catalog readback and same-origin revision-checked mutations independently of Controller transport.
- backend.backend_info: Reports the actual backend host, public configuration, catalog location and current catalog readability without exposing NATS credentials.
- app.renderCatalogSelects: Merges current catalog/New choices with the selected historical projection, preserves dialog cancellation and project-local animal filtering, and never mutates captured Session identity.

## gui/tests/test_catalog_identity_browser.py

- CatalogIdentityBrowserTests: Exercises all three selectors through acceptance, creation/cancellation, refresh, rename/removal/name reuse, explicit working selection and confirmed release while preserving accepted and executed configuration readback.
- services-view.refreshGuiBackend: Reads backend-owned status without inventing Controller service membership or lifecycle operations.
- services-view.guiBackendCard: Reuses Services styling for an independently sourced backend entry while retaining its configuration disclosure.

## gui/tests/test_catalog.py and test_catalog_browser.py

- CatalogTests: Exercise durable catalog restart, sharing, revision races, relationships, immutable definitions, owner edits, interrupted updates, corruption refusal and stopped-store backup/restoration.
- CatalogHttpTests: Exercise bounded origin-protected mutations, shared readback and backend information without a broker.
- CatalogBrowserTests: Exercise existing catalog forms and protocol authoring across two browser pages, stale-draft retention, project filtering, backend Services rendering, themes and narrow layout against real local persistence.


## Decision 458 implementation status

**Status:** CLOSED within the bounded software scope at
`b8c4e1e1d608a0d43741654bf0334ece0b572898`, after implementation, independent ICC
validation and independent Codex re-audit PASS. See the canonical
[evidence, correction history and limitations](validated_workflows.md#decision-458-software-scope).
Earlier Q013/G4 scopes and broader outstanding deployment obligations are unchanged.

The subsequent independent audit at `bf6287a917311e09ae7e787277607d88684420bd`
reported FAIL (P2): an ordinary configured health policy named `decision_458`
incorrectly excluded a healthy device from further scientific collection.
The bounded developer correction now requires the existing confirmed scientific
collection/recording observation types for exclusion and Controller's special
early canonical failure path. Policy identifiers remain unrestricted. Regression-first
checks reproduced warning/informational exclusion and the equivalent Controller
ordering error; focused post-correction developer verification is recorded below.
Independent correction validation and re-audit subsequently passed; the original
failed audit remains historical evidence, not overwritten by the corrected PASS.

Bounded P2 developer verification: 7/7 selected methods PASS (two new regression
methods, including warning and informational sustained-acquisition cases, and five
existing optional/mandatory collection, recording, partial-preservation and
unconfirmed-finalization checks). The live transport fixture now retains its
already-created node handler for these sustained checks, without replacing the
older controlled fixture reference or creating another runtime implementation.

DeviceManager.collect_products retains every identified failure and valid partial
collection while continuing other participants. AcquisitionNode isolates confirmed
failed sources using existing retained health evidence, finalizes their available
outputs and emits actual-participant mandatory/optional interpretations without
requiring configured health mappings. Controller validates participation, fails the
affected active Experiment without failing its Session, and accounts for historical
evidence without terminating a subsequent Experiment. Cleanup uncertainty remains
unconfirmed even after canonical Experiment failure. Valid negative expiry reports
are processed without becoming affirmative finalization proof. Existing native
delivery, fatal accounting and preservation/retirement guards remain in force.
Public constructor and method signatures are unchanged.

### tests/test_confirmed_acquisition_failures.py

- FaultingScientificAdapter: Supplies deterministic collection and partial-result failures through the existing Device Adapter API.
- ConfirmedAcquisitionFailureTests: Exercises public distributed Experiment workflows with real disposable NATS transport, temporary scientific storage and controlled collection, recording, timing and publication failures.
- ConfirmedAcquisitionFailureTests.workflow: Prepares the existing authorized distributed workflow with selected participating devices and optional additional node.
- ConfirmedAcquisitionFailureTests.until: Waits within a bounded window for an observable workflow condition.
- ConfirmedAcquisitionFailureTests.iteration: Executes one node collection through the existing runtime command transport.
- ConfirmedAcquisitionFailureTests.confirm_health: Confirms processing through the existing Controller health-processing interface.
- ConfirmedAcquisitionFailureTests.rows: Reads flushed scientific event records for a selected source.
- ConfirmedAcquisitionFailureTests.test_colliding_warning_policies_keep_sustained_scientific_collection: Exercises sustained acquisition with warning/informational policies named `decision_458` and verifies subsequent scientific rows, normal policy consequences and healthy-device continuation.
- ConfirmedAcquisitionFailureTests.test_colliding_configured_fatal_policy_keeps_existing_finalization_order: Confirms that an ordinary configured fatal health condition sharing the identifier does not acquire confirmed-scientific-failure lifecycle ordering when finalization is unresolved.

Initial developer verification: 14 new workflow tests and 10 directly affected existing
regressions passed (24/24), covering collection order, required/optional and shared
failures, partial JSONL/HDF5 preservation, recording/finalization uncertainty,
negative expiry, historical evidence, policy precedence, multiple nodes, blocked
publication, timing provenance, fatal accounting and native closeout obligations.
Regression-first probes reproduced the optional node-wide failure, suppressed
mandatory Experiment failure under finalization uncertainty, and unacknowledged
negative expiry report before their respective corrections.

Three selected legacy AcquisitionHealthTests fail during scientific-output fixture
preparation, with subsequent cleanup errors. The identical failures were reproduced
using the starting revision 575ca052b009fb9f7a3ee07cd8645581fe5d9194 production
package; these tests are not passing coverage and were not repaired in this scope.
No hardware, deployment, restart-durable unpublished-evidence or remote crash
detection validation is claimed. That Decision 458 slice did not implement Decision
459; the later, separate Decision 459 software closure is recorded above.

## gui/src/miceball_gui/static/experiment-defaults.mjs

- exampleConfiguration(operation): Builds independent existing fictional defaults for demonstration preparation and complete fixture templates; connected adapter values remain separate.
