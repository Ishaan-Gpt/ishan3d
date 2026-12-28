"""Where everything is. Finished work goes into the folder HM_WORK (default: human-work in the folder you start from); this skill's own folder is only read."""
import os,shutil
SRC=os.path.dirname(os.path.abspath(__file__)); SKILL=os.path.dirname(os.path.dirname(SRC)); DATA=os.path.join(os.path.dirname(SRC),'data'); WORK=os.path.abspath(os.environ.get('HM_WORK') or 'human-work').replace('\\','/'); SRC=SRC.replace('\\','/')
for _d in ('mh','rig','out','people'): os.makedirs(f'{WORK}/{_d}',exist_ok=True)
os.environ.setdefault('NUMBA_CACHE_DIR',WORK+'/cache')      # compiled code stays out of the skill's folder too
for _f in os.listdir(DATA):      # the shared data, copied once
    if _f=='bodies.json' and os.path.exists(f'{WORK}/mh/{_f}'): continue      # holds your own people too, make.py keeps it
    if not os.path.exists(f'{WORK}/mh/{_f}') or os.path.getsize(f'{WORK}/mh/{_f}')!=os.path.getsize(f'{DATA}/{_f}'): shutil.copyfile(f'{DATA}/{_f}',f'{WORK}/mh/{_f}')
