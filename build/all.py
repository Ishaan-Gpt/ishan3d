"""Makes kit/base again from the sources. Only needed to change the base itself.   python all.py WORKFOLDER [--install]
Fetches both projects (git; about 1 GB with their data), then runs the six steps. What is already in WORKFOLDER is kept, so it can be stopped and taken up again.
Needs: git, uv (the reference brings its own Python 3.13 through it), and here numpy scipy pyyaml fast-simplification."""
import os, shutil, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); W = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else sys.exit(__doc__); os.makedirs(W, exist_ok=True); P = lambda *a: os.path.join(W, *a)
REF = ('https://github.com/robin38n/human-muscle-rig', '133c81575283693d818cd37014358005193359bb'); MH = ('https://github.com/makehumancommunity/makehuman', 'a8bc2d54ff0ac92e78ff71431b1023eda42bf482')
def run(*c, cwd=None): print('>', ' '.join(map(str, c)), flush=True); subprocess.run(list(map(str, c)), cwd=cwd, check=True)
def repo(name, src):
    if os.path.isdir(P(name)): return P(name)
    run('git', 'clone', '--filter=blob:none', '--no-checkout', src[0], P(name)); run('git', 'checkout', src[1], cwd=P(name)); return P(name)
def step(out, script, *args, cwd=None):
    if os.path.exists(P(out)): print('kept', out); return
    run(sys.executable, os.path.join(HERE, script), *args, cwd=cwd)
if not os.path.exists(P('mh.npz')): step('mh.npz', 'mh_pack.py', os.path.join(repo('makehuman', MH), 'makehuman', 'data'), P('mh.npz'))
limits = P('limits.yaml')
if not (os.path.exists(P('ref.npz')) and os.path.exists(limits)):
    r = repo('human-muscle-rig', REF); shutil.copy(os.path.join(r, 'rig', 'limits.yaml'), limits)
    for s in ('fetch', 'geometry'): run('uv', 'run', '--no-dev', 'python', '-m', 'pipeline', s, cwd=r)
    run('uv', 'run', '--no-dev', 'python', os.path.join(HERE, 'extract.py'), P('ref.npz'), cwd=r)
step('fit.npz', 'fit.py', P('mh.npz'), P('ref.npz'), P('fit.npz'))
step('human.hm.gz', 'assemble.py', P('mh.npz'), P('ref.npz'), P('fit.npz'), limits, P('human.hm.gz'), P('anatomy_full.hm.gz'))
step('anatomy.hm.gz', 'anatomy.py', P('ref.npz'), P('fit.npz'), P('anatomy.hm.gz'))
if '--install' in sys.argv:
    for f in ('human.hm.gz', 'anatomy.hm.gz'): shutil.copy(P(f), os.path.join(HERE, '..', 'kit', 'base', f))
print('ready in', W, '' if '--install' in sys.argv else '(--install puts it into the kit)')
