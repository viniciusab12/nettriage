# NetTriage

Ferramenta em Python que mede uma rede com ping, detecta períodos de degradação
e indica onde o problema provavelmente está: na rede local, no trecho
externo a ela ou em um destino específico.

![Dashboard com as métricas e os eventos de uma sessão real](docs/imagens/dashboard.png)

## O que faz

- **Coleta:** um ping por segundo para o gateway e para destinos externos, em horários fixos, gravado em SQLite.
- **Métricas:** mediana, P95 e P99 do RTT, perda com intervalo de confiança, variação de RTT e disponibilidade.
- **Alertas:** janelas de 60 s comparadas com o comportamento normal de cada destino, com histerese para não disparar em picos isolados.
- **Localização:** compara o gateway com os destinos externos para indicar a origem provável.
- **Rota:** usa o traceroute para achar o trecho em que o atraso aumenta e se mantém até o destino.
- **Dashboard:** métricas, eventos e gráficos por sessão, destino e período.

## Validação com falhas provocadas

Quatro falhas foram aplicadas em horários registrados, em duas redes Wi-Fi
diferentes, com o resultado esperado definido antes do teste.

| Falha provocada | Localização indicada | Rede 1 | Rede 2 |
|---|---|---|---|
| Atraso de cerca de 75 ms em todos | Rede local | detectada | detectada |
| Atraso de cerca de 75 ms só nos externos | Trecho externo à rede local | detectada | detectada |
| Perda de 20% em um destino | Destino ou rota até ele | detectada | detectada |
| Queda total de 30 s | Rede local, interrupção de 30 s | detectada | detectada |

![RTT nos três destinos durante as quatro falhas, com a localização indicada em cada uma](docs/imagens/rtt.png)

As falhas foram intensas e simuladas no próprio computador. Também houve eventos
sem falha provocada, dois deles com localização duvidosa. Detalhes em
[docs/validacao.md](docs/validacao.md).

## Instalação (Windows, PowerShell)

Requer Python 3.12 ou mais recente.

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev,dashboard]"
Copy-Item config.example.toml config.toml
```

No config.toml, troque o endereço do gateway pelo "Gateway Padrão" do ipconfig.

## Uso

Coleta de 30 minutos:

```powershell
python -m npa.cli --interface Wi-Fi --duracao 30 --obs "descrição do ambiente"
```

Relatório de uma sessão no terminal:

```powershell
python -m npa.relatorio --sessao 1
```

Dashboard, acessível só neste computador:

```powershell
streamlit run dashboard/app.py --server.address localhost
```

Rota até os destinos externos:

```powershell
python -m npa.rota
```

Testes automatizados (171, sem usar a rede):

```powershell
python -m pytest
```

Para repetir as falhas provocadas, baixe o
[Clumsy 0.3 de 64 bits](https://jagt.github.io/clumsy/) na pasta Downloads e rode
os scripts abaixo. Eles pedem permissão de administrador e afetam só os pings
deste computador.

```powershell
.\scripts\testar_clumsy.ps1
.\scripts\validar_falhas.ps1 -Interface Wi-Fi
```

## Limitações

- Funciona só no Windows, porque lê a saída do ping e do tracert do sistema.
- O ping do Windows tem resolução de 1 ms.
- Todas as medições foram feitas por Wi-Fi, em sessões de até 30 minutos.
- O horário de início de um evento pode aparecer até 1 minuto antes da falha.
- Não mede throughput.

## Documentação

- [docs/metricas.md](docs/metricas.md): definição de cada métrica e dos métodos de cálculo.
- [docs/calibracao.md](docs/calibracao.md): como os limites dos alertas foram escolhidos e o que falta testar.
- [docs/validacao.md](docs/validacao.md): o que foi testado em cada etapa, com resultados e limitações.

## Tecnologias

Python, pandas, NumPy, SQLite, Streamlit, Plotly e pytest.

## Uso responsável

Meça apenas redes e destinos que você tem autorização para testar. O programa
envia pings só para os endereços definidos na configuração.
