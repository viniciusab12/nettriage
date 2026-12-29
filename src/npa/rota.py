"""Mostra no terminal a rota até os destinos externos do config.toml.

Uso: python -m npa.rota
     python -m npa.rota --destino "Google DNS"
"""

import argparse
import sys

from npa.analysis.rotas import maior_aumento
from npa.collectors.tracert_collector import ErroDeTracert, executar_tracert
from npa.collectors.tracert_parser import Rota
from npa.config import ErroDeConfiguracao, carregar
from npa.relatorio import formatar


def montar_texto(nome: str, rota: Rota) -> str:
    """Tabela dos saltos e conclusão sobre o atraso."""
    linhas = [f"Rota até {nome} ({rota.destino})", "", f"{'Salto':>5}  {'Endereço':<16}{'Mediana (ms)':>13}{'Respostas':>11}"]
    for salto in rota.saltos:
        linhas.append(
            f"{salto.numero:>5}  {salto.endereco or '*':<16}{formatar(salto.mediana_ms, 1):>13}"
            f"{f'{salto.respostas}/{len(salto.tempos_ms)}':>11}"
        )
    linhas.append("")
    if not rota.chegou:
        linhas.append("O destino não foi alcançado. Ele pode estar fora do ar ou não responder ao ICMP.")
    else:
        aumento = maior_aumento(rota)
        if aumento is None:
            linhas.append("O atraso não aumentou de forma sustentada ao longo da rota.")
        else:
            linhas.append(
                f"Maior aumento que se mantém até o destino: {formatar(aumento.aumento_ms, 1)} ms, "
                f"entre os saltos {aumento.do_salto} e {aumento.ao_salto}."
            )
    return "\n".join(linhas)


def criar_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="npa.rota", description="Rota até os destinos externos do config.toml.")
    parser.add_argument("--config", default="config.toml", help="arquivo de configuração (padrão: config.toml)")
    parser.add_argument("--destino", help="nome de um destino do config.toml (padrão: todos os externos)")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = criar_parser().parse_args(argv)
    try:
        config = carregar(args.config)
    except ErroDeConfiguracao as erro:
        print(f"Erro na configuração: {erro}", file=sys.stderr)
        return 2

    if args.destino:
        escolhidos = [d for d in config.destinos if d.nome == args.destino]
        if not escolhidos:
            nomes = ", ".join(d.nome for d in config.destinos)
            print(f"Destino '{args.destino}' não está no config.toml. Opções: {nomes}", file=sys.stderr)
            return 2
    else:
        escolhidos = [d for d in config.destinos if d.papel == "externo"]

    falhou = False
    for destino in escolhidos:
        print(f"Medindo a rota até {destino.nome}. Pode levar mais de um minuto...", flush=True)
        try:
            print(f"\n{montar_texto(destino.nome, executar_tracert(destino.endereco))}\n", flush=True)
        except ErroDeTracert as erro:
            print(f"{erro}\n", file=sys.stderr)
            falhou = True
    return 1 if falhou else 0


if __name__ == "__main__":
    raise SystemExit(main())
