"""python3 export.py chair|ring|office|van|station| any prop name in tools.py : writes <name>.blend with one collection per set piece"""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import wl,importlib,bpy
for n in sys.argv[1:]:
    wl.reset(); (getattr(__import__('tools'),n)() if n in __import__('tools').ALL else importlib.import_module(n).build()); wl.save(n+'.blend'); print('SAVED',n,len(bpy.data.objects),[c.name for c in bpy.data.collections][:20],flush=True)
