"""python captions.py : two to four words at a time, from the voice's own word times -> captions.json"""
import json,os; H=os.path.dirname(os.path.abspath(__file__)); W={b['id']:b for b in json.load(open(H+'/audio/words.json'))}
CUT=dict(b01=[3,2,4],b02=[4,3],b03=[3,4],b04=[3,2,3],b05=[4],b06=[1],b07=[4],b08=[4,3,2],b09=[3,3,2],b10=[1],b11=[3,3],b12=[4,3,3],b13=[3,3],b14=[2],b15=[4],b16=[3,3],b17=[4]); C=[]
for k,n in CUT.items():
    w=W[k]['words']; t=W[k]['text'].split(); assert sum(n)==len(t)==len(w),(k,len(t),len(w)); i=0
    for m in n: C.append([w[i][1]-.03,w[i+m-1][2]+.10,' '.join(t[i:i+m]).rstrip(',')]); i+=m
for a,b in zip(C,C[1:]):
    if b[0]-a[1]<.35: a[1]=b[0]
json.dump([[round(a,3),round(b,3),c] for a,b,c in C],open(H+'/captions.json','w'),ensure_ascii=False); [print('%.2f %.2f %s'%tuple(c)) for c in C]
