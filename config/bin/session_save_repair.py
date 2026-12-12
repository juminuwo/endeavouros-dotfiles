"""Bounded Codex triage for failed desktop-session captures."""
import fcntl
import hashlib
from pathlib import Path
import subprocess
import tempfile
import time


def classify(message):
    for needle, category in (
        ('Desktop restore is incomplete', 'incomplete desktop restore'),
        ('Cannot identify one connected', 'unverified Codex pane'),
        ('duplicate Codex conversation', 'unverified Codex pane'),
        ('changed', 'live capture changed'),
        ('timed out', 'capture timeout'),
        ('restart is incomplete', 'Codex restart in progress'),
        ('snapshot is frozen', 'shutdown in progress'),
        ('restore placeholder', 'incomplete desktop restore'),
    ):
        if needle in message:
            return category
    return 'other save failure'


def decide(scope, category):
    # Send only fixed labels. Raw terminal titles, paths and conversation text
    # stay local. The output is data; the worker never executes model text.
    prompt = (
        f'A local {scope} snapshot failed: {category}. Choose one action. '
        'RETRY repeats the original capture with fresh discovery. PROJECTS saves '
        'project workspaces independently during an incomplete full desktop restore. '
        'WAIT preserves the last snapshot during shutdown or a Codex restart. '
        'Prefer RETRY for other errors. Reply with the action alone. Use no tools.'
    )
    with tempfile.TemporaryDirectory(prefix='session-save-repair-') as folder:
        output = Path(folder) / 'decision'
        subprocess.run([
            'codex', '-a', 'never', 'exec', '--ignore-user-config', '--ignore-rules',
            '--disable', 'shell_tool', '--disable', 'enable_mcp_apps',
            '--sandbox', 'read-only', '--ephemeral', '--skip-git-repo-check',
            '-C', folder, '-c', 'model_reasoning_effort="low"', '-o', str(output), prompt,
        ], cwd=folder, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL, timeout=90, check=True)
        action = output.read_text().strip()
        if action not in {'RETRY', 'PROJECTS', 'WAIT'}:
            raise ValueError('Unrecognized repair action')
        return action


def same_incident(first, second):
    return all(first.get(field) == second.get(field) for field in
               ('desktop', 'generation', 'repair_scope', 'message'))


def still_current(ds, scope, context):
    try:
        return ds.repair_context(scope) == context
    except (OSError, RuntimeError, subprocess.SubprocessError):
        # A repair queued in a previous login cannot target this desktop.
        return False


def run(ds):
    state, ps = ds.STATE, ds.ps
    last_path = state / 'last-save.json'
    repair_path = state / 'last-repair.json'
    # All normal save entry points use this same lock. Release it during
    # inference, then revalidate the failure and login before touching a snapshot.
    with (state / 'session.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        requests = [path for path in (state / 'repair-projects.json', state / 'repair-desktop.json') if path.exists()]
        if not requests:
            return
        request = min(requests, key=lambda path: path.stat().st_mtime_ns)
        failure = ps.read_json(request)
        scope = failure['repair_scope']
        category = classify(failure['message'])
        context = {name: failure[name] for name in ('desktop', 'generation')}
        if not still_current(ds, scope, context):
            request.unlink()
            return
        reason = hashlib.sha256(failure['message'].encode()).hexdigest()
        key = [context['desktop'], scope, reason, context['generation']]
        cooldown = state / f'repair-attempt-{scope}.json'
        previous = ps.read_json(cooldown, {})
        if previous.get('key') == key and time.time() - previous['time'] < 1800:
            request.unlink()
            return
        record = {'key': key, 'time': time.time(), 'scope': scope, 'message': 'Repair in progress'}
        ps.atomic_json(cooldown, record)
        ps.atomic_json(repair_path, record)
        fcntl.flock(lock, fcntl.LOCK_UN)
        ds.notify('Session save repair started', f'Repairing {scope} save ({category})')
        try:
            action = decide(scope, category)
        except (ValueError, OSError, subprocess.SubprocessError) as error:
            print(f'Codex decision unavailable ({type(error).__name__}); retrying original save', flush=True)
            action = 'RETRY'
        fcntl.flock(lock, fcntl.LOCK_EX)
        if not same_incident(ps.read_json(request, {}), failure) or not still_current(ds, scope, context):
            record['message'] = 'Skipped repair because the save state changed'
        elif action == 'WAIT' and category in {'shutdown in progress', 'Codex restart in progress'}:
            record['message'] = 'Waiting for the active restart or shutdown to finish'
        else:
            projects_only = scope == 'projects' or (action == 'PROJECTS' and category == 'incomplete desktop restore')
            target = (ps.STATE if projects_only else state) / 'current.json'
            initial = ps.read_json(target, {})
            try:
                ds.save(projects_only=projects_only)
                published = ps.read_json(target, {})
                if not published.get('generation') or initial == published:
                    raise RuntimeError('No new snapshot was published')
                record['message'] = 'Verified new snapshot ' + published['generation']
                if projects_only and scope == 'desktop':
                    record['message'] += '; full desktop restore still incomplete'
                    ps.atomic_json(last_path, failure)
            except (OSError, ValueError, RuntimeError, KeyError, subprocess.SubprocessError) as error:
                record['message'] = 'Repair needs attention: ' + str(error)
                ds.notify('Session save repair needs attention', str(error), error=True)
        ps.atomic_json(repair_path, record)
        if same_incident(ps.read_json(request, {}), failure):
            request.unlink()
        print(record['message'], flush=True)
