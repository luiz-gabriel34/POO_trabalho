"""Objetos de valor (imutáveis) do domínio."""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from functools import total_ordering
from typing import ClassVar


class ErroDominio(ValueError):
    """Entrada ou operação inválida segundo as regras do domínio."""


def validar_inteiro(valor, nome: str) -> int:
    # bool é subclasse de int, por isso é recusado explicitamente
    if not isinstance(valor, int) or isinstance(valor, bool):
        raise ErroDominio(f"{nome} deve ser um número inteiro (recebido: {valor!r}).")
    return valor


def validar_id(valor) -> str:
    if not isinstance(valor, str) or not valor or any(c.isspace() for c in valor):
        raise ErroDominio(f"Identificador inválido: {valor!r} (não vazio e sem espaços).")
    return valor


@dataclass(frozen=True, order=True)
class Intervalo:
    """Intervalo inteiro inclusivo. Protocolos: pertinência, iteração e tamanho."""
    inicio: int
    fim: int

    def __post_init__(self):
        validar_inteiro(self.inicio, "Início")
        validar_inteiro(self.fim, "Fim")
        if self.inicio > self.fim:
            raise ErroDominio(f"Intervalo invertido: [{self.inicio},{self.fim}].")

    @classmethod
    def ponto(cls, t: int) -> "Intervalo":
        return cls(t, t)

    def __contains__(self, t):
        return isinstance(t, int) and self.inicio <= t <= self.fim

    def __iter__(self):
        return iter(range(self.inicio, self.fim + 1))

    def __len__(self):
        return self.fim - self.inicio + 1

    def __str__(self):
        return f"[{self.inicio},{self.fim}]"


@dataclass(frozen=True)
class Acontecimento:
    id: str
    descricao: str
    intervalo: Intervalo

    def __post_init__(self):
        validar_id(self.id)
        if not isinstance(self.intervalo, Intervalo):
            raise ErroDominio("O acontecimento precisa de um Intervalo.")

    def __str__(self):
        return f"{self.id} — {self.descricao} {self.intervalo}"


@dataclass(frozen=True)
class Restricao:
    """Exige minimo <= t(b) - t(a) <= maximo."""
    id: str
    a: str
    b: str
    minimo: int
    maximo: int

    def __post_init__(self):
        for valor in (self.id, self.a, self.b):
            validar_id(valor)
        validar_inteiro(self.minimo, "Mínimo")
        validar_inteiro(self.maximo, "Máximo")
        if self.a == self.b:
            raise ErroDominio("A relação exige dois acontecimentos distintos.")
        if self.minimo > self.maximo:
            raise ErroDominio("Limites invertidos: mínimo maior que máximo.")

    def satisfeita(self, horarios: Mapping) -> bool:
        return self.minimo <= horarios[self.b] - horarios[self.a] <= self.maximo

    def __str__(self):
        return f"{self.id}: {self.minimo} <= {self.b} - {self.a} <= {self.maximo}"


@dataclass(frozen=True)
class EvidenciaHorario:
    """Preferência: o acontecimento ocorreu dentro do intervalo."""
    tipo: ClassVar[str] = "horario"
    id: str
    acontecimento: str
    intervalo: Intervalo
    peso: int

    def __post_init__(self):
        validar_id(self.id)
        validar_id(self.acontecimento)
        if validar_inteiro(self.peso, "Peso") <= 0:
            raise ErroDominio("O peso deve ser um inteiro positivo.")

    def satisfeita(self, horarios: Mapping) -> bool:
        return horarios[self.acontecimento] in self.intervalo

    def conteudo(self) -> tuple:
        return (self.tipo, self.acontecimento, self.intervalo)

    def equivalente_a(self, outra) -> bool:
        """Mesmo conteúdo, ainda que a identidade (id) seja diferente."""
        return self.conteudo() == outra.conteudo()

    def __str__(self):
        return f"{self.id}: {self.acontecimento} em {self.intervalo} (peso {self.peso})"


@dataclass(frozen=True)
class EvidenciaRelacao:
    """Preferência: minimo <= t(b) - t(a) <= maximo."""
    tipo: ClassVar[str] = "relacao"
    id: str
    a: str
    b: str
    minimo: int
    maximo: int
    peso: int

    def __post_init__(self):
        self.como_restricao()  # reaproveita as validações da relação
        if validar_inteiro(self.peso, "Peso") <= 0:
            raise ErroDominio("O peso deve ser um inteiro positivo.")

    def como_restricao(self) -> Restricao:
        return Restricao(self.id, self.a, self.b, self.minimo, self.maximo)

    def satisfeita(self, horarios: Mapping) -> bool:
        return self.como_restricao().satisfeita(horarios)

    def conteudo(self) -> tuple:
        return (self.tipo, self.a, self.b, self.minimo, self.maximo)

    def equivalente_a(self, outra) -> bool:
        return self.conteudo() == outra.conteudo()

    def __str__(self):
        return (f"{self.id}: {self.minimo} <= {self.b} - {self.a} <= "
                f"{self.maximo} (peso {self.peso})")


@total_ordering
class Cronologia(Mapping):
    """Atribuição imutável id -> horário. Protocolo Mapping.

    A ordem (usada no desempate) é lexicográfica pelos horários, com os
    identificadores em ordem crescente de str.
    """

    def __init__(self, horarios: Mapping):
        self._itens = tuple(sorted(dict(horarios).items()))  # cópia defensiva
        self._mapa = dict(self._itens)

    def __getitem__(self, chave):
        return self._mapa[chave]

    def __iter__(self):
        return iter(self._mapa)

    def __len__(self):
        return len(self._mapa)

    def vetor(self) -> tuple:
        return tuple(t for _, t in self._itens)

    def __eq__(self, outra):
        if not isinstance(outra, Cronologia):
            return NotImplemented
        return self._itens == outra._itens

    def __hash__(self):
        return hash(self._itens)

    def __lt__(self, outra):
        if not isinstance(outra, Cronologia) or set(self) != set(outra):
            return NotImplemented
        return self.vetor() < outra.vetor()

    def __str__(self):
        return "(" + ", ".join(f"{k}={v}" for k, v in self._itens) + ")"

    def __repr__(self):
        return f"Cronologia({self._mapa!r})"
