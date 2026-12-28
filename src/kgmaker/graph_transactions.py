"""Local graph publication arbitration and process-interruption recovery.

The graph file is the only commit point. The journal stores ownership witnesses
for the already prepared side outputs; it is not an alternate graph publisher.
"""
from contextlib import contextmanager, suppress
import errno
import hashlib
import json
import os
from pathlib import Path
import stat

from .analysis_model import decode_json, digest, read_regular_bytes


def _regular(path):
    info = path.lstat()
    if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or not info.st_ino
            or getattr(info, 'st_reparse_tag', 0)
            or getattr(info, 'st_file_attributes', 0) & 0x400):
        raise ValueError('Unsafe publication coordination or recovery file')
    return info


def _identity(info):
    return info.st_dev, info.st_ino


@contextmanager
def exclusive_guard(path):
    """Never unlink this stable lock inode; kernel release follows process exit."""
    from .store import GraphPublicationConflict

    try:
        if path.exists() or path.is_symlink():
            _regular(path)
        fd = os.open(path, os.O_CREAT | os.O_RDWR | getattr(os, 'O_BINARY', 0)
                     | getattr(os, 'O_NOFOLLOW', 0), 0o600)
    except (OSError, ValueError) as error:
        raise GraphPublicationConflict('Publication lock unavailable on this filesystem') from error
    held = False
    try:
        try:
            if _identity(_regular(path)) != _identity(os.fstat(fd)):
                raise ValueError('Publication lock changed while opening')
            if os.name == 'posix':
                import fcntl
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            elif os.name == 'nt':
                import msvcrt
                # The Windows byte-range lock may extend beyond EOF. No byte
                # or length changes are needed when opening an existing guard.
                os.lseek(fd, 0, os.SEEK_SET)
                msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
            else:
                raise ValueError('No supported publication locking contract')
            held = True
            if _identity(_regular(path)) != _identity(os.fstat(fd)):
                raise ValueError('Publication lock path changed while acquiring')
        except (OSError, ValueError, ImportError) as error:
            message = ('Graph publication is already in progress' if isinstance(error, OSError)
                       and error.errno in (errno.EACCES, errno.EAGAIN, errno.EDEADLK)
                       else 'Publication lock unavailable on this filesystem')
            raise GraphPublicationConflict(message) from error
        yield
    finally:
        if held and os.name == 'nt':
            with suppress(OSError):
                os.lseek(fd, 0, os.SEEK_SET)
                msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
        os.close(fd)


def witness(state):
    if state is None:
        return None
    device, inode, mode, payload = state
    return [device, inode, mode, hashlib.sha256(payload).hexdigest()]


def _observe(path):
    from .store import _file_state

    if path.resolve() != path:
        raise ValueError('Recovery path no longer resolves to its authorized destination')
    if path.exists() or path.is_symlink():
        _regular(path)
    return witness(_file_state(path))


def _same_content(left, right):
    return left == right or (left is not None and right is not None and left[2:] == right[2:])


def _valid_witness(value):
    return (value is None or isinstance(value, list) and len(value) == 4
            and all(type(item) is int and item >= 0 for item in value[:3]) and value[1] > 0
            and isinstance(value[3], str) and len(value[3]) == 64
            and all(char in '0123456789abcdef' for char in value[3]))


def _temporary(target, value):
    if (not isinstance(value, str) or not value.startswith('.kgmaker-')
            or Path(value).name != value or '/' in value or '\\' in value):
        raise ValueError('Invalid recovery staging filename')
    return target.parent / value


