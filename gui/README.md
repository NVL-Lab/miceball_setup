# Miceball GUI

## Bounded observation closure (December 10, 2026)

Decision 461 is CLOSED within its independently validated/audited software scope,
including event-triggered passive readback and controlling readiness cadence.
See the [evidence and limitations](../docs/validated_workflows.md#december-10-2026---consolidated-bounded-closure).
Earlier D461 developer-stage pending labels are historical, not current blockers.
This does not establish complete GUI Unit 2, Activity History extension or general
deployment qualification; D465 and other packages retain their existing status.

## Ordered Protocol applicability (Decision 463; developer implementation)

The application backend enforces included Step order for execution, recording
satisfaction, optional skip and reassessment confirmation. Controller remains the
lifecycle/communication authority. Current fulfillment derives from accepted
procedure, execution outcomes and minimal applicability metadata retained by
Ingestor and preserved in the existing Session Record.

Successful upstream repetition or recording change/clear/skip undo makes previously
fulfilled downstream Steps require reassessment. Confirm Step restores applicability
without another Experiment; historical scientific facts and inputs remain unchanged.
Current identity references, not execution-history copies, establish dependencies.
The existing duplicate-proof map also retains an original-submission hash so retries
do not recompute an old action against a new applicability context.

Historical entries without predecessor-applicability metadata retain their scientific
facts; the application does not invent prior approval for a nonempty predecessor
prefix. Explicit reassessment can establish current applicability without rerunning
science. No deployment data migration or historical rewriting is performed.

Connected presentation distinguishes completed/recording (green), skip (grey),
reassessment (orange) and blocking with the preceding Step. Confirmation shares
the existing full-width action row. File navigation remains node-local metadata-only,
with an up-arrow and explicit bottom pagination. Open Protocol capability pickers
refresh from new inventory without recreating the Step. Free Mode, passive View
Only and independently running acquisition remain unchanged.

Focused developer checks, from the repository root with GUI dependencies installed:

```text
python -B -m unittest gui.tests.test_protocol_progression tests.test_application_progression
python -B -m unittest gui.tests.test_backend.GUIIntegrationTests.test_ordered_protocol_reassessment_is_enforced_and_preserved
python -B -m unittest gui.tests.test_scientific_input_picker
node --test gui/tests/test_protocol_session_refinements.mjs gui/tests/test_protocol_reconstruction.mjs
```

Native workflows need the existing disposable NATS fixture; rendered checks need
Node/Playwright and a supported browser. These are developer checks, not independent
ICC validation, audit, deployment qualification or closure. Prior reported 92/92
Decision 460 and 33/33 Decision 462 independent checks retain their original scope.

## Local recording satisfaction and Protocol refinements (Decision 462)

Developer implementation; independent ICC validation/audit remain pending.
The existing selected-Step panel groups Launch Experiment, Load existing recording
and permitted optional Skip Step below View/Edit Parameters. A recording is browsed
on the acquisition node associated with the Step's selected devices (or accepted
Session acquisition pool before participation is chosen). Multiple applicable
locations are explicit directory roots, never an automatic first-node selection or
an independent execution-node configuration.

The transient dialog starts in node scientific storage and supports parent/other
accessible directory navigation, pages of 100 entries, file highlighting, Select
file and Cancel. Service-account OS permissions apply. Only navigation/file stat
metadata uses Controller/NATS; contents are not read, transferred or staged.
Highlighting/cancellation makes no progression change. Select file explicitly
requests durable satisfaction with generated node/file reference and provenance.
Authoritative decisions show the recording and allow Change recording/Clear
selection; clearing does not delete the file. Explicit skips offer Undo skip.
View Only cannot browse or mutate this workflow, and stale grants/Session contexts
cannot confirm it. There is no background scan or additional polling schedule.

Fresh optional Steps are included but remain explicitly excludable; templates and
accepted plans retain their choices. Only a new authoritative successful autonomous
completion may select the next included unfinished Step, never execute or terminate
anything or replay navigation on attachment/takeover. Repeat preparation suggests
`name-repeat`, `name-repeat-2`, etc., avoiding existing Session IDs while retaining
editable names and Controller identity checks. Connected reusable-Step wording now
identifies its real catalog; demonstration wording remains mode-specific.

This is recording selection and non-execution satisfaction, not Analysis execution
or proof that an algorithm consumed a file. Connected Analysis remains deferred.
Future file changes/availability and scientific suitability remain distinct from
selection metadata. Existing acquisition, StorageManager collection/deletion and
scientific history ownership are unchanged.

Focused developer checks (existing isolated NATS and Playwright prerequisites):

```sh
python -B -m unittest gui.tests.test_backend.GUIIntegrationTests.test_node_local_browsing_is_read_only_and_session_authorized gui.tests.test_backend.GUIIntegrationTests.test_active_protocol_inventory_reconstructs_in_connected_browsers
node --test gui/tests/test_protocol_session_refinements.mjs gui/tests/test_protocol_reconstruction.mjs
```

## Integrated connected Storage (developer implementation)

Storage uses one common Session list, collection and deletion buckets, explicit
reviews, progress/capacity and collapsed Storage Activity History. A Session can
belong to only one bucket. Each selected Session is independently authorized;
failed or unconfirmed outcomes are not automatically retried. Archived exact
collection outcomes replace obsolete current uncertainty without treating a lost
response as transfer failure. Successfully collected Sessions cannot be added for
unnecessary duplicate collection, but remain accessible for original deletion.

Independent manual deletion uses the existing Controller/AcquisitionNode workflow,
requires irreversible-data-loss acknowledgment and can include uncollected
originals. It does not delete permanent copies, historical metadata or evidence.
Post-collection deletion remains unchecked by default and requires its separate
confirmation. Existing backend selected-Experiment deletion remains unchanged;
this initial connected selection uses whole Sessions.
Owner-only deletion file-stat identities stay in authoritative records rather
than browser diagnostics; exact configuration-number validation remains intact.

Live byte progress, transfer speed and ETA are unavailable: pending requests and
recorded file outcomes are presented separately. Successful history defaults to
30 days and older history remains searchable; there is no history database or
additional polling timer. View Only cannot submit Storage mutations. Independent
validation, audit and deployment verification remain pending; Q034 is not closed.

Focused checks from the repository root, with the existing isolated NATS and
Playwright/browser prerequisites configured:

```sh
python -B -m unittest gui.tests.test_connected_storage.ConnectedStorageTests.test_historical_collection_in_browser gui.tests.test_backend.GUIIntegrationTests.test_storage_browser_collects_and_deletes_sessions_through_real_owners
python -B -m unittest gui.tests.test_backend.GUIIntegrationTests.test_collection_and_deletion_keep_exact_owner_preservation gui.tests.test_backend.GUIIntegrationTests.test_selected_experiment_deletion_preserves_other_scientific_originals
python -B -m unittest tests.test_remote_saved_collection.RemoteSavedCollectionTests.test_slow_transfer_keeps_service_communication_responsive tests.test_remote_saved_collection.RemoteSavedCollectionTests.test_external_uncertainty_reads_exact_archived_outcome_without_transfer_retry tests.test_remote_saved_collection.RemoteSavedCollectionTests.test_requester_cancellation_does_not_cancel_admitted_transfer_or_lose_retirement tests.test_remote_saved_collection.RemoteSavedCollectionTests.test_large_hdf5_collection_preserves_exact_scientific_bytes
```

The native browser workflow uses genuine authority, registration, lifecycle,
durable owner readback and disposable scientific files; only the remote SFTP
source is simulated. Controlled browser scenarios separately exercise uncertain,
failed, disconnected and View Only presentation paths.

