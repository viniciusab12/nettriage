"""Testes do parser do tracert com saídas reais capturadas no Windows.

Nas capturas, os endereços internos da operadora foram trocados por endereços de exemplo.
"""

from pathlib import Path

from npa.collectors.ping_parser import decodificar
from npa.collectors.tracert_parser import interpretar_rota, interpretar_salto

FIXTURES = Path(__file__).parent / "fixtures"


def ler_rota(nome, destino):
    return interpretar_rota(decodificar((FIXTURES / nome).read_bytes()), destino)


def test_rota_completa_ate_o_destino():
    rota = ler_rota("tracert_google.txt", "8.8.8.8")
    assert rota.chegou
    assert [s.numero for s in rota.saltos] == list(range(1, 17))
    assert rota.saltos[0].endereco == "192.168.2.1"
    assert rota.saltos[-1].endereco == "8.8.8.8"
    assert rota.saltos[-1].tempos_ms == (24.0, 23.0, 23.0)


def test_salto_que_respondeu_so_uma_vez():
    salto = ler_rota("tracert_cloudflare.txt", "1.1.1.1").saltos[13]
    assert salto.tempos_ms == (None, 18.0, None)
    assert salto.respostas == 1
    assert salto.mediana_ms == 18.0


def test_concluido_sem_chegar_ao_destino():
    # O Windows escreve "Rastreamento concluído" mesmo parando no limite de 6 saltos.
    texto = decodificar((FIXTURES / "tracert_sem_resposta.txt").read_bytes())
    assert "Rastreamento concluído" in texto
    rota = interpretar_rota(texto, "192.0.2.1")
    assert len(rota.saltos) == 6
    assert not rota.chegou


def test_mediana_usa_so_as_respostas():
    salto = interpretar_salto("  8    18 ms    22 ms     *     172.16.0.6 ")
    assert salto.mediana_ms == 20.0


# As duas linhas abaixo foram digitadas: esses casos não apareceram nas capturas.


def test_salto_sem_nenhuma_resposta():
    salto = interpretar_salto("  7     *        *        *     Esgotado o tempo limite do pedido.")
    assert salto.endereco is None
    assert salto.respostas == 0
    assert salto.mediana_ms is None


def test_tempo_menor_que_1_ms():
    salto = interpretar_salto("  1    <1 ms    <1 ms     1 ms  192.168.2.1 ")
    assert salto.tempos_ms == (0.5, 0.5, 1.0)


def test_linhas_que_nao_sao_saltos():
    assert interpretar_salto("") is None
    assert interpretar_salto("Rastreando a rota para 8.8.8.8 com no máximo 20 saltos") is None
    assert interpretar_salto("Rastreamento concluído.") is None


def test_saida_vazia_nao_chegou():
    assert not interpretar_rota("", "8.8.8.8").chegou
