"""Método B: classificação da vegetação por NDVI, limiar de Otsu e segmentação SLIC.

Versão organizada do script que o Claude Opus 5.5 escreveu e executou na sessão
(scripts/original/clf_sc.py). Os cálculos são os mesmos, na mesma ordem; mudam
apenas a leitura dos caminhos pela linha de comando e o registro das versões do
ambiente. A equivalência entre as duas versões é testada em tests/.

Entrada: mosaico Sentinel-2 L2A com 4 bandas na ordem B2, B3, B4, B8 (uint16,
deslocamento radiométrico de +1000 da linha de processamento 05.11, NoData = 0).

Saídas (uint8, 0 = fora da área, 1 = não vegetação, 2 = vegetação):
  VEG_IA_SC_PIXEL.tif   versão pixel a pixel
  VEG_IA_SC_OBJETO.tif  versão por objetos (SLIC + classe majoritária)
  res_sc.json           limiar, áreas, número de segmentos e tempos

Uso:
  python scripts/01_classificar_metodo_B.py --imagem dados/IMG_CANAA_COMP.tif --saida resultados/
"""
import argparse
import json
import os
import platform
import sys
import time
from datetime import datetime, timezone

import numpy as np
import rasterio
import scipy
import skimage
from rasterio.windows import Window
from scipy import ndimage as ndi
from skimage.filters import threshold_otsu
from skimage.segmentation import slic

DESLOCAMENTO = 1000      # BOA_ADD_OFFSET = -1000
ESCALA = 10000           # QUANTIFICATION_VALUE
FATOR_OTSU = 4           # histograma do NDVI calculado na grade de 40 m (10 m x 4)
BLOCO = 1024             # blocos de 1.024 x 1.024 pixels
PIXELS_POR_SEGMENTO = 40
COMPACIDADE = 0.1
SIGMA = 0.5
MIN_SIZE_FACTOR = 0.3


def indices(a):
    """Reflectância de superfície e índices a partir das 4 bandas."""
    v = a[0] > 0
    b, g, r, n = [(x - DESLOCAMENTO) / ESCALA for x in a.astype('f4')]
    ndvi = np.where(v, (n - r) / (n + r + 1e-6), 0).astype('f4')
    ndwi = np.where(v, (g - n) / (g + n + 1e-6), 0).astype('f4')
    return v, b, g, r, n, ndvi, ndwi


