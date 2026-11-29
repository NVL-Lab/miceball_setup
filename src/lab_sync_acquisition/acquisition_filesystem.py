"""Optional AcquisitionNode filesystem identity and standard Linux mount boundary."""

import json
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys


def validate_required_filesystem(declaration):
    """Validate an optional hardware declaration without accessing storage."""
    if declaration is None:
        return
    if (not isinstance(declaration, dict)
            or set(declaration) != {'required', 'uuid', 'mount_point'}
            or type(declaration['required']) is not bool
            or not isinstance(declaration['uuid'], str)
            or not re.fullmatch(r'[A-Za-z0-9-]+', declaration['uuid'])
            or not isinstance(declaration['mount_point'], str)):
        raise ValueError('required_filesystem requires required (boolean), uuid and mount_point')
    target = PurePosixPath(declaration['mount_point'])
    if (not target.is_absolute() or str(target) != declaration['mount_point']
            or str(target) == '/' or '..' in target.parts
            or any(c in declaration['mount_point'] for c in '\n\r\t\0')):
        raise ValueError('Required filesystem mount_point must be a concrete absolute Linux path')


def validate_required_filesystem_paths(declaration, *protected_paths, base_directory=None):
    """Resolve configuration paths without creating them and reject invalid mount relationships."""
    validate_required_filesystem(declaration)
    if declaration is None or not declaration['required']:
        return None
    try:
        target = Path(declaration['mount_point']).resolve()
        base = Path(base_directory) if base_directory is not None else Path.cwd()
        paths = tuple((base / path).resolve() for path in protected_paths if path is not None)
        if len(paths) != len(protected_paths) or any(not path.is_relative_to(target) for path in paths):
            raise ValueError('Protected storage paths must remain within the required filesystem')
        return target, paths
    except RuntimeError as error:
        raise ValueError('Protected storage path resolution is unconfirmed') from error


def _fstab_fields(line):
    return [re.sub(r'\\([0-7]{3})', lambda m: chr(int(m[1], 8)), field)
            for field in line.split('#', 1)[0].split()]


def _fstab_entry(contents, declaration):
    entries = [_fstab_fields(line) for line in contents.decode('utf-8').splitlines()]
    matches = [fields for fields in entries if len(fields) >= 2 and fields[1] == declaration['mount_point']]
    if matches:
        if (len(matches) != 1 or len(matches[0]) < 4
                or matches[0][0] not in {'UUID=' + declaration['uuid'], '/dev/disk/by-uuid/' + declaration['uuid']}):
            raise ValueError('Existing mount entry conflicts; administrator action required')
        return matches[0]
    return None


def required_filesystem_fstab(contents, declaration):
    """Return an unchanged valid fstab or an additive ordinary-user mount entry."""
    validate_required_filesystem(declaration)
    if declaration is None or not declaration['required']:
        return contents
    if _fstab_entry(contents, declaration) is not None:
        return contents
    target = declaration['mount_point'].replace('\\', '\\134').replace(' ', '\\040').replace('#', '\\043')
    entry = f"UUID={declaration['uuid']} {target} auto noauto,user 0 0\n"
    return contents + (b'\n' if contents and not contents.endswith(b'\n') else b'') + entry.encode('utf-8')


def _mounted_uuid(declaration, *, backing_path=None):
    if sys.platform != 'linux':
        raise OSError('Required filesystem verification is supported on Linux only')
    try:
        option = '--mountpoint' if backing_path is None else '--target'
        location = declaration['mount_point'] if backing_path is None else str(backing_path)
        result = subprocess.run(['findmnt', '--json', option, location,
                                 '--output', 'TARGET,UUID'], capture_output=True, text=True,
                                check=False, timeout=10)
    except (OSError, UnicodeError, subprocess.TimeoutExpired) as error:
        raise OSError('Required filesystem inspection unavailable') from error
    if result.returncode == 1 and not result.stdout.strip() and not getattr(result, 'stderr', '').strip():
        return None
    try:
        entries = json.loads(result.stdout)['filesystems']
        if result.returncode != 0 or len(entries) != 1 or not entries[0]['uuid']:
            raise ValueError()
        if not PurePosixPath(entries[0]['target']).is_absolute():
            raise ValueError()
        if backing_path is None:
            if entries[0]['target'] != declaration['mount_point']:
                raise ValueError()
        elif not backing_path.is_relative_to(Path(entries[0]['target']).resolve()):
            raise ValueError()
        return entries[0]['uuid']
    except (ValueError, KeyError, TypeError, RuntimeError) as error:
        raise OSError('Required filesystem identity is unconfirmed') from error


def verify_required_filesystem(declaration, *protected_paths):
    """Require the exact mounted UUID before resolving or probing protected paths."""
    validate_required_filesystem(declaration)
    if declaration is None or not declaration['required']:
        return
    identity = _mounted_uuid(declaration)
    if identity is None:
        raise OSError('Required filesystem is not mounted at ' + declaration['mount_point'])
    if identity != declaration['uuid']:
        raise OSError('Different filesystem mounted at ' + declaration['mount_point'])
    try:
        _, paths = validate_required_filesystem_paths(declaration, *protected_paths)
    except ValueError as error:
        raise OSError(str(error)) from error
    for path in paths:
        ancestor = path
        while True:
            try:
                ancestor.stat()
                break
            except FileNotFoundError:
                if ancestor == ancestor.parent:
                    raise OSError('Protected storage backing filesystem is unconfirmed')
                ancestor = ancestor.parent
        if _mounted_uuid(declaration, backing_path=ancestor) != declaration['uuid']:
            raise OSError('Protected storage backing filesystem is incorrect or unconfirmed: ' + str(path))


def startup_required_filesystem(declaration, *protected_paths):
    """Attempt only an absent, fstab-authorized mount once during node construction."""
    validate_required_filesystem(declaration)
    if declaration is None or not declaration['required']:
        return
    validate_required_filesystem_paths(declaration, *protected_paths)
    identity = _mounted_uuid(declaration)
    if identity is None:
        try:
            contents = Path('/etc/fstab').read_bytes()
            entry = _fstab_entry(contents, declaration)
            flags = [flag for flag in entry[3].split(',') if flag in {'user', 'users', 'nouser'}] if entry else []
            if not flags or flags[-1] == 'nouser':
                raise OSError('Required filesystem has no authorized ordinary-user fstab entry')
            result = subprocess.run(['mount', '--', declaration['mount_point']],
                                    capture_output=True, check=False, timeout=30)
            if result.returncode != 0:
                raise OSError('Startup mount failed; check standard OS authorization and device availability')
        except (ValueError, subprocess.TimeoutExpired) as error:
            raise OSError('Startup mount authorization or completion is unconfirmed') from error
    verify_required_filesystem(declaration, *protected_paths)
