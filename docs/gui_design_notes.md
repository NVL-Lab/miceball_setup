# Future GUI Design Notes

## Decision 467 minimum CaBMI scope (developer implementation; independent verification pending)

Existing inventory/Parameters controls expose the five supported adapter roles,
their locally selected path/configuration values and scientific products. During
a running accepted Session, Parameters includes explicit native-file registration
and writer-finality confirmation under current Controller control. Existing Storage
continues artifact inspection/collection with truthful native `copied_unverified`
outcomes. The controlled browser developer test covers native identity submission
and View Only; it does not establish real CaBMI execution or physical qualification.
See [current interfaces](code_map.md#decision-467-developer-interfaces-and-verification).

The December 13 accepted minimum uses existing Protocol, the single Parameters
workspace, Session, Experiment and Storage: configure applicable devices/Experiment,
show separate microscope and CaBMI identities, select locally accessible scientific
inputs, request authorized Start/Stop, observe existing device/Experiment state and
inspect/collect finalized scientific products. Microscope and CaBMI original/derived
products are distinct; manual SlideBook control and external preparation/calibration
are permitted. Do not represent a manual operation as framework Analysis execution.

Connected Analysis, integrated Suite2p, ROI/baseline displays, GUI neuron selection/
calibration, and live cursor/neuronal visualization remain deferred, not prerequisites.
Controller and the existing node retain execution authority; GUI/backend calculations
and round trips are outside the scientific closed loop. Preserve Decision 465's
working configuration and immutable execution captures, and View Only restrictions.

The accepted communication-loss warning and Administrator timeout X controls are
deferred under [Q030](open_questions.md#decision-467-deferred-closed-loop-communication-loss-warning).
No numerical X is accepted. Initial scientific execution retains sufficient expectation,
receipt and interruption/restoration information; do not add an unconditional heartbeat,
new monitoring system or automatic Experiment termination. Reuse existing warnings,
condition resolution/history and acknowledgment when that future work is authorized.
This status does not close Q026-Q030 or establish implemented GUI functionality.
See [Decision 467](architecture_decisions.md#decision-467-minimum-distributed-cabmi-execution-preserves-independent-devices-bounded-closed-loop-communication-and-native-scientific-files)
and the [proposed scope](code_map.md#minimum-distributed-cabmi-integration-decision-467-scope-review).

## December 10, 2026 bounded observation closure

D461, including the accepted live passive observation clarification, is CLOSED
within independently validated/audited software scope. See the
[canonical evidence and disclosed audit provenance](validated_workflows.md#december-10-2026---consolidated-bounded-closure).
Its developer-stage pending labels below are historical. This does not close all
GUI Unit 2 or the separate D448 Activity History extension, and does not turn
Release into complete archival closure. D465 and unrelated GUI work retain their
existing verification status.

## Decision 465 approved Parameters workspace (developer implementation)

Developer implementation follows Decision 465; independent validation and audit
remain pending. Decision 465 replaces navigation-dependent editable ownership with one current
configured procedure before and during a Session. The 2026-12-03 experimenter
reference image illustrates Parameters content, not a replacement sidebar, new
Home/Results tabs or new scientific device definitions.

Protocol Mode displays all Steps in order, each in a distinct bounded section.
Keep its number and existing name together with an immediately adjacent compact
duration control, not at the far end of empty space. There is no separately
editable Protocol Experiment name. Each applicable device has a column of vertical
parameter controls with existing supported types, units, validation, overrides and
scientific outputs. Illustrative Camera/Imaging/Stimulation/Reward values in the
mockup do not establish actual adapter capabilities or defaults.

Pack whole Step sections side by side when they fit, preserving order and keeping
each Step's devices together. Move a next nonfitting Step to a new row. Wrap device
columns inside a Step only when that Step itself exceeds available column capacity.
Approximately four or five device columns per desktop row is a target; exact
breakpoints and widths are implementation choices. Preserve clear Step boundaries,
compact readable controls, narrow-layout usability and both themes. Steps without
configurable devices do not acquire empty artificial device panels.

Free Mode has equivalent compact device columns, editable Experiment name and
duration, without artificial Step names/numbers. Do not reintroduce participation
checkboxes in Parameters. Keep existing participation mechanisms and retain settings
for nonparticipants without submitting them as participating configuration.

Provide explicit complete Session Template saving using the existing catalog
mechanisms, not sequential per-Step loading/saving or a separate template editor.
Standalone Experiment Templates remain explicit applicable value sources. Remove
context selectors and redundant contextual editing controls; ordinary navigation,
history and preparation never load/reset parameters. Current values remain editable
during acquisition while submitted/accepted execution captures stay immutable.
There are no Session-level parameters in this workspace; preserve their appropriate
existing interface. Existing View Only and administrative authority rules remain.

Preserve the existing sidebar, unrelated tabs and global styles. Do not use extra
explanatory paragraphs to compensate for obsolete ownership complexity. Development
catalogs may be recreated explicitly; no legacy adapters or new working persistence,
automatic template saving, synchronization mechanism or template versioning is
authorized. Unsaved edits need not survive complete GUI closure.

Implementation and focused tests are not yet authorized. Final developer and
independent validation must jointly cover ownership; complete Session Templates
and lab/personal permissions; execution/repetition with edits during pending
admission and acquisition; naming/collisions/path safety; scoped estimates and
participation; reconnect/history integrity; approved desktop/narrow graphical
behavior; and directly affected authority, lifecycle, acquisition, preservation
and Decision 463 progression regressions. No validation or closure is claimed.

## Decision 463 approved Protocol presentation (developer implementation; independent verification pending)

The subsequent parameter-preparation correction removes the Parameters-only
participant selector and permits device overrides and scientific-output choices
for the available Session device pool independently of Experiment participation.
Session inclusion and the dedicated Session Experiment devices controls retain
their separate responsibilities. Working/template/Step values and output choices
survive deselection; submission and storage estimation use only explicit
participants and their selected outputs. No estimate is submitted without
participation. Repeat preparation retains nonparticipant drafts without changing
executed snapshots. Read-only, running-Experiment and control-authority guards
remain in force. This is developer implementation, not independent closure.
The Session presenter retains the root GUI preparation context when checking
automatic storage estimates; it does not copy estimates into Session state.
Focused developer verification covers four browser workflows and seven working-
configuration checks. Browser checks use controlled WebSocket readbacks and actual
local owner estimation/catalog operations, not live deployment validation. Two
selected legacy framework workflows remain unavailable as regression coverage:
their fixtures fail at mandatory Ingestor readiness and confirmed Controller
claim admission before reaching override/participant assertions. They were not
repaired or counted as passes in this slice.

The graphical follow-up groups Experiment name (ID) and duration in the initially
expanded Experiment information section, followed by device settings, a separate
Scientific outputs section and Storage budgets. Scientific product selection is
not nested within storage allocation. Existing recording uses Completed's green treatment; Step-list status
labels have no filled rectangles, and prerequisite explanations avoid duplicate
locks. Compact shared supporting typography covers recording paths, picker labels,
skip and reassessment explanations. A previous skip requiring reassessment is
explicitly distinguished from a currently valid skip.

A compact Protocol completion message below the list derives only from confirmed
fulfillment of all included Steps. It disappears for unfinished, reassessment or
unconfirmed progression, ignores excluded optional Steps and is absent in Free
Mode. It neither stops the Session nor stores a completion flag. Shared parameter
bindings, immutable executed configuration, authority and fulfillment actions are
unchanged. Focused browser developer checks use controlled readbacks in both
themes; independent graphical correction validation and separate audit remain pending.

Retained ICC evidence before this follow-up comprises 85 original A-C, 17 original
D01-D17, 52 corrected connected, 16 recovery/finalization-fence and 23 projection
edge assertions: 193 successful assertions with overlapping regression coverage,
not 193 distinct requirements. Connected functional validation passed, including
refresh, takeover, reassessment, Normal Stop/release and subsequent Free Mode.
Independently inspected Session Records retained five included Steps with four
actual Experiments plus recording/skip/confirmation provenance for Protocol Session
`f067e600bd7f4ef5a2858d310d82e3fe`, and one actual Experiment with empty plan and
progression for Free Session `44cb47bc644f497d92d837e1e025a458`.

During that validation an observed IPython event-loop lapse coincided with
unconfirmed communication, Unknown services and disabled mutations. Resuming the
loop recovered communication, retained Session/progression and mutation controls
without refresh or service restart; subsequent Normal Stop/release succeeded.
This is observed recovery, not proof of the precise interruption cause or complete
synchronization evidence recovery. No communication correction is included.

Select the first included Step for a new Session; hide Start Session after start.
Keep unrestricted Step navigation independent of fulfillment styling: completed
and existing recording green, explicit skip neutral grey with a distinct icon,
reassessment orange, and blocked unfinished grey. Blocked Steps identify the
preceding unresolved Step and show a lock; blocked reassessment remains orange.

Below Parameters, distribute applicable actions across the full width: Launch
Experiment, Load/Change recording and optional Skip/Undo skip; prepend orange
Confirm Step only during reassessment, without reserving an empty slot otherwise.
Keep Clear selection in a compact recording-information card with filename,
ellipsized path/full-path access and the nondeletion explanation. Suppress irrelevant
acquisition preparation warnings for fulfilled recording/skip states, restoring
them for new Experiment preparation without relaxing admission.

Navigate after newly confirmed completion, initial recording satisfaction, skip,
confirmation and successful repeat to the next subsequent unresolved included Step,
including reassessment. Keep selection after recording replacement/clear/undo skip.
Never replay navigation on reconstruction/takeover or execute automatically.

The node-local picker opens directly for a single applicable node, omits redundant
Recording locations navigation, uses an adjacent up-arrow and places Load more
entries below the listing only when needed. Preserve legitimate multi-node
associations and explicit bounded pagination. Remove Experiment ID's extra exact
character editor while preserving ordinary input fidelity; display executed-history
Session times to three decimals without altering records. No general redesign,
new polling, connected Analysis or validation closure is authorized.

## Decision 462 connected Session actions (developer implementation)

The existing selected-Step panel retains its configuration and history layout.
Directly below View / Edit Parameters, one row offers primary Launch Experiment,
secondary Load existing recording and optional-Step Skip Step. Authoritative
satisfaction displays filename/location with Change recording and Clear selection;
an explicit skip offers Undo skip. Clearing never deletes the source recording.

The transient file dialog starts at the applicable AcquisitionNode scientific
storage location, presents applicable node roots without choosing the first of
multiple nodes, and supports parent/subdirectory navigation and explicit file
confirmation. It uses Controller-mediated metadata reads, not browser-host files
or scientific-content transfer. Highlighting/cancellation does not mutate
progression. Existing control and Session-context guards remain authoritative.

Fresh Protocol selection includes optional Steps while preserving explicit/template
choices. Newly confirmed successful autonomous completion selects the next included
unfinished Step only during the same controlling connection; attachment/takeover
does not replay navigation. Repeat preparation suggests a distinct editable name.
Connected reusable-definition wording identifies the persistent catalog.

This records developer implementation, not independent validation or audit closure.
Connected Analysis execution and scientific input consumption remain deferred.

## Integrated Storage arrangement (accepted presentation; developer implementation)

Storage remains one page: a shared searchable AcquisitionNode Session list at
left, collection bucket then truthful progress/capacity and a red-tinted deletion
bucket at right, with initially collapsed Storage Activity History below. Preserve
Refresh Sessions and Collect everything pending; do not add the mockup's extra
filter. Selection is mutually exclusive and never authorization. Post-transfer
deletion is unchecked by default. Independent manual deletion uses the existing
Controller and node-owned safeguards, with explicit irreversible-data-loss warning
for uncollected originals. Historical discovery does not establish source presence.
Successful collection history defaults to 30 days, with older results searchable;
this does not hide old Session originals from the common list or delete history.
No live byte/rate/ETA values are invented. Independent validation/audit remain pending.

**Decision 461 developer work; independent verification pending:** Default controlling-GUI readiness is
60 seconds. View Only is passive: initial/explicit reads and, under the accepted
December 9 clarification (implementation pending), bounded relevant-notice reads;
takeover refreshes state/readiness and loss of control stops
controlling periodic communication. Session-level error-destination input is
removed without replacing installed node destinations or weakening failure
preservation. Existing source behavior and historical verification remain separate.
The final accepted clarification authorizes transient Core NATS invalidations,
existing WebSocket delivery and selective authoritative retrieval, not persistent
notification history. Estimated Experiment time is presentation only.

## Decision 461 live passive observation assessment (December 9, 2026)

Documentation/source assessment only at `35eb14f0d87548bbe4c9dcd8413a7f4e7a2e96e7`.
No production/test changes or new runtime verification. The accepted clarification
does not close Q031 or replace the December 8 evidence and teardown limitation.

| Existing boundary | Confirmed behavior and proposed scope |
| --- | --- |
| `connected.js:814-831`, connection/notices | Initial and restored connections already read state. Notice handling rejects other Controller/instance identities, projects newer control, then suppresses observer readback at 828. Permit relevant read-only reconciliation for both modes, retaining context/relevance checks. |
| `connected.js:224-355`, `refresh` | Serializes reads and selectively restores Protocol, clock, inventory and Activity History. The final queued-follow-up guard at 352-355 drops a notice received during an observer read. Reuse `refreshAgain` coalescing for that bounded follow-up, not a timer or new cache. |
| `connected.js:380-434`, outcomes | `reconcilePending` currently requires control for reads and result application, while also setting navigation intent. Separate event-triggered read-only reconciliation from control-only scheduling/navigation; retain exact operation/Session/owner validation and connection/instance/generation fencing. Keep `schedulePending` control-only. |
| `connected-storage.js:283-290`, outcome projection | Activity updates already deduplicate outcome signatures. A control guard also blocks read-only history refresh after a resolved local collection outcome. Include this narrow display guard, retain loading/collection/signature suppression and every transfer/deletion authority check. No new collection outcome notification or producer change. |
| `connected.js:285-288,435-468,483-620,644-745` | Retain controlling automatic readiness, command authorization, launch/start and Stop/Release continuation fences, expected-size/action admission and scientific execution checks. Event readback must not resume these chains. |
| `services-view.js:292-306,434-444` | Retain the single controlling readiness interval (default 60 seconds), double ownership checks and existing explicit check behavior; no observer schedule. |
| `session-context.mjs:86-98` | Retain same-generation, previous-and-current-control gating for automatic Protocol completion navigation; authoritative presentation itself remains read-only. |
| `backend.py:24-25,116-166`; `Controller.browser_control` | Existing read operations and all-browser notice forwarding already support observation. Subscribe/flush precedes authoritative reads. No backend, Controller, NATS or service change is justified. |

Minimum proposed production scope: the existing `connected.js` reconciliation
paths and the resolved-outcome display guard in `connected-storage.js`. Reuse
existing snapshots, pending Activity History, single-flight flags and signatures;
do not add persistent state, transport messages, helpers with parallel ownership
or new public interfaces. Keep mutation/continuation checks at their independent
execution boundaries. Wrong-instance notices remain ignored; relevant notices
coalesce during an in-flight read. Existing code does not establish a permanent
notice-ID deduplication cache; do not promise one or add one. Selective retrieval
and unchanged authoritative state must not issue follow-up commands.

Communication impact: one bounded state/outcome reconciliation per relevant event
or coalesced burst per observer, with existing context-dependent supplemental reads
(Protocol, clock, inventory/destinations). No fixed byte count follows from source;
payload and context vary. Idle observers add zero recurring application reads;
controller readiness and immediate operational checks remain unchanged. Lost
transient notices remain an accepted stale-presentation limitation, not a reason
for periodic observer recovery. Local clock interpolation never proves completion.

Focused developer verification after authorization must use production frontend
modules in actual browsers, real isolated NATS/Controller/backend and simulated
scientific input: one controlling browser plus at least two observers. Extend the
existing `test_connected_browser.py`/`.mjs` infrastructure with a focused workflow;
avoid rerunning unrelated presentation checks. Cover launch, activation, autonomous
completion, subsequent Experiment, explicit Stop/failure, termination/Release,
duplicate/coalesced notices, stale/unrelated identity, a notice during pending
readback, takeover/revocation, reconnect and an unavailable read. Assert displayed
authoritative transitions and request counts, not merely socket receipt. Verify
no observer command/continuation/readiness/synchronization demand, including a
pending operation resolving after revocation. Observe idle long enough to cross
the configured readiness interval without automatically repeating the one-hour run.

Extend `test_connected_storage.mjs` only for event-driven outcome/history updates
after control loss, no transfer/deletion replay and retained signature suppression.
Existing backend notification/reconnection and takeover tests remain valid:
`test_transient_notifications_follow_authoritative_changes_not_reads`,
`test_sdk_reconnection_notifies_existing_browser_without_monitoring`, and
`test_concurrent_takeovers_fence_new_work_and_explicit_view_only_relinquishes`.
Inspection found no explicit automated assertion requiring observers to ignore
general notices; that behavior lacks coverage rather than providing a passing
regression. Existing View Only mutation-refusal tests must remain unchanged.

No architectural blocker was demonstrated. At this assessment boundary ICC scope
review was required; authorization was subsequently supplied for the developer
implementation below. Collection observations do not justify StorageManager changes;
D464/466 audit, estimator recovery, D465, Q034 and CaBMI remain separate packages.

## Decision 461 live passive observation developer implementation

December 9 bounded correction, starting at
`35eb14f0d87548bbe4c9dcd8413a7f4e7a2e96e7`, preserving the eight preexisting
documentation modifications. Only `connected.js` and `connected-storage.js`
production code changed; no public interface changed.

The existing notice handler retains Controller/instance checks and uses the same
single-flight state refresh for either control mode. A notice during observer
readback now retains the existing coalesced follow-up. `reconcilePending(observe)`
uses its existing in-flight state as a completion promise so event readback waits
for an older generation's read before reconciling current outcomes. Exact result
correlation and connection/instance/generation fences remain. Observer reads do
not arm outcome timers or successful-command navigation. Scheduled reconciliation,
readiness and launch/start/Stop/Release continuations remain control-only.

Storage's existing outcome-signature transition may refresh read-only history
after control loss; transfer, deletion, selection and confirmation guards remain
unchanged. The special notice-to-outcome branch is consolidated into the existing
refresh/reconcile path, not a second observer mechanism. No framework/backend,
NATS, persistence, scientific runtime or synchronization change was necessary.

Focused developer verification uses `gui/tests/test_live_observation.py`/`.mjs`
with production frontend, backend, Controller and real isolated authenticated
JetStream, simulated camera input and actual headless Edge browsers. It checks
one controlling browser and two observers, launch/start, repeated autonomous
Experiments, explicit Stop, scientific failure, Normal Stop and automatic Release;
same-browser reconnect after an interrupted read, all-GUI absence during autonomous
completion, held-response/coalesced notice races and a pending launch outcome
crossing revocation. The latter changes only local uncertainty of an actual
accepted request; authority and its retrieved outcome remain genuine.

Idle measurement is continuous for 11.5 seconds with the supported readiness
setting at five seconds (default field separately checked as 60). Both observers,
including the revoked controller, send zero application requests. The controller
performs two readiness cycles: ten service reads, two state reads and two timing
readbacks. `LAB_COMMANDS`, `LAB_COMMAND_RESULTS`, `LAB_EVIDENCE` sequences and the
seven retained timing-evidence items remain unchanged during that interval.
This is not another one-hour test or a claim about arbitrary deployed workloads.
A duplicate burst during a held read produces one current read plus exactly one
follow-up; wrong Controller/instance notices produce no readback. Whole-workflow
request totals include deliberate test wire commands and bounded outcome waits,
not just automatic GUI communication.

The selected Storage browser regression covers `observer-recovered`, `recovered`,
`mismatched`, `view-only`, `delete-view-only` and `pending`: six scenarios passed
using existing controlled responses, including post-revocation correlated outcome
and deduplicated history refresh without another transfer/deletion. This is not
physical collection validation. Three existing real-backend regressions passed:
notification emission versus reads, SDK reconnection and concurrent takeover.
Final actual-browser workflow: one test method PASS in 73.954 seconds with clean
unittest teardown and no closing-transport exception. Storage: one method PASS
containing the six selected scenarios. Existing backend regressions: three methods
PASS. No skips in these executions; repeated developmental runs are not additional
independent coverage.

Commands (with `PYTHONPATH=src;gui/src`, installed Playwright module and
`LAB_SYNC_BROWSER_CHANNEL=msedge`):

```text
python -B -m unittest gui.tests.test_live_observation.LiveObservationTests -v
python -B -m unittest gui.tests.test_connected_storage.ConnectedStorageTests -v
python -B -m unittest gui.tests.test_backend.GUIIntegrationTests.test_transient_notifications_follow_authoritative_changes_not_reads gui.tests.test_backend.GUIIntegrationTests.test_sdk_reconnection_notifies_existing_browser_without_monitoring gui.tests.test_backend.GUIIntegrationTests.test_concurrent_takeovers_fence_new_work_and_explicit_view_only_relinquishes -v
```

Set `MICEBALL_STORAGE_SCENARIOS=observer-recovered,recovered,mismatched,view-only,delete-view-only,pending`
for the selected Storage run. Environment: Windows, Python 3.12.14, nats-py 2.16.0,
NATS Server 2.14.3. No hardware/deployed transport validation or independent audit.

The existing missed-notification orchestration regression was attempted but blocked
by obsolete `[data-setup-parameters]` at `test_session_preparation.mjs:101`; that
selector is also absent from the baseline production frontend. It is missing
regression evidence, not a pass, and was not repaired in this scope. New browser
harness assertions were corrected during development; initial sandbox attempts
were interrupted, not passed. An initial module invocation also discovered an
imported fixture class; it was stopped and the import changed to module form to
prevent unintended test discovery. Earlier browser closure with outstanding replies
logged backend closing-transport errors; the final harness waits for read replies
before closure, without changing excluded backend handling. Pre-correction source
reproduced the stale observer Session snapshot before the production fix.

Subsequent ICC independent validation, accepted audit and bounded closure are
recorded in the December 10 canonical evidence section. Missed transient
notices may still leave observers stale until another relevant notice, reconnect or
explicit refresh. No polling or new recovery mechanism was introduced; D461/Q031
were not closed by developer work alone; their subsequent bounded closure does
not imply complete GUI Unit 2 verification.

## Connected preparation and autonomous completion corrections (developer implementation)

The 2026-11-29 bounded correction reuses one launch-payload builder for Setup
feedback and submission. Missing Experimenter, Project, Animal, Session identity,
acquisition devices or required configuration cannot be described as ready.
The summary distinguishes complete local preparation from Controller admission;
after launch it presents accepted Session context and returns to preparation on
confirmed release. Generic service status remains in Services.

Controller-confirmed configured-duration completion is projected into the existing
informative Activity History with Session/Experiment identity, deduplicated by
Controller instance, Session and lifecycle sequence. No persistence, lifecycle
command, automatic retry or scientific authority is added.

Readback now fixes a newly observed executed attempt even when the GUI never saw
it running. This corrects the missing Prepare repeat action after short Experiments;
explicit repeat preparation still edits a separate working configuration, and
subsequent readback preserves it. Accepted Session settings remain fixed.

Device Validation duration already uses Parameters, a five-second page-local
default, positive-value validation, shared View Only enforcement and per-operation
capture. Those mechanisms are retained without another guard or connected
Validation execution. Independent validation and audit remain pending; this is
implementation status, not closure of Q030 or any deployment/hardware scope.

Developer verification: 41 focused JavaScript model/presentation regressions and
two rendered real-backend workflows passed, using disposable real NATS/JetStream,
Controller and existing service owners with simulated camera input. Both Protocol
and Free Mode cover incomplete/complete preparation, launch/release transitions,
autonomous completion without a GUI expiry command, navigation/poll deduplication,
repeat editing, fixed executed/Session values, ordinary Validation-duration editing,
View Only refusal, positive-duration validation, both themes and a narrower viewport.
Regression-first checks reproduced misleading readiness and terminal-first
readback leaving an executed attempt editable. These are developer checks, not
physical distributed deployment validation or an independent audit.

One immediate automated field fill during Take Over repaint was lost; incomplete
configuration remained unsent with Experiment launch disabled. The final workflows
enter preparation before handover and verify retained values afterward. Typing
through that repaint remains a physical-validation concern, not an established
physical-use defect or a corrected behavior claimed by this batch.

## Accepted global Administrator mode and synchronization defaults (Decision 451)

Decision 451 makes Administrator mode and its once-entered name client-wide across
navigation, with consistent header controls on Services, Storage and Parameters
and a mode/identity indicator elsewhere. Other browser clients are independent.
Preserve Danger Zone and per-operation confirmations, Controller ownership and
framework admission. Use a muted global reddish workspace tint in both themes
without recoloring panels or plots. Backend-owned synchronization defaults are an
accepted separate responsibility within existing catalog persistence. The user
has approved initial values for all eight settings as recorded in Decision 451;
they are not inferred from examples or claimed as validated tolerances. No independent validation or
closure is claimed by this architectural synchronization.

## Synchronization initialization clarification (Decision 451)

Initial synchronization values are now user-approved in Decision 451, not
experimentally validated tolerances. One backend-owned definition initializes
missing settings automatically, accepts installer Advanced Settings proposals,
and preserves saved administrative values. Replace the unresolved Parameters
notice with the bounded Administrator editor; this does not authorize runtime
reconfiguration or changing accepted Sessions. Independent verification is pending.

## Accepted administrative device settings (Decision 454; implementation pending)

Decision 454 classifies `frames_per_collect` as a device-specific technical
batching setting, editable only through the existing Parameters workspace in
global Administrator mode. Authoritative device readback supplies its actual
configured value; unavailable values must not be invented. Width, height and FPS
remain in the experimenter Experiment/Step editor. Ordinary overrides, including
retained reusable definitions, must not change administrative settings. Preserve
immutable accepted/executed configurations and active acquisition. Persistent
changes apply to subsequent Sessions, not global GUI synchronization defaults.
Device-configuration ownership and the supported durable mutation/restart path
were unresolved at the Decision 454 assessment. Decision 455 now accepts
AcquisitionNode-owned durable updates of its existing hardware file through
Controller/NATS only when unreserved, outside an active Session and free of
conflicting lifecycle work. Reuse the same Administrator Parameters controls and
Activity History, displaying saved and loaded values per node/device and deriving
restart-required feedback from their difference. Uncertainty requires authoritative
saved readback before another write; no automatic retry or restart. Normal node
restart applies saved settings. Generic consumers use adapter classification and
validation, not OpenCV-specific fields/defaults. Package C developer implementation
replaces Package B's temporary name-specific omission with classification-based
enforcement and saved/loaded Administrator Parameters. Dirty drafts retain their
original revision; uncertainty requires saved readback before explicit resubmission.
Independent validation and audit remain pending.

## Catalog correction boundary (Decision 452)

Decision 452 records normalized scoped uniqueness, simple catalog removal and
historical identity independence. Its bounded developer implementation extends
the existing catalog transaction, header mode selector, Setup disclosures and
personal reusable-entry controls. No scientific storage is part of catalog
removal. Independent validation, audit and closure remain pending; earlier partial
Windows evidence does not validate this correction.

## Accepted catalog, backend service and Parameters integration (Decision 449)

**Architecture accepted; implementation, independent validation and audit pending.**
[Decision 449](architecture_decisions.md#decision-449-gui-backend-installations-own-durable-catalogs-and-expose-one-contextual-parameters-workspace)
sets the permanent order to **Setup, Session, Experiment, Analysis, Storage,
Parameters, Services**. Parameters is always accessible; Setup, Step creation and
Experiment provide contextual **Edit Parameters** navigation to that one workspace.
The duplicate Experiment drawer is removed. Step-selected device settings are
immediately visible/expanded, with supported advanced settings accessible through
authoritative definitions, validation and available defaults, not fictional
capabilities, guessed resolved defaults or unsupported generic interfaces.

Each backend installation owns durable application catalogs outside replaceable
package files; browsers on that backend share them, while separate installations
remain independent without automatic synchronization. One backend per laboratory
deployment is recommended, not required. Projects own protocols and Session
Templates; the project is not a Session Template field. Preserve stable identities,
existing uniqueness and template editing rules, immutable saved Steps with
copy-based customization, optional pre-launch Session Template selection, and
fixed launched template/protocol structure and accepted Session configuration.
Permitted skipping, repetition and between-operation parameter edits remain within
existing constraints; historical accepted configuration and evidence are unchanged.

Services shows the GUI backend in the existing style with backend-sourced status,
actual host, relevant configuration and available catalog location. It is not a
Controller-managed scientific participant and gains no unsupported lifecycle
controls. Decision 448's unified page-local Activity History remains separate.
Catalog location/configuration and safe backup/restoration belong in the
[framework deployment guide](installation_and_deployment.md#gui-catalogs-and-backend-services-presentation-decision-449),
not an additional GUI locality warning. Decisions 447 and 448 retain their separate
scope/status; Session storage-destination selection is excluded.

Earlier implementation/closure descriptions below retain their historical scope.
In particular, contextual-only sidebar visibility and the Experiment drawer are
not the accepted target layout after Decision 449; this synchronization does not
claim that their replacement has been implemented.

## Unified Activity History (Decision 448; implementation pending independent validation)

Services consolidates consequential connected GUI actions into one informative
Activity History. Browser-local observation times are not execution timestamps;
local preparation, submission, pending/uncertain results and confirmed Controller
outcomes remain distinct. History survives tab navigation only; page reload may
clear it. Existing scientific lifecycle history, owner diagnostics and evidence
remain separate. No persistence or historical-retrieval subsystem is introduced.
The earlier browser-control-only presentation below is superseded by Decision 448,
not a requirement to retain competing action-history panels. The original Jetson
launch failure has not been diagnosed by this correction. Independent validation,
audit and documentation closure remain separate pending stages.

This document preserves ideas for future GUI discussions. It is not an
implementation roadmap or architecture decision record. Explicitly identified
accepted requirements are referenced below; other presentation ideas remain
proposals. Under Decision 426, GUI implementation belongs in the separately
packaged top-level `gui/` project in this repository, outside the existing
`lab-sync-acquisition` package and distribution.

## Consolidated usability improvements 1–6 (developer implementation)

The current batch retains new Project Primary Experimenter associations locally,
uses confirmed Controller ownership for View Only tint, simplifies named
administrative confirmations without replacing durable recovery authorization,
and presents browser-control outcomes separately from scientific Session history.
New Session preparation uses the local calendar date; accepted values and edits
survive polling/navigation and failed release. Ordinary configuration strings need
no JSON quotation marks. The shared editor retains an optional exact-character
representation for native-normalization-sensitive values, with the existing typed
configuration and serialization safeguards. See [input details and boundaries](../gui/README.md#connected-backend-integration-unit-1).
This is developer implementation, pending independent validation and audit; it
does not reopen prior closure or claim deployment validation.

The bounded validation corrections strengthen confirmed View Only workspace/header
tint in both themes, require fresh Administrator name entry in connected and demo
confirmations, and place retained Control activity history in a collapsed-by-default
disclosure at the bottom of Services. Recovery still requires an exact name match
to existing durable authorization. History uses the existing outcomes and available
timestamps; no additional records or persistence are introduced. These corrections
remain subject to independent validation and audit.

## Implemented browser-demo presentation (not framework integration)

**Connected-entry implementation update:** GUI Integration Unit 1 now serves this
shell from a separate Python backend using existing external NATS operations,
Controller-owned browser grants and authoritative Session/configuration/outcome
readback. The authorized presentation-preservation correction retains the original
shared presenters in both modes rather than replacing cards/workspaces. Connected
mode suppresses fixture initialization and simulated execution, binds existing
controls to the same backend and distinguishes local preparation from accepted
read-only values. Analysis, Storage, Services and scientific output surfaces remain
present with explicitly unavailable operational integration, not fictional outcomes.
See [connected setup and scope](../gui/README.md#connected-backend-integration-unit-1).
Unit 1 is CLOSED within its accepted software scope after independent full audit
PASS at `83ee000f885744e0486b5873acde5625a0d5b0d6`; see the
[evidence and remaining limits](validated_workflows.md#gui-integration-unit-1---software-scope-closure).
Later-unit functionality and hardware/cross-machine deployment remain deferred.

**Subsequent Unit 2 implementation:** Existing Services refresh and exact-target
maintenance bindings, Session Kill, timing-evidence and closeout presentation are
connected within the [developer implementation boundary](../gui/README.md#unit-2-developer-implementation-not-independent-validation-or-closure).
Independent manual validation and audit remain pending. This qualifies the
historical Unit 1 statement about unavailable Services integration, not its closure
or the remaining scientific/Storage/notification and deployment deferrals.

Slice 6, as corrected by the project owner, adds read-only availability
presentation for the four accepted operation categories. Scientific Validation
and operator interaction remain unpopulated; no new procedure, input, duration,
decision, acceptance/rejection outcome or application API is supplied or inferred.
Their concrete application definitions are deferred work, not architectural
blockers. Existing Experiment, Analysis, recorded-input and independent Device
Validation behavior remains unchanged.

The owner's navigation correction replaces hover/focus expansion with the
explicit top-left navigation toggle. Tab selection closes the unpinned menu,
and it stays closed until explicitly reopened. Outside click and Escape dismiss
it, keyboard tab navigation is retained, and pinned layout remains available.
The former pointerleave/suppression/focus-within interaction was removed rather
than masked by timing delays.

Slice 5 adds active **Device Validation** presentation under Decision 425, not
scientific Validation under Decision 428. A Validate button beside each selected
Experiment participant remains usable with editable, running or completed
configuration and opens Experiment. Browser-local fixtures show repeated synthetic
camera images, fixed sensor/position traces with update counters, actuator status,
or no visualization as appropriate. They do not activate hardware or create
scientific execution, recording, progression or preservation evidence.

**Historical demonstration implementation (superseded by the clarification below):**
Setup exposes the Device Validation maximum in seconds, without a default.
Its positive value is captured at simulated Session launch. Without it the demo
explains why activity cannot start; it does not run indefinitely or block ordinary
Session launch. Manual Stop Validation and the configured deadline return to the
normal Experiment view, leaving scientific records and recorded inputs intact.
The browser timer is presentation-only and may be delayed by suspension/throttling;
it is not physical safety enforcement. The last end reason is transient feedback,
not durable operational evidence. Unavailable/unsupported fixtures and unverified
concurrent use of a running device are explained without asserting real readiness
or interrupting the Experiment. Reverse-order conflicting demo starts are likewise
refused. Actual permission, compatibility, reservations, activation, cleanup and
deadline enforcement remain framework-owner integration responsibilities.

Decision 425's [accepted 2026-11-23 clarification](architecture_decisions.md#accepted-device-validation-maximum-clarification-2026-11-23)
instead places a general Device Validation section in Parameters, with a
GUI-owned, nonpersistent 5-second initial working value and "Applies to the next
Device Validation." Authorized edits during Sessions affect only subsequent
admissions, not running limits or accepted Session/Experiment configuration.
This bounded GUI/demonstration correction is implemented; independent validation
and audit remain pending. Connected Device Validation remains deferred.

Slice 4 replaces the one-click previous-result mock with native file/folder
selection for the existing ROI-identification and cursor-calibration Analysis
fixtures. No Experiment fixture currently declares recorded-input support;
normal Experiment execution is unchanged. Metadata selection is occurrence-local
and does not change status/history. Explicit simulated scientific-application
acceptance marks **Satisfied using previous recording**, distinct from **Executed**
and **Skipped**, without adding an execution attempt or scientific output.
Rejection preserves earlier status/results; input-outcome history is retained.
The existing protocol downstream-review proposal also retains this distinction.
The GUI copies filenames, available folder-relative paths, sizes and modification
timestamps only: it does not read/upload contents, fabricate absolute paths,
ingest data or establish suitability. Folder selection depends on browser support
and may omit empty folders. Cancellation leaves the prior selection unchanged.
Real recording resolution, suitability, scientific acceptance and processing
remain scientific-application/framework integration work.

Slice 3 demonstrates Decision 430's Protocol Mode and Free Mode within the six
existing tabs. Setup's None selection captures an absent protocol (JavaScript
`null`), not a fabricated definition. Mode and physical Session devices remain
fixed at simulated launch. Protocol Mode retains its fixed checklist; Free Mode
prepares independent occurrences from the existing application fixtures and shows
operation history, not a predefined sequence or completion requirement.
Capability compatibility is separate from readiness. Both modes reuse the same
Parameters, execution, attempt/result history and confirmed Stop mechanisms.
Browser-local attempt identifiers are not framework execution identities. No
scientific dependency policy is inferred from Free Mode history. New Validation
and operator-interaction examples remain deferred, as does
real scientific-application/framework integration; Slice 4 adds the bounded
browser-local recorded-input selection described above.

Slice 2 corrects animal selection using page-memory metadata: selecting an
existing or newly created example restores all supported summary fields; dismissing
New Animal leaves selection and metadata unchanged. Setup edits do not change
the active Session's captured animal identity. Nothing is durably cataloged.

Session Stop and Experiment Stop now first ask **Confirm Stop / Keep Running**.
Dismissal initiates no Stop, lifecycle change, history entry or escalation.
Confirmation alone invokes the existing browser-local Stop workflow; the later
blocked Stop, Cancel and Kill authorization previews remain separate and unchanged.
This records implementation only, not independent audit or slice closure.

The static `gui/` demonstration now presents Session, Parameters, Experiment and
Analysis as separate full-width views within the existing six-tab shell and themes.
This records presentation implementation only; accepted framework requirements and
the unresolved contracts below remain unchanged.

- Session retains its protocol checklist, selected-step details, history and local
  review simulation. Experiment steps show balanced template/current-configuration
  cards, followed by capability-grouped participant checkboxes populated from
  Setup-selected devices. One physical device has one participation state across
  groups; multiple providers are permitted. Concise required-coverage and other
  illustrative checks precede View / Edit Parameters and simulated Launch Experiment.
  Replacing modified working values with a template requires confirmation. Generic
  Experiment information/readiness cards, empty actions/output and redundant workspace
  navigation are removed; retained results and history remain in a compact disclosure.
  Modified-from-template wording is an ephemeral hint, not authoritative provenance.
- Parameters follows the single Session step selection, with no second step
  selector or participation controls. Collapsible timing and participating-device settings use explicitly
  fictional control definitions, not a universal scientific or SDK parameter schema.
  Working edits survive navigation and can be used without saving a template. New
  named personal Experiment templates are distinct from Session templates and
  immutable reusable scientific step definitions; laboratory references are not
  overwritten. Launch captures a separate read-only mock configuration. Preparing
  a repeat creates editable working values without changing earlier attempts.
- Experiment is a monitoring view: compact identity/status/duration information
  above a synthetic image on the left, two example plots stacked on the right.
  It has no launch button. Elapsed time is not measured; running progress is an
  explicitly indeterminate simulation, not scientific telemetry.
  Only a running example exposes the large red Stop Experiment control here, never
  in Session. It requests a local Normal Stop preview, not Kill. A pending flag keeps
  the existing mock run/configuration protected until explicit Complete stop simulation
  reuses local completion. No new canonical framework state or stop protocol is
  introduced. Results, configuration snapshots and output nodes remain intact;
  distributed cleanup and preservation remain explicitly unverified, including after
  the local stop scenario finishes.
- Analysis uses four equally sized output panels in a 2×2 desktop grid: example
  traces, image/selection interaction, numerical results/table and distribution.
  These are replaceable application-output examples, not required Analysis types.
  Existing result/review interactions remain in Session; no shell or algorithms
  are introduced.
- Both output views share one workspace-local expand/restore mechanism. Escape or
  navigation restores the layout without cloning or replacing output nodes. Local
  legend and example-selection state survives expansion and tab navigation. Theme
  changes recolor plot surfaces/axes/text, not the fixed trace data/colors or the
  synthetic image content, brightness or colors.

All configuration, templates, attempt snapshots and results remain page-memory
examples and reset on refresh. Demonstration duration, capability and participant
checks establish no Controller readiness, storage-capacity estimate, reservation,
scientific acceptance or execution authority. No NATS, hardware, persistence,
scientific processing, actual Experiment launch or framework integration is added.
The existing downstream review behavior remains a GUI design proposal, not an
accepted framework dependency policy. Production parameter definitions, template
representation and scientific-output transport still require authorized work.

## Accepted Functional Direction

**Status:** User-accepted architecture in Decisions 396-405, 409-418 and 424-432.
GUI/Analysis/Validation/visualization implementation is pending; Decision 424's
bounded framework metadata implementation and independent audit are complete/PASS,
with deployment validation and Q008 closure still pending.

- The GUI is a general-purpose framework client. The complete scientific workflow
  must be operable from the microscope workstation through a laboratory-network
  web GUI without cloud dependence. A separate Python backend process runs by
  default, not obligatorily, on the Controller computer; it uses external NATS,
  never Controller-internal shortcuts. Web frameworks/libraries remain unselected.
- Decision 431 adds Storage to Decision 425's historical six-tab layout; Decision
  449 supersedes only its order. The seven permanent tabs are **Setup, Session,
  Experiment, Analysis, Storage, Parameters, Services**. Navigation never
  interrupts operations. These are presentation boundaries, not lifecycle owners.
- One Session corresponds to one animal and may contain Experiments, Analyses,
  Validation and interactions. Successive animals must not require restarting
  GUI/services; existing closeout and resource-reuse obligations still apply.
- The application owns protocols and editable reusable templates. Steps may be
  scientific operations, Validation, preparation, annotations or review, not
  necessarily Experiments. Actual executed configuration is preserved independently
  of its starting template. Decisions 409-411 settle catalog and template rules;
  Decision 424 settles final accepted Session values and launch-time durability;
  Decision 427 settles protocol authoring, name-only association and reusable
  template defaults without a protocol snapshot/version requirement. Remaining
  detailed catalog/template representation stays in Q008.
- Analysis is lightweight, Session-scoped, and identified by `analysis_id`, not
  a fabricated Experiment. Execution success is distinct from scientific result
  acceptance/selection. Preserve completed valid results, including unselected
  results, and actual inputs/parameters. Discard incomplete failed/cancelled
  computational outputs without altering original inputs or earlier valid results;
  retain applicable operational evidence. New selections cannot rewrite completed
  operations. Application-specific
  dependency interpretation does not become a framework workflow engine.
- Scientific products from Experiments and Analyses share existing local storage
  and collection ownership. Results require no timestamps, fabricated Experiment
  identity or Experiment timing fields; acquired-data timing remains unchanged.
  Technical schema/invocation implementation is pending. Scientific calculations
  execute locally where data and
  resources reside, with an existing AcquisitionNode as the intended coordinator,
  not GUI/Controller calculation or a DeviceManager analysis scheduler.
- Commands follow GUI application -> Controller -> AcquisitionNode through NATS;
  selected visualization flows AcquisitionNode -> NATS -> GUI backend -> browser,
  without Controller payload relay or backend scientific calculation. Ingestor is
  not a visualization relay. Detailed schemas, recipient authorization, correlation,
  buffering and reconnect implementation remain pending; shared paths/overwritten
  PNGs are not the general result transport.
- Time-critical acquisition/closed-loop execution is independent of browser,
  Controller and network round trips. Framework services remain GUI-independent.

Decision 405 preserves the initial CaBMI use case: approximately two minutes of
imaging, local rapid Suite2p ROI identification, approximately 15 minutes of
baseline with those masks, inspection/selection of four neurons, neural-cursor
simulation and target T calculation, iterative calibration review, then local
closed-loop CaBMI. Imaging/baseline/closed-loop runs are candidate Experiments;
ROI identification, baseline calculations, neuron selection and target calibration
are Analyses. Operational tests remain Validation. This is not a mandatory protocol
or a specified Suite2p/CaBMI integration interface. Legacy GUI/MATLAB code is a
scientific/UX reference, not architectural authority. Decision 425 accepts selected
bounded scientific feedback, not general scientific streaming or large artifacts.

### Accepted Protocols, Templates And Recorded Inputs

Decisions 427/430 record the accepted reconciliation, not implemented functionality.
Experimenters create, edit, reorder, copy and save protocols from the existing
Setup tab using scientific-application-supplied operations. Protocol Mode
preparation selects a protocol and adjusts permitted optional steps/capabilities;
Free Mode preparation selects no protocol.
Scientific coherence belongs to the experimenter; no generic protocol execution
engine or automatic scientific dependency validator is required.

Session configuration retains the selected protocol name in Protocol Mode or
`None` in Free Mode, not a complete ordered protocol definition copied into every
Session. The owner explicitly supersedes
the earlier fixed-protocol-snapshot requirement; `protocol_plan` does not require
such a snapshot. Expected project-level protocol stability is not framework-enforced.
No snapshot/version-management system is required. Accepted Session values remain
immutable, externally readable and durably preserved under Decisions 291/424.
Session/Experiment configuration and execution evidence preserve actual configured
and performed work; later protocol edits cannot rewrite historical records.

#### Protocol Mode And Free Mode (Decision 430)

The mode is fixed at Session launch by the accepted protocol name or `None`;
`None` means no protocol association, not a protocol named "Free Mode". No separate
mode identifier is required. Decision 424's immutable accepted configuration,
external readback and authoritative durable launch confirmation remain unchanged.

For Protocol Mode, the scientific application fixes the ordered procedure at
launch. The active Session cannot replace its protocol, add/remove/reorder its
defined steps, or change their required/optional status or declared capability
requirements. Reusable protocols remain separately editable for future Sessions;
those edits cannot alter the active procedure. Permitted skipping, repetition,
recorded-input selection and pre-execution Experiment configuration remain
available. The Controller stores only the selected name, not the full procedure;
no mandatory persistent snapshot, version management or second protocol authority
is introduced.

Decision 460 narrowly qualifies the preceding name-only retention wording: retain
the minimal active procedure in accepted `protocol_plan`, occurrence associations
in Experiment descriptors and applicable standalone progression at Ingestor.
Controller mediates progression communication without mutable application history;
StorageManager preserves it in the existing Session Record. Reconnection uses
these accepted/owner-retained values, not current reusable catalogs, and performs
no automatic execution or advancement. This is not a complete reusable Protocol
snapshot or version system. Independent Decision 460 validation/audit remain pending.

For Free Mode, the experimenter selects supported application-supplied operations
during the Session, including order and repetition: Experiments, Analysis,
Validation and operator interactions remain distinct operations. Expose operations
compatible with the fixed Session device pool and applicable capabilities and
execution prerequisites. Device capabilities alone do not define scientific
operations. Respect multi-capability and distinct-device requirements; matching
does not prove technical readiness. Reuse existing lifecycle/readiness/preservation
mechanisms, not a Free Mode engine or automatic allocator.

Step presentation distinguishes **Executed**, **Satisfied using previous
recording**, and **Skipped**. A satisfied step may count as completed for protocol
progression without claiming new acquisition; skipping does not claim successful
execution or scientific outputs. Preserve actual input identities/provenance.
Processing existing data alone is Analysis, never a zero-device Experiment.
Accepted Experiment execution configuration is immutable from execution start.

This is accepted architecture awaiting separately authorized implementation, not
a description of the browser demonstration or evidence of functional validation.
Decision 429 reusable-step immutability, Decision 410 template editing and
Decision 411 historical integrity remain unchanged.

Decision 429 settles reusable scientific steps; this functionality remains
unimplemented. Applications maintain saved definitions with name, description,
configured scientific operation, required/optional status and applicable
capabilities. Display names remain distinct from scientific operation identities.
All saved definitions are immutable, including laboratory/application and personal
definitions. Customize by copying and editing the copy, leaving the original
unchanged. Blank steps and unsaved copies remain editable working steps.

Explicit reusable saving requires a name unique across the application's entire
saved-step collection, including different experimenters' definitions. Selection
includes shared laboratory/application definitions and the current experimenter's
saved personal definitions; personal steps are not automatically shared.
Uniqueness does not make other experimenters' personal definitions selectable.

One saved definition may occur repeatedly within or across protocols; each
occurrence is independently ordered and removable. Saving a protocol does not
automatically save working steps as reusable definitions. Creating or copying
saved steps must not silently change saved protocols or historical scientific
evidence. These rules do not change name-only Session association, introduce
snapshots/version management/provenance mechanisms or add a protocol engine.
Decision 428's operation distinctions remain authoritative.

Session templates supply reusable starting defaults, potentially protocol
selection, optional functionality, Session settings and preferred devices, not
execution authority. Final accepted Session configuration governs. Templates need
no immutable full protocol copies, new service or version mechanism; retain existing
template editing rules and no template-provenance requirement.

Decision 410's editable personal templates are distinct from Decision 429's
immutable saved personal steps; neither rule changes the other.

Match exact protocol capability identifiers to installation-time
`DeviceDeclaration.declared_capabilities`, never infer them from device type.
One device may supply several capabilities; multiple devices may collectively
satisfy requirements, respecting explicit distinct-device requirements. Sequential
steps may reuse devices; hardware-free steps need no capabilities. No GUI capability
catalog, automatic device allocation or resource scheduler is introduced.

Decision 428 requires each Experiment to acquire scientific data using at least
one participating data-acquisition device. Hardware-free protocol steps remain
permitted as non-Experiment operations: Analysis processes existing scientific
data, Validation is a distinct scientific validation operation, and operator
interaction is an experimenter action or decision. Their existing contracts
remain unchanged. Zero recorded outputs as an execution outcome are not zero
configured participants. No new deadline owner or Controller mechanism is added.

When supported by the scientific application, operators may select recorded inputs
from this Session, another Session or another project. Processing those inputs
alone is Analysis, not an Experiment; this qualifies Decision 427's earlier
recorded-input wording. The experimenter, not GUI, judges scientific suitability.
Preserve existing access, identity, provenance, readiness and historical integrity;
no universal scientific-input validator or historical Session reopening is implied.
The general recorded-input execution interface is missing, not defined here.

### Accepted Tab Interactions And Device Scope

Setup prepares experimenter/project/animal context, Session name/identity,
templates, editable Session values, storage information under existing owner
authority, device choices, readiness and launch. Installed nodes/devices remain
visible when offline/unreachable with explanations; installation membership is
not live readiness, and communication loss is not hardware failure. Reuse node
declarations/inventory, not a GUI registry. Controller confirms applicable
availability/readiness before Session selection/launch. Accepted Setup becomes
read-only after launch; after closeout it supports the next Session without restart.

In Protocol Mode, Session shows the application's fixed protocol checklist on
the left and selected-step controls on the right, including permitted
optional/repeated/revisited steps. In Free Mode, it exposes selection of supported
application operations compatible with the fixed Session devices; no protocol
checklist or new execution engine is required. The selected operation determines
Experiment type where applicable; edit duration/Experiment values before launch,
select participating Session devices with template-prefilled checkboxes, and use
Configure Parameters to navigate to Parameters. Non-Experiment steps have their
own controls/navigation. Keep Session status/readiness/notifications and applicable
Session Stop/Kill accessible; do not create a core workflow engine or mandatory
historical scientific browser.

Controller reserves whole AcquisitionNodes, not devices independently across
Sessions. Session inclusion selects individual devices; each Experiment selects
participants independently of recorded products, including outputless devices.
The experimenter selects actual devices before launch; final accepted identities
remain fixed throughout that Session in both modes; devices cannot be added during
an active Session. Manual or automatic replacement requires a
new Session. Required-device readiness
must be checked before each Experiment; an unavailable device blocks Experiments
requiring it, not unrelated Experiments, and does not necessarily end the Session.
Existing health/safety consequences remain authoritative. Decision 427 Slice 1
now scopes Experiment preparation/readiness/activation to explicit participants
and retains that scope through expiry/finalization; independent validation and
audit remain pending. See the implementation interfaces in `code_map.md`.
Apply Experiment overrides only to participants as appropriate; deselected devices
remain in the Session's node reservation. Parameters groups actual supported
settings by Session device independently of Experiment participation and
shares working values with any legitimate duplicate view. Executed settings are
read-only during the active Experiment.

Successful Experiment start navigates to Experiment: show identity/status,
elapsed/configured duration, progress, relevant feedback/notifications and Stop.
Completion leaves final status/results visible until the next Experiment; Session
permits subsequent preparation. Duration/capacity gates and autonomous expiry stay
under Decisions 394-395; runtime duration extension remains deferred.

Analysis presents the selected Analysis step's application-specific interaction,
controls and results according to actual state; with none selected, direct the
operator to select a step in Session. CaBMI examples do not mandate universal
Analysis types or widgets. Only one Analysis is active per Session; required
cleanup precedes another admission.

### Accepted Validation, Visualization And Closeout

Validation is selected-device acquisition into memory inside a Session, not an
Experiment or persistent test recording. Successful data acquisition without
reported errors suffices for the recording-function check. Allow manual Stop,
automatic Stop at a Setup-configurable maximum duration and applicable preview;
clean temporary activity without changing installation/reservations. Incompatible
device activation is prohibited; compatible use requires existing ownership and
isolation guarantees. Applicable operational evidence remains required.

Only experimenter-selected visualization streams transmit, initially one image
and up to two scientific streams; multiple traces in a plot may count as one.
Initial targets are approximately 1-2 fps previews and 5-10 scientific updates/s
where appropriate, not permanent limits or guarantees. Camera inspection belongs
to applicable Validation/operation presentation, not required Setup preview.
Optional bounded visualization must degrade/drop safely for slow/disconnected
viewers without delaying acquisition, storage, synchronization or local closed-loop
computation. No extra transport is authorized; full-resolution video is deferred.

Normal Session Stop coordinates active Experiment Stop with acquired-data
preservation, Analysis cancellation with incomplete-result disposal and confirmed
cleanup, and Validation Stop/cleanup before existing closeout. No relevant active
work means existing closeout. No separate lifecycle/cleanup authority is added;
emergency Kill, Stage A, intake finality, preservation, binding release and safe
retry remain unchanged. Early Experiment Stop permits another Experiment in the
Session; independent Experiment Kill is not required initially.

### Accepted Catalog, Configuration And Recovery Requirements

Decisions 409-413 and 424-425 govern these requirements; the GUI remains pending:

- The application owns an editable experimenter/project/animal/template catalog.
  Projects have one primary experimenter; another actual Session experimenter is
  recorded separately. Animals are project-local; cross-project copies are
  independent, without biological identity tracking across projects. Selected
  metadata enters authoritative Session history at creation and cannot be changed
  by later catalog edits. GUI catalog ownership is not scientific-history ownership
  and does not make Controller the scientific metadata owner.
- Lab templates are shared immutable references that experimenters may copy, not
  overwrite. Personal templates are owned, creatable, copyable, editable and
  overwritable by their experimenter. Copying someone else's configuration makes
  an independent copy by default. Before or after an Experiment, working edits
  may become a new personal template, overwrite an owned template or stay unsaved.
- Templates may concern Sessions or selected Experiment types; not every Experiment
  needs one. Reusable templates, working configuration, accepted execution values
  and immutable historical configuration are distinct. Completed Experiment and
  Session history cannot change with later edits; Experiments in one Session may
  differ. Templates prefill editable fields; experimenters may change values before
  submission. Only final accepted values matter: no template identity, provenance
  or comparison with defaults must be preserved. Whole-Session template
  reconstruction is not required. Detailed settings representation remains open;
  accepted Session-level configuration and later Experiment-specific configuration
  remain separate under Decision 424.
- Controller accepts Session-level metadata and configuration at launch. Accepted
  values remain fixed throughout that Session; GUI working edits and later catalog
  changes cannot modify them or historical Session records. Experiment-specific
  configuration may be prepared during an active Session under existing constraints
  and validation contracts without changing accepted Session-level values.
- Under Decision 424, successful Session launch requires authoritative confirmation
  that all accepted Session metadata and configuration are durably preserved through
  existing Ingestor/StorageManager mechanisms, independently of Controller memory.
  A Controller crash after successful launch must not erase them. Missing, failed
  or uncertain preservation is not launch success. An initial Session Record does
  not prove scientific finalization, Stage A or terminal preservation, collection,
  completion or release. Existing failed-launch cleanup and authorized write-recovery
  rules remain unchanged; no record repair/deletion or automatic recovery policy
  is added. Bounded implementation and independent Codex audit PASS at `5da9b35`
  are recorded in Q008; deployment validation and final closure remain pending.
  Reuse configuration readback and initial-record preservation; do not restart them.
- Browser closure, freezing or disconnection does not automatically interrupt
  Sessions, Experiments, Analyses or services. Reopening retrieves authoritative
  current state; lost connectivity implies neither success nor failure and cannot
  trigger automatic repetition. Backend restart permits reconnection without
  restarting Controller/services. GUI is not the sole holder of authoritative
  history or provenance. This is not a general service-restart/recovery policy.
- One GUI connection controls at a time; others may observe. A new connection
  offers Take Over or View Only. Takeover makes the previous controller read-only
  without its response; reconnect cannot restore superseded authority. Distinct
  browser identities pass through the shared Python backend's existing authorized
  NATS identity; backend prevents impersonation and Controller owns grants,
  observer permissions and enforcement. No per-browser NATS clients/credentials
  or general authentication infrastructure are required. Exact identity mechanism
  and takeover ordering remain implementation details under existing broker,
  request-correlation, Session-binding and deduplication guarantees.
- Reconnect retrieves Controller-authoritative configuration, lifecycle/operation
  state, control ownership, relevant device/service status and unacknowledged
  notifications, including work that continued while disconnected, without replay.

No project-sharing or general authentication infrastructure is introduced. Concrete
configuration schemas/control-grant implementation remain bounded technical work.
Existing lifecycle, provenance, deployment-local configuration, SessionConfig,
device configuration and node-owned
storage-root authority remain unchanged.

### Unapproved Approaches And Unresolved Contracts

Remaining implementation choices include concrete node-hosted Analysis invocation,
request/outcome and provenance schemas, installed-software integration, selected
NATS visualization schemas/buffering/recipient checks, bounded authoritative state
reads, browser identity/grant details, notification acknowledgment/history reads,
web frameworks and widgets. These choices must satisfy Decision 425 rather than
reopen accepted architecture or add a general scheduler, registry or recovery system.

See Q026-Q030 and Q008 in [open questions](open_questions.md) for execution and
interruption implementation, persistence/collection, acceptance/provenance, communication
and trust, presentation/deployment, and catalog/template persistence, identities,
transfer and Session/Experiment settings boundaries. The application protocol
editor is accepted under Decision 427; no template installation framework,
historical Analysis platform, generic workflow engine or broad online processing
is required. Decisions 019/021
continue to exclude GUI implementation and scientific analysis pipelines from the
core `lab-sync-acquisition` package and distribution. Decision 426 places the
separately packaged GUI project under top-level `gui/` in this repository; it does
not admit scientific analysis pipelines into the core. G4/G5 integration and
hardware validation are separate.

---

## Insufficient Storage Warning

**Status:** Accepted future GUI requirement under Decision 394; not implemented.

Before starting an Experiment, the GUI must clearly inform the experimenter when
available storage is insufficient for that Experiment's configured requirements.
Where known, identify the affected destination, required capacity and available
capacity. Use the framework's authoritative per-Experiment readiness result; the
GUI cannot bypass failed capacity readiness or substitute its own readiness
authority. Headless Controller operation is subject to the same framework gate.
No GUI functionality is implemented or validated by this documentation.

Decision 394's [accepted Expected size clarification](architecture_decisions.md#accepted-expected-size-and-adjustable-budget-clarification-2026-11-23)
adds automatic aggregate Expected size alongside Experiment timing, with individual
budget controls exposed for adjustments or missing material estimates. Empty
estimates, explicit fallback, retained working overrides, return-to-automatic and
stale-result refusal must use authoritative framework readback; estimates are not
capacity confirmation or runtime recording limits. Developer implementation is
present; independent validation/audit and physical deployment verification remain
pending. Preserve the existing Parameters
usability corrections and immutable executed records.

## Storage Tab

### Accepted Session destination selection (Decision 450; independent verification pending)

[Decision 450](architecture_decisions.md#decision-450-storagemanager-owns-approved-session-scientific-artifact-destinations)
adds StorageManager-owned approved scientific-artifact destinations, separately
from Decision 449's GUI catalogs and Decision 447's installation choices.
Storage Administrator mode displays the installation default and approved
alternatives with understandable names, owner-resolved paths and validation/
availability; it permits registration and safe disablement/removal subject to
historical bindings and outstanding obligations. Setup replaces arbitrary path
entry with approved selection, preselects the default and shows relevant
availability/capacity. After launch the accepted destination is read-only and
applies to all Experiments. Controller/NATS and StorageManager retain admission
authority; the GUI does not validate remote filesystems or redirect unavailable
destinations. Package B implements the connected selector and Administrator
management through Package A's existing Controller/NATS operations, with unified
Activity History and no browser-owned registry. Developer checks do not establish
independent validation, audit, operational deployment or closure for either package.

**Slice 7 browser-local presentation:** Storage now provides Collection, Delete
originals and History between Analysis and Services. Labeled fictional fixtures
exercise whole-Session bucket Add/Remove/drop and pending selection, separate
Experiment/whole-Session original-file deletion selections, and complete selection
reviews. Red is reserved for deletion; uncertain collection/verification uses amber
or neutral presentation. Manual deletion always opens confirmation and risky
selections require the explicit loss acknowledgment. Cancel/Escape/dismissal do
nothing; proceeding reports no request and no collection/deletion, preserving all
fixture records. Unknown capacity, size, counts and transfer metrics remain
unavailable. Search/default 30-day completion-based history and cooperative owner/
existing administrator-mode visibility are presentation only. Controller readback,
request enforcement, exact-target/local-safety admission, execution and durable
evidence remain unconnected Q034 dependencies; this slice does not validate or
close framework Storage functionality.

**Status:** Accepted requirements under Decisions 431-432; not implemented or validated
by this synchronization. The browser-demo implementation descriptions above
retain their historical six-tab scope and do not establish Storage functionality.

Decision 431 added Storage as the seventh permanent tab. Decision 449 now orders
the tabs **Setup, Session, Experiment, Analysis, Storage, Parameters, Services**,
superseding only the earlier navigation placement. Storage handles
scientific-data collection, recording management and collection history. Services
continues to own the presentation of service health, readiness, dependencies and
administrative operational controls, not scientific-recording management.

Decisions 432-433 fix ownership to the experimenter name supplied at Session
launch and retained in immutable accepted metadata under Decision 424. Ordinary
experimenter Storage requests require matching recorded ownership; GUI-selected
administrator mode permits access to all Sessions, including those with missing
or ambiguous owners, subject to unchanged scientific-data safety requirements.
Historical ownership is not inferred or fabricated. Controller enforces these
functional rules independently of GUI visibility.

Shared GUI/backend clients convey the selected experimenter name and
administrator mode with applicable Controller/NATS Storage requests. NATS
`client_id` is routing information, not human identity. This is cooperative
laboratory access separation, not authenticated access control: impersonation is
possible and explicitly accepted. Do not introduce user accounts, passwords,
login screens, authentication tokens, administrator credentials, privileged
deployment identities or new authentication services for it. Administrator mode
does not bypass warnings, explicit destructive-action confirmation, preservation
or local-safety checks, or replace separate service-specific authorizations.
The request-context integration and Controller enforcement remain unimplemented
by this documentation synchronization; existing presentation modes are not proof
that the backend behavior is operational.

### Collection selection and outcomes

Provide expandable Sessions, Experiments and recordings, a collection-selection
bucket, and drag-and-drop and click selection. **Collect everything pending**
populates the bucket only; the explicit **Store** action initiates collection.
Collection remains whole-Session only, even when individual recordings are shown.
Individual-recording collection remains deferred. Apply existing independently
verified eligibility/availability under Decision 364; selection cannot bypass it.

Present independent results for multiple selected Sessions, progress, verification,
preservation results, capacity and searchable history. Controller coordinates;
StorageManager retrieves, verifies and preserves using existing mechanisms.
Artifact bytes never traverse GUI, Controller or Ingestor. Capacity displays do
not replace authoritative checks or Decision 394's per-Experiment admission gate.

### Original scientific artifact deletion by Experiment or Session

Decision 434 replaces the earlier recording-level deletion selection. Operators
may select one or more Experiments or an entire Session. Existing Session ->
Experiment -> ArtifactManifest relationships resolve the exact original
scientific files on AcquisitionNodes, including applicable timing/index artifacts.
One manifest remains one file. No logical recording identifier or membership
mechanism is required; do not infer scientific associations or deletion targets
from broad filenames/directories. Missing or uncertain targets remain explicit.

Manual deletion is permitted before or after StorageManager collection and does
not require successful collection or verification. Require warnings, explicit
selection and confirmation and local safety checks. Whole-Session selection now
expressly selects that Session's original scientific artifacts; it is not directory
deletion or implicit selection of other Sessions. Manual deletion is not collection
or preservation success. Collected global copies, historical Session/Experiment
metadata and preserved evidence are never deleted by original-file deletion.

Conditional post-collection deletion remains optional and unchecked by default,
with explicit Experiment/Session selection, successful whole-Session collection,
required verification, durable preservation evidence, exact-original coverage and
local safety. Failed or uncertain collection/verification/preservation cannot
grant deletion permission, and collection success alone is not authorization.
Deletion failure does not invalidate independently successful collection. Both
policies use the same exact-target LocalStorageManager mechanism.

Controller coordinates authorized requests. LocalStorageManager on each
AcquisitionNode performs deletion; StorageManager establishes applicable
preservation status; GUI presents authoritative outcomes. Use exact Session,
Experiment and artifact identities, reject unsafe active/recovery-dependent
targets and durably retain
required deletion evidence. Do not add an allocator, cleanup policy or transfer
engine, or equate device cleanup with scientific-original deletion. Do not add a
separate list of undeleted Sessions; use authoritative artifact information and
deletion outcomes. Decision 433's cooperative access rules remain unchanged.
Storage GUI implementation and detailed warning presentation remain deferred;
no Experiment/Session deletion is implemented by this synchronization.

Deletion does not require permanent archive closure or implicitly request it.
Decision 362's separate explicit closure authorization and immutable closed
archives remain authoritative. Decision 432 supplies the separate local durability
and framework-evidence contracts below, without reopening Session intake/archives.

### Durable deletion outcomes and explicit retry

Before deleting any original file, LocalStorageManager durably retains the stable
operation identity, authorization, original Session/Experiment/artifact identities, exact
targets, policy and eligibility confirmation. Actual per-file outcomes are durably
recorded for restart reconciliation; this is not another scientific archive or
general-purpose database.

Preserve confirmed partial outcomes and show **Missing — deletion unconfirmed**
when a file is absent without confirmed deletion evidence. Duplicate delivery must
not initiate another destructive operation; a lost reply is not success.
Cancellation cannot undo completed deletion. No automatic retry occurs after
restart. Explicit retry uses a new linked operation identity, renewed authorization
and safety admission, and only exact originals confirmed to remain. Previously
confirmed deletions are not repeated.

Outcomes use LocalStorageManager -> AcquisitionNode -> NATS -> Ingestor -> existing
framework evidence preservation -> StorageManager monthly archive. The envelope
has `session_id=None`; the payload retains original Session, Experiment, artifact,
operator, operation and outcome relationships. Reuse journal-before-ACK,
deduplication, preservation confirmation and monthly archival, with evidence
identities distinguishing identical redelivery from later observations/retries.
Physical deletion, local durable recording, publication, durable intake and
permanent archival must not be conflated. Closed Session archives remain immutable;
no separate StorageManager deletion-history database is introduced.

### History visibility and remaining contracts

Use a default 30-day visibility window for successfully collected Sessions,
measured from confirmed collection completion. Pending, active, failed, incomplete
and unresolved collections stay visible regardless of age; older successful
collections remain searchable. This is a display filter, not data deletion.

Reuse existing saved-Session enumeration, records, manifests, collection outcomes
and preservation mechanisms. Authoritative Session, Experiment, artifact,
collection, capacity and deletion-history readback uses Controller-mediated
interfaces with authoritative ownership filtering. Q034 remains OPEN for concrete
readback/target resolution, identity/authorization integration, local record/safety,
interruption/retry, framework evidence and GUI implementation plus independent
verification. Decision 433 resolves the former operator-identity architectural
blocker; cooperative request-context implementation remains pending. These
requirements now use Decision 434's Experiment/Session deletion scope, which
resolves the recording-membership blocker without introducing a grouping
mechanism. These dependencies do not reopen Decisions 432-434's accepted policies
or introduce a registry, permanent GUI database, service or lifecycle authority.

## Services Tab

### Browser-local presentation implementation

The static demo now provides a full-width continuous configured-service list with
whole-row pointer/keyboard expansion, inline service details and expandable warning
history: latest three by default, Show more / Show less in normal page flow without
an inner scroll container. The three decorative standalone obligation, startup-guidance and readiness
panels are removed; useful service-owned context remains in expanded rows. All reports
are explicit fixtures. A local refresh does not update confirmation timestamps or
infer readiness, recovery, archival preservation or failure from communication loss.
Notification history reuses the existing demonstration notifications and acknowledgment
path; acknowledgment retains history and never resolves the represented problem.

Per Decision 415 and the user's explicit clarification, administrative controls remain
hidden in Experimenter mode. Administrator entry has a Danger Zone confirmation;
returning is immediate. Mode is not authorization. Administrative buttons expose only
operation-specific risk/scope previews, not executable commands or invented recovery
procedures. Session's prominent red Stop control is beneath protocol steps; no outcome
selector is exposed to the experimenter. Its fixed blocker scenario is presentation-only;
only a reported blocker offers a separately warned Kill preview. Timeout/unknown
does not enable escalation. Cancel leaves the local run unchanged. These previews
add no lifecycle protocol or framework validation claim; Q030–Q033 stay open.

Administrator expanded rows offer orderly Stop Service before any Kill escalation.
A separate Shutdown Framework action retains whole-framework scope. Confirmation,
pending local progress and participant-level fictional reports remain distinct. Only
a blocked participant offers explicit service-specific Kill authorization; unknown
or ineligible outcomes do not. Other participant outcomes and all service reports,
results and obligations are retained. These previews do not implement dependency
ordering or establish real shutdown, forced termination or preservation. Decision 314
already accepts independent service-owned maintenance; GUI integration remains pending.

Stop-report fixtures no longer branch on service identity. All configured services
share the explicit blocked example; tests supply successful, failed and unknown
outcomes for each service. Decision 315's retained blocked-attempt requirement for
Kill remains authoritative: terminal failed examples require assessment, not an
invented new forced command. No automatic Kill or transport integration is added.

The Session/Parameters/Experiment presentation described above is retained. References
to devices outside the Session set are warnings/removable references, not selectable
Experiment devices. Services uses the same six-tab shell and light/dark styling.

### Accepted functional direction (integration remains pending)

**Status:** Accepted functional requirements in Decisions 414-418, 423, 425 and 441,
with layout qualified by Decision 431. Bounded Unit 2 bindings are implemented as
noted above, not independently validated/audited; broader Services and notification
integration remains outstanding. Detailed widgets, layouts and technical contracts
remain implementation work under Q030-Q033. Q031's architectural freshness
contract is resolved by Decision 441; Unit 2's bounded developer implementation
is recorded above, with independent validation/audit pending.

A permanently accessible **Services tab** shows all configured framework services
for inspection, startup guidance and existing administrative operations. This
implements Services within Decision 431's seven-tab layout, qualifying Decision
425's historical six-tab layout; it does
not become a service/process owner.

### Readiness and startup guidance

The tab must provide the following accepted readiness and guidance behavior:

- Display configured services, their current or last-known readiness, and the
  timestamp of the most recent confirmed status. Distinguish historical reports
  from current confirmation and unknown/unconfirmed availability using existing
  readiness terminology, not new service states.
- Identify missing dependencies and explain which operations cannot proceed and
  which remain available.
- Explain which services need to be started and suggest a startup order where
  known; do not invent an order where the accepted contracts do not specify one.
- Let users request readiness checks, distinguishing technical readiness from
  local stop-readiness survey results and actual closeout blockers.
- Clearly state that services start independently: the GUI does not launch
  services or control operating-system processes.
- Distinguish each service's connected, reconnecting/disconnected, restored and
  unknown connectivity under Decision 423. Transport restoration does not imply
  lifecycle replay, successful prior publication, readiness, cleanup or
  preservation. This is an accepted future presentation requirement, not
  implemented GUI functionality or a new service lifecycle state.

Decision 461 qualifies the earlier 10-second default: assess readiness at a
configurable default interval of **60 seconds**, only for the controlling GUI;
relevant incoming framework information updates affected presentation promptly.
Distinguish current confirmation, stale/last-known reports, unknown availability
and confirmed problems. Do not keep a disappeared service labeled currently
confirmed available when checks can no longer establish availability. Decisions
284/328 remain authoritative; announcements alone do not implement proactive
disappearance detection. Decision 441 resolves Q031's freshness contract: use
existing authoritative readiness/dependency evidence, keep failed/timed-out/invalid
checks unknown and last-known reports historical, and prevent older replies from
replacing newer observations through existing correlation/ordering. Communication
loss alone does not establish unreadiness or a problem. GUI status cannot override
Controller admission, maintenance restrictions or service-owned readiness.
The bounded Unit 2 implementation remains pending independent verification.
No heartbeat, registry, monitoring service,
additional persistence, lifecycle states, automatic recovery or guaranteed
detection latency is authorized.

### Shutdown, authorization, and outstanding obligations

Selectable trust-based administrator mode hides administrative controls from
ordinary experimenter mode, without passwords or login infrastructure. It prevents
accidental action, not unauthorized access as a security boundary. Mode selection
is neither operation authorization nor satisfaction of technical prerequisites.
Do not introduce authentication, role management or framework authorization
infrastructure. Accepted controls expose existing Stop/Kill/Cancel, framework
shutdown and supported recovery/abandonment operations:

- Provide access to existing orderly shutdown and administrator-authorized kill
  operations, with clear separation between readiness checks, ordinary cleanup,
  preparation, and confirmed operational retirement.
- Display the services included in the requested shutdown, initial local survey
  results, and each service's actual progress and confirmed outcomes as Controller
  coordinates closeout. Use existing `blocked`, `failed`, and `completed` attempt
  outcomes, explain blockers, and never present missing confirmation as success.
- Require explicit administrator authorization for each blocked service's Kill;
  authorization for one does not authorize another. A separate **Kill** button
  per service is a presentation proposal, not a mandated widget.
- Allow administrators to decline forced termination while preserving actual
  outcomes; explain that already stopped services will not automatically restart.
- Warn about dependencies, affected scope, unresolved obligations, and forced
  termination consequences, including possible loss of unpreserved scientific
  data or runtime evidence. Successful forced retirement does not confirm that
  unresolved cleanup or preservation obligations succeeded.
- Display unresolved obligations from previous operation attempts to all
  experimenters, within the accepted service-owned boundaries below.

Ordinary experimenters retain applicable normal Session/Experiment operations,
including established Stop/Kill controls. Session Kill differs from service Kill,
framework shutdown and administrative recovery. Its active-Experiment consequence
follows Decision 365. Decision 425 resolves the initial GUI requirement: no
independent Experiment Kill is required; Q033 retains only deferred future scope.

### Operator-facing recovery guidance

**Status:** Accepted requirements under Decision 416; detailed presentation remains
unresolved. Within Services, provide the following distinctions:

- Group unresolved obligations by responsible service and show which recovery
  actions are supported, unsupported, or not yet established. Distinguish work
  already proven complete from work for which a potentially safe procedure exists.
- Display known facts, uncertain conditions, affected resources/scopes, operational
  consequences, and current prerequisites from service-owned assessments; do not
  invent a technical assessment when information is unavailable.
- Let an administrator explicitly authorize a supported attempt for a particular
  obligation, leave it unresolved, or abandon it. Explain that authorization
  permits an attempt, not guaranteed success or unrelated work, and that leaving
  unresolved differs from abandonment. Abandonment does not prove cleanup,
  resource safety, recovery or deletion.
- Show the administrator choice, actual attempted actions, confirmed outcomes,
  remaining obligations, and evidence-preservation warnings separately. Publication
  or command acknowledgment is not recovery success or confirmed archival.
- Explain that partial artifact preservation and device/resource cleanup are
  independent actions: success in one does not establish success or safe reuse in
  the other. Keep existing service-specific kill authorization and forced-action
  warnings separate from recovery authorization.

Decision 416 accepts these GUI requirements within Q024-B Decisions 339-346's
existing framework recovery boundaries. The GUI remains a client: services own technical assessment,
immediate prerequisite/safety checks, and authorized execution through existing
interfaces. These ideas define no detailed control behavior, command schema,
automatic recovery, data deletion, process supervision, or new recovery authority.
Unsupported procedures and broader application recovery remain undefined/deferred;
the GUI must not present them as available operations.

### Architectural boundary

Existing accepted contracts separate GUI interaction from Controller coordination
and service-owned cleanup (Decisions 001-002, 305, and 314). Decisions 284, 295,
and 320-321 define readiness interpretation, independent startup, and dependency
behavior without automatic interrupted-work recovery. Decisions 308-311 and
315-316 preserve explicit authorization, truthful outcomes, and unrelated scopes;
Decisions 325-326 establish progressive shutdown, service-specific authorization,
and two-phase closeout. Decisions 332-338 establish narrow service-owned reporting
and administrative abandonment; Decisions 339-346 accept Q024-B's service-specific
operator-authorized execution boundaries; their supported framework implementation
is independently validated and audited after correction in W039. The newly
accepted GUI controls themselves remain unimplemented and unvalidated.

Decisions 414-418 and 425 accept the GUI requirements identified here; widget
details beyond the accepted layout remain implementation choices/proposals. They
do not change existing
service states, lifecycle behavior, startup or recovery policy. No GUI implementation
or validation is claimed; Q019 is closed in W050 while Q024 and other open
questions retain their existing status.

### Accepted Operational Warnings And Session History

Decision 425 replaces automatic resolution-based notification removal with
operator acknowledgment, qualifying Decisions 417-418. Both warnings and errors
show severity, source, description and occurrence timestamp and remain visible
until acknowledged. Controller owns notifications and acknowledgment state across
reconnection; the GUI cannot override it. The persistent bottom-left indicator
across all seven permanent tabs shows current unacknowledged notifications,
distinguishes severity and opens details; Session/Experiment views show relevant
notifications.

Acknowledgment removes a notification from that indicator, not historical Services
evidence. It proves neither underlying resolution, service recovery, deletion,
authorization nor permission to resume unsafe operations. Do not automatically
remove notifications on inferred service recovery. Existing health monitoring,
readiness, safety decisions and restrictions are unaffected; a service problem
alone is not canonical Experiment failure and GUI cannot terminate operations.
Decision 418's reviewable Session-associated history in Experiment/Run remains
available independently of acknowledgment and Services history access.

Reuse Controller, service evidence, Ingestor and StorageManager. Notification
delivery/correlation, acknowledgment reconciliation and historical readback remain
implementation work in Q032; persistence alone is not a completed query interface.
No GUI warning database, duplicate archive or automatic-resolution subsystem is
authorized. Presentation minimization cannot replace Controller acknowledgment.

## Session Closeout, Collection, and Archived Evidence

**Status:** Historical presentation proposals. Decision 431 now accepts the Storage
tab and whole-Session collection selection/history; Decision 434 replaces the
earlier recording-level deletion with Experiment/Session selection. Other
proposals below remain proposals unless separately accepted.
The historical table/dropdown suggestions do not replace the accepted bucket and
explicit Store interaction. No implementation or validation is claimed.

The future GUI could:

- Present Normal Stop and separately operator-authorized **Kill Session** distinctly
  from service-level Kill and operational framework shutdown. Explain partial
  preservation, possible data/evidence loss, and unresolved resource-safety
  conditions; authorization is not proof of successful cleanup.
- Show actual participant progress, elapsed time, the last confirmed progress,
  and unresolved conditions, never treating missing confirmation as completion.
- Distinguish Stage A acquisition preservation/Session completion from later
  Stage B collection-evidence preservation and permanent archive closure. Explain
  that killed Sessions retain a partial archive open for later collection.
- Provide a future dropdown or multi-select table of saved Sessions that may need
  scientific-data collection, showing Session identity and lifecycle status,
  including `completed`, `failed`, and `aborted`. Operators could select one or
  multiple confirmed eligible and available Sessions for collection without automatic collection or restoration of
  their original bindings. Proposed collection labels are not collected, partially
  collected, fully collected, failed, or unresolved; these are future presentation
  ideas, not accepted backend states or definitions; no detailed mapping of these
  presentation labels is defined here.
  Display actual retrieval, verification, and evidence-preservation outcomes
  separately from acquisition. This feature is not current Q019 implementation
  or an accepted GUI requirement.
- Add a future **collection-availability column** to that table, distinguishing
  Session eligibility from whether collection can currently proceed and explaining
  why it is unavailable or requires recovery. Reflect Decision 364's accepted
  backend distinction: scientific-file defects alone do not block collection
  attempts, unconfirmed preservation information requires existing authorized
  recovery, and permanently closed archives cannot accept further collection.
  This is future GUI functionality, not current Q019 implementation or a new GUI
  contract; retain lifecycle/collection-status displays and multi-selection.
- In the future table, keep unavailable Sessions visible but disable their
  selection controls. Display a reason explaining why collection is blocked for
  each unavailable Session. This proposed GUI behavior reflects the accepted
  backend selection boundary; it is not implemented GUI functionality in Q019.
- Present future collection scheduling only after the relevant Q021 architecture
  is accepted. No scheduling policy or command contract is defined here.
- Explain missing/incomplete/corrupted files and guide manual recovery within
  supported service-owned contracts. Unsupported procedures remain undefined;
  evidence-persistence interruption must not be presented as authority to replay
  artifact transfer or rewrite a permanently closed archive.
- Offer archived evidence viewing by Session or date for operational inspection.
  This proposal is not a general historical scientific-artifact browser; the
  active-Session requested scientific results accepted in Decision 404 are a
  distinct scope, with delivery details still unresolved. Artifact
  metadata is not artifact bytes; NWB conversion and Cheaha upload remain separate
  later processing stages, not newly specified GUI execution mechanisms.

Decisions 356-365 accept the framework boundaries. Decision 431 subsequently
accepts the Storage subset described above, not every historical presentation idea.
W041-W049 backend slices are complete; overall Q019 software integration validation
is complete in W050. GUI integration remains pending; the accepted Storage direction
is no longer merely a future idea. Decision 364 accepts StorageManager enumeration
from existing persistent directories/records and Controller-coordinated operator
selection, with independent eligibility validation for each candidate, not these
GUI presentation ideas or unresolved collection-status semantics. These historical
proposals add no commands, lifecycle states, recovery authority or requirements
beyond the separately accepted Storage direction. Closing the GUI remains distinct from
both Session closeout and operational framework shutdown.

## GUI Closure Versus Framework Shutdown

**Closing the GUI and shutting down the operational framework are separate actions.**

Browser-local Slice 1 now provides a simulated Setup launch that captures a
detached application-owned Session context (Decision 430): protocol occurrences,
order, inclusion/capabilities, identity, Session values and physical device pool.
Execution views use this context while Setup remains editable for future work.
Launch does not start an Experiment or establish Controller acceptance,
reservation or persistence. One active context is supported until reload; prior
illustrative results/attempts remain demonstrations. This is not framework
integration, independent validation/audit or closure of the wider GUI work.

This distinction is already accepted by Decisions 304 and 314: operational
services have GUI-independent lifetimes, and GUI closure is separate from
framework shutdown. The future GUI should communicate this distinction clearly
to administrators, avoiding the assumption that closing the interface
automatically terminates the operational framework. Its presentation remains
part of the proposed GUI design, not an implemented feature.

## Contextual Parameters and mouse-date correction

**Historical implemented presentation:** Decision 449 supersedes the contextual-
only sidebar and duplicate Experiment drawer described below. Its replacement is
pending implementation; prior correction and closure evidence remains unchanged.

Parameters is hidden in the sidebar by default. The existing Session View / Edit
Parameters action reveals it and opens the selected Session operation. Return to
Session or navigation to another main section hides the contextual entry without
clearing working values; the existing immediate working-edit contract is unchanged.
There is no Parameters editor or parameter store in Setup. Its other independent
disclosures and Expand All / Collapse All remain on one page; multiple sections
can stay expanded, preserving configuration values and validation state.
Parameters remains an internal tab; its contextual sidebar visibility qualifies
the always-visible navigation descriptions above, without changing authority.

Experiment places Show Parameters directly below Back to Session. Its right-side
read-only drawer reads the existing prepared active-Session configuration or fixed
executing/executed attempt, filters fields by participating devices, and never
creates defaults to fill missing information. Missing configuration is explained.
The existing Experiment rendering lifecycle refreshes drawer content and source
labels during Stop/completion transitions while preserving the user's visibility
choice, button text and `aria-expanded` state.
The earlier empty drawer omitted prepared Session working values and depended on
executed attempts or an unrelated Setup store; that binding/store was removed.

Animal birth dates, Session calendar-date displays and saved-Session recording-date
metadata use YYYYMMDD. ISO dates remain unchanged in underlying models. Native
calendar inputs retain platform picker/validation behavior and show an adjacent
canonical YYYYMMDD readout because their editable visual format is browser/OS
controlled. Service events, completion timestamps and file/audit times are unchanged.
Storage History accepts both displayed YYYYMMDD and existing ISO-date searches,
retaining ordinary search/filter behavior and stored date values (Decision 431).

This is browser-local presentation, not authoritative framework integration. No
Controller, scientific execution, service/NATS contract or configuration authority
changed. Investigation found that explicit Session failure information can
distinguish confirmed Session failure from connection loss; disconnection,
unreadiness or command failure alone does not establish a service crash. No
general severity-classification system or critical-alert implementation was added.

Existing Protocol Editor Cancel behavior was verified; no Back/Exit button was
added. Copy to Edit worked in the tested environment. The reported cross-machine
editing restriction was not reproduced, so no universal resolution is claimed.

### GUI usability closure evidence

**CLOSED within this browser-local usability scope** after owner visual approval
and final independent re-audit PASS. This does not close wider GUI integration,
deployment or framework milestones. Decisions 425-426 and 431 retain their
ownership and packaging boundaries; no new architectural decision is recorded.

- Initial independent audit of `3973cd5df6a7eeec1f42381b50276886b9164b17`:
  **FAIL**, P2 canonical-date History search and P3 drawer visibility/stale source
  label. Both received bounded corrections using the existing date helper and
  Experiment rendering lifecycle.
- Final independent re-audit of `d1718b4ccf81e627feea74ae274eafef7547b29b`:
  **PASS, no confirmed P0-P3 findings**. Local Git inspection confirms this is the
  direct child of the initial audited commit and the implementation HEAD before
  these documentation edits; neither reference establishes publication or includes
  this later closure documentation.
- Developer implementation verification reported 58 focused JavaScript tests and
  17 GUI shell tests passing, plus focused browser checks. The separate final
  audit reported 63 focused JavaScript tests, 17 shell tests and 48 additional
  independent assertions passing. These are distinct reported evidence sources,
  not tests newly executed for closure.
- Reported final browser checks covered both failures and relevant regressions,
  both themes and a 900px viewport in the Windows in-app browser, with no captured
  warnings/errors. The audit reported `git diff --check` passing.

Limits: verification exercised the static demonstration, not live framework/NATS
execution. Cross-browser/platform behavior and exhaustive concurrency/interleaving
coverage remain unverified. The earlier 600px overflow observation was below the
existing 720px shell minimum and was not classified as a new regression. The
cross-machine Copy to Edit report remains unreproduced. No fully deployed or
end-to-end integrated GUI is claimed. Documentation-only closure reruns no tests,
browser validation or independent audit.