def versoes():
    return {
        'python': sys.version.split()[0],
        'numpy': np.__version__,
        'scipy': scipy.__version__,
        'scikit-image': skimage.__version__,
        'rasterio': rasterio.__version__,
        'gdal': rasterio.__gdal_version__,
        'sistema': platform.platform(),
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--imagem', required=True, help='mosaico de 4 bandas (B2, B3, B4, B8)')
    ap.add_argument('--saida', default='.', help='pasta de saída')
    ap.add_argument('--com-canga', action='store_true',
                    help='reproduz a versão preliminar, que incluía a vegetação sobre canga (não usada no artigo)')
    args = ap.parse_args()
    os.makedirs(args.saida, exist_ok=True)
    sufixo = 'B1' if args.com_canga else 'SC'
    saida_pix = os.path.join(args.saida, f'VEG_IA_{sufixo}_PIXEL.tif')
    saida_obj = os.path.join(args.saida, f'VEG_IA_{sufixo}_OBJETO.tif')
    saida_json = os.path.join(args.saida, 'res.json' if args.com_canga else 'res_sc.json')

    # 1. Limiar de Otsu sobre o histograma do NDVI da cena reamostrada para 40 m
    with rasterio.open(args.imagem) as s:
        prof = s.profile
        H, W = s.height, s.width
        a = s.read(out_shape=(4, H // FATOR_OTSU, W // FATOR_OTSU))
    v, b, g, r, n, ndvi, ndwi = indices(a)
    T = float(threshold_otsu(ndvi[v]))
    print('Limiar de Otsu (NDVI):', T, flush=True)

    prof.update(dtype='uint8', count=1, nodata=0, compress='deflate', predictor=2, tiled=True,
                blockxsize=512, blockysize=512, BIGTIFF='IF_SAFER')
    tp = ts = 0
    nseg = 0
    SZ = []
    C = {'pix': 0, 'obj': 0, 'tot': 0, 'agree': 0, 'forest': 0, 'canga': 0}

    # 2. Classificação em blocos
    with rasterio.open(args.imagem) as s, \
            rasterio.open(saida_pix, 'w', **prof) as dp, \
            rasterio.open(saida_obj, 'w', **prof) as do:
        for y in range(0, H, BLOCO):
            for x in range(0, W, BLOCO):
                w = Window(x, y, min(BLOCO, W - x), min(BLOCO, H - y))
                a = s.read(window=w)

                # 2a. Versão pixel a pixel: vegetação = NDVI >= limiar de Otsu
                t0 = time.time()
                v, b, g, r, n, ndvi, ndwi = indices(a)
                forest = v & (ndvi >= T)
                # Regra da canga (só entra na classe vegetação com --com-canga)
                canga = v & (ndvi >= 0.15) & (ndvi < T) & (n < 0.16) & ((b + g + r) < 0.22) & (ndwi < -0.2)
                pix = np.zeros(v.shape, 'u1')
                pix[v] = 1
                if args.com_canga:
                    pix[forest | canga] = 2
                else:
                    pix[forest] = 2
                tp += time.time() - t0

                # 2b. Versão por objetos: SLIC + classe majoritária de cada segmento
                obj = pix.copy()
                if v.sum() > 0:
                    t1 = time.time()
                    f = np.dstack([ndvi, np.clip(n / 0.5, 0, 1), np.clip(r / 0.3, 0, 1)])
                    lab = slic(f.astype('f4'), n_segments=max(1, v.size // PIXELS_POR_SEGMENTO),
                               compactness=COMPACIDADE, sigma=SIGMA, channel_axis=-1, start_label=1,
                               min_size_factor=MIN_SIZE_FACTOR)
                    k = np.arange(lab.max() + 1)
                    nseg += lab.max()
                    vv = ndi.sum((pix == 2), lab, k)
                    cc = ndi.sum(v, lab, k)
                    fr = vv / np.maximum(cc, 1)
                    obj = np.where(fr[lab] >= 0.5, 2, 1).astype('u1')
                    obj[~v] = 0
                    ts += time.time() - t1
                    SZ.append(cc[cc > 0])

                dp.write(pix, 1, window=w)
                do.write(obj, 1, window=w)
                C['pix'] += int((pix == 2).sum())
                C['obj'] += int((obj == 2).sum())
                C['tot'] += int(v.sum())
                C['agree'] += int(((pix == obj) & v).sum())
                C['forest'] += int(forest.sum())
                C['canga'] += int(canga.sum())
            print('linha', y, round(tp, 1), round(ts, 1), flush=True)

    km = lambda p: round(p * 100 / 1e6, 2)
    R = dict(
        T_otsu=round(T, 3),
        veg_pixel_km2=km(C['pix']),
        veg_obj_km2=km(C['obj']),
        total_km2=km(C['tot']),
        floresta_pix_km2=km(C['forest']),
        canga_pix_km2=km(C['canga']),
        concord_pct=round(100 * C['agree'] / C['tot'], 2),
        n_segmentos=int(sum(len(z) for z in SZ)),
        area_media_seg_ha=round(float(np.concatenate(SZ).mean()) * 100 / 1e4, 2),
        t_pixel_s=round(tp, 1),
        t_seg_s=round(ts, 1),
        nota_tempos='tempo de cálculo, sem leitura e gravação dos arquivos nem o cálculo do limiar',
        versoes=versoes(),
        executado_em=datetime.now(timezone.utc).isoformat(timespec='seconds'),
    )
    with open(saida_json, 'w', encoding='utf-8') as fh:
        json.dump(R, fh, indent=1, ensure_ascii=False)
    print(json.dumps(R, indent=1, ensure_ascii=False))


if __name__ == '__main__':
    main()
