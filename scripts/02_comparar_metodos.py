"""Tabulação cruzada entre o método A (eCognition) e o método B (IA).

Reúne, numa só rotina, os cálculos feitos na sessão (scripts/original/comparacao_sessao.py):
concordância global, Kappa, discordâncias de quantidade e de alocação (Pontius e Millones, 2011),
proporções coincidentes, número de fragmentos e caracterização das áreas discordantes pelo NDVI,
pelo tamanho dos fragmentos e pela distância à borda dos polígonos do método A.

O vetor do método A é rasterizado na grade de 10 m dos mapas do método B (pixel incluído quando
o centro cai dentro do polígono, opção padrão do rasterio). Os índices medem concordância entre
mapas, não exatidão.

Fragmentos: pixels de vegetação conectados pelos 4 vizinhos ortogonais, sem área mínima.

Uso:
  python scripts/02_comparar_metodos.py \
      --metodo-a dados/floresta_Canaa_Carajas.shp \
      --pixel resultados/VEG_IA_SC_PIXEL.tif --objeto resultados/VEG_IA_SC_OBJETO.tif \
      --imagem dados/IMG_CANAA_COMP.tif --saida resultados/ \
      --conferir resultados/valores_publicados.json
"""
import argparse
import json
import os

import geopandas as gpd
import numpy as np
import rasterio
from rasterio.features import rasterize
from scipy import ndimage as ndi

PIXEL_KM2 = 100 / 1e6   # 10 m x 10 m
PIXEL_HA = 100 / 1e4


def km2(x):
    return float(x.sum()) * PIXEL_KM2


def ler_mapa(caminho):
    with rasterio.open(caminho) as s:
        return s.read(1), s.profile


def rasterizar(g, prof, shape):
    return rasterize([(geom, 1) for geom in g.to_crs(prof['crs']).geometry], out_shape=shape,
                     transform=prof['transform'], fill=0, dtype='u1').astype(bool)


def metricas(A_vec_km2, A, o):
    """Matriz 2x2 e índices derivados, sobre os pixels válidos do mapa do método B."""
    v = o > 0
    B = o == 2
    A = A & v
    N = v.sum()
    a = (A & B).sum(); b = (A & ~B).sum(); c = (~A & B).sum(); d = (v & ~A & ~B).sum()
    oa = (a + d) / N
    pa = A[v].mean(); pb = B[v].mean()
    pe = pa * pb + (1 - pa) * (1 - pb)
    _, nfrag = ndi.label(B)
    area_b = B.sum() * PIXEL_KM2
    return {
        'area_vegetacao_km2': round(area_b, 2),
        'Dk_pct': round(100 * (area_b - A_vec_km2) / A_vec_km2, 2),
        'vegetacao_nos_dois_km2': round(a * PIXEL_KM2, 2),
        'apenas_metodo_A_km2': round(b * PIXEL_KM2, 2),
        'apenas_metodo_B_km2': round(c * PIXEL_KM2, 2),
        'nao_vegetacao_nos_dois_km2': round(d * PIXEL_KM2, 2),
        'concordancia_global_pct': round(100 * oa, 2),
        'kappa': round((oa - pe) / (1 - pe), 3),
        'discordancia_quantidade_pct': round(100 * abs(b - c) / N, 2),
        'discordancia_alocacao_pct': round(100 * 2 * min(b, c) / N, 2),
        'veg_A_coincidente_com_B_pct': round(100 * a / A.sum(), 1),
        'veg_B_coincidente_com_A_pct': round(100 * a / B.sum(), 1),
        'fragmentos_vegetacao': int(nfrag),
        'area_valida_km2': round(N * PIXEL_KM2, 2),
    }


def caracterizar(m, nd, dist_borda):
    lab, nl = ndi.label(m)
    sz = np.bincount(lab.ravel())[1:] * PIXEL_HA
    return {
        'n_fragmentos': int(nl),
        'pct_area_em_fragmentos_menores_1ha': round(100 * sz[sz < 1].sum() / sz.sum(), 1),
        'pct_area_em_fragmentos_maiores_10ha': round(100 * sz[sz > 10].sum() / sz.sum(), 1),
        'pct_area_ate_30m_da_borda_A': round(100 * (m & (dist_borda <= 30)).sum() / m.sum(), 1),
        'ndvi_mediana': round(float(np.median(nd[m])), 3),
    }


