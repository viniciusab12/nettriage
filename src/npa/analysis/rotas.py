"""Análise de uma rota: em que trecho o atraso aumenta e continua até o fim.

Um roteador do meio pode responder devagar só porque dá prioridade baixa ao ICMP.
Nesse caso, os saltos seguintes voltam a ter RTT baixo. Por isso, o atraso atribuído
a cada salto é a menor mediana dele até o fim da rota (mínimo à direita).
"""

from dataclasses import dataclass

from npa.collectors.tracert_parser import Rota


@dataclass(frozen=True)
class Aumento:
    """Maior aumento de RTT que se mantém até o fim da rota."""

    do_salto: int
    ao_salto: int
    aumento_ms: float


def atraso_sustentado(rota: Rota) -> list[tuple[int, float]]:
    """(salto, menor mediana dele em diante), só para os saltos que responderam."""
    resultado, menor = [], float("inf")
    for salto in reversed(rota.saltos):
        if salto.mediana_ms is None:
            continue
        menor = min(menor, salto.mediana_ms)
        resultado.append((salto.numero, menor))
    return resultado[::-1]


def maior_aumento(rota: Rota) -> Aumento | None:
    """Trecho com o maior aumento sustentado. None se nada aumentou ou se a rota não chegou ao fim."""
    if not rota.chegou:
        return None   # sem o destino, não dá para saber se o aumento se mantém
    atrasos = atraso_sustentado(rota)
    aumentos = [Aumento(a, b, tb - ta) for (a, ta), (b, tb) in zip(atrasos, atrasos[1:])]
    maior = max(aumentos, key=lambda x: x.aumento_ms, default=None)
    return maior if maior is not None and maior.aumento_ms > 0 else None