**Decision 461 implemented and CLOSED within bounded software scope:** Readiness defaults to 60 seconds for
the controlling GUI. View Only performs connection and explicit user reads plus
bounded relevant-notice readback, not automatic polling/readiness checks; takeover requires fresh state and
readiness, and control loss ends controlling periodic communication. Session-level
error-destination input is removed, preserving installed node destinations
and GUI-independent failure preservation. Transient Core NATS notifications on
`controller_updates.<controller>.<client>` carry instance, Session, kind, control
generation/holder and applicable request/operation identities, not state snapshots.
The backend subscribes before initial readback and forwards over the existing
WebSocket. Controlling browsers reconcile on notices and the readiness cycle;
The original implementation suppressed observer notice readback, as reproduced
on December 8. **Accepted December 9 Decision 461 clarification, developer
correction implemented:** both modes make bounded read-only retrievals on relevant
existing notices. Existing single-flight refresh coalesces follow-ups, and outcome
reads remain separate from control-only scheduling and continuations.
Readback cannot resume operations, acquire control or create synchronization demand.
Missed transient notices may leave observers stale until a relevant notice,
reconnection or explicit refresh. See the
[focused assessment](../docs/gui_design_notes.md#decision-461-live-passive-observation-assessment-december-9-2026).
Specific pending outcomes have bounded targeted reconciliation. Experiment time
is a locally interpolated estimate, never completion authority. No independent
validation, audit, deployment performance or closure is claimed.

## Catalog corrections (Decision 452; developer implementation)

Catalog names compare without case or surrounding whitespace in their accepted
ownership/project scopes. Stored labels and IDs are preserved. Setup's shared
Administrator selector exposes an initially collapsed Catalog management section;
personal reusable-entry removal uses the existing protocol, Step and template
controls. Each removal requires confirmation of the exact revision-bound target.
Removing a project also removes its animals, protocols and Session templates,
but not saved Steps or Experiment templates. Catalog removal does not remove
scientific files or rewrite accepted/executed configurations. Retained references
are not reassigned. Legacy ownerless protocols remain readable/copyable without
invented ownership. Independent validation, audit and closure remain pending.

Focused checks: `python -B -m unittest gui.tests.test_catalog
gui.tests.test_catalog_removal gui.tests.test_catalog_removal_browser -v` and
`node --test gui/tests/test_catalog_client.mjs`. Browser checks require the
existing Playwright module/browser setup described below.

The static preview of this separately packaged browser interface is a demonstration with fictional
Setup information, a Protocol Editor, and seven permanent sections including Parameters. It runs entirely
in the browser. Launch Session and other operational-looking controls do not
start or contact scientific framework services or execute scientific algorithms.

## Global Administrator mode (Decision 451; partial implementation)

Services, Storage and Parameters share one header mode selector. Entry retains
the Danger Zone confirmation and requests an administrator name once. Navigation
preserves the mode and identity, including an indication on other tabs. Exit is
global within that open page; other browsers and Controller ownership are
unchanged. Administrative operations still require separate exact-target
confirmations and existing framework admission. Recovery remains disabled when
the retained identity does not match its durable authorization.

Administrator mode adds a muted reddish workspace tint in both themes while
leaving panels and plots unchanged. The existing 720 px minimum layout remains.

Synchronization defaults are stored in the existing backend SQLite database,
separate from catalog entities and using the shared revision. Approved initial
values have one definition in `catalog_store.py`; these are initial software
defaults, not experimentally validated tolerances. Missing settings initialize
automatically, including existing databases; malformed saved values are refused.
The installer offers optional Advanced initialization overrides and preserves
saved administrative settings on updates. Parameters exposes seven numeric
fields, an interpretation choice and Save in Administrator mode, independent of
scientific selection. Unsaved edits survive automatic refresh; stale saves reject
without overwriting them. After a conflict, reload and review before saving.
New Session submissions use the backend's committed settings even if browser JSON
contains other values. Accepted Sessions remain unchanged. Unrelated additional
Session JSON fields and adapter-driven `frames_per_collect` editing remain.
This developer implementation is pending independent validation and audit.

Developer checks: `python -B -m unittest gui.tests.test_synchronization_settings
gui.tests.test_synchronization_browser -v`. The browser check uses the existing
Playwright/Edge setup. `CatalogStore.read()` includes installation settings at
top-level `synchronization_configuration`; catalog and settings saves share the
same revision. Upgrade adds this field to the existing SQLite singleton row,
preserving catalog content and initializing settings only when absent.

Developer check: `python -B -m unittest gui.tests.test_global_administrator -v`
with the Playwright/browser configuration described below.

## Windows validation corrections — developer implementation

Services Activity History now receives early connection/catalog failures, local
validation failures and destination readback transitions through the same
page-local outcome collection as connected commands. Routine successful reads and
repeated unavailable polling do not create entries. Local panels retain current
status and actionable validation; scientific evidence and safety confirmations
remain separate. Configured membership is unavailable until Controller readback,
then retained as last known after disconnection; the independent GUI backend card
appears after configured services.

Catalogs load on startup and refresh on confirmed control acquisition and existing
navigation/mutation events. There is no manual reload button. Automatic refresh
waits for an in-flight catalog operation and never advances an open draft's
revision baseline; stale saves still fail and preserve the draft. A fresh edit can
be started after explicitly discarding stale changes.

Focused developer checks: `node --test gui/tests/test_activity_history_store.mjs
gui/tests/test_catalog_client.mjs` and `python -B -m unittest
gui.tests.test_gui_corrections gui.tests.test_catalog_browser
gui.tests.test_parameters_browser gui.tests.test_artifact_destinations -v`.
Browser checks require the installed Playwright/browser configuration described
below. Independent validation, audit and closure remain separate and pending.

## Scientific artifact destinations (Decision 450-B)

Connected Setup uses StorageManager-approved destination identities, initially
selecting the installation default. Refresh obtains current names and reported
capacity; unverified availability remains explicit and launch requires framework
admission. Disabled, missing or rejected selections never fall back silently.
The Controller-confirmed accepted destination is read-only for the Session.

Storage's Administrator mode provides registration, enable/disable and removal
requests through the existing Controller/NATS path. Enter an administrator name
and confirm each change; StorageManager enforces suitability and retained-binding
restrictions. These controls do not mount disks, move data or delete recordings.
Consequential outcomes appear in Services Activity History. Static demonstration
mode does not acquire a registry or submit these operations.

Explicit Refresh records one pending-to-result Activity History entry for each
request, including repeated failures; background updates remain transition-based.
Connected preparation initializes an empty Experiment-template projection before
catalog hydration without treating it as an available persistent catalog.
Controller destination replies retain authoritative owner rejection reasons;
missing or invalid confirmation remains unconfirmed. These bounded developer
corrections await independent validation/audit and do not resolve the separately
investigated live destination-discovery failure.

Developer checks: `python -B -m unittest gui.tests.test_artifact_destinations -v`.
The rendered check requires Node, installed Playwright (optionally selected with
`LAB_SYNC_PLAYWRIGHT_MODULE`) and Edge, or `LAB_SYNC_BROWSER_CHANNEL`. It uses
controlled Controller replies; independent validation/audit and live deployment
verification remain pending for both Decision 450 packages.

## Unified Parameters (Decision 449-B)

Package B deployment corrections are developer-implemented, pending independent
validation/audit. Connected **Launch Session** sequences the existing launch and
start operations only after confirmed completion and matching fresh Controller,
Session and browser-control readback. Pending operations remain observed; uncertain
launches never authorize automatic continuation after later reconciliation or
reconnect. A separate **Start Session** remains for initialized Sessions after an
interrupted/rejected start. Each operation retains its own Activity History result.

Inventory optionally includes `configured_parameters` with `scope` (`installation`
or `session`), applicable `session_id` and definition-filtered per-device `values`.
Parameters displays inherited requested configuration without creating overrides;
matching Session readback is required after acceptance. Explicit null, missing
readback and explicit overrides remain distinct. Refresh preserves working edits;
these values are not measured camera properties. Definitions-only older responses
remain usable with configured values reported unavailable. Decision 454
resolves the classification left open by Decision 451: device-specific technical
batching configuration, editable only in Administrator Parameters and persisted
for subsequent Sessions without changing active/accepted configurations. That
classification and administrative update path are developer-implemented in
Package C. Width, height and FPS remain experimenter-adjustable. Device
settings do not belong in the GUI backend's global synchronization-default store.

Decision 455's Package C developer implementation lets AcquisitionNode modify its
existing startup hardware file through
authorized Controller/NATS requests only while unreserved, outside an active
Session and without conflicting lifecycle work. The same Administrator Parameters
workspace shows saved and loaded device-specific values and restart-required
feedback. Durable save confirmation does not mean loaded/application confirmation;
normal node restart is required, with no automatic restart or live reload. After an
uncertain save, authoritative saved readback is required before another write.
The mechanism remains adapter-driven; the OpenCV-specific installer initial value
is `frames_per_collect=1`, with optional Advanced Settings and retained-value
preservation. Dirty edits retain the saved revision until explicit reload or a
successful save; refresh does not silently rebase them. An uncertain save remains
in Activity History, with no automatic retry; fresh saved inventory is required
before another explicit attempt. Source-less nodes remain readable but cannot
claim persistent modification. Retained templates/Steps are not rewritten;
prohibited administrative overrides must be explicitly removed before future use.
Independent Package C validation and audit remain pending.

The persistent header distinguishes **Connected Framework** from
**Demonstration -- no framework operations**, independently of current connectivity.
Use the existing backend command below for connected mode, with the authorized
Controller/client, connection file and catalog path; use the port-8000 static
preview command in Local preview for the independent demonstration. No host-binding
defaults or startup mechanisms have changed. Free Mode now explains incomplete
configuration and unconfirmed inventory separately; the reported unexpected reset
was not reproduced and still requires targeted deployment validation.

Focused developer checks: `python -B -m unittest tests.test_device_parameters
gui.tests.test_connected_feedback.ConnectedFeedbackTests.test_package_b_launch_and_parameter_feedback_in_browser -v`
and `node --test gui/tests/test_unified_parameters.mjs`. Browser prerequisites are
the existing Playwright/browser settings documented below.

Developer implementation; independent validation, audit and closure remain pending.
Permanent navigation is **Setup | Session | Experiment | Analysis | Storage |
Parameters | Services**. Setup, Protocol Editor Step configuration and Experiment
provide **Edit Parameters** links to the same workspace; Return goes to the
originating workspace. Direct navigation retains the current context, or selects
the available Setup/Session context. No new scientific-operation definition is
inferred when no supported configuration is available.

Setup edits future working values in the existing preparation records. Step
editing reuses the existing Experiment working-configuration shape in an optional
`parameters` field, persisted by the same 449-A catalog interfaces; the legacy
freeform field remains operation notes. Saved Steps and laboratory references
remain read-only and require Copy to Edit. Session working edits keep their
existing lifecycle guards. Experiment navigation reads `activeParameterSnapshot()`
and is strictly read-only, following the actual executing/executed attempt rather
than mutable Setup or a different selected Step. The former Experiment drawer and
its styles/handlers are removed; older drawer descriptions below are historical.

Selected-device settings open immediately; unrelated sections are collapsed and
disabled. All supplied supported adapter fields are rendered, including advanced
fields, allowed values and inclusive/exclusive bounds. Strings retain the existing
lossless ordinary/exact-character controls; absent overrides and explicit null
remain distinct. Inventory does not expose resolved installation defaults, so
the interface says **Use configured default**. Unsupported definitions and opaque
internal dictionaries do not become fabricated parameter controls.

Preparation is detached when launching a Session, and existing accepted Session
configuration, selected template, application-fixed protocol structure and actual
execution configurations remain separate. Catalog edits and subsequent Setup
edits cannot rewrite those accepted values. Controller remains authoritative.
449-A persistence and Decision 448 page-local Activity History are unchanged.

Focused developer checks: `node --test gui/tests/test_unified_parameters.mjs` and
`python -B -m unittest gui.tests.test_parameters_browser -v` (Node/Playwright/browser
settings as documented below). These do not replace ICC validation or audit.

## Connected backend (Integration Unit 1)

**Status:** CLOSED within the accepted software scope at audited commit
`83ee000f885744e0486b5873acde5625a0d5b0d6`. Independent full audit PASS,
with no confirmed P0-P3 findings. See the
[closure evidence and limitations](../docs/validated_workflows.md#gui-integration-unit-1---software-scope-closure).
Developer checks described below remain distinct from prior manual GUI checks
and independent audit evidence; closure does not certify hardware or deployment.

Disabled buttons share muted, readable colors and a not-allowed cursor in both
themes, including pending requests, View Only controls and missing prerequisites.
Native `disabled` and disabled-fieldset inheritance control this visual treatment;
enabled buttons retain their workspace styling. This presentation correction does
not change command admission or close Integration Unit 1. The rendered feedback
regression below covers both themes, pending inventory, unavailable readiness,
View Only Session controls and restoration when controls become enabled.

Confirmed View Only uses a distinct workspace/header tint in both themes; busy
Controlling and unconfirmed connections do not receive that tint. Services contains
a collapsed-by-default **Activity History** disclosure at the bottom (Decision
448), projecting consequential actions from the existing in-memory outcomes.
Concise readable messages distinguish local preparation, submitted/pending work,
confirmed outcomes and uncertainty; raw JSON and request IDs are not normal history
content. Times are browser-local observations, not authoritative execution times.
Navigation retains history; reload/closure may clear it. Scientific lifecycle
evidence and existing owner diagnostics remain separate. Administrative
confirmations require a freshly typed nonblank name,
including disconnected previews; recovery additionally matches the selected durable
authorization. These bounded corrections await independent validation and audit.

Activity History developer checks run with
`node --test gui/tests/test_activity_presentation.mjs` and the existing rendered
fixture `python -B -m pytest gui/tests/test_connected_feedback.py -q -p no:cacheprovider`
(with the Playwright module/browser settings described below). The latter covers
local/backend/Controller failures, pending and uncertain launch reconciliation,
Session/Experiment controls, navigation, page reload, authority-loss refusal and
both themes. These are developer checks, not independent validation or audit.

The Python backend serves the approved shared Setup, Session, Parameters, Experiment,
Analysis, Storage and Services presenters. A single connected-mode marker selects
Controller readback and operation bindings instead of fixture initialization or
simulated lifecycle handlers; connected mode does not replace the workspaces.
Install the core checkout
and this separate package in a compatible Python 3.12 environment:

```text
python -m pip install -e . -e ./gui
miceball-gui --deployment-config CONNECTION_CONFIG_PATH --controller CONTROLLER_ID --client GUI_CLIENT_ID --origin http://GUI_HOST:8043 --host 0.0.0.0 --port 8043 --timeout 10 --catalog-path CATALOG_SQLITE_PATH
```

The existing guided installer also offers optional separate GUI package setup
under Decision 447-B (developer implementation; independent validation/audit
pending). It discovers package/connection candidates, requests separate GUI
credentials or confirmation of an appropriate existing connection file, and prints
the selected-environment launch command and browser address. Local Controller
GUI-access changes require explicit approval and manual restart; remote owner
setup remains pending. It never starts the GUI, creates Controller authority or
acquires browser control. See the [installation guide](../docs/installation_and_deployment.md#guided-setup-from-an-existing-checkout-decision-421).

### Durable application catalogs (Decision 449-A)

Developer implementation; independent validation and audit remain pending.
### Decision 465 development catalog recreation

Decision 465 uses catalog schema **2**. Existing schema-1 development databases
are refused without modification; there is no migration or dual-format reader.
Protocols and reusable Steps no longer store execution `parameters`; their text
operation notes remain structural. Session Templates now store complete
`configurations` keyed by Step occurrence. Standalone Experiment Templates keep
their existing configuration representation.

For connected validation, the operator must:

1. Identify the exact existing `--catalog-path` from the GUI backend launch command
   or its catalog information. The installation launcher normally prints
   `gui-catalog.sqlite3` beside deployment configuration. Do not guess a different
   catalog or use a scientific-storage path.
2. Record the existing **Synchronization defaults** through the existing
   Administrator interface before stopping the old backend, or read the
   `synchronization_configuration` column of its `catalog` table with a read-only
   SQLite connection. Stop only that GUI backend and retain an untouched backup of
   its SQLite file. Do not reset a running validation environment.
3. Start the corrected backend with an explicitly chosen **new catalog filename**.
   Normal `CatalogStore` initialization creates an empty schema-2 catalog using
   the existing approved initial synchronization defaults. Re-enter the recorded
   installation synchronization settings through the existing Administrator
   Parameters interface **before launching a Session**; initialization defaults
   must not silently replace installation-specific settings.
4. Recreate the desired development identities, structural Protocols/Steps and
   complete Session Templates using the existing catalog interfaces. Compatible
   standalone Experiment Template values may be explicitly re-entered. No owner
   is inferred and no automatic conversion is performed.

This procedure does not delete, rewrite or migrate accepted Session records,
historical Experiment configurations, scientific artifacts or the old catalog.
The current editable Parameters workspace remains page-local; navigating,
reconciling or reconnecting does not save a template. Saving/loading templates is
explicit. Developer implementation is present; independent ICC validation,
independent audit and closure remain pending.

`--catalog-path` is required by the CLI and selects one local SQLite file outside
the installed GUI package (for example, `/var/lib/miceball-gui/catalog.sqlite3`
with operator-managed permissions). The installer prints a path beside its local
configuration files, `gui-catalog.sqlite3`; operators may explicitly change it.
The GUI creates a new empty catalog at a new path and refuses corrupt, incomplete
or unsupported existing databases. It never imports browser demonstration fixtures.

Browsers connected to one backend share experimenters, projects, project-local
animals, project-owned protocols and Session Templates, immutable saved Steps and
existing reusable Experiment configurations. Saves check the catalog revision;
conflicts retain the unsaved draft. Use **Reload catalogs**, review the retained
draft, and save explicitly. No automatic merging or retries occur. Separate
backend installations use separate files and do not synchronize. Reuse the same
configured file after backend restart or software update. Active Sessions,
execution results, inventory and scientific evidence are not catalog contents.

Services displays the backend's own host/configuration and catalog availability;
it is not a Controller participant and has no self-maintenance controls.
`GET /api/catalog`, revision-checked `POST /api/catalog`, and `GET /api/backend`
use the existing web server. Mutations require the exact browser Origin and Host;
catalog ownership is cooperative Experimenter identity, not authentication.
Programmatic `create_gui_app(..., catalog_path=None)` remains compatible but
reports catalogs unavailable; it does not fall back to browser-only saving.

For backup/restore, stop all GUI backends using the file. Open the existing file
with the backend once after an interrupted process so SQLite can recover any hot
journal; then stop it cleanly and copy the catalog file. Keep the original file
and any SQLite journal sidecar together until recovery completes; do not delete
sidecars or copy a live database. Restore the stopped backend's configured file
from a verified backup, retaining IDs and relationships, then restart and read
the catalogs. Close or reload browser pages after restoration before editing;
pre-restoration drafts/revisions are not a merge against the restored backup.
Missing recent edits are not reconstructed from scientific records.
Catalog backup does not replace scientific-evidence backup.

Focused developer checks:
`python -B -m unittest gui.tests.test_catalog gui.tests.test_catalog_browser -v`.
The browser test requires Node/Playwright; select the module through
`LAB_SYNC_PLAYWRIGHT_MODULE` and an installed browser through
`LAB_SYNC_BROWSER_CHANNEL` when needed. Package B Parameters changes are not
implemented by this package.

Replace every deployment value; no framework services or broker are started by this
command. `--origin` is the exact browser origin (no trailing slash); Host and WebSocket
Origin checks reject other origins. Use HTTPS termination on untrusted networks;
this is not a human authentication system. Never expose broker credentials to browsers.

Decision 445 connection fields are read from the deployment JSON: `servers`, and
optionally both `nats_username` and `nats_password`. Explicit credentials must be
nonempty strings and cannot be combined with userinfo in any server URL. Values
are forwarded exactly to the SDK, not encoded/decoded/trimmed. The GUI reads only
connection fields, not the service role or authority in that file. Legacy
`--server` remains available; do not put secrets in shell commands/history.
There are no password flags. Decision 445's bounded authentication scope is
[separately closed](../docs/validated_workflows.md#decision-445---nats-authentication-compatibility);
that evidence does not validate the new Decision 447-B setup flow or full deployment.

In the existing Controller deployment JSON, set `external_client_id` to the backend's
client ID and `browser_control_required` to `true`. Broker permissions must authorize
only this backend identity for the intended `controller_external.CONTROLLER_ID.CLIENT_ID.OPERATION`
subjects and request inboxes, including the applicable bounded operations below.
Decision 461 also requires backend subscription permission for the exact Core NATS
`controller_updates.CONTROLLER_ID.CLIENT_ID` subject and Controller publication
permission for that subject. It is not a JetStream stream or durable consumer;
there is no notification history or new broker resource to provision. Existing
restricted installations must update these permissions before using live updates.
The backend refuses readiness against a legacy unguarded external endpoint. Existing
Controller claim settings and independent service startup remain mandatory.

Open the configured origin, choose View Only or explicitly Take Over. Controller
owns grants; each WebSocket has a server-assigned browser identity. Reconnection or
backend restart establishes a new observing connection, not automatic control.
Superseded connections cannot issue new mutations; already-admitted work continues.

Refresh inventory for an actual configured AcquisitionNode and select its returned
device declarations in the existing device card. Catalog dialogs create local,
unsaved entries only. Session identity, notes and storage retain their original
controls. Connected launch constructs configuration from these typed controls,
selected declarations and existing preparation state; no framework JSON is needed.
Under Decision 460, `protocol_plan` retains the minimal fixed active procedure in
Protocol Mode and remains an empty mapping in Free Mode. `protocol_reference`
is the selected protocol name or `None` in Free Mode. The backend supplies its
authoritative synchronization configuration. Only final Controller-accepted Session
values establish acceptance and preservation.
Controller validates readiness, selection and durable initial preservation. No
fictional inventory or capacity is substituted. Accepted configuration is read-only.
Launch requests Session acceptance and then Session start within the same guarded
user action; it does not start an Experiment or scientific acquisition. Experiment identity
and configuration use the existing Session preparation and Parameters controls:
duration, node recording budgets, preservation budget, participating devices,
explicit scientific outputs and adapter-declared overrides. Missing values are not
filled from the former camera/stimulation examples. The read-only Parameters view uses
Controller-reported executed configuration, not later working edits.
Developer implementation (independent validation/audit and physical verification
pending): Parameters shows automatic Expected size beside timing through bounded
Controller/NATS owner readback. It counts the scientific dataset once, not its
preservation copies. Budget fields display available calculated values without
storing them as explicit overrides. Manual edits remain distinguishable, and
**Calculate value** restores an available current calculation beside each override;
explicit overrides survive recalculation, cannot lower known automatic requirements
and can return to automatic mode. Unrelated new preparations do not inherit these
overrides. Configuration, Session, connection and Controller changes invalidate
obsolete readback; reconnect requires current inventory confirmation. Estimates
neither establish readiness nor impose runtime quotas. See the
[representation measurements and owner contracts](../docs/installation_and_deployment.md#experiment-capacity-and-duration-g2-closed).
Start/Stop Experiment, explicit expiry reconciliation, Normal Session Stop and
release delegate to existing Controller operations. Released Sessions permit another
launch without restarting the GUI.

Developer implementation, pending independent validation/audit: connected Session
Stop uses one confirmation for Normal Stop followed by conditional Controller
release and authoritative readback. The continuation requires successful Stop and
the same Session, Controller instance, connection and controlling generation.
Reconnect never resumes it. A retained terminal binding offers Retry Release,
without repeating Normal Stop; failed or uncertain release remains distinct from
successful Stop. Controller preservation/release checks and reconciliation
warnings remain unchanged. This does not certify physical G5 deployment closeout.

Bounded deployment corrections are developer implementation, pending independent
validation/audit. Launch feedback uses its existing control/busy/pending/uncertain/
accepted-Session predicates, not a second readiness decision. Ordinary numeric
clearing removes a draft override; untouched fields inherit without a default button.
An explicit empty-value checkbox remains distinct, with camera wording supplied by
adapter metadata. Non-numeric explicit empty/false values retain a small draft-clear
control because clearing their visible value alone cannot mean omission.

Readback uses `read_controller_state`, existing `read_session_configuration`,
`get_node_inventory` and non-executing `read_operation_outcome`. Pending/uncertain
request identities are retained in page memory only for readback, never
automatic lifecycle replay. Controller restart changes the operational-instance
identity; lost outcomes remain unknown, and no running Session is reconstructed
from historical metadata. Initial NATS connection availability is reported without
preventing the web page from loading.

Experiment monitoring reconciles each readback against the active Experiment, or
otherwise the latest canonical Experiment-start sequence. An Experiment completed
while disconnected therefore replaces an older monitored attempt, including for
a fresh observer. The read-only drawer uses that attempt's accepted configuration;
Session preparation selection and unsent working values remain separate.

Analysis/Validation, scientific visualization, Storage integration and notifications
remain unavailable. Unit 2's developer implementation below connects Services
readiness and bounded maintenance without changing Unit 1's audited history.
Their original workspaces and harmless interactions remain; missing data is unknown
or unavailable, never fictional readiness, capacity, history or scientific output.
Connected Services uses configured service identities and owner reports; absent
current confirmation remains unknown. Disconnected demonstration behavior is
unchanged. Inventory refresh immediately shows pending work, admits one request
at a time, and restores controls on completion or connection loss. Confirmed
inventory is not service readiness; failed, pending or superseded-owner results
remain unconfirmed and never trigger automatic retry.
Decision 441 resolves the Q031 architecture for live Services freshness;
see [Q031 tracking](../docs/open_questions.md#q031-how-is-gui-service-status-freshness-established).
Unit 2 independent validation/audit remain pending; Unit 1 closure is unchanged.
The bounded Services usability correction retains Owner report disclosure choices
per configured service through status repaints, preserves readiness-check feedback
through unrelated Controller refreshes, and invalidates feedback on connection or
Controller ownership loss. Available failed-owner check reasons remain diagnostic
text, not proof of technical unreadiness. Developer verification does not establish
the cause or resolution of the observed Windows unknown-readiness behavior.
Decision 460 reconstructs new Protocol Sessions from the accepted minimal procedure,
Experiment descriptor occurrence associations and selectively retrieved Ingestor
progression, not current reusable catalogs. Refresh, another browser and backend
restart do not execute or advance operations. Standalone skip/satisfaction/clear
requests require control and a running Session between operations; satisfaction
retains the supplied scientific reference and provenance, not a scientific
suitability claim or new acquisition. Applicable decisions are preserved in the
existing Session Record. Routine status refresh can omit the already-known plan;
progression is read on reconnect or after an explicit change, not continuously.
Older name-only Sessions show an unavailable procedure without inventing Step
associations, retaining Controller execution history and Stop/Release. Independent
Decision 460 validation/audit remain pending. Unverified device-to-node
associations remain unavailable until actual inventory establishes a unique match.
The connected inventory correction obtains the accepted Session's node inventory
automatically on attachment/reconnection and takeover. Accepted declarations and
reserved nodes still determine Session membership; current installed devices do
not enlarge that pool and inventory does not prove readiness. Executed settings,
repeat preparation and other included Steps reuse that projection without a manual
Setup refresh. A View Only browser performs bounded necessary reconstruction,
then remains passive. Failed inventory stays unconfirmed without automatic retries;
obsolete connection/Session/control-generation responses cannot hydrate current
state. Protocol capability selectors now read hydrated declarations when rendered.
This is developer implementation, not independent validation or closure.

Focused checks (existing isolated NATS and Playwright/browser prerequisites):

```sh
python -B -m unittest gui.tests.test_backend.GUIIntegrationTests.test_active_protocol_inventory_reconstructs_in_connected_browsers gui.tests.test_session_preparation.SessionPreparationTests.test_notification_updates_and_passive_observer_traffic
node --test gui/tests/test_protocol_reconstruction.mjs
```

Static GitHub Pages remains demonstration-only; it cannot operate this backend.
Developer tests: `python -B -m unittest gui.tests.test_backend` from repository root
with GUI dependencies and the existing optional local NATS test binary installed.
These are developer checks, not ICC independent validation, audit or deployment closure.

Rendered developer verification is available through
`python -B -m unittest gui.tests.test_connected_browser.ConnectedPresentationTests.test_shared_presentation_and_controller_actions_in_browser -v`.
It requires Node, Playwright (`LAB_SYNC_PLAYWRIGHT_MODULE` may select its installed
module), an installed browser (`LAB_SYNC_BROWSER_CHANNEL`, e.g. `msedge`), Git and the
optional test NATS binary. It uses disposable owners/storage and isolated brokers,
not the deployment. `LAB_SYNC_GUI_EVIDENCE_DIR` optionally retains screenshots and a
comparison manifest; otherwise generated evidence is temporary. The comparison
baseline is the committed HEAD static demonstration, extracted to temporary storage.
Independent validation, audit and owner visual acceptance remain separate stages.

The bounded Services/inventory feedback regression is
`python -B -m unittest gui.tests.test_connected_feedback -v`, with the same browser
environment variables. It renders the production GUI/backend shell on disposable
web servers with controlled WebSocket responses for pending, failure, disconnect
and stale-owner cases; it does not establish live transport behavior. It also
compares disconnected Services pixels and interactions with committed HEAD.
The subsequent full audit and bounded closure are recorded in the closure reference above.
The same rendered regression covers the bounded Unit 1 attribute-injection
correction: Session participant and Validation attributes use the existing HTML
escaping helper, preserving original identifiers in DOM data and outgoing requests.
Framework-produced quoted/metacharacter identities and the audited event-handler
payload are checked with controlled replies; no acquisition is executed by those
cases. These developer cases are distinct from the subsequent independent full audit.
The Session summary fallback correction is covered there as well: nonempty
escaped parameter summaries take precedence over mode-specific empty messages,
for working and executed configuration. The regression checks both modes and
unchanged outgoing overrides; this does not establish independent validation.

The systemic rendering-safety correction uses the same `escapeText` helper for
Setup and other Unit 1 HTML text/quoted attributes, including adapter-provided
`minimum`, `exclusive_minimum` and `maximum` values. Existing `textContent`, DOM
property insertion and trusted presentation markup remain unchanged; HTML escaping
is not a JavaScript, CSS or URL sanitizer. The rendered regression exercises nine
adversarial bound cases plus hostile node/device/capability/product identities,
parameter names/values, accepted metadata and operation errors. It checks literal
DOM values, no injected elements/handlers or execution, numeric editing, exact
outgoing configuration, executed read-only values and View Only, in both themes
and representative viewports. These cases use production presenters and
adapter-produced inventory with controlled transport, not live scientific work.
Raw interpolations confined to fixed demonstration notifications/Storage/Services
fixtures and synthetic plots are not live-input safety guarantees for future
integrations. Deferred interfaces remain disconnected. The subsequent independent
full audit covers the accepted Unit 1 scope, not future integrations.

The coordinated configuration-integrity correction uses JSON-tuple internal
coordinates and own-property-safe request dictionaries. Raw node/device/parameter
names remain unchanged in framework requests, including prototype-sensitive keys.
Connected Parameters distinguishes untouched/default values, explicit empty
strings and explicit null; Use default removes an override and Set null is
available only for nullable definitions. Executed controls remain read-only and
the drawer distinguishes explicit null from missing overrides.

The consolidated usability batch uses ordinary text for connected Session name,
notes, storage/error paths, Experiment ID and adapter string settings. No surrounding
quotes are needed; quotes, whitespace, Unicode and literal backslashes are values.
Multiline text uses a textarea. Session names and Error evidence location automatically use the lossless
representation only when required, with an explanation and no editing-mode toggle.
For other configuration strings, **Edit exact characters** retains the existing
escaped-string editor for CR/CRLF, control characters and lone surrogates that a
native textarea cannot safely represent; these loaded values select that mode
automatically. Switching to ordinary text refuses normalization of such values.
Normalization-sensitive paste/input is captured before native insertion and
selects the same exact-character representation, retaining the supplied value.
This exceptional mode still uses an escaped JSON string; ordinary fields do not.

Connected configuration editors follow confirmed browser ownership across tabs and
open dialogs. View Only and unconfirmed ownership prevent preparation/catalog and
administrative edits; navigation and inspection remain available. Temporary busy
Controlling does not change ownership. Existing operation-specific restrictions
continue to apply when control returns. This is GUI presentation enforcement, not
a replacement for Controller admission or administrator authorization.

Administrator Parameters groups adapter-declared administrative fields under
**Device Parameters**, identified by AcquisitionNode/device. Metadata changes retain
valid dirty values and their original saved revision under current definitions;
incompatible drafts remain intact with saving blocked until explicit reload.
unavailable devices remain noneditable. Saving still uses node-owned durable
configuration and normal restart application. These developer changes await the
separate independent verification stages.
Empty text is an empty string; Use default and Set null remain separate actions.
Malformed exact-character edits remain invalid unsent drafts and cannot pass the
shared Experiment submission guard, even if disabled-button presentation is
bypassed. Accepted Session fields remain read-only. Additional configuration JSON
already preserves escaped strings and retains its existing numeric checks.
The earlier closure covers the underlying fidelity safeguards, not this new batch.

The same developer batch populates Project Primary Experimenter from the existing
Experimenter list and retains new associations locally, without assigning missing
historical associations or adding an editing screen. Confirmed View Only has a
subtle tint; unconfirmed connectivity and busy Controlling remain distinct. Control
and other consequential outcomes appear under Services → **Activity History**,
while original correlation and results remain in memory for reconciliation.
Administrative confirmations require a manually
entered nonblank name; recovery also matches the existing durable authorization.
Session preparation starts with the computer-local date, preserves edits and
accepted dates, and resets only after confirmed release into fresh preparation.
These changes await independent validation and audit; no new closure is claimed.

Scientific-output checkboxes and edits compare the exact source node, source
device and data-product tuple, not serialized record property order. Canonical
framework readback therefore remains selected in executed Parameters, and repeat
deselection removes the intended output without altering other identities.
Accepted device declarations also compare complete values independently of
object-key order; unique reserved-node association is still required.

The browser explicitly refuses integer-valued numbers outside JavaScript's safe
integer range, nonfinite values, negative zero and underflow to zero rather than
silently changing scientific values. Refusal applies to numeric editing, additional
configuration JSON, outgoing serialization and incoming readback. Unsupported
input cannot launch an Experiment; unsupported readback leaves communication
unconfirmed and controlling operations disabled. This is a GUI representation
limitation, not a restriction of the Python/framework scientific contract; use an
authorized framework client for unsupported values. Numeric JSON verification
requires a browser supporting source context in the JSON.parse reviver.
Declared integer controls validate the original decimal/exponent token before
conversion, including valid integral exponent notation. Non-integral tokens cannot
become accepted integers through rounding; invalid text remains in working state
and the visible summary until corrected or explicitly unset. Integer byte budgets
use the same rule. The final submission guard reuses that parser, independently of
native HTML validity. Untyped JSON and floating controls also refuse fractional
tokens that would round into integers, while ordinary supported floating values
retain the existing binary floating-point behavior.

The rendered feedback regression uses independently specified Python SessionConfig
and ExperimentConfiguration fixtures, not outgoing requests as its only expected
values. It covers special keys, multi-node/delimiter collisions, empty/unset/null,
numeric refusal and independently supplied executed readback. Framework-produced
scientific-output records exercise empty and partial repeat selections, distinct
products and repeated edits against separately specified intended output sets.
The separate real NATS rendered workflow checks ordinary and nullable adapter
overrides and an explicitly outputless repeat against Controller-accepted
descriptors, plus explicit autonomous-expiry reconciliation.
Its explicit mapping-age test configuration accommodates the long screenshot pass.
These are developer checks only, not independent validation, audit or closure.

### Unit 2 developer implementation (not independent validation or closure)

The bounded retirement/diagnostic correction releases NATS command callbacks while
tracked dependency-confirmation work completes; missing confirmation still retains
the process. Services retains diagnostics when aggregate readiness is unknown,
keeps recovery explanations across refresh and shows owner evidence in Review
obligations. Operational retirement, dependency confirmation and OS exit remain
distinct. The existing external interface has no retained-retirement-delivery
continuation operation; that integration is stopped for ICC review, not supplied
through another Stop, Kill or recovery command. These corrections still require
independent manual validation and audit; Unit 2 is not closed.

Services refresh reuses configured Controller participants and existing owner
readiness/dependency diagnostics. The existing refresh selector defaults to 10
seconds. Valid current reports confirm communication/readiness; failed, invalid or
timed-out checks leave availability unknown and retain last-known reports as
history. Per-target pending guards and connection/Controller-instance checks
prevent overlapping checks and obsolete replies promoting current availability.
Installed membership and previously retrieved device declarations are not erased
by failed checks. Inventory is not readiness or reservation permission.

The original Administrator confirmation flow now submits exact-target Stop,
explicit Kill or Cancel of a current owner-reported blocked attempt, and
Controller-coordinated whole-framework shutdown. Administrator mode alone does
not authorize an operation. View Only cannot mutate; takeover and existing request
identity/outcome lookup remain authoritative. No force escalation or retry is
automatic. Controller retirement can make GUI outcome readback unavailable; loss
of that connection is not confirmation of retirement or OS process exit.

Session Kill uses the existing explicitly authorized Controller closeout and
Session binding. Setup exposes read-only timing evidence/Controller interpretation
and closeout information; no GUI synchronization computation or release authority
is introduced. Recovery availability offers only existing durably authorized owner
records for the six existing commands: archive/Session Record/transfer recovery,
scientific-artifact preservation, device-resource cleanup and corrupt temporary-
evidence disposal. The original command, obligation, administrator and authorization
identities are unchanged; owners recheck all prerequisites and confirmation remains
distinct from evidence preservation. Disposal explicitly warns of permanent loss.
Creating administrator decisions and abandoning obligations are unavailable through
this interface; absent an exact authorized procedure, no recovery command is sent.
This unit exposes no generic recovery/abandonment command, claim
clearing, process supervision, scientific visualization or hardware synchronization.

Developer verification commands: `python -B -m unittest gui.tests.test_backend -v`
and the two rendered workflows described above (set the existing Playwright/browser
environment variables). Use disposable brokers/storage only. These checks do not
replace subsequent independent manual validation and audit; Unit 2 remains OPEN.

### Public interfaces

Existing result serialization signatures remain unchanged; Session Kill adds the
optional expected-Session binding shown below. Unit 1's bounded operations are `read_controller_state`,
`read_operation_outcome`, `take_browser_control`, `view_only` and `get_node_inventory`.
Unit 2 adds `kill_session`, `read_service_status`, `read_synchronization_status`,
`stop_service`, `kill_service`, `cancel_service`, `shutdown_framework` and the six
existing recovery command names. Recovery accepts only an exact configured target,
administrator authorization, existing authorization-evidence ID, original recovery
command ID and obligation; it cannot create a new administrator decision.

```text
Controller(acquisition_node=None, ingestor=None, storage_manager=None, session_record_path=None, synchronization_manager=None, *, component_id="controller")
  browser_control(client_id, context, operation, *, instance_id)
  read_controller_state(*, instance_id, control)
  kill_session(*, communication, result_window_s, operator_authorized, reason=None, storage_participant=None, expected_session_id=None)
ExternalSessionLaunchRequest(controller_id, client_id, request_id, selections, config_parameters, scientific_outputs, browser_context=None)
ExternalControllerRequest(controller_id, client_id, request_id, operation, session_id, parameters, browser_context=None)
ExternalControllerResult(controller_id, client_id, request_id, operation, session_id, status, outcome=None, error=None)
NatsExternalSessionLaunchReceiver(boundary, controller, *, communication, maintenance, client_id, participants, result_window_s, browser_control_required=False)
  start()
  close(*, retiring_command_id=None)
create_gui_app(*, servers, controller_id, client_id, origin, timeout_s, max_request_bytes=1048576, **nats_auth)
main()
confirmStop(kind, initiateStop, description="Confirm to initiate the existing browser-local Stop workflow. Keeping it running or dismissing this dialog does not initiate a Stop.", labels={})
```

`browser_context` contains `browser_id`, `instance_id` and integer `generation`;
the backend constructs it, never browser request JSON. It is a connection/grant
binding, not human authentication. Request `to_dict()`/`from_dict()` retain detached
values and accept legacy envelopes lacking this optional field. New live reads
are non-executing and uncached; admitted mutations retain existing lifetime-only
duplicate protection. `launch_independent_service()` additionally accepts the
keyword `browser_control_required=False`; no new service launcher is introduced.

## Local preview

From the repository root:

```powershell
python -m http.server 8000 --bind 127.0.0.1 --directory gui/src/miceball_gui/static
```

Then open <http://127.0.0.1:8000/>.

## Storage preview (Slice 7)

**G5 connected integration: implemented; independent validation and audit pending.**
Connected mode now uses the existing external Controller `read_storage_sessions`,
`read_storage_session` and `collect_saved_session_artifacts_remote` operations.
Refresh Sessions reads owner-filtered historical records and StorageManager capacity;
source-node availability is separate from enumeration. Add/drop and Collect everything
pending only select whole Sessions. Store reviews the exact selection and submits
independent requests using existing command identity, authority and outcome readback.
Failed or uncertain outcomes are not success; pending/uncertain requests are never
automatically replayed on reconnect. Store is the primary action and opens review;
the final Store confirmation uses the same primary styling. Originals are
preserved by default. Each review offers an unchecked **Delete originals after
successful collection** option for the listed entire Sessions, requiring explicit
irreversible-deletion warning acknowledgment before submission. Authorization is
not retained for later reviews. Controller invokes the existing separate deletion
operation only after successful collection; StorageManager verifies exact current
global copies and archived evidence, and AcquisitionNodes enforce local safety.
Feedback distinguishes collection success from deletion success or incomplete
confirmation. Refresh and outcome lookup never repeat either execution request.
Source inspection can remain unconfirmed without removing historical Sessions.
The connected History workspace exposes retained owner readback and search, without
inventing missing collection-completion dates or estimating transfer progress.
Only owner-reported available capacity is shown, not invented total/used space.
No real G5 collection, SSH retrieval or physical deployment validation is claimed.
This bounded optional-deletion GUI integration awaits independent validation,
audit and physical deployment verification. Separate manual original deletion
remains disconnected; no original-deletion safety contract has changed.
The following Slice 7 record describes the unchanged disconnected demonstration.

Primary navigation is Setup, Session, Experiment, Analysis, Storage and Services;
Parameters appears contextually from Session. Storage has Collection, Delete originals and History workspaces. All
Session records shown there are labeled fictional browser-local fixtures; nothing
is retrieved from the framework or persisted by Storage.

Add or drag whole Sessions into the collection bucket, remove them, or use Collect
everything pending. Store reviews the complete selection and the unchecked
conditional-original-deletion option; proceeding reports that integration is
unavailable, not successful preservation. Transfer, verification and durable
preservation are distinct. Unknown counts, sizes, capacity and progress remain
unavailable rather than estimated.

Delete originals independently selects Experiments or all Experiments of a Session,
including original scientific timing/index files on AcquisitionNodes. It never
selects individual recordings or removes StorageManager/global copies, historical
metadata or evidence. Manual deletion can be reviewed before or after collection.
Every review requires confirmation; missing verified copies or incomplete/uncertain
collection additionally requires the loss-risk acknowledgment. Cancel, Escape and
backdrop dismissal do nothing. Proceeding sends no request and deletes no files.
Red is confined to deletion controls/warnings in Storage; ordinary uncertainty is
amber or neutral in both themes.

History defaults to unresolved/pending/active/failed/incomplete entries plus
successful collections completed within 30 days, independently of recording date.
Search or Include older successful collections exposes older successes. Fields
search Session identity, experimenter, project, animal and recording/collection
dates. Real historical queries and capacity readback remain unavailable.

The Setup experimenter selection filters fixtures by recorded owner. Existing
Services administrator mode (with its Danger Zone confirmation) shows all fixture
Sessions; returning to Experimenter mode restores filtering. This is presentation,
not backend authorization. Controller-mediated readback/requests, authoritative
access enforcement, exact target resolution, local safety/durable deletion records
and evidence preservation remain framework integration dependencies under Q034.
The existing Q034 backend interfaces are not connected by this visual slice;
their software validation does not establish GUI integration or deployment.

Focused Storage/navigation checks:

```powershell
node --test gui/tests/test_storage_demo.mjs gui/tests/test_navigation_menu.mjs
python -B -m unittest discover -s gui/tests -p test_gui_shell.py -v
```

## Checks

```powershell
python -m unittest discover -s gui/tests -v
node --check gui/src/miceball_gui/static/app.js
node --test gui/tests/test_protocol_demo.mjs
```

Setup includes a fictional CaBMI protocol, protocol-filtered templates, optional
Session steps, independent device selection and declared-capability coverage.
New/Edit/Copy opens the temporary Option A Protocol Editor. Saved demonstration
protocols and unsaved drafts remain only in page memory; refreshing resets them.
Coverage and the sample connection labels do not constitute runtime readiness.

Protocol steps can be reordered with their six-dot handles or the Move Up / Move
Down buttons. Reordering keeps the selected step and its configuration together;
Save applies the order to Setup and Cancel discards the draft after confirmation.
Required and optional capabilities use multi-selection dropdowns with removable
chips. Assigning a capability to either list removes it from the other list.
Saved reusable steps (shared or personal) are read-only. Use **Copy to edit** or
choose **Blank step** in the existing Add step selector. **Save as reusable step**
explicitly saves a uniquely named personal definition for the selected demonstration
experimenter; Save Protocol does not implicitly add definitions to that selector.
Repeated occurrences keep independent identities and refer to the same definition.
Reusable saves survive cancelling a protocol draft, but all demonstration records
reset on refresh. Protocol Save/Cancel actions are at the editor's bottom-right.
Optional capabilities show selected-device coverage separately in Setup; enabling them for an
individual Session is not implemented in this demonstration.

## Session preview

Session reads the selected protocol, Session identity and device declarations from
Setup. It shows a scrollable step list and selected-step information, simulated
readiness, state-dependent demonstration actions, output summaries and history.
The first two included steps have explicitly illustrative existing results.
Run/Repeat starts an indeterminate simulation; Complete simulation or Simulate
error ends it. No acquisition, computation, file loading or framework commands occur.

Completing, repeating or loading a replacement result for an earlier step marks
later completed mock results Needs review without
removing them. Validate existing result confirms only the local example. This is
a design proposal, not accepted framework dependency policy or Controller acceptance.
Previous-result examples are offered only for the illustrative ROI/calibration
operations; optional steps can be skipped locally. View parameters and the contextual
workspace buttons navigate to the corresponding full-width views. Progress/results/
history reset on refresh. Switching tabs does not stop the local simulation.

Experiment steps show balanced template/current-configuration cards and a working
parameter summary. Capability-grouped checkboxes in Session select participating
Setup devices, allowing multiple providers and one consistent state per physical
device. Missing required coverage blocks simulated launch; unused optional
capabilities do not. Template loading confirms replacement of modified working
values. Retained results/history remain accessible without empty Experiment cards.
View / Edit Parameters opens contextual collapsible timing and participating-device
settings with fictional control definitions, plus Expand all /
Collapse all and optional Save as personal template. There is no step selector in
Parameters, and no device-participation controls there. Edits survive navigation without requiring a template save. Launch
Experiment exists only in Session and is explicitly simulated. It checks example
duration, participant inclusion/availability, acquisition-device presence and exact
declared capability coverage, not real Controller readiness or storage capacity.
Running/completed mock configurations are read-only; Prepare repeat makes a new
working copy while retaining previous immutable attempt configurations.

Experiment shows information and a fixed synthetic image on the left and two plots
on the right. Analysis uses a 2×2 grid of illustrative traces, image/selection,
metrics/table and distribution outputs. Neither calculates scientific results.
Each output panel supports Expand/Restore and Escape within the workspace, without
browser fullscreen or replacing the panel contents. Legend choices and example ROI
selection survive expansion and tab navigation. Dark mode changes plot presentation,
not image content or underlying data. No live streams are implemented. All records
remain page-local; only the existing theme preference persists in browser storage.

Only a running example shows the red **Stop Experiment** button in Experiment,
not Session. It starts a pending Normal Stop preview; **Complete stop simulation**
explicitly finishes the local scenario using the existing mock completion path.
This is not Kill and confirms no real distributed cleanup or preservation. Earlier
results, immutable attempt configurations and output-panel state are retained.

## Services and Session closeout previews

Services presents six fictional configured services in compact wrapping rows,
inline expandable status/dependency/history details, per-service readiness-check
affordances and warning history showing the latest three entries by default, with
Show more / Show less expanding within normal page flow (no nested scrolling).
The standalone obligations, startup-guidance and readiness panels are removed;
accepted functional requirements and obligation fixtures remain unchanged.
The existing bottom-left indicator and Services
share acknowledgment state: acknowledgment removes the current alert but retains
its historical entry. Restore demonstration resets those local acknowledgments.
All fixture reports and history reset on refresh; there is no notification database.
Ten older acknowledged fixtures exercise scrolling without changing the original
three active notifications. History expansion survives acknowledgment and repaint.

Decision 461 changes the historical 10-second default below to 60 seconds and
restricts connected automatic readiness/reconciliation to the controlling GUI.
The following describes the original local demonstration, not connected authority:
automatic refresh is configurable or Off, repaints only while
Services is visible and idle, and never advances a fixture's confirmation timestamp
or promotes unknown/stale reports to readiness. Manual checks send no commands.
Services start independently; no process launch, live polling or discovery exists.

Administrative controls are **hidden** in Experimenter mode (Decision 415).
Entering Administrator mode requires Danger Zone confirmation; returning is immediate.
This is a trust-based presentation safeguard, not authentication. Each administrative
affordance opens a scope/risk/limitation preview only. Execution remains unavailable
because service authorization, prerequisites and supported recovery contracts are
not connected. No shutdown, service Kill, recovery or abandonment is performed.

Session has a prominent red Stop Session button beneath its protocol list. The
ordinary GUI has no outcome selector; it uses a fixed browser-local blocker example.
Other outcome branches remain covered by model tests. Only the reported-blocker modal offers a Kill
preview, with a second forced-termination warning. Cancel/Escape leave the demo run
unchanged. Unknown results never authorize Kill. These dialogs do not stop a real
Session, mutate operation results, or claim real cleanup/preservation. They are
distinct from Stop Experiment and service-level administration.

Click a service row (or press Enter/Space) to expand its details inline. Administrator
mode adds Stop Service, recovery-availability and abandonment-review controls there,
plus a separate Shutdown Framework action below warning history. Stop previews require
confirmation, show pending progress, and then explicit fictional reports. Only a
reported blocked participant exposes Kill; each Kill needs a target-specific risk
warning and authorization checkbox. Forced outcomes remain unconfirmed, not success.
Fixtures never mutate live service reports or obligations. Framework participants'
outcomes are retained separately; no whole-framework completion is inferred.

Every configured service uses the same explicit blocked-stop presentation scenario;
service identity no longer selects the outcome or Kill eligibility. Model tests pass
completed, failed and unknown reports for every service without an ordinary GUI
fixture selector. Decision 315 permits forced continuation of a retained blocked
attempt, not a new Kill after an arbitrary terminal failed attempt. Failed examples
explain this limitation and require service-owned assessment/manual intervention.

Independent individual service maintenance is accepted in Decision 314 and implemented
by the existing service-owned maintenance interface, not necessarily Controller
orchestration. This demo does not connect that interface or establish the GUI transport,
authorization or readback contracts. It does not simulate actual dependency ordering,
restart, supported recovery execution or preservation confirmation.

## GitHub Pages demonstration

The intended public URL is <https://nvl-lab.github.io/miceball_setup/>. The workflow
is prepared locally; adding it does not enable Pages or establish a live deployment.
This project site belongs to `NVL-Lab/miceball_setup` and is independent of the
organization homepage in `NVL-Lab/NVL-Lab.github.io`. No homepage repository,
custom domain, DNS setting, or separate deployment branch is involved.

After owner review, approved changes are committed and pushed through the normal
project workflow. `.github/workflows/deploy-gui-pages.yml` runs on pushes to `main`
that change any of:

- `gui/src/miceball_gui/static/**`
- `gui/tests/**`
- `.github/workflows/deploy-gui-pages.yml`

It runs the existing GUI-only Python and Node tests and JavaScript syntax checks,
then uses GitHub's `configure-pages`, `upload-pages-artifact` and `deploy-pages`
actions. There is no build or dependency-installation step. Only the contents of
`gui/src/miceball_gui/static/` are uploaded, with `index.html` at the artifact root;
framework sources, configuration, tests, and data are outside that artifact.
Relative asset URLs and module imports support the `/miceball_setup/` project path.

### One-time owner settings

Configure these only in **NVL-Lab/miceball_setup**, after approval:

1. **Settings → Pages → Build and deployment → Source: GitHub Actions**.
   Leave the custom-domain field empty. The workflow intentionally does not enable
   Pages automatically.
2. Check **Settings → Actions → General** allows the workflow and the official
   GitHub `actions/*` used by it. Organization policies must allow its requested
   `contents: read`, `pages: write`, and `id-token: write` job permissions.
   No personal access token or repository secret is needed.
3. Check the `github-pages` environment permits deployment from `main`. If required
   reviewers are configured, the owner must approve each pending deployment.
   The workflow itself rejects other branches and repositories.

Do not change the organization homepage's Pages settings or workflows.

### Manual deployment and published-version checks

After the reviewed workflow exists on `main`, open **Actions → Deploy GUI demo to
GitHub Pages → Run workflow**, select **main**, and run it. Manual runs from other
branches are skipped. An initial manual run can publish the site after enabling
Pages if no subsequent relevant push has triggered the workflow.

Inspect the run's test, upload, and deployment steps, its `github-pages` environment
link, and **Settings → Pages** for the published URL. A successful local check is
not confirmation of a successful public deployment.

To verify the version, match the successful deployment run's commit SHA against
the reviewed `main` commit. Hard-refresh the public URL and check the changed
feature. In browser developer tools, confirm the CSS, JavaScript and `.mjs` module
load successfully from `/miceball_setup/`, with no console errors or backend
requests. Check all six sections, Protocol Editor, and theme switching. The URL
stays the same across deployments while the repository name/domain stays the same.

Protocol edits, acknowledgments and catalog examples remain page-local and reset
on refresh. Only the theme preference uses browser-local storage, per origin; it
is not a framework record. GitHub Pages does not host an operational GUI backend.

### Active Session demonstration

**Navigation:** Use the top-left logo button (**Open navigation**) to expand the
unpinned menu. Selecting a tab closes it; hover/focus does not reopen it. The same
toggle, clicking outside, or Escape dismisses it. Pinning retains the expanded
workspace layout; the toggle can unpin and close it. Existing keyboard navigation
among tabs is preserved.

**Operation categories:** Session reports the available application definitions
for Experiment, Analysis, scientific Validation and operator interaction. The last
two remain unpopulated: no procedures, bounds, decisions or acknowledgment/outcome
fixtures have been supplied. Slice 6 adds no scientific examples or execution
semantics for them. This is deferred application work, not an architectural blocker.

**Device Validation (historical demonstration implementation):**
Before Session launch, enter a positive **Device Validation
maximum (seconds)** in Setup. No default is assumed. This field is needed only
for Validation; a missing value does not prevent normal Session/Experiment demos.
The captured limit cannot be changed by editing future Setup preparation.

The accepted [Decision 425 clarification](../docs/architecture_decisions.md#accepted-device-validation-maximum-clarification-2026-11-23)
changes this to a general Parameters control initialized to 5 seconds per GUI
opening, retained without persistence across Sessions and editable under existing
control authority. Each Validation captures its own maximum at admission; edits
affect only subsequent Validations. This bounded GUI/demonstration correction is
implemented; independent validation and audit are pending. Connected Device
Validation remains unavailable. The control is editable in connected mode under
existing browser authority, but does not enforce a hardware deadline there.

In Session, participating Experiment devices have **Validate** controls even when
their configuration is read-only. Validate opens the separate Device Validation
view in Experiment. **Stop Validation** immediately returns to normal monitoring,
without Session/Experiment Stop confirmation or history. The configured maximum
also ends the demonstration and reports its reason. Camera and position examples
reuse fixed synthetic output with an elapsed/update counter; water-delivery
actuators need only status. All activity is simulated; no physical actions occur.

Unavailable/unsupported cases or unverified concurrent device use show an
explanation rather than simulated activation. Stop a running device's activity
before trying the conflicting demo. These are not real authorization/readiness
decisions. Browser clocks can be throttled or suspended, so this timer is not a
hardware safety mechanism. Real activation, device ownership/compatibility,
autonomous deadline enforcement, cleanup and evidence remain future integration.
Device Validation does not count as a scientific Validation operation or alter
protocol/Free Mode history, configurations, results or recorded inputs.

Run focused checks with `node --test gui/tests/test_device_validation.mjs`.

**Previous recordings:** ROI identification and cursor calibration offer **Load
previous recording**, alongside their normal execution action. These are the
existing Analysis fixtures with recorded-input support; other operations do not
gain inferred support. Choose a file or, in supporting browsers, a nonempty folder
from any accessible Session/project. **Use selection** stages metadata only.
Choose an explicitly labeled simulated acceptance/rejection afterward; selecting
a file alone never satisfies the occurrence. Acceptance shows **Satisfied using
previous recording**, not new execution or acquisition. Prior results and input
decisions remain in history. Cancel/Escape preserves the old selection and adds
no history. Clear selection removes the staged input, not earlier decisions.

Only browser-provided names, relative paths (when available), sizes and timestamps
are retained in page memory. No absolute path, content reading, upload, import,
scientific suitability check or processing is performed. Folder support and empty
folder selection depend on the browser. Reload discards selection metadata.
Run focused checks with `node --test gui/tests/test_recording_selection.mjs`.

Choose an existing protocol for Protocol Mode or **None — Free Mode** before
launch. None is stored as an absent protocol (`null` in this JavaScript demo),
without creating a protocol definition. In Free Mode, use **Prepare operation**
in Session to choose from the existing Experiment/Analysis fixtures. Configure
Experiments in Parameters and launch them explicitly from Session. Operation
history retains separate occurrences, attempts and results; there is no required
next step or protocol-completion condition. Missing capabilities disable choices;
compatible does not mean ready. Both modes retain the launched physical device
pool despite subsequent Setup edits, and use the same Stop confirmations.

Run Free Mode model regressions with `node --test gui/tests/test_free_mode.mjs`.

Animal selections now restore their own summary metadata, including newly created
examples, in page memory only. Reload discards added animals. Setup animal changes
after launch do not change the active Session's captured animal identity.

Both Stop controls first require **Confirm Stop**. **Keep Running** or Escape
dismisses the dialog without starting any Stop or adding execution history.
After confirmation, the existing Stop/blocked-Stop/Kill previews are unchanged.

Setup's **Launch Session** captures a fixed browser-memory Session context and
opens Session; it does not start an Experiment. Subsequent Setup edits prepare a
future Session without changing the active procedure, identity, included steps or
device pool. Session, Parameters and Experiment use that captured context.
Existing illustrative results remain explicitly fictional. Finish any running
pre-launch preview before launching. Only one active demonstration Session is
supported; reload resets it. No Controller acceptance, reservations or durable
Session persistence are simulated by launch.

Run the focused active-context checks with
`node --test gui/tests/test_active_session.mjs` from the repository root.

## Contextual Parameters and mouse-date correction

Parameters is hidden in the sidebar by default. The existing Session View / Edit
Parameters action reveals it and opens the selected Session operation. Return to
Session or navigation to another main section hides the contextual entry without
clearing working values; the existing immediate working-edit contract is unchanged.
There is no Parameters editor or parameter store in Setup. Its other independent
disclosures and Expand All / Collapse All remain on one page. Multiple sections
may stay open; collapsing them preserves values and validation state.

Experiment places Show Parameters directly below Back to Session. Its right-side
read-only drawer reads the existing prepared active-Session configuration or fixed
executing/executed attempt, filters fields by participating devices, and never
creates defaults to fill missing information. Missing configuration is explained.
Experiment lifecycle updates preserve the drawer visibility choice, synchronize
button text/`aria-expanded`, and refresh prepared/executing/executed source labels.
The earlier empty drawer omitted prepared Session working values and depended on
executed attempts or an unrelated Setup store; that binding/store was removed.

Animal birth dates, Session calendar-date displays and saved-Session recording-date
metadata use YYYYMMDD. ISO dates remain unchanged in underlying models. Native
calendar inputs retain platform picker/validation behavior and show an adjacent
canonical YYYYMMDD readout because their editable visual format is browser/OS
controlled. Service events, completion timestamps and file/audit times are unchanged.
Storage History searches accept both YYYYMMDD and ISO calendar dates without
changing stored dates, ordinary search terms or filters.

This is browser-local presentation, not authoritative framework integration. No
Controller, scientific execution, service/NATS contract or configuration authority
changed. No critical alerts or general severity classification were added. Session
failure information is distinct from connection loss; disconnection, unreadiness
or command failure alone does not prove a service crash. Protocol Editor Cancel
and Copy to Edit worked in the tested environment; no Back/Exit control was added
and the cross-machine editing report remains unreproduced.

This usability slice is closed after owner visual approval and independent
re-audit **PASS, no confirmed P0-P3 findings**, at implementation commit
`d1718b4ccf81e627feea74ae274eafef7547b29b`. The
[closure evidence and limitations](../docs/gui_design_notes.md#gui-usability-closure-evidence)
distinguish implementation checks from independent audit, preserve both resolved
findings, and record the Windows in-app-browser/static-demo validation boundary.
Cross-browser/platform and exhaustive interleaving behavior remain unverified;
this is not live framework/NATS integration or deployment certification.
Static app entry/dependency URLs remain identical to avoid duplicate shell
initialization. A clean preview origin was used after development cache changes.
