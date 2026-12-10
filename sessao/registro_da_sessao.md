# Registro da sessão do método B

Resumo cronológico do que o modelo fez na sessão de 4 e 5 de novembro de 2026, montado a partir do histórico da conversa. Os scripts citados estão em `scripts/original/`.

## Ambiente

O modelo (Claude Opus 5.5) foi usado no aplicativo Claude, em uma sessão vinculada ao computador do primeiro autor (Windows) pelo aplicativo de desktop. Por esse vínculo o modelo listava a pasta do projeto, copiava arquivos dela para o ambiente de execução em nuvem da plataforma (Linux, Python 3) e devolvia os resultados à mesma pasta. O QGIS Desktop 3.44.11 do autor foi operado pelo próprio modelo, por controle da interface (capturas de tela, cliques e digitação), apenas para compactar o mosaico.

No início da sessão o modelo executou `pip install` de rasterio, scikit-image e scikit-learn, e mais tarde de geopandas, para ler o vetor do método A. As versões instaladas não foram anotadas no histórico. O arquivo `res_sc.json` gerado por `scripts/01_classificar_metodo_B.py` passa a registrar as versões em cada execução.

## Etapas

1. **Leitura dos metadados.** O modelo leu o `.aux.xml` do mosaico e verificou que o arquivo (837 MB) excedia o limite de cópia.
2. **Compactação no QGIS.** O modelo gravou `prep_raster.py` na pasta do autor e o executou no Console Python do QGIS. O resultado, `IMG_CANAA_COMP.tif` (190 MB, DEFLATE com PREDICTOR=2, sem perdas), foi copiado para o ambiente em nuvem.
3. **Identificação das bandas.** O arquivo tinha 4 bandas. Pelas estatísticas, o modelo as identificou como B2, B3, B4 e B8 com deslocamento de +1000 e pediu ao autor que confirmasse a ordem.
4. **Exploração.** Composição falsa-cor, histograma do NDVI e amostragem de reflectâncias em pontos de floresta, pastagem, mineração, área urbana e canga.
5. **Primeira classificação.** Uma primeira versão, com a imagem inteira em memória, foi substituída por processamento em blocos de 1.024 × 1.024 pixels (`clf2`). O SLIC começou restrito à área válida (`mask`). O modelo interrompeu essa execução, comparou o tempo do SLIC com e sem máscara num bloco de teste e adotou a versão sem máscara. Em seguida testou compacidades de 0,01 a 0,5 e fixou 0,1, com σ = 0,5 e cerca de 40 pixels por segmento.
6. **Regra da canga.** A regra inicial para vegetação sobre canga foi revista depois de o modelo inspecionar os valores espectrais de uma área de canga, chegando a 0,15 ≤ NDVI < limiar, NIR < 0,16, soma do visível < 0,22 e NDWI < −0,2 (`clf2_com_canga.py`). Resultado dessa versão: 1.903,8 km² (pixel) e 1.903,9 km² (objetos).
7. **Comparação com o método A.** O vetor `floresta_Canaa_Carajas.shp` (1.745,1 km² em UTM 22S) foi rasterizado na grade de 10 m e cruzado com os mapas. Com a canga, a versão por objetos teve concordância de 91,1% e Kappa de 0,818.
8. **Exclusão da canga.** A pedido dos autores, a classificação foi refeita com vegetação = NDVI ≥ limiar de Otsu (0,614), sem a regra da canga (`clf_sc.py`). Resultado na versão por objetos: 1.862,2 km², concordância de 92,2% e Kappa de 0,841 (demais valores na Tabela 1 do artigo). É a versão publicada.
9. **Caracterização das discordâncias.** Tamanho dos fragmentos, distância à borda dos polígonos do método A e NDVI das áreas discordantes (`comparacao_sessao.py`, parte 2).

## Tempos

Os tempos da Tabela 1 (1,0 s e 52,9 s) somam apenas o cálculo feito em cada bloco (índices e limiar, no primeiro caso; SLIC e regra de maioria, no segundo). Não incluem a leitura e a gravação dos arquivos, o cálculo do limiar de Otsu, a compactação no QGIS nem o tempo de interação com o modelo. O tempo do método A não foi medido.

## O que não é determinístico

O código gera sempre o mesmo mapa a partir do mesmo mosaico e das mesmas versões das bibliotecas (o teste em `tests/` confere isso entre as duas versões do script). O que pode mudar é o próprio código: uma nova sessão com o modelo, ainda que com os mesmos pedidos, pode escolher outros índices, limiares ou parâmetros.
