"""Required node filesystem workflows with simulated Linux mount responses only."""

import contextlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from lab_sync_acquisition import AcquisitionNode, DeviceManager
from lab_sync_acquisition import acquisition_filesystem as filesystem
from lab_sync_acquisition.local_storage import LocalStorageManager
from lab_sync_acquisition.service_startup import load_acquisition_node
from lab_sync_acquisition.session import ExperimentConfiguration
from lab_sync_acquisition import (DeviceDeclaration, ScientificProductDeclaration,
    ScientificOutputSelection, SynchronizationManager, ActiveExperimentRuntimeContext)
from tests.test_scientific_acquisition_persistence import ScientificEventAdapter
from scripts import install_framework as installer
from tests.fakes import ReadyFakeAdapter


class RequiredAcquisitionFilesystemTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        target = self.root.as_posix()
        if sys.platform == 'win32':
            target = target[2:]  # Linux-style declaration resolving to the same disposable C: directory.
        self.declaration = {'required': True, 'uuid': 'test-filesystem-123', 'mount_point': target}
        self.data = self.root / 'scientific'
        self.errors = self.root / 'errors'
        self.identity = self.declaration['uuid']
        self.mounts = 0
        self.mount_status = 0
        self.mount_identity = self.declaration['uuid']
        self.backing_identity = self.identity
        self.backing_overrides = {}
        self.inspected_backing_paths = []
        self.fstab = filesystem.required_filesystem_fstab(b'# existing unrelated entry\n', self.declaration)

    def run_os(self, arguments, **kwargs):
        if arguments[0] == 'findmnt':
            if '--target' in arguments:
                path = Path(arguments[arguments.index('--target') + 1])
                self.inspected_backing_paths.append(path)
                identity = self.backing_identity
                target = self.declaration['mount_point']
                for parent, value in self.backing_overrides.items():
                    if path.is_relative_to(parent):
                        identity = value
                        target = parent.as_posix()[2:] if parent.drive else parent.as_posix()
                return SimpleNamespace(returncode=0, stdout=json.dumps({'filesystems': [{
                    'target': target, 'uuid': identity}]}))
            if self.identity is None:
                return SimpleNamespace(returncode=1, stdout='')
            return SimpleNamespace(returncode=0, stdout=json.dumps({'filesystems': [{
                'target': self.declaration['mount_point'], 'uuid': self.identity}]}))
        self.assertEqual(arguments, ['mount', '--', self.declaration['mount_point']])
        self.mounts += 1
        if self.mount_status == 0:
            self.identity = self.mount_identity
        return SimpleNamespace(returncode=self.mount_status)

    @contextlib.contextmanager
    def operating_system(self):
        read = Path.read_bytes
        def read_bytes(path):
            return self.fstab if str(path).replace('\\', '/') == '/etc/fstab' else read(path)
        with patch.object(filesystem.sys, 'platform', 'linux'), \
                patch.object(filesystem.subprocess, 'run', side_effect=self.run_os), \
                patch.object(Path, 'read_bytes', read_bytes):
            yield

    def node(self, declaration=True, *, session_id='session'):
        return AcquisitionNode(session_id=session_id, node_id='node', role='acquisition',
            device_manager=DeviceManager([ReadyFakeAdapter('device', 'fake', ('stream',), True)]), synchronization_source_id='clock',
            default_local_storage_root=self.data, error_evidence_location=str(self.errors),
            required_filesystem=self.declaration if declaration else None)

    def storage_readiness(self, node):
        return next(r for r in node.check_ready()['service_readiness'] if r.component_id == 'failure_evidence')

    def test_undeclared_node_retains_storage_behavior_without_os_calls(self):
        with patch.object(filesystem.subprocess, 'run', side_effect=AssertionError('Unexpected mount inspection')):
            node = self.node(False)
            self.assertTrue(self.storage_readiness(node).ready)
            self.assertTrue(node.prepare_local_storage('session', []).check_ready().ready)

    def test_correct_mount_preserves_normal_storage_preparation(self):
        with self.operating_system():
            node = self.node()
            self.assertTrue(self.storage_readiness(node).ready)
            self.assertTrue(node.prepare_local_storage('session', []).check_ready().ready)
        self.assertEqual(self.mounts, 0)

    def test_nested_scientific_filesystem_blocks_existing_and_missing_destinations(self):
        nested = self.root / 'nested-scientific-volume'
        nested.mkdir()
        self.backing_overrides[nested] = 'another-filesystem'
        for existing in (False, True):
            with self.subTest(existing=existing), self.operating_system():
                self.data = nested / ('existing' if existing else 'missing')
                if existing:
                    self.data.mkdir()
                node = self.node()
                self.assertFalse(self.storage_readiness(node).ready)
                with self.assertRaises(OSError):
                    node.prepare_local_storage('session', [])
                if not existing:
                    self.assertFalse(self.data.exists())
        self.assertFalse(self.errors.exists())

    def test_nested_failure_evidence_filesystem_prevents_directory_creation(self):
        nested = self.root / 'nested-errors-volume'
        nested.mkdir()
        self.errors = nested / 'errors'
        self.backing_overrides[nested] = 'another-filesystem'
        with self.operating_system():
            node = self.node()
            self.assertFalse(self.storage_readiness(node).ready)
        self.assertFalse(self.errors.exists())

    def test_unknown_backing_identity_is_not_ready(self):
        self.backing_identity = None
        with self.operating_system():
            node = self.node()
            self.assertFalse(self.storage_readiness(node).ready)
            with self.assertRaises(OSError):
                node.prepare_local_storage('session', [])
        self.assertFalse(self.errors.exists())
        self.assertFalse(self.data.exists())

    def test_missing_destination_uses_existing_ancestor_without_creating_it(self):
        self.data = self.root / 'not-created' / 'scientific'
        with self.operating_system():
            node = self.node()
            node.prepare_local_storage('session', [])
        self.assertIn(self.root, self.inspected_backing_paths)
        self.assertTrue(all(path.exists() for path in self.inspected_backing_paths))
        self.assertFalse(self.data.parent.exists())

    def test_installer_prepares_valid_directories_with_verified_backing(self):
        settings = dict(required_filesystem=self.declaration,
                        local_storage_root=self.data.name, error_evidence_location=self.errors.name)
        with self.operating_system(), patch.object(installer.os, 'geteuid', return_value=1001, create=True):
            installer._prepare_node_directories(self.root / 'node.json', settings)
        self.assertTrue(self.data.is_dir())
        self.assertTrue(self.errors.is_dir())
        self.assertTrue(self.inspected_backing_paths)

    def test_manual_backing_filesystem_recovery_restores_same_node(self):
        self.backing_identity = 'wrong-volume'
        with self.operating_system():
            node = self.node()
            self.assertFalse(self.storage_readiness(node).ready)
            self.backing_identity = self.declaration['uuid']
            self.assertTrue(self.storage_readiness(node).ready)
            self.assertTrue(node.prepare_local_storage('session', []).check_ready().ready)
        self.assertEqual(self.mounts, 0)

    def test_direct_construction_rejects_protected_ancestor_before_mount_attempt(self):
        self.data = self.root.parent
        with self.operating_system():
            with self.assertRaises(ValueError):
                self.node()
        self.assertEqual(self.mounts, 0)
        self.assertFalse(self.errors.exists())

    def test_absent_authorized_mount_is_attempted_once_and_verified(self):
        self.identity = None
        with self.operating_system():
            node = self.node()
            self.assertTrue(self.storage_readiness(node).ready)
            self.assertTrue(self.storage_readiness(node).ready)
        self.assertEqual(self.mounts, 1)

    def test_failed_mount_blocks_all_node_storage_paths_without_underlying_writes(self):
        self.identity, self.mount_status = None, 1
        with self.operating_system():
            node = self.node()
            report = self.storage_readiness(node)
            self.assertFalse(report.ready)
            self.assertIn('Startup mount failed', report.reason)
            for operation in (
                    lambda: node.prepare_local_storage('session', []),
                    lambda: node.attach_local_storage_manager(LocalStorageManager(self.data, 'session', 'node'), []),
                    lambda: node.read_historical_artifacts(),
                    lambda: node.read_storage_history(session_id='session'),
                    lambda: node.deletion_evidence(),
                    lambda: node.delete_original_artifacts(operation_id='delete', request={'session_id': 'old'})):
                with self.assertRaises(OSError):
                    operation()
            self.assertFalse(self.storage_readiness(node).ready)
        self.assertFalse(self.data.exists())
        self.assertFalse(self.errors.exists())
        self.assertEqual(self.mounts, 1)

    def test_wrong_identity_is_not_replaced_and_never_writes(self):
        self.identity = 'another-filesystem'
        with self.operating_system():
            node = self.node()
            self.assertIn('Different filesystem', self.storage_readiness(node).reason)
            with self.assertRaises(OSError):
                node.prepare_local_storage('session', [])
        self.assertEqual(self.mounts, 0)
        self.assertFalse(self.errors.exists())
        self.assertFalse(self.data.exists())

    def test_successful_mount_command_without_correct_identity_remains_not_ready(self):
        self.identity, self.mount_identity = None, 'wrong-mounted-filesystem'
        with self.operating_system():
            node = self.node()
            self.assertFalse(self.storage_readiness(node).ready)
            with self.assertRaises(OSError):
                node.prepare_local_storage('session', [])
        self.assertEqual(self.mounts, 1)
        self.assertFalse(self.data.exists())
        self.assertFalse(self.errors.exists())

    def test_manual_mount_restores_readiness_without_restart_or_automatic_retry(self):
        self.identity, self.mount_status = None, 1
        with self.operating_system():
            node = self.node()
            self.assertFalse(self.storage_readiness(node).ready)
            self.identity = self.declaration['uuid']
            self.assertTrue(self.storage_readiness(node).ready)
            self.assertTrue(node.prepare_local_storage('session', []).check_ready().ready)
        self.assertEqual(self.mounts, 1)

    def test_mount_without_authorized_entry_is_not_attempted(self):
        self.identity = None
        self.fstab = b'# not configured\n'
        with self.operating_system():
            node = self.node()
            self.assertFalse(self.storage_readiness(node).ready)
        self.assertEqual(self.mounts, 0)
        self.assertFalse(self.errors.exists())

    def test_boot_only_or_revoked_user_mount_permission_is_not_bypassed(self):
        for options in ('defaults', 'user,nouser'):
            with self.subTest(options=options), self.operating_system():
                self.identity = None
                self.fstab = f"UUID={self.declaration['uuid']} {self.declaration['mount_point']} ext4 {options} 0 2\n".encode()
                node = self.node()
                self.assertFalse(self.storage_readiness(node).ready)
        self.assertEqual(self.mounts, 0)

    def test_session_initialization_and_capacity_recheck_mount_before_storage_access(self):
        with self.operating_system():
            node = self.node()
            node.prepare_local_storage('session', [])
            unbound = self.node(session_id=None)
            self.identity = None
            capacity = node.check_experiment_capacity([], ExperimentConfiguration(5))
            self.assertFalse(capacity['ready'])
            self.assertIn('not mounted', capacity['reason'])
            self.assertTrue(unbound.reserve('session'))
            with self.assertRaisesRegex(OSError, 'not mounted'):
                unbound.initialize_session('session', unbound.declared_devices)
            self.assertFalse(self.data.exists())

    def test_disabled_requirement_preserves_legacy_behavior(self):
        self.declaration['required'] = False
        with patch.object(filesystem.subprocess, 'run', side_effect=AssertionError('Unexpected OS call')):
            node = self.node()
            self.assertTrue(self.storage_readiness(node).ready)

    def test_malformed_declarations_are_rejected_before_os_access(self):
        for change in ({'required': 1}, {'uuid': ''}, {'uuid': '../device'},
                       {'mount_point': '/'}, {'mount_point': '/mount/../other'}, {'mount_point': 'relative'}):
            with self.subTest(change=change), patch.object(filesystem.subprocess, 'run') as run:
                self.declaration.update(change)
                with self.assertRaises(ValueError):
                    self.node()
                run.assert_not_called()
                self.declaration = {'required': True, 'uuid': 'test-filesystem-123',
                                    'mount_point': self.root.as_posix()[2:] if sys.platform == 'win32' else self.root.as_posix()}

    def test_permission_failure_remains_not_ready_on_correct_mount(self):
        with self.operating_system():
            node = self.node()
            with patch('lab_sync_acquisition.acquisition_node.NamedTemporaryFile', side_effect=PermissionError('service account denied')):
                report = self.storage_readiness(node)
            self.assertFalse(report.ready)
            self.assertIn('service account denied', report.reason)

    def test_storage_override_cannot_escape_declared_mount(self):
        with self.operating_system():
            node = self.node()
            with self.assertRaisesRegex(OSError, 'within the required filesystem'):
                node.prepare_local_storage('session', [], root_path=self.root.parent / 'outside')

    def test_unresolvable_storage_path_is_not_ready_without_directory_writes(self):
        with self.operating_system():
            node = self.node()
            with patch.object(Path, 'resolve', side_effect=RuntimeError('Symlink loop')):
                report = self.storage_readiness(node)
                self.assertFalse(report.ready)
                self.assertIn('path resolution is unconfirmed', report.reason)
        self.assertFalse(self.errors.exists())

    def test_loader_forwards_declaration_without_touching_unmounted_storage(self):
        from tests.test_install_framework import FrameworkInstallerTests
        fixture = FrameworkInstallerTests()
        fixture.setUp()
        try:
            hardware = fixture.hardware()
            document = json.loads(hardware.read_bytes())
            document.update(required_filesystem=self.declaration, local_storage_root=str(self.data),
                            error_evidence_location=str(self.errors))
            hardware.write_text(json.dumps(document))
            with self.operating_system():
                self.identity, self.mount_status = None, 1
                node = load_acquisition_node(hardware, 'clock')
                self.assertFalse(self.storage_readiness(node).ready)
            self.assertFalse(self.errors.exists())
            self.assertFalse(self.data.exists())
        finally:
            fixture.doCleanups()

    def test_relative_hardware_paths_use_hardware_directory_not_working_directory(self):
        from tests.test_install_framework import FrameworkInstallerTests
        fixture = FrameworkInstallerTests()
        fixture.setUp()
        try:
            document = json.loads(fixture.hardware().read_bytes())
            document.update(required_filesystem=self.declaration,
                            local_storage_root=self.data.name, error_evidence_location=self.errors.name)
            hardware = self.root / 'node.json'
            hardware.write_text(json.dumps(document))
            with self.operating_system():
                node = load_acquisition_node(hardware, 'clock')
                self.assertEqual(node.default_local_storage_root, self.data)
                self.assertTrue(self.storage_readiness(node).ready)
            document['local_storage_root'] = '..'
            hardware.write_text(json.dumps(document))
            with patch.object(filesystem.subprocess, 'run') as run:
                with self.assertRaises(ValueError):
                    load_acquisition_node(hardware, 'clock')
                run.assert_not_called()
        finally:
            fixture.doCleanups()

    def test_inspection_failure_is_not_treated_as_absence_or_mount_authority(self):
        with patch.object(filesystem.sys, 'platform', 'linux'), \
                patch.object(filesystem.subprocess, 'run', side_effect=subprocess.TimeoutExpired('findmnt', 10)) as run:
            node = self.node()
            self.assertFalse(self.storage_readiness(node).ready)
            self.assertTrue(all(call.args[0][0] == 'findmnt' for call in run.call_args_list))


class NodeMountInstallationTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.fstab = self.root / 'fstab'
        self.original = b'# keep comment\nUUID=other /other ext4 defaults 0 2\n'
        self.fstab.write_bytes(self.original)
        self.declaration = {'required': True, 'uuid': 'fixture-uuid', 'mount_point': '/fixture-storage'}

    def test_valid_existing_entry_is_preserved_byte_for_byte(self):
        contents = self.original + b'UUID=fixture-uuid /fixture-storage ext4 noauto,user 0 2\n'
        self.assertEqual(filesystem.required_filesystem_fstab(contents, self.declaration), contents)

    def test_invalid_protected_parent_is_rejected_before_mount_preparation(self):
        for field in ('local_storage_root', 'error_evidence_location'):
            with self.subTest(field=field):
                protected = self.root / field
                target = (protected / 'mount').as_posix()
                if sys.platform == 'win32':
                    target = target[2:]
                declaration = dict(self.declaration, mount_point=target)
                document = dict(required_filesystem=declaration,
                    local_storage_root=str(protected / 'mount' / 'science'),
                    error_evidence_location=str(protected / 'mount' / 'errors'))
                document[field] = field  # Relative to the hardware file, not the installer CWD.
                publications = []
                with patch.object(installer.sys, 'platform', 'linux'), \
                        patch.object(installer, '_confirm', return_value=True), \
                        patch.dict(installer._PUBLICATION, read_configuration_bytes=lambda path: self.original,
                            publish_configuration=lambda *args: publications.append(args)), \
                        contextlib.redirect_stdout(io.StringIO()):
                    rejected = False
                    try:
                        plan = installer._node_mount_plan((self.root / 'node.json', json.dumps(document).encode()))
                        installer._apply_node_mount_plan(plan)
                    except ValueError:
                        rejected = True
                self.assertFalse(protected.exists(), 'Protected parent created before mount verification')
                self.assertTrue(rejected)
                self.assertEqual(publications, [])

    def test_conflicting_entries_require_administrator_resolution(self):
        for entry in (b'UUID=wrong /fixture-storage ext4 user 0 2\n',
                      b'UUID=fixture-uuid /fixture-storage ext4 user 0 2\n' * 2):
            with self.subTest(entry=entry), self.assertRaises(ValueError):
                filesystem.required_filesystem_fstab(self.original + entry, self.declaration)

    def test_existing_boot_mount_configuration_does_not_require_rewriting(self):
        for source in ('UUID=fixture-uuid', '/dev/disk/by-uuid/fixture-uuid'):
            contents = self.original + (source + ' /fixture-storage ext4 defaults 0 2\n').encode()
            self.assertEqual(filesystem.required_filesystem_fstab(contents, self.declaration), contents)

    def test_approved_addition_preserves_unrelated_bytes_and_uses_protected_publication(self):
        target = (self.root / 'mount').as_posix()
        if sys.platform == 'win32':
            target = target[2:]
        declaration = dict(self.declaration, mount_point=target)
        candidate = filesystem.required_filesystem_fstab(self.original, declaration)
        installer._apply_node_mount_plan((self.fstab, self.original, candidate, declaration,
                                         (Path(target) / 'science', Path(target) / 'errors')))
        self.assertEqual(self.fstab.read_bytes(), self.original + f'UUID=fixture-uuid {target} auto noauto,user 0 0\n'.encode())

    def test_changed_configuration_is_not_overwritten(self):
        candidate = filesystem.required_filesystem_fstab(self.original, self.declaration)
        self.fstab.write_bytes(self.original + b'# another administrator\n')
        with self.assertRaisesRegex(RuntimeError, 'changed during setup'):
            installer._apply_node_mount_plan((self.fstab, self.original, candidate, self.declaration,
                                             (Path('/fixture-storage/science'), Path('/fixture-storage/errors'))))
        self.assertEqual(self.fstab.read_bytes(), self.original + b'# another administrator\n')

    def test_redirected_paths_are_revalidated_before_mount_configuration_mutation(self):
        mount = self.root / 'mount'
        target = mount.as_posix()[2:] if mount.drive else mount.as_posix()
        declaration = dict(self.declaration, mount_point=target)
        science, errors = mount / 'science', mount / 'errors'
        candidate = filesystem.required_filesystem_fstab(self.original, declaration)
        resolve = Path.resolve
        def redirected(path, *args, **kwargs):
            return self.root if path == science else resolve(path, *args, **kwargs)
        with patch.object(Path, 'resolve', redirected):
            with self.assertRaises(ValueError):
                installer._apply_node_mount_plan((self.fstab, self.original, candidate, declaration, (science, errors)))
        self.assertEqual(self.fstab.read_bytes(), self.original)
        self.assertFalse(mount.exists())

    def test_mount_point_used_as_storage_root_is_never_created_on_underlying_filesystem(self):
        for existing in (False, True):
            with self.subTest(existing=existing):
                mount = self.root / ('existing-mount' if existing else 'absent-mount')
                target = mount.as_posix()[2:] if mount.drive else mount.as_posix()
                declaration = dict(self.declaration, mount_point=target)
                if existing:
                    mount.mkdir()
                candidate = filesystem.required_filesystem_fstab(self.original, declaration)
                plan = (self.fstab, self.original, candidate, declaration, (mount, mount / 'errors'))
                if existing:
                    installer._apply_node_mount_plan(plan)
                    self.assertEqual(self.fstab.read_bytes(), candidate)
                else:
                    with self.assertRaises(ValueError):
                        installer._apply_node_mount_plan(plan)
                    self.assertEqual(self.fstab.read_bytes(), self.original)
                    self.assertFalse(mount.exists())
                self.assertFalse((mount / 'errors').exists())

    def test_declined_administrator_authorization_does_not_publish(self):
        document = json.dumps({'required_filesystem': self.declaration,
                               'local_storage_root': '/fixture-storage/science',
                               'error_evidence_location': '/fixture-storage/errors'}).encode()
        with patch.object(installer.sys, 'platform', 'linux'), \
                patch.dict(installer._PUBLICATION, read_configuration_bytes=lambda path: self.original), \
                patch.object(installer, '_confirm', return_value=False), contextlib.redirect_stdout(io.StringIO()):
            with self.assertRaisesRegex(RuntimeError, 'declined'):
                installer._node_mount_plan((self.root / 'node.json', document))
        self.assertEqual(self.fstab.read_bytes(), self.original)

    def test_installer_creates_no_protected_directories_without_verified_mount(self):
        settings = {'required_filesystem': self.declaration, 'local_storage_root': 'scientific', 'error_evidence_location': 'errors'}
        with patch.dict(installer._FILESYSTEM, verify_required_filesystem=lambda *args: (_ for _ in ()).throw(OSError('not mounted'))), \
                contextlib.redirect_stdout(io.StringIO()) as output:
            installer._prepare_node_directories(self.root / 'node.json', settings)
        self.assertIn('PENDING / NOT VERIFIED', output.getvalue())
        self.assertFalse((self.root / 'scientific').exists())
        self.assertFalse((self.root / 'errors').exists())

    def test_authorized_permission_setup_targets_only_configured_directories(self):
        settings = {'required_filesystem': self.declaration, 'local_storage_root': 'scientific', 'error_evidence_location': 'errors'}
        with patch.dict(installer._FILESYSTEM, verify_required_filesystem=lambda *args: None), \
                patch.object(installer.os, 'geteuid', return_value=0, create=True), \
                patch.dict(sys.modules, pwd=SimpleNamespace(getpwnam=lambda name: SimpleNamespace(pw_uid=1001))), \
                patch.object(installer, '_ask', return_value='ordinary-user'), \
                patch.object(installer, '_confirm', return_value=True), \
                patch.object(installer.os, 'chown', create=True) as chown:
            installer._prepare_node_directories(self.root / 'node.json', settings)
        self.assertEqual([call.args for call in chown.call_args_list], [
            (self.root / 'scientific', 1001, -1), (self.root / 'errors', 1001, -1)])

    def test_declined_permission_setup_creates_no_protected_directories(self):
        settings = {'required_filesystem': self.declaration, 'local_storage_root': 'scientific', 'error_evidence_location': 'errors'}
        with patch.dict(installer._FILESYSTEM, verify_required_filesystem=lambda *args: None), \
                patch.object(installer.os, 'geteuid', return_value=0, create=True), \
                patch.dict(sys.modules, pwd=SimpleNamespace(getpwnam=lambda name: SimpleNamespace(pw_uid=1001))), \
                patch.object(installer, '_ask', return_value='ordinary-user'), \
                patch.object(installer, '_confirm', return_value=False):
            with self.assertRaises(RuntimeError):
                installer._prepare_node_directories(self.root / 'node.json', settings)
        self.assertFalse((self.root / 'scientific').exists())
        self.assertFalse((self.root / 'errors').exists())


