"""Propagação de restrições, busca de cronologias, políticas e avaliação."""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from enum import Enum
from itertools import combinations
from types import MappingProxyType

from .dominio import Cronologia, ErroDominio, EvidenciaHorario, validar_inteiro
from .investigacao import Versao

# ---- Políticas: qualquer chamável (horarios, versao) -> chave (menor é melhor)


def politica_termino_cedo(horarios: Mapping, versao: Versao):
    """Minimiza o horário do último acontecimento."""
    return max(horarios.values(), default=0)


def politica_maior_peso(horarios: Mapping, versao: Versao):
    """Maximiza a soma dos pesos das evidências satisfeitas."""
    return -sum(e.peso for e in versao.evidencias if e.satisfeita(horarios))


POLITICAS = MappingProxyType({"cedo": politica_termino_cedo,
                              "peso": politica_maior_peso})


# ---- Propagação


def dominios_iniciais(versao: Versao) -> dict:
    return {a.id: (a.intervalo.inicio, a.intervalo.fim) for a in versao.acontecimentos}


def propagar(dominios: Mapping, restricoes) -> dict | None:
    """Aperta os limites até estabilizar. Devolve None se houver contradição.

    Para restrições de diferença, a propagação é completa: se não devolver
    None, todo valor que sobra em cada domínio pertence a alguma solução.
    A entrada não é modificada.
    """
    d = dict(dominios)  # cópia rasa basta: os valores são tuplas imutáveis
    mudou = True
    while mudou:
        mudou = False
        for r in restricoes:
            la, ha = d[r.a]
            lb, hb = d[r.b]
            lb, hb = max(lb, la + r.minimo), min(hb, ha + r.maximo)
            if lb > hb:
                return None
            la, ha = max(la, lb - r.maximo), min(ha, hb - r.minimo)
            if la > ha:
                return None
            if d[r.a] != (la, ha) or d[r.b] != (lb, hb):
                d[r.a], d[r.b] = (la, ha), (lb, hb)
                mudou = True
    return d


def verificar(versao: Versao, horarios: Mapping) -> list:
    """Lista de violações; lista vazia significa cronologia admissível."""
    problemas = []
    for ident in sorted(set(horarios) - set(versao.ids)):
        problemas.append(f"Acontecimento desconhecido: {ident}.")
    for a in sorted(versao.acontecimentos, key=lambda x: x.id):
        if a.id not in horarios:
            problemas.append(f"Falta o horário de {a.id} (cronologia parcial).")
        elif (not isinstance(horarios[a.id], int) or isinstance(horarios[a.id], bool)
              or horarios[a.id] not in a.intervalo):
            problemas.append(f"{a.id}={horarios[a.id]} fora do intervalo {a.intervalo}.")
    if not problemas:
        problemas = [f"Violada {r}" for r in versao.restricoes
                     if not r.satisfeita(horarios)]
    return problemas


class Status(Enum):
    OTIMA = "melhor hipótese comprovada"
    PARCIAL = "melhor PARCIAL (limite de busca atingido)"
    INEXISTENTE = "não há cronologia admissível (comprovado)"
    INCONCLUSIVA = "busca INCONCLUSIVA (limite atingido sem solução)"


@dataclass(frozen=True)
class Hipotese:
    """Resultado preso à versão (e aos pesos) com que foi calculado."""
    versao: Versao
    cronologia: Cronologia
    politica: str

    @property
    def satisfeitas(self) -> tuple:
        return tuple(e for e in self.versao.evidencias if e.satisfeita(self.cronologia))

    @property
    def contrariadas(self) -> tuple:
        return tuple(e for e in self.versao.evidencias
                     if not e.satisfeita(self.cronologia))

    @property
    def pontuacao(self) -> int:
        return sum(e.peso for e in self.satisfeitas)

    def __str__(self):
        return (f"{self.cronologia} | política {self.politica} | versão "
                f"{self.versao.numero} | pontuação {self.pontuacao}")


@dataclass(frozen=True)
class Resultado:
    status: Status
    hipotese: Hipotese | None
    nos: int


