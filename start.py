"""Copies the kit into a folder of your own, so the skill itself stays clean.   python start.py FOLDER
Then, inside FOLDER:   python sheet.py maya      python new.py nina --from maya      python film.py bee --preview"""
import importlib.util, os, shutil, sys
HERE = os.path.dirname(os.path.abspath(__file__))
def main():
    if len(sys.argv) != 2 or sys.argv[1].startswith('-'): print(__doc__); return 1
    to = os.path.abspath(sys.argv[1]); skip = shutil.ignore_patterns('__pycache__', 'out', '*.part*', 'test.hm.gz'); new = not os.path.exists(os.path.join(to, 'film.py'))
    if new: os.makedirs(to, exist_ok=True)
    kept = 0
    for root, dirs, files in os.walk(os.path.join(HERE, 'kit')):
        dirs[:] = [d for d in dirs if d not in ('__pycache__', 'out')]; rel = os.path.relpath(root, os.path.join(HERE, 'kit')); os.makedirs(os.path.join(to, rel), exist_ok=True)
        for f in files:
            if f == 'test.hm.gz' or '.part' in f: continue
            dst = os.path.join(to, rel, f)
            if os.path.exists(dst) and rel.split(os.sep)[0] in ('people', 'films'): kept += 1; continue   # your own people and films are never overwritten
            shutil.copy2(os.path.join(root, f), dst)
    miss = [n for n, m in (('playwright', 'playwright'), ('numpy', 'numpy'), ('pillow', 'PIL')) if importlib.util.find_spec(m) is None]
    print('kit is in', to, '' if new else '(brought up to date, %d of your own files kept)' % kept)
    if miss: print('still needed:  "%s" -m pip install %s' % (sys.executable, ' '.join(miss)))
    if shutil.which('ffmpeg') is None: print('ffmpeg is not on the path: pictures work, films need it')
    print('next:  cd "%s"  then  python sheet.py maya' % to); return 0
if __name__ == '__main__': sys.exit(main())
