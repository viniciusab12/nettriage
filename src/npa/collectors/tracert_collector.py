"""Executa o tracert do Windows e devolve a rota interpretada."""

import ipaddress
import subprocess

from npa.collectors.ping_parser import decodificar
from npa.collectors.tracert_parser import Rota, interpretar_rota

MEDICOES_POR_SALTO = 3   # fixo no tracert do Windows
FOLGA_PROCESSO_S = 10.0


class ErroDeTracert(Exception):
    """O tracert não rodou, estourou o prazo ou devolveu uma saída sem saltos."""


def montar_comando(endereco: str, timeout_ms: int, max_saltos: int) -> list[str]:
    """Monta o comando como lista de argumentos, sem passar por um shell."""
    ipaddress.ip_address(endereco)
    # -d: não procura os nomes dos roteadores no DNS, o que deixaria tudo mais lento.
    return ["tracert", "-d", "-h", str(max_saltos), "-w", str(timeout_ms), endereco]


def executar_tracert(endereco: str, timeout_ms: int = 1000, max_saltos: int = 30, executar=subprocess.run) -> Rota:
    """Mede a rota até o endereço. Pode levar mais de um minuto se muitos saltos não responderem."""
    comando = montar_comando(endereco, timeout_ms, max_saltos)
    # Pior caso: nenhuma medição respondida em nenhum salto.
    prazo_s = max_saltos * MEDICOES_POR_SALTO * timeout_ms / 1000 + FOLGA_PROCESSO_S
    try:
        processo = executar(comando, capture_output=True, timeout=prazo_s)
    except subprocess.TimeoutExpired as erro:
        raise ErroDeTracert(f"O tracert para {endereco} passou do prazo de {prazo_s:.0f} s.") from erro
    except OSError as erro:
        raise ErroDeTracert(f"Não foi possível executar o tracert: {erro}") from erro

    rota = interpretar_rota(decodificar(processo.stdout), endereco)
    if not rota.saltos:
        raise ErroDeTracert(f"O tracert para {endereco} não devolveu nenhum salto.")
    return rota
