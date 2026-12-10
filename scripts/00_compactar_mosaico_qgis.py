"""Compactação sem perdas do mosaico, executada no Console Python do QGIS (3.44.11 na sessão).

O mosaico original tinha 837 MB, acima do limite de 400 MB por arquivo para cópia ao ambiente
de execução em nuvem. O modelo gerou este script, abriu o QGIS do primeiro autor por controle da
interface e o executou no console. A compressão DEFLATE com PREDICTOR=2 não altera os valores
dos pixels. Também grava info_raster.json com os metadados do arquivo.

Uso no Console Python do QGIS (ajuste PASTA):
  exec(open(r'caminho/para/00_compactar_mosaico_qgis.py', encoding='utf-8').read())
Ou fora do QGIS, com GDAL instalado:
  python scripts/00_compactar_mosaico_qgis.py caminho/da/pasta
"""
import json
import os
import sys

from osgeo import gdal

gdal.UseExceptions()

PASTA = sys.argv[1] if len(sys.argv) > 1 and os.path.isdir(sys.argv[1]) else r'dados'
ENTRADA = 'IMAGEM_CANAA_DOS_CARAJAS.tif'
SAIDA = 'IMG_CANAA_COMP.tif'

ds = gdal.Open(os.path.join(PASTA, ENTRADA))
info = {'size': [ds.RasterXSize, ds.RasterYSize, ds.RasterCount],
        'gt': ds.GetGeoTransform(), 'crs': ds.GetProjection(),
        'metadata': ds.GetMetadata(), 'image_structure': ds.GetMetadata('IMAGE_STRUCTURE'),
        'bands': []}
for i in range(1, ds.RasterCount + 1):
    b = ds.GetRasterBand(i)
    info['bands'].append({'i': i, 'desc': b.GetDescription(), 'type': gdal.GetDataTypeName(b.DataType),
                          'nodata': b.GetNoDataValue(), 'md': b.GetMetadata(),
                          'color': gdal.GetColorInterpretationName(b.GetColorInterpretation())})
with open(os.path.join(PASTA, 'info_raster.json'), 'w', encoding='utf-8') as f:
    json.dump(info, f, indent=1, ensure_ascii=False)

co = ['COMPRESS=DEFLATE', 'PREDICTOR=2', 'ZLEVEL=9', 'TILED=YES', 'BIGTIFF=IF_SAFER', 'NUM_THREADS=ALL_CPUS']
nd = ds.GetRasterBand(1).GetNoDataValue()
nd = 0 if nd is None else nd
gdal.Translate(os.path.join(PASTA, SAIDA), ds, creationOptions=co, noData=nd)
print(f'Compactado: {os.path.getsize(os.path.join(PASTA, SAIDA)) / 1e6:.0f} MB')
