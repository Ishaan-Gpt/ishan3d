"""python dress.py NAME   cuts, drapes and binds the clothes of one person -> HM_WORK/rig/NAME_clothes.npz (one to three minutes).
Which clothes: 'outfit' in the person's settings, one of the names below. Colours: 'colours': {"tshirt": [r,g,b], "trousers": {"kind": "twill", "col": [r,g,b]}} (linear, 0 to 1).
A new cut is a function in wardrobe.py, a new cloth a kind in fabrics.py."""
import sys,json,time; from where import WORK,SRC; from people import PEOPLE; import numpy as np
CLOTH={'dev':{'tshirt':dict(kind='breton',col=(.40,.060,.030),c1=(.66,.58,.44),neck=[.0994,.0190,.0728]),'neckband':dict(col=(.36,.052,.026))},      # the cloth the people of The last pickle wear
 'rosa':{'shirt':dict(kind='gingham',col=(.075,.16,.36)),'apron':dict(kind='canvas',col=(.62,.33,.045))},
 'zuri':{'coat':dict(kind='turnout',grid=None,diag=165.),'trousers':dict(grid=None),'flap':dict(grid=None,diag=165.),'collar':dict(diag=165.)},
 'bell':{'jumper':dict(kind='cable',col=(.27,.15,.40)),'shirt':dict(kind='cotton')}}
def go(n):
    p=PEOPLE[n]; o=p.get('outfit',n); t=time.time()
    if o in('maya','mayaf'): import clothes; clothes.go(n); print(n,'dressed as',o,round(time.time()-t),'s'); return      # her colours: 'wear' in the settings
    import wardrobe as w; d=w.Dress(n); w.OUTFIT[o](d); d.save(); f=f'{WORK}/rig/{n}_clothes.npz'; Z=dict(np.load(f,allow_pickle=True)); i=json.loads(str(Z['info'])); P=i['pieces']
    for g,k in CLOTH.get(o,{}).items():
        if g in P: P[g].update(k)
    if o=='rosa':
        for g,v in P.items():
            if v['col']==[.50,.56,.62] and v['kind']=='cotton': v.update(kind='gingham',col=(.075,.16,.36))
            if g.startswith(('tie_','brace')): v.update(kind='canvas',col=(.62,.33,.045))
    for g,k in p.get('colours',{}).items():
        if g not in P: print('no piece called',g,'- there are',', '.join(P)); continue
        P[g].update(k if isinstance(k,dict) else dict(col=k))
    Z['info']=np.array(json.dumps(i)); np.savez(f,**Z); print(n,'dressed as',o,round(time.time()-t),'s, pieces:',', '.join(P))
if __name__=='__main__': go(sys.argv[1])
