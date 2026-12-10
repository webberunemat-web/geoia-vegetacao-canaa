# GeoIA na extração de vegetação com Sentinel-2: eCognition × fluxo assistido por IA

Material suplementar do trabalho

> Ramos, A. W. P.; Nascimento Junior, W. R. **GeoIA aplicada à automação de fluxos de geoprocessamento: uma análise comparativa na extração de áreas de vegetação com imagens Sentinel-2.** Simpósio Brasileiro de Sensoriamento Remoto (SBSR), 2027.

O estudo compara dois mapas de vegetação de Canaã dos Carajás (PA) em 2025, feitos sobre o mesmo mosaico Sentinel-2 L2A. O método A é a classificação orientada a objetos no eCognition. No método B, o modelo de linguagem Claude Opus 5.5 escreveu e executou o código Python. O modelo não classificou a imagem diretamente. A classificação seguiu regras determinísticas (NDVI ≥ limiar de Otsu, seguido de segmentação SLIC com classe majoritária por segmento), e é esse código que está aqui.

## Conteúdo

| Pasta | O que tem |
|---|---|
| `scripts/` | Rotinas organizadas, prontas para reproduzir os resultados |
| `scripts/original/` | Scripts exatamente como foram executados na sessão com o modelo |
| `sessao/` | Pedidos feitos ao modelo e registro cronológico da sessão |
| `resultados/` | Valores publicados no artigo, usados na conferência automática |
| `metodo_A/` | Parâmetros do eCognition (método A) |
| `dados/` | Como obter e organizar os dados de entrada |
| `tests/` | Teste de equivalência entre os scripts originais e os organizados |

## Como reproduzir

Requer Python 3.10 ou mais recente.

```bash
pip install -r requirements.txt

# 1. Classificação do método B (gera VEG_IA_SC_PIXEL.tif, VEG_IA_SC_OBJETO.tif e res_sc.json)
python scripts/01_classificar_metodo_B.py --imagem dados/IMG_CANAA_COMP.tif --saida resultados/

# 2. Tabulação cruzada com o método A e conferência com os valores do artigo
python scripts/02_comparar_metodos.py \
    --metodo-a dados/floresta_Canaa_Carajas.shp \
    --pixel resultados/VEG_IA_SC_PIXEL.tif --objeto resultados/VEG_IA_SC_OBJETO.tif \
    --imagem dados/IMG_CANAA_COMP.tif --saida resultados/ \
    --conferir resultados/valores_publicados.json
```

A segunda etapa imprime cada métrica da Tabela 1 ao lado do valor publicado e indica se confere, admitindo a diferença de arredondamento da última casa. A execução completa leva alguns minutos. A comparação carrega o mosaico inteiro na memória, o que exige alguns gigabytes de RAM.

O script `scripts/00_compactar_mosaico_qgis.py` só é necessário para quem partir do mosaico original de 837 MB. A compressão é sem perdas e não altera os resultados.

## Parâmetros do método B

| Etapa | Valor |
|---|---|
| Bandas | B2, B3, B4 e B8 (10 m), linha de processamento 05.11 |
| Conversão para reflectância | (ND − 1.000) / 10.000 |
| Limiar de Otsu | calculado sobre o histograma do NDVI da cena reamostrada para 40 m; 0,614 |
| Regra pixel a pixel | vegetação se NDVI ≥ limiar |
| SLIC | NDVI, NIR/0,5 e vermelho/0,3 (limitados a 0–1); compacidade 0,1; σ = 0,5; ~40 pixels por segmento; `min_size_factor` 0,3; blocos de 1.024 × 1.024 pixels |
| Versão por objetos | classe majoritária dos pixels válidos de cada segmento (empate vai para vegetação) |
| Fragmentos | 4 vizinhos ortogonais, sem área mínima |

A vegetação sobre canga ficou na classe não vegetação nos dois métodos. O script aceita `--com-canga` para reproduzir a versão preliminar que a incluía, descrita em `sessao/registro_da_sessao.md` e não usada no artigo.

## Reprodutibilidade e limites

O código é determinístico. Com o mesmo mosaico e as mesmas versões das bibliotecas, gera sempre os mesmos mapas. O teste `python tests/test_equivalencia.py` cria um mosaico sintético e confirma que os scripts organizados dão resultado idêntico, pixel a pixel, aos scripts originais.

Três pontos merecem atenção.

1. As versões das bibliotecas usadas na sessão original não ficaram registradas (ver `sessao/registro_da_sessao.md`). O `requirements.txt` traz as versões com que o teste de equivalência foi executado, e cada nova execução grava as versões em `res_sc.json`. Mudanças de versão do scikit-image podem alterar o traçado dos segmentos SLIC.
2. O que não se reproduz é a geração do código. Uma nova sessão com o modelo, com os mesmos pedidos, pode produzir outro código e outros parâmetros.
3. As métricas medem concordância entre os dois mapas, não exatidão, porque não foram usados dados de referência independentes.

Os tempos de processamento do artigo (1,0 s e 52,9 s) contam só o cálculo, sem leitura e gravação dos arquivos.

## Licença

Código sob licença MIT (`LICENSE`). Os dados Sentinel-2 seguem os termos do Programa Copernicus.

## Como citar

Use o arquivo `CITATION.cff` ou a citação do artigo acima.
