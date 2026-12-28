"""Sets up Stuck by the nose in a folder of your own, people included.   python prepare.py FOLDER [maya,argyle,bald,pink,cutters,ladder,chief]
The people are made from settings by blender/make.py (three to five minutes each the first time). One take needs only the people in it: README.md."""
import os,shutil,subprocess,sys
H=os.path.dirname(os.path.abspath(__file__)); B=os.path.join(H,'..','..','blender'); S=H+'/src'
def main():
    if len(sys.argv)<2 or sys.argv[1].startswith('-'): print(__doc__); return 1
    to=os.path.abspath(sys.argv[1]); who=(sys.argv[2] if len(sys.argv)>2 else 'maya,argyle,bald,pink,cutters,ladder,chief').split(','); no=shutil.ignore_patterns('__pycache__')
    for a,b in (('film','film/src2'),('acting','asrc'),('sets','world'),('play','perf'),('audio','audio'),('data','data')): shutil.copytree(f'{S}/{a}',f'{to}/{b}',dirs_exist_ok=True,ignore=no)
    [shutil.copytree(f'{B}/{x}',f'{to}/tools/{x}',dirs_exist_ok=True,ignore=no) for x in ('src','data')]; shutil.copyfile(S+'/captions.json',to+'/film/captions.json'); shutil.copytree(S+'/audio',to+'/film/audio',dirs_exist_ok=True); os.makedirs(to+'/cache',exist_ok=True); os.makedirs(to+'/data/cast2',exist_ok=True); shutil.move(to+'/data/face_basis2.npz',to+'/cache/face_basis2.npz')
    env=dict(os.environ,HM_WORK=os.environ.get('HM_WORK') or to+'/human-work')
    for n in who:      # she is close to the camera all the time, so she gets every strand
        lv='full' if n=='maya' else 'fast'; subprocess.run([sys.executable,B+'/make.py','build','mayaf' if n=='maya' else n,'--level',lv],check=True,env=env); f='maya.blend' if n=='maya' else n+'_fast.blend'; shutil.copyfile(f"{env['HM_WORK']}/out/{f}",f'{to}/data/cast2/{f}')
    print('ready:',to); return 0
sys.exit(main())
