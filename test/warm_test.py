#!/usr/bin/env python3
"""warm_test.py - warm.py makes a clean copy of a Flutter repo test-ready; route.py uses it. python3 warm_test.py (exit 0: all pass)"""
import os, subprocess, sys, tempfile, time
BIN = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'bin')
sys.path.insert(0, BIN)
import warm
fails = 0
def check(name, ok):
    global fails
    print(('ok   ' if ok else 'FAIL ') + name); fails += 0 if ok else 1
T = tempfile.mkdtemp()
def mk(d, lock='L1'):
    os.makedirs(d); open(f'{d}/pubspec.yaml', 'w').write('name: x\n'); open(f'{d}/pubspec.lock', 'w').write(lock)
src, wt, wt2, plain = (os.path.join(T, n) for n in ('src', 'wt', 'wt2', 'plain'))
mk(src); mk(wt); mk(wt2, 'L2'); os.makedirs(plain)
os.makedirs(f'{src}/.dart_tool/flutter_build'); open(f'{src}/.dart_tool/flutter_build/big', 'w').write('x' * 1000)
for f in warm.SMALL: open(f'{src}/.dart_tool/{f}', 'w').write(f)
open(f'{src}/.flutter-plugins-dependencies', 'w').write('{}')
old = time.time() - 100; os.utime(f'{wt}/pubspec.yaml', (old, old))
check('a copy with the same pubspec and lock is warmed', warm.warm(src, wt) is True)
check('the three small files and the plugins file arrive', all(os.path.isfile(f'{wt}/.dart_tool/{f}') for f in warm.SMALL) and os.path.isfile(f'{wt}/.flutter-plugins-dependencies'))
check('the big build folder is NOT copied', not os.path.exists(f'{wt}/.dart_tool/flutter_build'))
check('they are newer than pubspec.yaml (no re-resolve)', os.path.getmtime(f'{wt}/.dart_tool/package_config.json') > os.path.getmtime(f'{wt}/pubspec.yaml'))
check('a different lock file is not warmed (a real pub get must run)', warm.warm(src, wt2) is False and not os.path.exists(f'{wt2}/.dart_tool'))
check('a repo with no pubspec is left alone', warm.warm(src, plain) is False and os.listdir(plain) == [])
check('route.py calls it and reports warm', 'warm.warm(a.repo, wt)' in open(os.path.join(BIN, 'route.py')).read())
sys.exit(1 if fails else 0)
