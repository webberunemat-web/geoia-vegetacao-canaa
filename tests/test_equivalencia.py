"""Confere se os scripts organizados (scripts/01 e 02) dão o mesmo resultado que os scripts
executados na sessão (scripts/original), usando um mosaico sintético.

Uso: python tests/test_equivalencia.py
"""
import json
import os
import re
import subprocess
import sys
import tempfile

import geopandas as gpd
import numpy as np
import rasterio
from rasterio.transform import from_origin
from shapely.geometry import Polygon

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ORIG = os.path.join(RAIZ, 'scripts', 'original')
CRS = 'EPSG:31982'  # SIRGAS 2000 / UTM 22S


def mosaico_sintetico(caminho, H=2300, W=2700, semente=7):
    rng = np.random.default_rng(semente)
    yy, xx = np.mgrid[0:H, 0:W]
    campo = (np.sin(xx / 97.0) + np.cos(yy / 61.0) + 0.6 * np.sin((xx + yy) / 37.0)
             + rng.normal(0, 0.35, (H, W)))
    veg = campo > 0.2
    canga = (campo > -0.6) & (campo <= 0.2) & ((xx // 300 + yy // 300) % 3 == 0)
    b = np.where(veg, 1250, np.where(canga, 1300, 1700)) + rng.integers(0, 120, (H, W))
    g = np.where(veg, 1450, np.where(canga, 1550, 1950)) + rng.integers(0, 120, (H, W))
    r = np.where(veg, 1250, np.where(canga, 1700, 2300)) + rng.integers(0, 200, (H, W))
    n = np.where(veg, 4300, np.where(canga, 2400, 3000)) + rng.integers(-600, 600, (H, W))
    a = np.stack([b, g, r, n]).astype('uint16')
    fora = (xx - W / 2) ** 2 / (W / 2.1) ** 2 + (yy - H / 2) ** 2 / (H / 2.1) ** 2 > 1
    a[:, fora] = 0
    prof = dict(driver='GTiff', height=H, width=W, count=4, dtype='uint16', crs=CRS,
                transform=from_origin(600000, 9300000, 10, 10), nodata=0, tiled=True,
                blockxsize=256, blockysize=256, compress='deflate')
    with rasterio.open(caminho, 'w', **prof) as d:
        d.write(a)


def vetor_sintetico(caminho):
    p1 = Polygon([(603000, 9298000), (618000, 9297500), (619000, 9282000), (604000, 9280500)])
    p2 = Polygon([(620000, 9295000), (625000, 9295000), (625000, 9289000), (620000, 9289000)])
    gpd.GeoDataFrame({'classe': ['FLORESTA', 'FLORESTA']}, geometry=[p1, p2], crs=CRS).to_file(caminho)


def rodar(cmd, cwd):
    out = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    if out.returncode not in (0,):
        print(out.stdout[-3000:], out.stderr[-3000:])
        raise SystemExit(f'falhou: {cmd}')
    return out.stdout


def adaptar(script, img, shp, pasta):
    s = open(os.path.join(ORIG, script), encoding='utf-8').read()
    s = s.replace('/mnt/user-data/uploads/RASTER/IMG_CANAA_COMP.tif', img)
    s = s.replace('/mnt/user-data/uploads/RASTER/floresta_Canaa_Carajas.shp', shp)
    s = s.replace('/mnt/user-data/outputs/', pasta + '/')
    destino = os.path.join(pasta, script)
    open(destino, 'w', encoding='utf-8').write(s)
    return destino


def iguais(f1, f2):
    with rasterio.open(f1) as a, rasterio.open(f2) as b:
        return np.array_equal(a.read(), b.read()) and a.transform == b.transform and a.crs == b.crs


def main():
    tmp = tempfile.mkdtemp(prefix='equiv_')
    img = os.path.join(tmp, 'IMG.tif'); shp = os.path.join(tmp, 'metodo_A.shp')
    mosaico_sintetico(img); vetor_sintetico(shp)
    d_orig = os.path.join(tmp, 'original'); d_novo = os.path.join(tmp, 'novo')
    os.makedirs(d_orig); os.makedirs(d_novo)

    # Classificação: versões com e sem canga
    for script in ['clf2_com_canga.py', 'clf_sc.py']:
        rodar([sys.executable, adaptar(script, img, shp, d_orig)], d_orig)
    py01 = os.path.join(RAIZ, 'scripts', '01_classificar_metodo_B.py')
    rodar([sys.executable, py01, '--imagem', img, '--saida', d_novo], d_novo)
    rodar([sys.executable, py01, '--imagem', img, '--saida', d_novo, '--com-canga'], d_novo)

    falhas = 0
    for nome in ['VEG_IA_SC_PIXEL.tif', 'VEG_IA_SC_OBJETO.tif', 'VEG_IA_B1_PIXEL.tif', 'VEG_IA_B1_OBJETO.tif']:
        ok = iguais(os.path.join(d_orig, nome), os.path.join(d_novo, nome))
        falhas += not ok
        print(('ok ' if ok else 'DIF'), nome)
    for js in ['res_sc.json', 'res.json']:
        a = json.load(open(os.path.join(d_orig, js))); b = json.load(open(os.path.join(d_novo, js)))
        for k in a:
            if k.startswith('t_'):
                continue  # tempos variam de uma execução para outra
            ok = a[k] == b[k]
            falhas += not ok
            print(('ok ' if ok else 'DIF'), js, k, a[k], b[k])

    # Comparação entre métodos
    saida = rodar([sys.executable, adaptar('comparacao_sessao.py', img, shp, d_orig)], d_orig)
    py02 = os.path.join(RAIZ, 'scripts', '02_comparar_metodos.py')
    rodar([sys.executable, py02, '--metodo-a', shp, '--pixel', os.path.join(d_novo, 'VEG_IA_SC_PIXEL.tif'),
           '--objeto', os.path.join(d_novo, 'VEG_IA_SC_OBJETO.tif'), '--imagem', img, '--saida', d_novo], d_novo)
    R = json.load(open(os.path.join(d_novo, 'metricas_comparacao.json')))

    linhas = {m.group(1): m.group(2) for m in re.finditer(r'^(VEG_IA_SC_\w+)\.tif (.*)$', saida, re.M)}
    mapa = {'area': 'area_vegetacao_km2', 'oa': 'concordancia_global_pct', 'k': 'kappa',
            'Q': 'discordancia_quantidade_pct', 'Al': 'discordancia_alocacao_pct',
            'ambos': 'vegetacao_nos_dois_km2', 'soA': 'apenas_metodo_A_km2', 'soB': 'apenas_metodo_B_km2',
            'prod': 'veg_A_coincidente_com_B_pct', 'user': 'veg_B_coincidente_com_A_pct',
            'frag': 'fragmentos_vegetacao'}
    for arq, versao in [('VEG_IA_SC_PIXEL', 'pixel'), ('VEG_IA_SC_OBJETO', 'objeto')]:
        toks = linhas[arq].split()
        vals = dict(zip(toks[0::2], toks[1::2]))
        for k_orig, k_novo in mapa.items():
            vo = float(vals[k_orig]); vn = R[versao][k_novo]
            casas = len(vals[k_orig].split('.')[1]) if '.' in vals[k_orig] else 0
            ok = round(vn, casas) == vo
            falhas += not ok
            print(('ok ' if ok else 'DIF'), versao, k_novo, vo, vn)

    m = re.search(r"^pix frag (\d+) pct<0.1ha ([\d.]+)$", saida, re.M)
    ok = R['pixel']['pct_fragmentos_menores_0001km2'] == float(m.group(2)); falhas += not ok
    print(('ok ' if ok else 'DIF'), 'pct_fragmentos_menores_0001km2', m.group(2), R['pixel']['pct_fragmentos_menores_0001km2'])
    d = eval(saida.strip().splitlines()[-1])  # dicionário impresso pelo script original
    pares = [('soIA', 'apenas_B'), ('soA', 'apenas_A')]
    chaves = {'n': 'n_fragmentos', 'lt1': 'pct_area_em_fragmentos_menores_1ha',
              'gt10': 'pct_area_em_fragmentos_maiores_10ha', 'ndvi': 'ndvi_mediana',
              'borda30': 'pct_area_ate_30m_da_borda_A'}
    for ko, kn in pares:
        for a, b in chaves.items():
            ok = d[ko][a] == R['discordancias_objeto'][kn][b]; falhas += not ok
            print(('ok ' if ok else 'DIF'), kn, b, d[ko][a], R['discordancias_objeto'][kn][b])
    ok = d['ambos_ndvi'] == R['discordancias_objeto']['ambos']['ndvi_mediana']; falhas += not ok
    print(('ok ' if ok else 'DIF'), 'ambos ndvi_mediana')
    ok = iguais(os.path.join(d_orig, 'CONCORDANCIA_FLORESTA_x_IA_SC.tif'),
                os.path.join(d_novo, 'CONCORDANCIA_A_x_B_OBJETO.tif')); falhas += not ok
    print(('ok ' if ok else 'DIF'), 'raster de concordância')

    print('\nEQUIVALENTES' if falhas == 0 else f'\n{falhas} DIFERENÇA(S)')
    raise SystemExit(1 if falhas else 0)


if __name__ == '__main__':
    main()
