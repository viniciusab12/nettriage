"""Converte a saída do comando tracert do Windows em uma rota estruturada.

O tracert escreve "Rastreamento concluído" mesmo quando para no limite de saltos
sem alcançar o destino. Por isso, a chegada é decidida pelo endereço do último salto.
"""

import re
from dataclasses import dataclass
from statistics import median

from npa.collectors.ping_parser import RTT_ABAIXO_DA_RESOLUCAO_MS

# Uma medição: "16 ms", "<1 ms" ou "*" (sem resposta no prazo).
_MEDICAO = r"(?:<?\d+\s*ms|\*)"

# Número do salto, três medições e o resto da linha (endereço ou mensagem).
_RE_SALTO = re.compile(rf"^\s*(\d+)\s+({_MEDICAO})\s+({_MEDICAO})\s+({_MEDICAO})\s+(.*)$")
_RE_IPV4 = re.compile(r"\b\d{1,3}(?:\.\d{1,3}){3}\b")


@dataclass(frozen=True)
class Salto:
    """Um roteador do caminho (ou o destino), com as três medições."""

    numero: int
    tempos_ms: tuple[float | None, ...]   # None: sem resposta
    endereco: str | None                  # None: nenhuma das três respondeu

    @property
    def respostas(self) -> int:
        return sum(tempo is not None for tempo in self.tempos_ms)

    @property
    def mediana_ms(self) -> float | None:
        """Mediana das medições respondidas. None se nenhuma respondeu."""
        validos = [tempo for tempo in self.tempos_ms if tempo is not None]
        return median(validos) if validos else None


@dataclass(frozen=True)
class Rota:
    """Caminho medido até um destino."""

    destino: str
    saltos: tuple[Salto, ...]

    @property
    def chegou(self) -> bool:
        """Verdadeiro só quando o último salto é o próprio destino."""
        return bool(self.saltos) and self.saltos[-1].endereco == self.destino


def _converter(medicao: str) -> float | None:
    if medicao == "*":
        return None
    if medicao.startswith("<"):
        return RTT_ABAIXO_DA_RESOLUCAO_MS
    return float(medicao.removesuffix("ms"))


def interpretar_salto(linha: str) -> Salto | None:
    """Interpreta uma linha. Devolve None se ela não for um salto com três medições."""
    achado = _RE_SALTO.match(linha)
    if achado is None:
        return None
    endereco = _RE_IPV4.search(achado.group(5))
    return Salto(
        numero=int(achado.group(1)),
        tempos_ms=tuple(_converter(achado.group(k)) for k in (2, 3, 4)),
        endereco=endereco.group(0) if endereco else None,
    )


def interpretar_rota(texto: str, destino: str) -> Rota:
    """Interpreta a saída completa do tracert para o destino informado."""
    saltos = (interpretar_salto(linha) for linha in texto.splitlines())
    return Rota(destino, tuple(salto for salto in saltos if salto is not None))