def conferir(R, caminho):
    """Compara com os valores do artigo, admitindo a diferença de arredondamento da última casa."""
    pub = json.load(open(caminho, encoding='utf-8'))
    falhas = 0
    for versao, campos in pub['tabela_1'].items():
        for chave, (valor, casas) in campos.items():
            calc = R[versao][chave]
            ok = abs(calc - valor) <= 0.5 * 10 ** (-casas) + 1e-9
            falhas += not ok
            print(f"{'ok ' if ok else 'DIF'} {versao:7s} {chave:32s} artigo={valor} calculado={calc}")
    for grupo, campos in pub['discordancias_objeto'].items():
        for chave, (valor, casas) in campos.items():
            calc = R['discordancias_objeto'][grupo][chave]
            ok = abs(calc - valor) <= 0.5 * 10 ** (-casas) + 1e-9
            falhas += not ok
            print(f"{'ok ' if ok else 'DIF'} {grupo:7s} {chave:32s} artigo={valor} calculado={calc}")
    print('Todos os valores conferem com o artigo.' if falhas == 0 else f'{falhas} valor(es) diferente(s).')
    return falhas


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--metodo-a', required=True, help='vetor da classe vegetação do método A')
    ap.add_argument('--pixel', required=True)
    ap.add_argument('--objeto', required=True)
    ap.add_argument('--imagem', required=True, help='mosaico de 4 bandas, para o NDVI das discordâncias')
    ap.add_argument('--saida', default='.')
    ap.add_argument('--conferir', help='JSON com os valores publicados, para conferência')
    args = ap.parse_args()
    os.makedirs(args.saida, exist_ok=True)

    g = gpd.read_file(args.metodo_a)
    R = {}

    # 1. Métricas da Tabela 1, para as duas versões do método B
    for nome, caminho in [('pixel', args.pixel), ('objeto', args.objeto)]:
        o, prof = ler_mapa(caminho)
        A_vec_km2 = float(g.to_crs(prof['crs']).area.sum()) / 1e6
        R['area_metodo_A_km2'] = round(A_vec_km2, 2)
        R[nome] = metricas(A_vec_km2, rasterizar(g, prof, o.shape), o)
        if nome == 'pixel':
            lab, _ = ndi.label(o == 2)
            sz = np.bincount(lab.ravel())[1:]
            R['pixel']['pct_fragmentos_menores_0001km2'] = round(100 * (sz < 10).mean(), 1)
            del lab

    # 2. Caracterização das discordâncias (versão por objetos)
    o, prof = ler_mapa(args.objeto)
    v = o > 0
    B = o == 2
    A = rasterizar(g, prof, o.shape) & v
    # Mesma expressão usada na sessão. As bandas são uint16, então valores abaixo de 1000
    # (reflectância negativa, rara) dão a volta no tipo inteiro; o efeito na mediana é desprezível,
    # e a expressão foi mantida para reproduzir os números publicados.
    with rasterio.open(args.imagem) as s:
        r = (s.read(3) - 1000) / 1e4
        n = (s.read(4) - 1000) / 1e4
    nd = np.where(v, (n - r) / (n + r + 1e-6), 0)
    del r, n
    conc = np.zeros(o.shape, 'u1')
    conc[A & B] = 1; conc[A & ~B] = 2; conc[~A & B] = 3; conc[v & ~A & ~B] = 4
    dist = ndi.distance_transform_edt(~(A ^ ndi.binary_erosion(A))) * 10
    R['discordancias_objeto'] = {
        'apenas_B': caracterizar(conc == 3, nd, dist),
        'apenas_A': caracterizar(conc == 2, nd, dist),
        'ambos': {'ndvi_mediana': round(float(np.median(nd[conc == 1])), 3)},
    }

    prof.update(nodata=0)
    with rasterio.open(os.path.join(args.saida, 'CONCORDANCIA_A_x_B_OBJETO.tif'), 'w', **prof) as d:
        d.write(conc, 1)
        d.update_tags(classes='1 vegetação nos dois; 2 apenas método A; 3 apenas método B; 4 não vegetação nos dois')
    with open(os.path.join(args.saida, 'metricas_comparacao.json'), 'w', encoding='utf-8') as fh:
        json.dump(R, fh, indent=1, ensure_ascii=False)
    print(json.dumps(R, indent=1, ensure_ascii=False))

    if args.conferir:
        raise SystemExit(1 if conferir(R, args.conferir) else 0)


if __name__ == '__main__':
    main()
