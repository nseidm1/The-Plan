"""warm.py - a throwaway copy of a Flutter repo that can run `flutter test` at once (ROUTEDART, 2026-12-18).

route.py cuts a clean git worktree for the agent; a clean worktree has no .dart_tool, so the agent's own `flutter test` and the
check both begin with `flutter pub get` (network, 10+ s, and the agent in its loopback sandbox cannot do it at all: it gave up
running tests and read SDK source for 20 turns, 1800 s, empty patch). The fix is NOT to copy .dart_tool (1.3 GB of native
assets): only its three small files are needed, and package_config.json names the repo root as '../' so it is right in any copy.
It is used only when the copy's pubspec.yaml and pubspec.lock equal the source checkout's (else the packages may differ and a
real `pub get` must run). Copied AFTER the checkout so they are newer than pubspec.yaml and flutter does not re-resolve.
"""
import filecmp, os, shutil

SMALL = ('package_config.json', 'package_graph.json', 'version')
HINT = ('\n\nThis checkout is ready for tests (packages resolved, offline): create the files FIRST, then run '
        '`flutter test <your test file>` and fix until it passes. Do not read Flutter SDK source; do not run `flutter pub get`.')


def warm(src, wt):
    """True when wt was made test-ready from src's .dart_tool; False (nothing changed) when not a Flutter repo or not safe"""
    sd = os.path.join(src, '.dart_tool')
    if not (os.path.isfile(os.path.join(wt, 'pubspec.yaml')) and os.path.isfile(os.path.join(sd, 'package_config.json'))):
        return False
    for f in ('pubspec.yaml', 'pubspec.lock'):
        a, b = os.path.join(src, f), os.path.join(wt, f)
        if os.path.exists(a) != os.path.exists(b) or (os.path.exists(a) and not filecmp.cmp(a, b, shallow=False)):
            return False
    os.makedirs(os.path.join(wt, '.dart_tool'), exist_ok=True)
    for f in SMALL:
        if os.path.isfile(os.path.join(sd, f)):
            shutil.copy2(os.path.join(sd, f), os.path.join(wt, '.dart_tool', f))
    pd = os.path.join(src, '.flutter-plugins-dependencies')
    if os.path.isfile(pd):
        shutil.copy2(pd, os.path.join(wt, '.flutter-plugins-dependencies'))
    now = None
    for f in SMALL + ('../.flutter-plugins-dependencies',):  # newer than pubspec.yaml: flutter skips re-resolving
        p = os.path.join(wt, '.dart_tool', f)
        if os.path.isfile(p):
            os.utime(p, now)
    return True
