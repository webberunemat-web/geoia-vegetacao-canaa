# Scripts originais da sessão

Arquivos como o modelo os escreveu e executou, sem limpeza. Os caminhos apontam para o ambiente de execução em nuvem usado na sessão (`/mnt/user-data/...`) e para a pasta do primeiro autor no Windows. Para rodar, use as versões em `scripts/`, que fazem os mesmos cálculos.

| Arquivo | Papel |
|---|---|
| `prep_raster.py` | Compactação sem perdas do mosaico no Console Python do QGIS |
| `clf2_com_canga.py` | Classificação preliminar, com a vegetação sobre canga na classe vegetação (não usada no artigo) |
| `clf_sc.py` | Classificação final, sem canga, que gerou os mapas `VEG_IA_SC_PIXEL.tif` e `VEG_IA_SC_OBJETO.tif` do artigo |
| `comparacao_sessao.py` | Trechos da tabulação cruzada e da caracterização das discordâncias, na ordem em que rodaram |

`clf2_com_canga.py` e `clf_sc.py` foram reconstituídos do histórico da sessão, aplicando ao script `clf2` as mesmas alterações que o modelo fez durante a conversa (troca dos parâmetros do SLIC, revisão da regra da canga e, por fim, retirada da canga). A pasta do projeto guarda ainda um `classificacao_vegetacao_IA.py`, que é a cópia de `clf2_com_canga.py` salva antes da retirada da canga.
