# Trechos executados na sessão, na ordem em que rodaram, reunidos num arquivo.
# Parte 1: métricas da tabulação cruzada (Tabela 1 do artigo)
import geopandas as gpd, rasterio, numpy as np
from rasterio.features import rasterize
from scipy import ndimage as ndi
g=gpd.read_file('/mnt/user-data/uploads/RASTER/floresta_Canaa_Carajas.shp')
for f in ['VEG_IA_B1_PIXEL.tif','VEG_IA_B1_OBJETO.tif','VEG_IA_SC_PIXEL.tif','VEG_IA_SC_OBJETO.tif']:
  with rasterio.open(f) as s: o=s.read(1); tr=s.transform; crs=s.crs
  A=rasterize([(x,1) for x in g.to_crs(crs).geometry],out_shape=o.shape,transform=tr,fill=0,dtype='u1').astype(bool)
  v=o>0;B=o==2;A&=v;N=v.sum()
  a=(A&B).sum();b=(A&~B).sum();c=(~A&B).sum();d=(v&~A&~B).sum()
  oa=(a+d)/N;pa=A[v].mean();pb=B[v].mean();pe=pa*pb+(1-pa)*(1-pb)
  l,nl=ndi.label(B)
  print(f,'area',round(B.sum()/1e4,1),'Dk',round(100*(B.sum()/1e4-1745.1)/1745.1,2),'oa',round(oa*100,2),'k',round((oa-pe)/(1-pe),3),'Q',round(abs(b-c)/N*100,2),'Al',round(2*min(b,c)/N*100,2),'ambos',round(a/1e4,1),'soA',round(b/1e4,1),'soB',round(c/1e4,1),'prod',round(100*a/A.sum(),1),'user',round(100*a/B.sum(),1),'frag',nl)

# Parte 2: caracterização das discordâncias (versão sem canga)
import json
from PIL import Image
with rasterio.open('VEG_IA_SC_PIXEL.tif') as s: p=s.read(1)
l,n=ndi.label(p==2); sz=np.bincount(l.ravel())[1:]; print('pix frag',n,'pct<0.1ha',round(100*(sz<10).mean(),1)); del l,p
with rasterio.open('VEG_IA_SC_OBJETO.tif') as s: o=s.read(1); prof=s.profile
A=rasterize([(x,1) for x in g.to_crs(prof['crs']).geometry],out_shape=o.shape,transform=prof['transform'],fill=0,dtype='u1').astype(bool)
v=o>0;B=o==2;A&=v
with rasterio.open('/mnt/user-data/uploads/RASTER/IMG_CANAA_COMP.tif') as s: r=(s.read(3)-1000)/1e4; nn=(s.read(4)-1000)/1e4
nd=np.where(v,(nn-r)/(nn+r+1e-6),0); del r,nn
c=np.zeros(o.shape,'u1'); c[A&B]=1; c[A&~B]=2; c[~A&B]=3; c[v&~A&~B]=4
R={}
for nm,m in [('soIA',c==3),('soA',c==2)]:
  l,nl=ndi.label(m); sz=np.bincount(l.ravel())[1:]*100/1e4
  R[nm]=dict(n=int(nl),lt1=round(100*sz[sz<1].sum()/sz.sum(),1),gt10=round(100*sz[sz>10].sum()/sz.sum(),1),ndvi=round(float(np.median(nd[m])),3))
d=ndi.distance_transform_edt(~(A^ndi.binary_erosion(A)))*10
for nm,m in [('soIA',c==3),('soA',c==2)]: R[nm]['borda30']=round(100*(m&(d<=30)).sum()/m.sum(),1)
R['ambos_ndvi']=round(float(np.median(nd[c==1])),3); print(R)
prof.update(nodata=0)
with rasterio.open('/mnt/user-data/outputs/CONCORDANCIA_FLORESTA_x_IA_SC.tif','w',**prof) as dd: dd.write(c,1)
pal=np.array([[255,255,255],[34,110,50],[230,120,30],[60,120,220],[235,228,205]],'u1')
Image.fromarray(pal[c[::4,::4]]).save('conc_sc.png')
