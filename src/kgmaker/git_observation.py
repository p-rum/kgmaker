"""Bounded local Git metadata reads for workflow advice and review.

Callers choose supported metadata commands and scopes; this helper does not
grant Git write, transport, project execution or authority to run arbitrary Git
operations. The configuration preflight is an observation, not an atomic lock
against independent edits of repository configuration.
"""
from __future__ import annotations

import os
import subprocess

_MAX_GIT_METADATA = 16_000_000
_PARTIAL_PROMISOR = r'extensions\.partialclone|remote\..*\.promisor'
_EXTERNAL_FILTERS = r'filter\..*\.(clean|smudge|process)'


class GitMetadataError(ValueError):
    """A local metadata observation is unavailable or exceeds its bound."""


def read_local_git(root, *args, allow_no_match=False):
    # These commands must not inherit ambient Git overrides, refresh the
    # index, consult a filesystem monitor, or initiate remote transport.
    env = {key: value for key, value in os.environ.items() if not key.upper().startswith('GIT_')}
    env.update(GIT_OPTIONAL_LOCKS='0', GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL=os.devnull,
               GIT_TERMINAL_PROMPT='0', GIT_NO_REPLACE_OBJECTS='1',
               GIT_NO_LAZY_FETCH='1', GIT_ALLOW_PROTOCOL='')
    try:
        run = subprocess.run(['git', '--no-optional-locks', '-c', 'core.fsmonitor=false',
                              '-c', 'diff.autoRefreshIndex=false', '-C', str(root), *args], env=env, capture_output=True,
                             check=False, timeout=30)
    except (OSError, subprocess.SubprocessError) as error:
        raise GitMetadataError('unavailable') from error
    if run.returncode != 0 and not (allow_no_match and run.returncode == 1 and not run.stdout and not run.stderr):
        raise GitMetadataError('unavailable')
    if len(run.stdout) > _MAX_GIT_METADATA:
        raise GitMetadataError('exceeds metadata bound')
    return run.stdout


def unsupported_git_config(root, *, worktree_diff=False):
    """Refuse configured promisor checkouts even if all needed objects exist.

    The worktree diff caller also refuses external filters, which can run
    despite --no-ext-diff and --no-textconv. Raw tree/index metadata and direct
    worktree byte reads do not invoke those filters. No config values, helper
    commands or remote URLs are returned.
    """
    alternatives = _PARTIAL_PROMISOR
    if worktree_diff:
        alternatives += '|' + _EXTERNAL_FILTERS
    return bool(read_local_git(root, 'config', '--includes', '--name-only', '--get-regexp',
                               '^(' + alternatives + ')$', allow_no_match=True))