class ConcreteStorageFilesystemTests(unittest.TestCase):
    def setUp(self):
        self.fixture = RequiredAcquisitionFilesystemTests()
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.root = self.fixture.root
        self.data = self.fixture.data

    def node(self, *, session='session', enabled=True):
        adapter = ScientificEventAdapter()
        adapter.initialize({})
        product = ScientificProductDeclaration('events', 'events', {'value': 'number'}, 'jsonl')
        declaration = DeviceDeclaration('camera', 'fake', True, True, ('events',), (product,))
        node = AcquisitionNode(session, DeviceManager([adapter]), SynchronizationManager(),
            node_id='node', role='acquisition', device_declarations=(declaration,),
            default_local_storage_root=self.data, error_evidence_location=str(self.fixture.errors),
            required_filesystem=self.fixture.declaration if enabled else None)
        return node, declaration

    def prepare(self, node, declaration, experiment='experiment'):
        manager = node.prepare_local_storage('session', (declaration,))
        node.start_runtime()
        return manager, node.prepare_experiment_scientific_outputs(experiment,
            (ScientificOutputSelection('camera', 'node', 'events'),),
            configuration=ExperimentConfiguration(60, {'node': 1000000},
                                                 participating_devices={'node': ['camera']}))

    def seed_artifact(self):
        manager = LocalStorageManager(self.data, 'old', 'node')
        self.assertTrue(manager.check_ready().ready)
        artifact = manager.create_stream(session_id='old', experiment_id='experiment', acquisition_node_id='node',
            source_component_id='camera', data_product_id='events', artifact_type='events', schema={})
        manager.finalize_all()
        manager.cleanup()
        return artifact

    def deletion_request(self):
        return {'session_id': 'old', 'experiment_ids': None, 'policy': 'manual',
                'administrator_mode': True, 'confirmed': True, 'warning_acknowledged': True}

    def test_foreign_session_and_experiment_destinations_never_create_streams(self):
        for name, suffix in (('session', ('session',)), ('experiment', ('session', 'experiment'))):
            with self.subTest(destination=name):
                foreign = self.data.joinpath(*suffix)
                foreign.mkdir(parents=True, exist_ok=True)
                self.fixture.backing_overrides = {foreign: 'foreign-volume'}
                with self.fixture.operating_system():
                    node, declaration = self.node()
                    rejected = False
                    try:
                        manager, report = self.prepare(node, declaration)
                        rejected = not report.ready
                    except OSError:
                        rejected = True
                    finally:
                        if node.status()['is_running']:
                            node.stop_runtime()
                        if node.local_storage_manager is not None:
                            node.local_storage_manager.cleanup()
                self.assertTrue(rejected)
                self.assertFalse(list(foreign.rglob('rows.jsonl')))

    def test_foreign_stream_destination_is_identified_before_creation(self):
        foreign = self.data / 'session' / 'experiment' / 'fixed-stream'
        foreign.mkdir(parents=True)
        self.fixture.backing_overrides[foreign] = 'foreign-volume'
        with self.fixture.operating_system(), patch('lab_sync_acquisition.local_storage.uuid4',
                                                     return_value=SimpleNamespace(hex='fixed-stream')):
            node, declaration = self.node()
            try:
                _, report = self.prepare(node, declaration)
                self.assertFalse(report.ready)
                self.assertIn('filesystem', report.reason)
            finally:
                node.stop_runtime()
                node.local_storage_manager.cleanup()
        self.assertEqual(list(foreign.iterdir()), [])

    def test_failure_evidence_file_on_foreign_filesystem_is_not_appended(self):
        self.data.mkdir()
        evidence = self.data / 'local_storage_evidence.jsonl'
        evidence.write_text('preserved\n')
        self.fixture.backing_overrides[evidence] = 'foreign-volume'
        with self.fixture.operating_system():
            node, declaration = self.node()
            try:
                _, report = self.prepare(node, declaration)
                self.assertFalse(report.ready)
            except OSError:
                pass
        self.assertEqual(evidence.read_text(), 'preserved\n')
        self.assertFalse((self.data / 'session').exists())

    def test_recording_preserves_rows_without_per_observation_inspection(self):
        with self.fixture.operating_system():
            node, declaration = self.node()
            manager, report = self.prepare(node, declaration)
            self.assertTrue(report.ready, report.reason)
            try:
                node.activate_experiment_runtime(ActiveExperimentRuntimeContext('experiment', 0, 60), ())
                before = len(self.fixture.inspected_backing_paths)
                for _ in range(3):
                    self.assertEqual(node.run_one_iteration().scientific_observations, 1)
                self.assertEqual(len(self.fixture.inspected_backing_paths), before)
                manifest, = manager.manifests
                manager.flush(manifest.storage_id)
                self.assertEqual(len(Path(manifest.local_storage_path).read_text().splitlines()), 3)
            finally:
                node.stop_runtime()
                manager.cleanup()

    def test_historical_foreign_subtree_is_not_read_or_deleted(self):
        artifact = self.seed_artifact()
        foreign = self.data / 'old'
        self.fixture.backing_overrides[foreign] = 'foreign-volume'
        original = Path(artifact.local_storage_path)
        with self.fixture.operating_system():
            node, _ = self.node()
            report = node.read_historical_artifacts(session_id='old')
            self.assertTrue(report['issues'])
            self.assertFalse(any(e['identity_confirmed'] for e in report['artifacts']))
            with self.assertRaises((OSError, RuntimeError)):
                node.delete_original_artifacts(operation_id='blocked', request=self.deletion_request())
        self.assertTrue(original.exists())
        self.assertFalse((self.data / 'deletion_operations').exists())

    def test_legacy_recording_never_requires_mount_inspection(self):
        with patch.object(filesystem.subprocess, 'run', side_effect=AssertionError('Unexpected filesystem inspection')):
            node, declaration = self.node(enabled=False)
            manager, report = self.prepare(node, declaration)
            self.assertTrue(report.ready, report.reason)
            try:
                node.activate_experiment_runtime(ActiveExperimentRuntimeContext('experiment', 0, 60), ())
                self.assertEqual(node.run_one_iteration().scientific_observations, 1)
            finally:
                node.stop_runtime()
                manager.cleanup()

    def test_hdf5_recording_keeps_verified_handle_without_per_frame_inspection(self):
        import h5py
        import numpy as np
        with self.fixture.operating_system():
            manager = LocalStorageManager(self.data, 'session', 'node')
            manager.require_filesystem(self.fixture.declaration)
            self.assertTrue(manager.check_ready().ready)
            artifact = manager.create_stream(session_id='session', experiment_id='experiment',
                acquisition_node_id='node', source_component_id='camera', data_product_id='frames',
                artifact_type='camera_frames', schema={'frame_shape': [2, 2], 'frame_dtype': 'uint8'},
                storage_format='hdf5')
            try:
                before = len(self.fixture.inspected_backing_paths)
                for index in range(2):
                    manager.append_rows(artifact.storage_id, [{'session_time_s': float(index),
                        'experiment_time_s': float(index), 'acquisition_node_local_time_s': float(index),
                        'timestamp_status': 'runtime_timestamped', 'experiment_id': 'experiment',
                        'frame_index': index, 'frame': np.full((2, 2), index, dtype='uint8')}])
                self.assertEqual(len(self.fixture.inspected_backing_paths), before)
                manager.finalize_all()
                with h5py.File(artifact.local_storage_path, 'r') as saved:
                    self.assertEqual(saved['frames'].shape, (2, 2, 2))
                    np.testing.assert_array_equal(saved['frames'][1], np.ones((2, 2), dtype='uint8'))
            finally:
                manager.cleanup()

    def test_separate_failure_destination_does_not_block_valid_scientific_preparation(self):
        self.fixture.errors.mkdir()
        self.fixture.backing_overrides[self.fixture.errors] = 'foreign-volume'
        with self.fixture.operating_system():
            node, declaration = self.node()
            manager = node.prepare_local_storage('session', (declaration,))
            self.assertTrue(manager.check_ready().ready)
            self.assertFalse(node.check_ready()['ready'])
            with self.assertRaisesRegex(RuntimeError, 'failure evidence location'):
                node.start_runtime()
            self.assertEqual(list(self.fixture.errors.iterdir()), [])
            self.fixture.backing_overrides.clear()
            self.assertTrue(node.check_ready()['ready'])
            self.assertIs(node.local_storage_manager, manager)
            manager.cleanup()

    def test_historical_readback_and_deletion_keep_authoritative_outcomes(self):
        artifact = self.seed_artifact()
        with self.fixture.operating_system():
            node, _ = self.node()
            report = node.read_historical_artifacts(session_id='old')
            self.assertTrue(report['artifacts'][0]['identity_confirmed'])
            outcome = node.delete_original_artifacts(operation_id='delete-old', request=self.deletion_request())
            self.assertTrue(outcome['finished'])
            self.assertEqual(outcome['files'][0]['status'], 'deleted')
            history = node.read_storage_history(session_id='old')['deletions']
            self.assertEqual(history['issues'], [])
            self.assertEqual(history['operations'][0], outcome)
        self.assertFalse(Path(artifact.local_storage_path).exists())

    def test_deletion_intent_failure_keeps_original_untouched(self):
        artifact = self.seed_artifact()
        from lab_sync_acquisition import local_storage
        with self.fixture.operating_system():
            node, _ = self.node()
            with patch.object(local_storage.os, 'fsync', side_effect=OSError('durability unavailable')):
                with self.assertRaises(OSError):
                    node.delete_original_artifacts(operation_id='failed-intent', request=self.deletion_request())
        self.assertTrue(Path(artifact.local_storage_path).exists())

    def test_deletion_duplicate_after_replacement_reads_exact_outcome_without_unlink(self):
        artifact = self.seed_artifact()
        with self.fixture.operating_system():
            node, _ = self.node()
            first = node.delete_original_artifacts(operation_id='duplicate', request=self.deletion_request())
            replacement, _ = self.node()
            unlink = Path.unlink
            def no_repeated_unlink(path, *args, **kwargs):
                self.assertNotEqual(path, Path(artifact.local_storage_path))
                return unlink(path, *args, **kwargs)
            with patch.object(Path, 'unlink', no_repeated_unlink):
                repeated = replacement.delete_original_artifacts(operation_id='duplicate', request=self.deletion_request())
            self.assertEqual(repeated, first)

    def test_interrupted_deletion_outcome_remains_unconfirmed_after_replacement(self):
        artifact = self.seed_artifact()
        from lab_sync_acquisition import local_storage
        with self.fixture.operating_system():
            node, _ = self.node()
            with patch.object(local_storage.os, 'replace', side_effect=OSError('outcome publication interrupted')):
                with self.assertRaises(OSError):
                    node.delete_original_artifacts(operation_id='interrupted', request=self.deletion_request())
            replacement, _ = self.node()
            history = replacement.read_storage_history(session_id='old')['deletions']
            self.assertFalse(history['operations'][0]['finished'])
            self.assertEqual(history['reconciliation'][0]['status'], 'missing_deletion_unconfirmed')
        self.assertFalse(Path(artifact.local_storage_path).exists())

    def test_foreign_deletion_directory_cannot_receive_intent_or_hide_uncertainty(self):
        self.data.mkdir()
        foreign = self.data / 'deletion_operations'
        foreign.mkdir()
        self.fixture.backing_overrides[foreign] = 'foreign-volume'
        with self.fixture.operating_system():
            node, _ = self.node()
            with self.assertRaises(OSError):
                node.deletion_evidence()
            with self.assertRaises(OSError):
                node.delete_original_artifacts(operation_id='blocked', request={'session_id': 'old'})
        self.assertEqual(list(foreign.iterdir()), [])

    def test_preconstructed_manager_inherits_requirement_without_allowing_removal(self):
        with self.fixture.operating_system():
            node, declaration = self.node()
            manager = LocalStorageManager(self.data, 'session', 'node')
            node.attach_local_storage_manager(manager, (declaration,))
            manager.require_filesystem(None)
            foreign = self.data / 'session' / 'experiment'
            foreign.mkdir(parents=True)
            self.fixture.backing_overrides[foreign] = 'foreign-volume'
            with self.assertRaises(OSError):
                manager.create_stream(session_id='session', experiment_id='experiment', acquisition_node_id='node',
                    source_component_id='camera', data_product_id='events', artifact_type='events', schema={})
            self.assertEqual(list(foreign.iterdir()), [])
            manager.cleanup()


if __name__ == '__main__':
    unittest.main()
