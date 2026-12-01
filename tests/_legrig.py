import sys, json, math
sys.path.insert(0,'tools')
from alive_core import save_json
def box(x0,y0,x1,y1,c='#888'): return {'points':[[x0,y0],[x1,y0],[x1,y1],[x0,y1]],'fill':c}
def rig():
    P=[{'name':'body','parent':None,'pivot':[300,300],'bbox':[240,200,360,320],'shapes':[box(240,200,360,320)]},
       {'name':'head','parent':'body','pivot':[300,200],'bbox':[250,100,350,200],'shapes':[box(250,100,350,200,'#c96')]}]
    for s,x in (('L',270),('R',330)):
        P.append({'name':'leg'+s,'parent':'body','pivot':[x,320],'bbox':[x-8,320,x+8,400],'shapes':[box(x-8,320,x+8,400)]})
        P.append({'name':'leg%s-2'%s,'parent':'leg'+s,'pivot':[x,400],'bbox':[x-8,400,x+8,480],'shapes':[box(x-8,400,x+8,480)]})
    return {'artboard':[600,600],'order':[p['name'] for p in P],'parts':P}
def slide():
    K=lambda t,**k: dict(t=t,**k)
    return {'body':{'parent':None,'pivot':[300,300],'keys':[K(0,x=0,y=0,rot=0,s=1),K(1,x=40,y=20,rot=0,s=1,bezier=[.4,0,.6,1])]}}
