# Compacta a imagem e registra metadados (executar no Console Python do QGIS)
import os, json
from osgeo import gdal
gdal.UseExceptions()
pasta = os.path.dirname(r"C:\Users\webbe\Desktop\SBSR 2027\BDG\Canaã dos Carajás\Canaã dos Carajás\RASTER\x")
src = os.path.join(pasta, "IMAGEM_CANAA_DOS_CARAJAS.tif")
ds = gdal.Open(src)
info = {"size": [ds.RasterXSize, ds.RasterYSize, ds.RasterCount],
        "gt": ds.GetGeoTransform(), "crs": ds.GetProjection(),
        "metadata": ds.GetMetadata(), "image_structure": ds.GetMetadata("IMAGE_STRUCTURE"),
        "bands": []}
for i in range(1, ds.RasterCount + 1):
    b = ds.GetRasterBand(i)
    info["bands"].append({"i": i, "desc": b.GetDescription(), "type": gdal.GetDataTypeName(b.DataType),
                          "nodata": b.GetNoDataValue(), "md": b.GetMetadata(),
                          "color": gdal.GetColorInterpretationName(b.GetColorInterpretation())})
with open(os.path.join(pasta, "info_raster.json"), "w", encoding="utf-8") as f:
    json.dump(info, f, indent=1, ensure_ascii=False)
co = ["COMPRESS=DEFLATE", "PREDICTOR=2", "ZLEVEL=9", "TILED=YES", "BIGTIFF=IF_SAFER", "NUM_THREADS=ALL_CPUS"]
nd = ds.GetRasterBand(1).GetNoDataValue()
nd = 0 if nd is None else nd
dst = os.path.join(pasta, "IMG_CANAA_COMP.tif")
gdal.Translate(dst, ds, creationOptions=co, noData=nd)
mb = os.path.getsize(dst) / 1e6
msg = f"Compactado: {mb:.0f} MB"
if mb > 390:
    h = ds.RasterYSize // 2
    for k, (y0, ny) in enumerate([(0, h), (h, ds.RasterYSize - h)], 1):
        gdal.Translate(os.path.join(pasta, f"IMG_CANAA_COMP_P{k}.tif"), ds, srcWin=[0, y0, ds.RasterXSize, ny],
                       creationOptions=co, noData=nd)
    msg += " -> dividido em P1 e P2"
open(os.path.join(pasta, "prep_ok.txt"), "w").write(msg)
print(msg)
