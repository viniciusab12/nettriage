# Calibração dos alertas

## Referência

Cada destino é comparado com a própria referência: a mediana do RTT na sessão,
ou `referencia_ms` no config.toml, quando definido. Cada rede tem a sua:

| Sessão | Rede | Gateway | Cloudflare | Google |
|---|---|---|---|---|
| 2 | Casa | 2 ms | 17 ms | 23 ms |
| 6 | Viagem | 1 ms | 5 ms | 5 ms |

## Margem de atenção: 2 ms

Eventos detectados em cada sessão de 30 min, variando só a margem de atenção:

| Margem | Sessão 2 | Sessão 4 | Sessão 6 |
|---|---|---|---|
| 1 ms | 0 | 3 | 6 |
| 2 ms | 0 | 3 | 6 |
| 3 ms | 0 | 0 | 6 |

- Na sessão 2, a mais estável, nenhuma janela passou da referência + 1 ms.
- Com 3 ms, a piora do fim da sessão 4 deixa de ser detectada.
- 2 ms detecta essa piora e deixa folga sobre a sessão estável.

## Variação de RTT: 15 ms

Na sessão 2, a maior variação média em uma janela foi de 13,5 ms.

## Confirmação: sessão 7

Sessão nova, na rede da viagem, com os limites já definidos (referência: 1, 5 e
5 ms). Eventos por margem: 8 com 1 ms, 7 com 2 ms e 7 com 3 ms. Os limites foram
mantidos. Dos 3 momentos detectados, 2 têm piora visível nos três destinos e 1
tem localização duvidosa. Detalhes em docs/validacao.md.

## Localização: 70% dos limites de atenção

Quando um destino passa do limite, os outros contam como afetados a partir de
70% do limite de atenção. Isso muda só a localização, não os eventos detectados.

Motivo: em dois eventos (sessão 7, 18:27, e sessão 9, 19:43), um destino ficou
pouco abaixo do limite e a origem apontada foi provavelmente errada: os picos
atingiram também o gateway.

| Fração | Sessão 7, 18:27 | Sessão 9, 19:43 | Falha B | Falha C |
|---|---|---|---|---|
| 100% | Destino (Cloudflare) | Acesso ou operadora | certa, 68% | certa, 79% |
| 80% | Acesso ou operadora | Rede local | certa, 68% | certa, 71% |
| 70% | Acesso ou operadora | Rede local | certa, 68% | certa, 67% |
| 60% | Rede local | Rede local | certa, 63% | certa, 54% |
| 50% | Rede local | Rede local | certa, 63% | errada |

O rótulo "Acesso ou operadora" passou a ser "Trecho externo à rede local" em
29/12/2026. A regra é a mesma.

As falhas B e C foram provocadas e têm causa conhecida (Etapa 6). A porcentagem
ao lado é a parte das janelas do evento com a localização indicada.

- 70% corrige o evento das 19:43 e mantém certas as falhas B e C.
- 60% corrigiria os dois, mas deixaria a falha C perto do erro.
- O evento das 18:27 continua com localização duvidosa.
- O valor foi escolhido com essas mesmas sessões. Na sessão 10, em outra rede, as
  quatro falhas provocadas tiveram a localização certa com 70%, mas também teriam
  com 100%. Falta um caso novo em que a regra faça diferença.

## Limitações

- São só quatro sessões, todas por Wi-Fi. Três serviram para escolher os limites
  e uma para confirmar.
- Perto do limite, uma diferença de 1 a 2 ms entre destinos pode mudar a
  localização, como no evento das 18:27 da sessão 7.
- Se a rede ficar ruim por mais da metade da sessão, a mediana sobe junto e a
  piora pode não ser detectada. Nesse caso, defina `referencia_ms`.
- Os limites de perda (2% e 5%) e os de "degradado" (10 ms e 30 ms) detectaram
  falhas provocadas de cerca de 80 ms e 20% de perda (Etapa 6), mas não foram
  testados com falhas próximas desses valores.
- A localização é uma indicação: o roteador pode atrasar ou ignorar pings.
