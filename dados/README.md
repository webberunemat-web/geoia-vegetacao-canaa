# Dados de entrada

Os arquivos abaixo não ficam no histórico do Git por causa do tamanho. Estão disponíveis como anexos da versão publicada do repositório (aba *Releases*) ou no depósito vinculado no Zenodo.

| Arquivo | Descrição |
|---|---|
| `IMG_CANAA_COMP.tif` | Mosaico Sentinel-2 L2A de Canaã dos Carajás, 4 bandas (B2, B3, B4, B8), uint16, 10 m, UTM 22S / SIRGAS 2000, NoData = 0, compressão DEFLATE sem perdas (190 MB) |
| `floresta_Canaa_Carajas.*` | Vetor da classe vegetação do método A (eCognition) |

## Cenas

Quatro cenas MSI/Sentinel-2, nível L2A, linha de processamento 05.11, órbita relativa 124, sem cobertura de nuvens, adquiridas em 22 de agosto e 9 de setembro de 2025, nos blocos T22MFT, T22MET, T22MFU e T22MEU. Os produtos podem ser obtidos gratuitamente no Copernicus Data Space Ecosystem (https://dataspace.copernicus.eu).

As bandas B2, B3, B4 e B8 das quatro cenas foram reunidas em mosaico e recortadas pelo limite do município, sem alteração dos números digitais.

## Organização esperada

```
dados/
  IMG_CANAA_COMP.tif
  floresta_Canaa_Carajas.shp (.shx, .dbf, .prj, .cpg)
```
