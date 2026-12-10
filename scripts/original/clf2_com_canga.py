import rasterio, numpy as np, time, json, sys
from rasterio.windows import Window
from skimage.filters import threshold_otsu
from skimage.segmentation import slic
from scipy import ndimage as ndi
src='/mnt/user-data/uploads/RASTER/IMG_CANAA_COMP.tif'
def idx(a):
    v=a[0]>0; b,g,r,n=[(x-1000)/10000 for x in a.astype('f4')]
    ndvi=np.where(v,(n-r)/(n+r+1e-6),0).astype('f4'); ndwi=np.where(v,(g-n)/(g+n+1e-6),0).astype('f4')
    return v,b,g,r,n,ndvi,ndwi
with rasterio.open(src) as s:
    prof=s.profile; H,W=s.height,s.width
    a=s.read(out_shape=(4,H//4,W//4))
v,b,g,r,n,ndvi,ndwi=idx(a); T=float(threshold_otsu(ndvi[v])); print('Otsu',T,flush=True)
prof.update(dtype='uint8',count=1,nodata=0,compress='deflate',predictor=2,tiled=True,blockxsize=512,blockysize=512,BIGTIFF='IF_SAFER')
TS=1024; tp=ts=0; nseg=0; SZ=[];C={'pix':0,'obj':0,'tot':0,'agree':0,'forest':0,'canga':0}
with rasterio.open(src) as s, rasterio.open('VEG_IA_B1_PIXEL.tif','w',**prof) as dp, rasterio.open('VEG_IA_B1_OBJETO.tif','w',**prof) as do:
    for y in range(0,H,TS):
        for x in range(0,W,TS):
            w=Window(x,y,min(TS,W-x),min(TS,H-y)); a=s.read(window=w)
            t0=time.time(); v,b,g,r,n,ndvi,ndwi=idx(a)
            forest=v&(ndvi>=T); canga=v&(ndvi>=0.15)&(ndvi<T)&(n<0.16)&((b+g+r)<0.22)&(ndwi<-0.2)
            pix=np.zeros(v.shape,'u1'); pix[v]=1; pix[forest|canga]=2; tp+=time.time()-t0
            obj=pix.copy()
            if v.sum()>0:
                t1=time.time()
                f=np.dstack([ndvi,np.clip(n/0.5,0,1),np.clip(r/0.3,0,1)])
                lab=slic(f.astype('f4'),n_segments=max(1,v.size//40),compactness=0.1,sigma=0.5,channel_axis=-1,start_label=1,min_size_factor=0.3)
                k=np.arange(lab.max()+1); nseg+=lab.max()
                vv=ndi.sum((pix==2),lab,k); nseg_valid=None; cc=ndi.sum(v,lab,k); fr=vv/np.maximum(cc,1)
                obj=np.where(fr[lab]>=0.5,2,1).astype('u1'); obj[~v]=0; ts+=time.time()-t1; SZ.append(cc[cc>0])
            dp.write(pix,1,window=w); do.write(obj,1,window=w)
            C['pix']+=int((pix==2).sum()); C['obj']+=int((obj==2).sum()); C['tot']+=int(v.sum())
            C['agree']+=int(((pix==obj)&v).sum()); C['forest']+=int(forest.sum()); C['canga']+=int(canga.sum())
        print('linha',y,round(tp,1),round(ts,1),flush=True)
km=lambda p:round(p*100/1e6,2)
R=dict(T_otsu=round(T,3),veg_pixel_km2=km(C['pix']),veg_obj_km2=km(C['obj']),total_km2=km(C['tot']),
 floresta_pix_km2=km(C['forest']),canga_pix_km2=km(C['canga']),concord_pct=round(100*C['agree']/C['tot'],2),
 n_segmentos=int(sum(len(z) for z in SZ)),area_media_seg_ha=round(float(np.concatenate(SZ).mean())*100/1e4,2),t_pixel_s=round(tp,1),t_seg_s=round(ts,1))
json.dump(R,open('res.json','w'),indent=1); print(R)