class GraphTransaction:
    def __init__(self, marker, allowed_targets, graph_target):
        self.marker = marker
        self.allowed = {str(path): path for path in allowed_targets}
        self.graph_target = graph_target
        self.entries = None
        self.plan = None
        self.marker_bytes = None
        self.keep = False

    def _marker_unchanged(self):
        if self.marker.exists() or self.marker.is_symlink():
            _regular(self.marker)
            if self.marker_bytes is not None and read_regular_bytes(self.marker) == self.marker_bytes:
                return
        elif self.marker_bytes is None:
            return
        from .store import GraphPublicationConflict
        raise GraphPublicationConflict('Publication marker changed outside the active transaction')

    def _record(self, entries):
        self._marker_unchanged()
        data = {'schema_version': 1, 'owner': 'graph', 'entries': entries, 'plan': self.plan}
        record = {**data, 'record_sha256': digest(data)}
        raw = json.dumps(record, sort_keys=True, ensure_ascii=False, allow_nan=False) + '\n'
        from .store import _stage_file

        payload = raw.encode('utf-8')
        temporary = _stage_file(self.marker.parent, payload, None)
        try:
            self._marker_unchanged()
            os.replace(temporary, self.marker)
        finally:
            temporary.unlink(missing_ok=True)
        self.marker_bytes = payload
        self.entries = entries

    def start(self):
        if self.marker.exists() or self.marker.is_symlink():
            self.recover()
        self._record(None)

    def prepare(self, targets, originals, prepared, backups):
        entries = []
        for _, path, _ in targets:
            backup = backups.get(path)
            entries.append({'target': str(path), 'before': witness(originals[path]),
                            'after': _observe(prepared[path]), 'stage': prepared[path].name,
                            'backup': backup.name if backup else None,
                            'backup_state': _observe(backup) if backup else None})
        self._record(entries)

    def replace_prepared(self, path, replacement):
        entries = [{**entry, 'stage': replacement.name, 'after': _observe(replacement)}
                   if entry['target'] == str(path) else entry for entry in self.entries]
        self._record(entries)

    def keep_if_rollback_unsettled(self):
        """Check even targets a rejected publication never attempted to replace."""
        if self.entries is not None:
            try:
                self.keep = any(
                    not _same_content(_observe(self.allowed[entry['target']]), entry['before'])
                    for entry in self.entries
                )
            except (OSError, ValueError):
                self.keep = True

    def finish(self):
        if not self.keep and self.marker_bytes is not None:
            # Keep conflicting or unrecognized state for explicit inspection.
            if _observe(self.marker) is not None and read_regular_bytes(self.marker) == self.marker_bytes:
                self.marker.unlink()

    def recover(self):
        from .store import GraphPublicationConflict

        try:
            _regular(self.marker)
            raw = read_regular_bytes(self.marker)
            record = decode_json(raw, self.marker.name)
            if (not isinstance(record, dict) or set(record) != {'schema_version', 'owner', 'entries', 'plan', 'record_sha256'}
                    or type(record['schema_version']) is not int or record['schema_version'] != 1
                    or record['owner'] != 'graph' or record['record_sha256'] != digest(
                        {key: value for key, value in record.items() if key != 'record_sha256'})):
                raise ValueError('Unrecognized interrupted publication marker')
            self.marker_bytes = raw
            entries = record['entries']
            # No output was replaced before the prepared journal was written.
            if entries is None:
                if record['plan'] is not None:
                    raise ValueError('Invalid preparing publication plan')
                return
            if not isinstance(entries, list) or not entries or len(entries) > len(self.allowed):
                raise ValueError('Invalid recovery target inventory')
            rows = []
            seen = set()
            for entry in entries:
                if (not isinstance(entry, dict) or set(entry) != {'target', 'before', 'after', 'stage', 'backup', 'backup_state'}
                        or not isinstance(entry['target'], str) or entry['target'] not in self.allowed
                        or entry['target'] in seen or not all(_valid_witness(entry[key]) for key in ('before', 'after', 'backup_state'))
                        or entry['after'] is None):
                    raise ValueError('Invalid or unapproved recovery target; rerun the original explicit publication')
                seen.add(entry['target'])
                target = self.allowed[entry['target']]
                stage = _temporary(target, entry['stage'])
                backup = _temporary(target, entry['backup']) if entry['backup'] is not None else None
                if ((entry['before'] is None) != (backup is None)
                        or (backup is None) != (entry['backup_state'] is None)
                        or not _same_content(entry['before'], entry['backup_state'])):
                    raise ValueError('Invalid recovery backup witness')
                rows.append((entry, target, stage, backup))
            artifacts = [path for _, _, stage, backup in rows for path in (stage, backup) if path is not None]
            if (rows[-1][1] != self.graph_target or len(artifacts) != len(set(artifacts))
                    or set(artifacts) & set(self.allowed.values())):
                raise ValueError('Invalid recovery commit point or staging inventory')
            last, graph, _, _ = rows[-1]
            from .change_plan import valid_change_plan_record
            base = last['before'][-1] if last['before'] is not None else None
            if not valid_change_plan_record(record['plan'], base):
                raise ValueError('Invalid interrupted graph change plan')
            graph_state = _observe(graph)
            committed = graph_state == last['after']
            if not committed and not _same_content(graph_state, last['before']):
                raise ValueError('Authoritative graph changed outside interrupted publication')
            # Prevalidate every target and prepared artifact before any restore.
            restores = []
            for entry, target, stage, backup in rows:
                current = _observe(target)
                stage_state = _observe(stage)
                backup_state = _observe(backup) if backup is not None else None
                if stage_state not in (None, entry['after']) or backup_state not in (None, entry['backup_state']):
                    raise ValueError('Interrupted staging changed outside publication')
                if committed:
                    if current != entry['after']:
                        raise ValueError('Committed publication side output changed outside publication')
                elif not _same_content(current, entry['before']):
                    if current != entry['after'] or (backup is not None and backup_state != entry['backup_state']):
                        raise ValueError('Interrupted publication output changed outside publication')
                    restores.append((entry, target, backup, current))
            for entry, target, backup, current in reversed(restores):
                self._marker_unchanged()
                if _observe(target) != current:
                    raise ValueError('Interrupted output changed during recovery')
                if backup is None:
                    target.unlink()
                elif _observe(backup) == entry['backup_state']:
                    os.replace(backup, target)
                else:
                    raise ValueError('Interrupted backup changed during recovery')
            self._marker_unchanged()
            # Clean only exact journal-owned artifacts. The graph and loaded
            # reader snapshots are never staging cleanup candidates.
            for entry, _, stage, backup in rows:
                for path, state in ((stage, entry['after']), (backup, entry['backup_state'])):
                    if path is not None and _observe(path) == state:
                        path.unlink(missing_ok=True)
        except (OSError, ValueError, TypeError, KeyError) as error:
            raise GraphPublicationConflict('Interrupted graph publication requires recovery: ' + str(error)) from error
