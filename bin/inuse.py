#!/usr/bin/env python3
"""inuse.py - which running processes work inside a worktree (what `plans.py inuse` and so `wt.sh land` ask).

A process counts only when it is alive now (ps resolves its pid, and it is not a zombie), is not one of the asker's own
processes, and has its working folder or an open file INSIDE the worktree (the folder itself or a path under it, at a path
boundary: .worktrees/ab never matches .worktrees/abc). The input is lsof's field output (-Fpcn): a block opens at each
`p<pid>` line and its `n<path>` lines belong to that pid until the next `p` line. Found 2026-12-17: a landing refused twice
naming pids that were gone or another project's; the old reader cut the text at a newline-p (dropping the first block) and
matched the folder as a substring of the whole block.
"""
import subprocess, sys


def alive(pid):
    """True when ps resolves the pid to a live (not zombie) process."""
    r = subprocess.run(['ps', '-o', 'stat=', '-p', str(pid)], capture_output=True, text=True)
    s = r.stdout.strip()
    return r.returncode == 0 and bool(s) and not s.startswith('Z')


def inside(wt, path):
    wt = wt.rstrip('/')   # (lsof prints real paths; the caller gives the worktree's real path too: /var is /private/var)
    path = path.rstrip('/')
    if path.endswith(' (deleted)'): path = path[:-len(' (deleted)')]
    return path == wt or path.startswith(wt + '/')


# (DOCKERHOLD 2026-12-18: Docker's own VM keeps file handles under the worktree after tool/build_native_npu.sh has finished (the
# build mounts native/ into it), so every landing after an engine rebuild was refused and agents landed with WT_LAND_BUSY=1.
# The VM is the machine Docker runs in, not work: it counts only while a container runs. lsof cuts the name at 31 characters.)
VM_COMMANDS = ('com.apple.Virtualization', 'com.docker.virtualization')


def containers_running(run=subprocess.run):
    """True when a container runs, False when docker answers with none, None when it cannot say (then the VM counts)."""
    try:
        r = run(['docker', 'ps', '-q'], capture_output=True, text=True, timeout=8)
    except (OSError, subprocess.SubprocessError):
        return None
    if r.returncode != 0: return None
    return bool(r.stdout.strip())


# (STRAYSLEEP 2026-12-18: an orphaned `sleep` (a wait loop's last child, its parent long gone) with its working folder in a worktree
# read as live work and refused a landing twice. `sleep` and `tail` write nothing: they only wait or read. Whatever started them,
# a shell or script that runs real work, holds the worktree itself and still counts.)
IDLE_COMMANDS = ('sleep', 'tail')


# (FSMONITOR 2026-12-20: a git fsmonitor daemon holds the worktree's folders open for as long as it lives, so it read as work
# forever and three landings were refused by such daemons. It is a cache, not work: ending it loses nothing, and git starts a
# new one when needed. lsof's 'c' field only says `git`, so the full command line is needed to tell it apart.)
FSMONITOR = 'fsmonitor--daemon'


def full_command(pid, run=subprocess.run):
    """the process's whole command line ('' where it cannot be read)"""
    try:
        return run(['ps', '-o', 'command=', '-p', str(pid)], capture_output=True, text=True).stdout.strip()
    except Exception:
        return ''


def find(wt, lsof_text, skip=(), is_alive=alive, vm_idle=False, args_of=full_command):
    """[(pid, command)] of the live processes, not in skip, with a path inside wt in the lsof field text.
    vm_idle: no container runs, so a virtual machine's handles (VM_COMMANDS) are not work. An idle `sleep` or `tail` (IDLE_COMMANDS) is not work.
    A git fsmonitor daemon (FSMONITOR in its command line) is a cache, not work."""
    pid, cmds, order = None, {}, []
    for line in lsof_text.splitlines():
        if not line: continue
        tag, val = line[0], line[1:]
        if tag == 'p':
            pid = val.strip(); cmds.setdefault(pid, '')
        elif tag == 'c' and pid:
            cmds[pid] = val
        elif tag == 'n' and pid and inside(wt, val) and pid not in order:
            order.append(pid)
    return [(p, cmds.get(p, '')) for p in order if p not in skip and p.isdigit() and is_alive(p)
            and not (vm_idle and cmds.get(p, '').startswith(VM_COMMANDS)) and cmds.get(p, '') not in IDLE_COMMANDS
            and FSMONITOR not in args_of(p)]


if __name__ == '__main__':
    # inuse.py <worktree> <lsof field file> [containers|none]  (a test's fake process table; every pid counts as alive unless it
    # is 999999; the third word says whether a container runs: none = no, anything else or absent = yes)
    t = open(sys.argv[2]).read()
    idle = len(sys.argv) > 3 and sys.argv[3] == 'none'
    for p, c in find(sys.argv[1], t, is_alive=lambda x: x != '999999', vm_idle=idle, args_of=lambda p: ''): print(p, c)