class Motor:
    LIMITE_PADRAO = 200_000  # atributo de classe: nós em cenários maiores

    def __init__(self, limite: int | None = None):
        if limite is not None and validar_inteiro(limite, "Limite") <= 0:
            raise ErroDominio("O limite deve ser positivo.")
        self.limite = self.LIMITE_PADRAO if limite is None else limite

    @staticmethod
    def pequeno(versao: Versao) -> bool:
        return len(versao.acontecimentos) <= 6 and versao.horizonte <= 12

    def _limite_para(self, versao):
        return None if self.pequeno(versao) else self.limite  # pequeno: exaustivo

    def gerar(self, versao: Versao, contador: list | None = None):
        """Gerador de cronologias admissíveis, em ordem lexicográfica.

        contador = [nós visitados, limite atingido?] (efeito colateral explícito).
        """
        contador = [0, False] if contador is None else contador
        limite = self._limite_para(versao)
        ids = versao.ids
        inicial = propagar(dominios_iniciais(versao), versao.restricoes)

        def descer(dom, i):  # enxerga contador, limite e ids do escopo envolvente
            if i == len(ids):
                yield Cronologia({k: lo for k, (lo, _) in dom.items()})
                return
            lo, hi = dom[ids[i]]
            for t in range(lo, hi + 1):
                if limite is not None and contador[0] >= limite:
                    contador[1] = True
                    return
                contador[0] += 1
                novo = propagar({**dom, ids[i]: (t, t)}, versao.restricoes)
                if novo is not None:
                    yield from descer(novo, i + 1)

        if inicial is not None:
            yield from descer(inicial, 0)

    def resolver(self, versao: Versao, politica, nome: str | None = None) -> Resultado:
        if not callable(politica):
            raise ErroDominio("A política deve ser uma função ou objeto chamável.")
        contador = [0, False]
        melhor = melhor_chave = None
        for cron in self.gerar(versao, contador):
            chave = (politica(cron, versao), cron.vetor())
            if melhor_chave is None or chave < melhor_chave:
                melhor, melhor_chave = cron, chave
        nos, estourou = contador
        if melhor is None:
            status = Status.INCONCLUSIVA if estourou else Status.INEXISTENTE
            return Resultado(status, None, nos)
        nome = nome or getattr(politica, "__name__", type(politica).__name__)
        status = Status.PARCIAL if estourou else Status.OTIMA
        return Resultado(status, Hipotese(versao, melhor, nome), nos)

    @staticmethod
    def horarios_possiveis(versao: Versao, ident: str) -> tuple:
        """Todos os horários que o acontecimento pode ter (exato, sem enumerar)."""
        if ident not in versao.ids:
            raise ErroDominio(f"Acontecimento inexistente: {ident}.")
        base = propagar(dominios_iniciais(versao), versao.restricoes)
        if base is None:
            return ()
        lo, hi = base[ident]
        return tuple(t for t in range(lo, hi + 1)
                     if propagar({**base, ident: (t, t)}, versao.restricoes) is not None)


# ---- Explicações


def compativeis(versao: Versao, evidencias) -> bool:
    """Existe cronologia que cumpre as obrigatórias E todas estas evidências?"""
    dom = dominios_iniciais(versao)
    restricoes = list(versao.restricoes)
    for e in evidencias:
        if isinstance(e, EvidenciaHorario):
            lo, hi = dom[e.acontecimento]
            lo, hi = max(lo, e.intervalo.inicio), min(hi, e.intervalo.fim)
            if lo > hi:
                return False
            dom[e.acontecimento] = (lo, hi)
        else:
            restricoes.append(e.como_restricao())
    return propagar(dom, restricoes) is not None


def pares_incompativeis(versao: Versao) -> list:
    possiveis = [e for e in versao.evidencias if compativeis(versao, [e])]
    return [(a.id, b.id) for a, b in combinations(possiveis, 2)
            if not compativeis(versao, [a, b])]


def explicar(hip: Hipotese) -> list:
    linhas = [f"  [ok] {e}" for e in hip.satisfeitas]
    for e in hip.contrariadas:
        if not compativeis(hip.versao, [e]):
            motivo = "impossível diante das restrições obrigatórias"
        else:
            conflitos = [s.id for s in hip.satisfeitas
                         if not compativeis(hip.versao, [e, s])]
            if conflitos:
                motivo = "não pode ocorrer junto com " + ", ".join(conflitos)
            else:
                motivo = "era possível, mas outra cronologia venceu pela política/desempate"
        linhas.append(f"  [contrariada] {e} -> {motivo}")
    return linhas


def comparar(h1: Hipotese, h2: Hipotese) -> str:
    linhas = [f"1) {h1}", f"2) {h2}", "Horários:"]
    for k in sorted(set(h1.cronologia) | set(h2.cronologia)):
        linhas.append(f"  {k}: {h1.cronologia.get(k, '-')} x {h2.cronologia.get(k, '-')}")
    for rotulo, h in (("Evidências na hipótese 1:", h1), ("Evidências na hipótese 2:", h2)):
        linhas.append(rotulo)
        linhas += explicar(h) or ["  (nenhuma evidência)"]
    linhas.append("Atenção: pontuação é preferência do modelo, não probabilidade nem prova.")
    return "\n".join(linhas)
