"""Where everything is. Finished work goes into the folder HM_WORK (default: human-work in the folder you start from); this skill's own folder is only read."""
import os,shutil
SRC=os.path.dirname(os.path.abspath(__file__)); SKILL=os.path.dirname(os.path.dirname(SRC)); DATA=os.path.join(os.path.dirname(SRC),'data'); WORK=os.path.abspath(os.environ.get('HM_WORK') or 'human-work').replace('\\','/'); SRC=SRC.replace('\\','/')
for _d in ('mh','rig','out','people'): os.makedirs(f'{WORK}/{_d}',exist_ok=True)
for _f in os.listdir(DATA):      # the shared data, copied once
    if not os.path.exists(f'{WORK}/mh/{_f}') or os.path.getsize(f'{WORK}/mh/{_f}')!=os.path.getsize(f'{DATA}/{_f}'): shutil.copyfile(f'{DATA}/{_f}',f'{WORK}/mh/{_f}')
