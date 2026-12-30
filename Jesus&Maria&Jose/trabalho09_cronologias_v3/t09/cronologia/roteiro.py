"""Confere os casos das seções 5 e 6 do enunciado: python -m cronologia.roteiro"""
from .busca import Motor, Status, POLITICAS, verificar
from .dominio import (Acontecimento, ErroDominio, EvidenciaHorario, Intervalo)
from .investigacao import Investigacao


def rejeitado(inv, operacao):
    antes = inv.atual
    try:
        operacao()
    except ErroDominio:
        return inv.atual is antes
    return False


def melhor(inv, politica, limite=None):
    return Motor(limite).resolver(inv.atual, POLITICAS[politica], politica)


def casos():
    inv = Investigacao.cenario_pratico()
    for politica, horarios, pontos in (("cedo", (0, 2, 4), 2), ("peso", (2, 5, 7), 7)):
        h = melhor(inv, politica).hipotese
        yield (f"Cenário, política {politica}: {h.cronologia}, pontuação {h.pontuacao}",
               h.cronologia.vetor() == horarios and h.pontuacao == pontos)
    alt = inv.derivar("Alt")
    alt.adicionar_restricao("B", "C", 4, 4)
    yield ("Alternativa contraditória não tem cronologia",
           melhor(alt, "peso").status is Status.INEXISTENTE)
    yield ("Original continua igual", melhor(inv, "peso").hipotese.pontuacao == 7)

    yield ("Intervalo invertido é rejeitado",
           rejeitado(inv, lambda: inv.alterar_intervalo("A", Intervalo(2, 0))))
    yield ("Acontecimento duplicado é rejeitado", rejeitado(
        inv, lambda: inv.adicionar_acontecimento(Acontecimento("A", "x", Intervalo(0, 1)))))
    yield ("Referência inexistente é rejeitada",
           rejeitado(inv, lambda: inv.adicionar_restricao("A", "Z", 0, 1)))

    s = Investigacao("S", 3)
    for i in "AB":
        s.adicionar_acontecimento(Acontecimento(i, i, Intervalo(0, 3)))
    s.adicionar_restricao("A", "B", 0, 0)
    yield ("Acontecimentos simultâneos são aceitos", verificar(s.atual, {"A": 1, "B": 1}) == [])
    yield ("Empate resolvido pela ordem A, B",
           melhor(s, "peso").hipotese.cronologia.vetor() == (0, 0))
    yield ("Hipótese parcial é recusada", bool(verificar(inv.atual, {"A": 0, "B": 2})))
    yield ("Horário fora do intervalo é recusado",
           bool(verificar(inv.atual, {"A": 3, "B": 5, "C": 7})))

    grande = Investigacao("G", 20)
    for i in "ABCDEFG":
        grande.adicionar_acontecimento(Acontecimento(i, i, Intervalo(0, 20)))
    yield ("Limite com solução: resultado parcial",
           melhor(grande, "peso", 30).status is Status.PARCIAL)
    yield ("Limite sem solução: inconclusivo",
           melhor(grande, "peso", 3).status is Status.INCONCLUSIVA)

    eq = inv.derivar("Eq")
    eq.adicionar_evidencia(EvidenciaHorario("P4", "C", Intervalo.ponto(7), 7))
    yield ("Evidências equivalentes somam separadas (14)",
           melhor(eq, "peso").hipotese.pontuacao == 14)
    antiga = melhor(inv, "peso").hipotese
    eq.alterar_peso("P2", 1)
    yield ("Alterar peso na alternativa não muda o original",
           antiga.pontuacao == 7 and inv.atual.evidencias[1].peso == 7)


def main():
    resultados = list(casos())
    for descricao, ok in resultados:
        print("[OK]    " if ok else "[FALHOU]", descricao)
    print(f"{sum(ok for _, ok in resultados)}/{len(resultados)} casos corretos")


if __name__ == "__main__":
    main()
