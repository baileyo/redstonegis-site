import json,base64,struct,sys,numpy as np
from shapely.geometry import Polygon
from shapely import contains_xy
from shapely.ops import unary_union
G=sys.argv[1]
meta=json.load(open('meta.json')); GS=meta['states']
b=base64.b64decode(open(G).read().strip()); assert b[:4]==b'GLO3'
E=struct.unpack_from('<I',b,4)[0]
ent=np.frombuffer(b,dtype=np.dtype([('la','<u2'),('lo','<u2'),('st','u1'),('n','<u4')]),count=E,offset=8)
T=int(ent['n'].sum()); rec=np.frombuffer(b,dtype=np.dtype([('y','<u2'),('k','u1'),('c','<u2')]),count=T,offset=8+9*E)
st=np.repeat(ent['st'],ent['n'].astype(np.int64)); eid=np.repeat(np.arange(E),ent['n'].astype(np.int64))
grid={};det={};occ={}
for i,name in enumerate(GS):
    m=st==i
    if not m.any(): continue
    import re as _re
    Y0=int(_re.search(r'Y0 = (\d+)',open('/home/claude/redstonegis-site/usa_lands/index.html',encoding='utf-8').read()).group(1))
    ys=rec['y'][m]+Y0; c=rec['c'][m].astype(int)
    hist={}
    for y,v in zip(ys.tolist(),c.tolist()): hist[y]=hist.get(y,0)+v
    cs=np.bincount(eid[m],weights=c,minlength=E); idx=np.nonzero(cs)[0]
    det[name]={'hist':hist,'cells':[[int(ent['la'][j]),int(ent['lo'][j]),int(cs[j])] for j in idx]}
    occ[name]={(int(ent['la'][j]),int(ent['lo'][j])) for j in idx}
    grid[name]=dict(y0=int(ys.min()),y1=int(ys.max()))
s=open('/home/claude/redstonegis-site/usa_lands/index.html',encoding='utf-8').read()
i=s.index('STATES = {')+9; topo=json.JSONDecoder().raw_decode(s[i:])[0]
sc,tr=topo['transform']['scale'],topo['transform']['translate']; arcs=[]
for a in topo['arcs']:
    x=y=0;pts=[]
    for dx,dy in a: x+=dx;y+=dy;pts.append((x*sc[0]+tr[0],y*sc[1]+tr[1]))
    arcs.append(pts)
def ring(idx):
    pts=[]
    for k in idx:
        p=arcs[k] if k>=0 else arcs[~k][::-1]; pts.extend(p if not pts else p[1:])
    return pts
area={};outl={}
for g in topo['objects']['states']['geometries']:
    n=g['properties']['name']; polys=g['arcs'] if g['type']=='MultiPolygon' else [g['arcs']]
    geo=unary_union([Polygon(ring(p[0]),[ring(h) for h in p[1:]]).buffer(0) for p in polys])
    minx,miny,maxx,maxy=geo.bounds
    la=np.arange(int(np.floor((miny+90)*10)),int(np.ceil((maxy+90)*10))+1); lo=np.arange(int(np.floor((minx+180)*10)),int(np.ceil((maxx+180)*10))+1)
    LA,LO=np.meshgrid(la,lo,indexing='ij'); ins=contains_xy(geo,(LO/10-180+.05).ravel(),(LA/10-90+.05).ravel())
    S=set(zip(LA.ravel()[ins].tolist(),LO.ravel()[ins].tolist())); o=occ.get(n,set())
    area[n]=dict(total=len(S),occ_in=len(o&S),pct=round(100*len(o&S)/max(1,len(S)),1))
    sim=geo.simplify(0.01 if n!='Alaska' else 0.05); gs=[sim] if sim.geom_type=='Polygon' else list(sim.geoms)
    big=max(gg.area for gg in gs)
    outl[n]=[[[round(x,3),round(y,3)] for x,y in gg.exterior.coords] for gg in gs if gg.area>max(0.002,big*0.002)]
json.dump(area,open('area_cov.json','w')); json.dump(grid,open('grid_stats.json','w'))
json.dump(det,open('state_detail.json','w')); json.dump(outl,open('outlines.json','w'))
print(len(det), {k:area[k]['pct'] for k in ['Delaware','West Virginia','Connecticut','Pennsylvania']})
