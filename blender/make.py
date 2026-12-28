"""Realistic people in Blender, from settings alone.  Run it from the folder where your work should go (everything lands in ./human-work, or in HM_WORK).

python make.py check                               is everything here that is needed
python make.py people                              who exists
python make.py new nina --from zuri [--set want/nose_width=.4 skin/melanin=.12 ...]     -> human-work/people/nina.json, then edit it
python make.py face nina                           the bare shape in clay, front and three quarter, in under a minute: for getting the face right
python make.py portrait nina --quick               skin, eyes, hair, clothes, light: a small picture
python make.py portrait nina [--view portq] [--size 1080x1350] [--samples 28] [--level full] [--expr '{"mouthSmile":0.6}'] [--pose '{"Head":[0,20,0]}']
python make.py build nina [--level fast]           -> human-work/out/nina_fast.blend, ready to pose and film
python make.py moves                               the 30 recorded moves
python make.py move nina walk [--quick] [--part 0,2] -> human-work/out/nina_walk.mp4
Painting, eyes and clothes are made when they are missing or their settings changed; --fresh makes them again."""
import argparse,hashlib,importlib.util,json,os,re,shutil,subprocess,sys,time
from concurrent.futures import ThreadPoolExecutor
sys.dont_write_bytecode=True; HERE=os.path.dirname(os.path.abspath(__file__)); S=os.path.join(HERE,'src'); sys.path.insert(0,S)
NEED=dict(bpy='bpy',numpy='numpy',scipy='scipy',numba='numba',imageio='imageio',PIL='pillow',OpenEXR='openexr')
def check(show=True):
    miss=[p for m,p in NEED.items() if importlib.util.find_spec(m) is None]; bad=False
    if miss: bad=True; print('missing Python packages. Run:\n  "%s" -m pip install %s'%(sys.executable,' '.join(miss)))
    if not shutil.which('node'): bad=True; print('node is missing (version 18 or newer): it turns the body sliders into a shape')
    if not bad and show: print('everything needed is here; work goes to',W.WORK)
    return not bad
def run(*a,**env):
    t=time.time(); r=subprocess.run([sys.executable,os.path.join(S,a[0]),*map(str,a[1:])],env=dict(os.environ,HM_WORK=W.WORK,PYTHONDONTWRITEBYTECODE='1',**env),stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,errors='replace'); log=f'{W.WORK}/out/log_{a[0][:-3]}.txt'; open(log,'w',encoding='utf8').write(r.stdout)
    if r.returncode: raise SystemExit(r.stdout[-2500:]+f'\n{a[0]} stopped; everything it said is in {log}')
    print(f'  {a[0][:-3]} {time.time()-t:.0f} s',flush=True); return r.stdout
def mine(n): return f'{W.WORK}/people/{n}.json'
def bodies(n):
    """the shape under the clothes"""
    J=json.load(open(W.DATA+'/bodies.json'))
    for x in sorted(os.listdir(W.WORK+'/people')):      # everybody of your own, so nobody is forgotten while you work on another
        if not x.endswith('.json'): continue
        try: b=json.load(open(f'{W.WORK}/people/{x}',encoding='utf8')).get('body')
        except ValueError: continue      # people.py says what is wrong with the file
        if isinstance(b,dict): J[x[:-5]]=b
        if isinstance(b,dict) and b.get('age',25)<18: sys.exit(x+': only adults: age 18 or more')
    f=f'{W.WORK}/mh/bodies.json'; new=json.dumps(J)
    if os.path.exists(f) and open(f).read()==new and all(os.path.exists(f'{W.WORK}/mh/sh_{k}.f32') for k in J): return
    kit=os.path.join(W.SKILL,'kit'); r=subprocess.run(['node',S+'/bodies.mjs',kit,'-',W.WORK+'/mh'],input=new,text=True,capture_output=True)
    if r.returncode: sys.exit('the body sliders were refused:\n'+r.stderr[-1500:])
    open(f,'w').write(new)
def shared():
    if not os.path.exists(W.WORK+'/mh/atlas.npz'): print('first time only: the layout of the skin'); run('skin.py')
    if not os.path.exists(W.WORK+'/mh/creases.exr'): run('creases.py')
def stamp(n,what,*x):
    """has this already been made from the same settings?"""
    f=f'{W.WORK}/mh/{n}_made.json'; M=json.load(open(f)) if os.path.exists(f) else {}; h=hashlib.sha1(json.dumps(x,sort_keys=True,default=str).encode()).hexdigest()
    def done(): m=json.load(open(f)) if os.path.exists(f) else {}; m[what]=h; json.dump(m,open(f,'w'))
    return M.get(what)==h,done
def ready(n,size,fresh=False,look=True):
    bodies(n); from people import PEOPLE
    if n not in PEOPLE: sys.exit(f'nobody called {n}. There are: '+', '.join(PEOPLE)+f'\nmake one:  python make.py new {n} --from zuri')
    if not look: return PEOPLE[n]
    shared(); p=PEOPLE[n]; body=json.load(open(W.WORK+'/mh/bodies.json')).get(p.get('body','maya')); jobs=[('skin',(p['skin'],p['seed'],size),lambda:run('paint.py',n,size)),('hands and body',(p['skin'],p['seed']),lambda:run('paint_body.py',n)),('eyes',(p['iris'],p['iris2'],p['seed']),lambda:run('eye_tex.py',n)),('clothes',({k:v for k,v in p.items() if k not in('skin','iris','iris2','hair','hairset','style','brow','lash','rest','beard','moustache')},body),lambda:run('dress.py',n))]
    if size<4096 and stamp(n,'skin',p['skin'],p['seed'],4096)[0]: jobs=jobs[1:]      # the fine skin is there already
    todo=[(what,do,stamp(n,what,*x)) for what,x,do in jobs]; todo=[(w_,do,d) for w_,do,(ok,d) in todo if fresh or not ok]
    if todo:      # these do not wait for each other
        print('making',', '.join(w_ for w_,_,_ in todo),'(about two minutes)',flush=True)
        with ThreadPoolExecutor(4) as T: F=[(d,T.submit(do)) for _,do,d in todo]
        for d,f in F: f.result(); d()
    return p
