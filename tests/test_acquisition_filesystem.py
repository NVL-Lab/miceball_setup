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


if __name__ == '__main__':
    unittest.main()
