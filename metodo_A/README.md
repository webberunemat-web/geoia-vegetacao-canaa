# Método A (eCognition)

Classificação orientada a objetos no eCognition Developer 10.2, feita pelos autores sobre o mesmo mosaico do método B.

| Etapa | Parâmetro |
|---|---|
| Segmentação | multirresolução; escala 10; forma 0,1; compacidade 0,5; peso 1 para B2, B3, B4 e B8 |
| Atributos | respostas espectrais das bandas do azul, verde, vermelho e infravermelho próximo; NDVI e NDWI |
| Classificação | hierárquica, com a classe vegetação definida primeiro e não vegetação em seguida |
| Vegetação sobre canga | incluída na classe não vegetação |
| Produto | vetor da classe vegetação (`floresta_Canaa_Carajas.shp`, 1.745,1 km² em UTM 22S / SIRGAS 2000), rasterizado na grade de 10 m para a comparação |

O conjunto de regras exportado do eCognition (`.dcp`) pode ser colocado nesta pasta.
