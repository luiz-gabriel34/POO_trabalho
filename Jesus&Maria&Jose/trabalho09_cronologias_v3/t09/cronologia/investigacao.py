"""Investigação (entidade mutável) e suas versões (imutáveis)."""
from __future__ import annotations

from dataclasses import dataclass, replace

from .dominio import (Acontecimento, ErroDominio, EvidenciaHorario,
                      EvidenciaRelacao, Restricao, validar_inteiro)


def _sem_repetidos(itens, rotulo):
    ids = [i.id for i in itens]
    if len(ids) != len(set(ids)):
        raise ErroDominio(f"Identificador de {rotulo} duplicado.")


@dataclass(frozen=True)
class Versao:
    """Fotografia imutável e sempre válida de uma investigação."""
    numero: int
    horizonte: int
    acontecimentos: tuple = ()
    restricoes: tuple = ()
    evidencias: tuple = ()
    motivo: str = "criação"

    def __post_init__(self):
        h = validar_inteiro(self.horizonte, "Horizonte")
        if h < 0:
            raise ErroDominio("O horizonte deve ser maior ou igual a 0.")
        _sem_repetidos(self.acontecimentos, "acontecimento")
        _sem_repetidos(self.restricoes, "restrição")
        _sem_repetidos(self.evidencias, "evidência")
        ids = {a.id for a in self.acontecimentos}
        for a in self.acontecimentos:
            self._no_horizonte(a.intervalo)
        for r in self.restricoes:
            self._relacao(r, ids)
        for e in self.evidencias:
            if isinstance(e, EvidenciaHorario):
                self._existe(e.acontecimento, ids)
                self._no_horizonte(e.intervalo)
            elif isinstance(e, EvidenciaRelacao):
                self._relacao(e, ids)
            else:
                raise ErroDominio("Tipo de evidência desconhecido.")

    def _no_horizonte(self, iv):
        if iv.inicio < 0 or iv.fim > self.horizonte:
            raise ErroDominio(f"Intervalo {iv} fora do horizonte [0,{self.horizonte}].")

    @staticmethod
    def _existe(ident, ids):
        if ident not in ids:
            raise ErroDominio(f"Acontecimento inexistente: {ident}.")

    def _relacao(self, r, ids):
        self._existe(r.a, ids)
        self._existe(r.b, ids)
        if max(abs(r.minimo), abs(r.maximo)) > self.horizonte:
            raise ErroDominio(f"Limites de {r.id} incompatíveis com o horizonte.")

    @property
    def ids(self) -> tuple:
        """Ordem documentada dos identificadores (usada no desempate)."""
        return tuple(sorted(a.id for a in self.acontecimentos))


class Investigacao:
    """Estado mutável: cada alteração válida publica uma nova Versao.

    Protocolos: len(inv), inv[n] (versão n, a partir de 1) e iteração.
    """

    def __init__(self, nome: str, horizonte: int):
        if not isinstance(nome, str) or not nome.strip():
            raise ErroDominio("A investigação precisa de um nome.")
        self.nome = nome.strip()
        self._versoes = [Versao(1, horizonte)]  # lista própria da instância
        self.hipoteses = []

    @property
    def atual(self) -> Versao:
        return self._versoes[-1]

    def __len__(self):
        return len(self._versoes)

    def __getitem__(self, numero: int) -> Versao:
        if not 1 <= numero <= len(self._versoes):
            raise IndexError(f"Versão {numero} não existe.")
        return self._versoes[numero - 1]

    def __iter__(self):
        return iter(tuple(self._versoes))

    def __str__(self):
        return f"{self.nome} (versão {self.atual.numero}, H={self.atual.horizonte})"

    def __repr__(self):
        return f"Investigacao({self.nome!r}, versoes={len(self)})"

    def _publicar(self, motivo, **mudancas):
        # replace() revalida tudo; se falhar, nada é alterado (atomicidade)
        nova = replace(self.atual, numero=len(self) + 1, motivo=motivo, **mudancas)
        self._versoes.append(nova)

    @staticmethod
    def _buscar(itens, ident):
        for item in itens:
            if item.id == ident:
                return item
        raise ErroDominio(f"Não existe item com identificador {ident}.")

    @staticmethod
    def _trocar(itens, novo):
        return tuple(novo if i.id == novo.id else i for i in itens)

    def adicionar_acontecimento(self, ac: Acontecimento):
        self._publicar(f"+ acontecimento {ac.id}",
                       acontecimentos=self.atual.acontecimentos + (ac,))

    def alterar_intervalo(self, ident, intervalo):
        antigo = self._buscar(self.atual.acontecimentos, ident)
        self._publicar(f"intervalo de {ident} = {intervalo}",
                       acontecimentos=self._trocar(self.atual.acontecimentos,
                                                   replace(antigo, intervalo=intervalo)))

    def adicionar_restricao(self, a, b, minimo, maximo) -> str:
        usados = {r.id for v in self for r in v.restricoes}  # ids nunca são reutilizados
        n = 1
        while f"R{n}" in usados:
            n += 1
        r = Restricao(f"R{n}", a, b, minimo, maximo)
        self._publicar(f"+ restrição {r}", restricoes=self.atual.restricoes + (r,))
        return r.id

    def adicionar_evidencia(self, ev):
        self._publicar(f"+ evidência {ev}", evidencias=self.atual.evidencias + (ev,))

    def alterar_peso(self, ident, peso):
        antiga = self._buscar(self.atual.evidencias, ident)
        self._publicar(f"peso de {ident} = {peso}",
                       evidencias=self._trocar(self.atual.evidencias,
                                               replace(antiga, peso=peso)))

    def remover(self, ident, grupo: str):
        """grupo: 'acontecimentos', 'restricoes' ou 'evidencias'."""
        if grupo not in ("acontecimentos", "restricoes", "evidencias"):
            raise ErroDominio("Grupo inválido.")
        itens = getattr(self.atual, grupo)
        alvo = self._buscar(itens, ident)
        self._publicar(f"- {ident} ({grupo})",
                       **{grupo: tuple(i for i in itens if i is not alvo)})

    def derivar(self, nome: str) -> "Investigacao":
        """Nova investigação independente a partir do estado atual.

        Os objetos internos da versão são imutáveis, então compartilhá-los é
        seguro; a lista de versões e a de hipóteses são novas.
        """
        nova = type(self)(nome, self.atual.horizonte)
        nova._versoes = [replace(self.atual, numero=1,
                                 motivo=f"derivada de {self.nome} v{self.atual.numero}")]
        return nova

    @classmethod
    def cenario_pratico(cls, nome="Estação") -> "Investigacao":
        """Dados do cenário obrigatório (apenas dados, sem respostas prontas)."""
        from .dominio import Intervalo as I
        inv = cls(nome, 7)
        for ident, desc, iv in (("A", "Ativação", I(0, 2)), ("B", "Leitura", I(2, 5)),
                                ("C", "Registro", I(4, 7))):
            inv.adicionar_acontecimento(Acontecimento(ident, desc, iv))
        inv.adicionar_restricao("A", "B", 2, 3)
        inv.adicionar_restricao("B", "C", 1, 2)
        for ident, ac, t, peso in (("P1", "B", 3, 4), ("P2", "C", 7, 7), ("P3", "A", 0, 2)):
            inv.adicionar_evidencia(EvidenciaHorario(ident, ac, I.ponto(t), peso))
        return inv
