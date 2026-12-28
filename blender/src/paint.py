"""python paint.py NAME [size]   the skin of the head, painted from settings -> HM_WORK/mh/sk_NAME_*.png"""
from where import WORK,SRC
import sys; from skin import *; from people import PEOPLE
n=sys.argv[1]; paint(PEOPLE[n]['skin'],f'{WORK}/mh/sk_{n}',int(sys.argv[2]) if len(sys.argv)>2 else 4096,seed=PEOPLE[n]['seed'])
