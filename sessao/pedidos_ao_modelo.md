# Pedidos feitos ao modelo

Descrição, redigida pelos autores, das solicitações feitas ao Claude Opus 5.5 no aplicativo Claude (claude.ai), na sessão em que o método B foi executado (4 e 5 de novembro de 2026). A sessão estava vinculada ao computador do primeiro autor pelo aplicativo de desktop, o que permitiu ao modelo ler a pasta do projeto, operar o QGIS e devolver os arquivos gerados à mesma pasta. Todas as solicitações foram feitas em linguagem natural. As que trataram apenas da redação do artigo (introdução, resumo e abstract) não alteraram a classificação e não estão descritas.

## 1. Classificação da vegetação

Os autores solicitaram a aplicação do método B ao mosaico Sentinel-2 de 2025 armazenado na pasta do projeto, com geração das versões pixel a pixel e por objetos, e a adaptação do texto da metodologia ao procedimento de fato executado. A solicitação foi acompanhada de um documento com o desenho do estudo (`metodo.pdf`) e deixou ao modelo a escolha do procedimento mais eficiente. O modelo propôs e executou a classificação por NDVI com limiar de Otsu, seguida de segmentação SLIC com atribuição da classe majoritária a cada segmento.

## 2. Compactação do mosaico no QGIS

O mosaico original (837 MB) excedia o limite de 400 MB por arquivo para cópia ao ambiente de execução em nuvem. Os autores autorizaram o modelo a operar o QGIS Desktop instalado no computador do primeiro autor, e o modelo gerou e executou no Console Python do QGIS o script de compactação sem perdas (`scripts/00_compactar_mosaico_qgis.py`).

## 3. Comparação com o método A

Os autores solicitaram o cálculo da área do vetor da classe vegetação do método A (`floresta_Canaa_Carajas.shp`) e sua comparação com a versão por objetos do método B. O modelo rasterizou o vetor na grade de 10 m dos mapas e fez a tabulação cruzada, com cálculo da concordância global, do índice Kappa e das discordâncias de quantidade e de alocação.

## 4. Exclusão da vegetação sobre canga

Na primeira execução, o modelo havia incluído a vegetação sobre canga na classe vegetação, por meio de uma regra espectral própria. Os autores definiram que essas áreas não deveriam ser mapeadas como vegetação e solicitaram a comparação dos resultados com e sem elas. A classificação foi refeita só com a regra do limiar de Otsu, e a canga passou à classe não vegetação. Foi a única intervenção dos autores na classificação, e esta é a versão usada no artigo (`VEG_IA_SC_*`).