def PEOPLE_(n):
    from people import PEOPLE; return PEOPLE[n]
def value(s):
    q=re.sub(r'(?<![\d.\w])(-?)\.(\d)',r'\g<1>0.\2',s.strip())      # .1 is a number too, inside lists as well
    try: return json.loads(q)
    except ValueError:
        if q[:1] in '[{"': sys.exit('--set: cannot read '+s+'\nlists and groups go in single quotes, like  \'hair=[0.012,0.009,0.007]\'  \'hairset={"kind":"bun"}\'')
        return s
def new(a):
    from people import PEOPLE
    if a.src not in PEOPLE: sys.exit('--from: one of '+', '.join(PEOPLE))
    if os.path.exists(mine(a.name)) and not a.fresh: sys.exit(mine(a.name)+' is there already (--fresh writes over it)')
    p=dict(PEOPLE[a.src]); b=p.pop('body','maya'); J=json.load(open(W.DATA+'/bodies.json'))
    if os.path.exists(mine(a.src)): J[b]=json.load(open(mine(a.src),encoding='utf8'))['body']
    j=dict(note='all words: references/realistic-people.md',body=J[b],**p)
    for s in a.set:
        k,_,v=s.partition('='); d=j; q=k.split('/')
        for x in q[:-1]: d=d.setdefault(x,{})
        d[q[-1]]=value(v)
    json.dump(j,open(mine(a.name),'w',encoding='utf8'),indent=1); print(mine(a.name)+f'\nsee it:  python make.py face {a.name}')
def main():
    A=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter); A.add_argument('do',choices='check people new face portrait build move moves'.split()); A.add_argument('name',nargs='?'); A.add_argument('move',nargs='?'); A.add_argument('--from',dest='src',default='zuri'); A.add_argument('--set',nargs='*',default=[]); A.add_argument('--quick',action='store_true'); A.add_argument('--fresh',action='store_true')
    A.add_argument('--view',default='port',choices='port portq face side bust full full3 back hands2 hand'.split()); A.add_argument('--size',default=None); A.add_argument('--samples',type=int); A.add_argument('--level',choices=('light','fast','full')); A.add_argument('--expr'); A.add_argument('--pose'); A.add_argument('--part',help='seconds of a move, from,to'); A.add_argument('--out'); a=A.parse_args()
    if not check(a.do=='check'): return 1
    if a.do=='check': return 0
    if a.do=='people': bodies('maya'); from people import PEOPLE; print(', '.join(k for k in PEOPLE if k!='mayaf')); return 0
    if a.do=='moves': [print(f'{m[0]:18s}{m[4]}') for m in json.load(open(HERE+'/moves/list.json'))]; return 0
    if not a.name: sys.exit('which person?')
    if a.do=='new': new(a); return 0
    o=a.out or f'{W.WORK}/out/{a.name}_{a.do if a.do!="portrait" else a.view}{"_quick" if a.quick else ""}.png'; o=os.path.abspath(o)
    if a.do=='face': ready(a.name,0,look=False); run('facesheet.py',o,json.dumps({a.name:[None]})); print(o); return 0
    ready(a.name,2048 if a.quick else 4096,a.fresh)
    if a.do=='build': lv=a.level or 'fast'; run('castexport.py',a.name,lv); print(f'{W.WORK}/out/{a.name}{"" if lv=="full" else "_"+lv}.blend'); return 0
    if a.do=='move':
        if not a.move: sys.exit('which move?  python make.py moves')
        lv=a.level or 'fast'; f=f'{W.WORK}/out/{a.name}{"" if lv=="full" else "_"+lv}.blend'
        if not os.path.exists(f) or a.fresh or not stamp(a.name,'blend_'+lv,PEOPLE_(a.name))[0]: run('castexport.py',a.name,lv); stamp(a.name,'blend_'+lv,PEOPLE_(a.name))[1](); shutil.rmtree(f'{W.WORK}/out/move_{a.name}_{a.move}',ignore_errors=True)
        o=os.path.abspath(a.out or f'{W.WORK}/out/{a.name}_{a.move}.mp4'); w,h=(a.size or ('360x480' if a.quick else '720x960')).split('x'); run('move.py',a.name,a.move,o,w,h,a.samples or (6 if a.quick else 16),3 if a.quick else 1,*(a.part.split(',') if a.part else (0,99)),lv); print(o); return 0
    w,h=map(int,(a.size or ('540x675' if a.quick else '1080x1350')).split('x')); run('full.py',a.name,o,w,h,a.samples or (10 if a.quick else 28),a.view,*([a.expr] if a.expr else []),POSE=a.pose or '',LEVEL=a.level or ('fast' if a.quick else 'full')); print(o); return 0
if __name__=='__main__':
    if importlib.util.find_spec('numpy') is None: check(); sys.exit(1)
    import where as W; sys.exit(main())
