"""Sets up The last pickle in a folder of your own, people included.   python prepare.py FOLDER [dev,rosa,zuri,bell]
The people are made from settings by blender/make.py (about three minutes each the first time). Then follow README.md, inside FOLDER."""
import os,shutil,subprocess,sys
H=os.path.dirname(os.path.abspath(__file__)); MAKE=os.path.join(H,'..','..','blender','make.py')
def main():
    if len(sys.argv)<2 or sys.argv[1].startswith('-'): print(__doc__); return 1
    to=os.path.abspath(sys.argv[1]); who=(sys.argv[2] if len(sys.argv)>2 else 'dev,rosa,zuri,bell').split(','); shutil.copytree(H+'/src',to,dirs_exist_ok=True); os.makedirs(to+'/people',exist_ok=True); os.makedirs(to+'/raw',exist_ok=True); env=dict(os.environ,HM_WORK=os.environ.get('HM_WORK') or to+'/human-work')
    for n in who:
        subprocess.run([sys.executable,MAKE,'build',n,'--level','fast'],check=True,env=env); f=f'{n}_fast.blend'; shutil.copyfile(f"{env['HM_WORK']}/out/{f}",f'{to}/people/{f}'); subprocess.run([sys.executable,to+'/skel.py',f'{to}/people/{f}',f'{to}/people/{n}_skel.json',n],check=True,stdout=subprocess.DEVNULL)
    print('ready:',to,'- one picture to try it, from inside that folder:  python draw.py try --list 30 --size 360x640'); return 0
sys.exit(main())
