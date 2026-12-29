"""Testes da execução do tracert e da análise da rota, sem usar a rede."""

import subprocess
from pathlib import Path

import pytest

import npa.rota
from npa.analysis.rotas import Aumento, atraso_sustentado, maior_aumento
from npa.collectors.tracert_collector import ErroDeTracert, executar_tracert, montar_comando
from npa.collectors.tracert_parser import Rota, Salto
from npa.rota import main, montar_texto

FIXTURES = Path(__file__).parent / "fixtures"


def executor_falso(saida: bytes, chamadas: list | None = None):
    """Finge ser o subprocess.run e devolve a saída dada."""

    def executar(comando, **opcoes):
        if chamadas is not None:
            chamadas.append((comando, opcoes))
        return subprocess.CompletedProcess(comando, 0, stdout=saida, stderr=b"")

    return executar


def rota_real(nome: str, destino: str) -> Rota:
    return executar_tracert(destino, executar=executor_falso((FIXTURES / nome).read_bytes()))


def rota_ficticia(*medianas: float | None) -> Rota:
    """Cada valor é a mediana de um salto; None é um salto sem resposta. O último é o destino."""
    saltos = [
        Salto(k, (m, m, m), f"10.0.0.{k}" if m is not None else None) for k, m in enumerate(medianas, start=1)
    ]
    return Rota(f"10.0.0.{len(medianas)}", tuple(saltos))


# --- Execução ---


def test_comando_e_uma_lista_sem_shell():
    assert montar_comando("8.8.8.8", 1000, 30) == ["tracert", "-d", "-h", "30", "-w", "1000", "8.8.8.8"]


def test_comando_recusa_endereco_que_nao_e_ip():
    with pytest.raises(ValueError):
        montar_comando("8.8.8.8 & calc", 1000, 30)


def test_prazo_cobre_o_pior_caso():
    chamadas = []
    saida = (FIXTURES / "tracert_google.txt").read_bytes()
    executar_tracert("8.8.8.8", timeout_ms=1000, max_saltos=30, executar=executor_falso(saida, chamadas))
    assert chamadas[0][1]["timeout"] == 100   # 30 saltos x 3 medições x 1 s, mais 10 s de folga


def test_prazo_estourado_e_saida_sem_saltos_viram_erro():
    def estoura(comando, **opcoes):
        raise subprocess.TimeoutExpired(comando, opcoes["timeout"])

    with pytest.raises(ErroDeTracert, match="prazo"):
        executar_tracert("8.8.8.8", executar=estoura)
    with pytest.raises(ErroDeTracert, match="nenhum salto"):
        executar_tracert("8.8.8.8", executar=executor_falso(b""))


# --- Análise ---


def test_salto_lento_isolado_nao_conta_como_aumento():
    # O salto 2 responde em 80 ms, mas os seguintes voltam a 6 ms: é prioridade baixa ao ICMP.
    rota = rota_ficticia(1, 80, 6, 20)
    assert atraso_sustentado(rota) == [(1, 1), (2, 6), (3, 6), (4, 20)]
    assert maior_aumento(rota) == Aumento(3, 4, 14)


def test_salto_sem_resposta_e_ignorado():
    assert maior_aumento(rota_ficticia(1, None, 15)) == Aumento(1, 3, 14)


def test_sem_aumento_ou_sem_chegar_nao_ha_conclusao():
    assert maior_aumento(rota_ficticia(5, 5, 5)) is None
    assert maior_aumento(rota_real("tracert_sem_resposta.txt", "192.0.2.1")) is None


def test_rotas_reais_aumentam_entre_os_saltos_6_e_7():
    for nome, destino in (("tracert_google.txt", "8.8.8.8"), ("tracert_cloudflare.txt", "1.1.1.1")):
        aumento = maior_aumento(rota_real(nome, destino))
        assert (aumento.do_salto, aumento.ao_salto) == (6, 7)


# --- Texto e linha de comando ---


def test_texto_da_rota_real():
    texto = montar_texto("Google DNS", rota_real("tracert_google.txt", "8.8.8.8"))
    assert "Rota até Google DNS (8.8.8.8)" in texto
    assert "entre os saltos 6 e 7" in texto


def test_texto_avisa_quando_nao_chega():
    texto = montar_texto("Teste", rota_real("tracert_sem_resposta.txt", "192.0.2.1"))
    assert "não foi alcançado" in texto


def test_main_mede_so_os_externos_e_recusa_nome_desconhecido(tmp_path, monkeypatch, capsys):
    config = tmp_path / "config.toml"
    config.write_text(
        '[[destinos]]\nnome = "Gateway"\nendereco = "192.168.2.1"\npapel = "gateway"\n'
        '[[destinos]]\nnome = "Google DNS"\nendereco = "8.8.8.8"\npapel = "externo"\n',
        encoding="utf-8",
    )
    medidos = []

    def falso(endereco):
        medidos.append(endereco)
        return rota_real("tracert_google.txt", endereco)

    monkeypatch.setattr(npa.rota, "executar_tracert", falso)
    assert main(["--config", str(config)]) == 0
    assert medidos == ["8.8.8.8"]
    assert main(["--config", str(config), "--destino", "Outro"]) == 2
    assert "Opções: Gateway, Google DNS" in capsys.readouterr().err
