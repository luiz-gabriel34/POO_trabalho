"""Demonstração dos conceitos de Python: python -m cronologia.demo"""
import copy

from .busca import Motor, politica_maior_peso
from .dominio import Intervalo, Cronologia
from .investigacao import Investigacao

ROTULO = "global"


class PriorizarCedo:
    """Política como objeto chamável, com estado próprio."""

    def __init__(self, ident):
        self.ident = ident

    def __call__(self, horarios, versao):
        return horarios[self.ident]


def contador_de_chamadas(politica):
    """Escopo envolvente + nonlocal: conta avaliações sem variável global."""
    chamadas = 0

    def avaliar(horarios, versao):
        nonlocal chamadas
        chamadas += 1
        return politica(horarios, versao)

    return avaliar, lambda: chamadas


def escopos():
    ROTULO = "envolvente"

    def interna():
        ROTULO = "local"
        return ROTULO, len(ROTULO)  # len vem do escopo embutido

    return interna(), ROTULO, globals()["ROTULO"]


def main():
    inv = Investigacao.cenario_pratico()
    print("Objetos: id/tipo/valor ->", id(inv), type(inv).__name__, str(inv))
    apelido = inv
    alternativa = inv.derivar("Alternativa")
    print("Aliasing:", apelido is inv, "| derivada é outro objeto:", alternativa is not inv)
    print("Compartilhamento de imutáveis:",
          alternativa.atual.evidencias is inv.atual.evidencias)
    alternativa.alterar_peso("P1", 100)
    print("Peso original / alternativo:",
          inv.atual.evidencias[0].peso, alternativa.atual.evidencias[0].peso)

    dados = {"A": [1]}
    rasa, profunda = copy.copy(dados), copy.deepcopy(dados)
    dados["A"].append(2)
    print("Cópia rasa vê a mudança:", rasa, "| profunda não:", profunda)

    print("Escopos:", escopos())
    motor = Motor(limite=10)
    print("Atributo de classe x instância:", Motor.LIMITE_PADRAO, motor.limite,
          "|", vars(motor))

    avaliar, total = contador_de_chamadas(politica_maior_peso)
    print("Política com closure:", motor.resolver(inv.atual, avaliar, "peso").hipotese,
          "| avaliações:", total())
    print("Política chamável:",
          motor.resolver(inv.atual, PriorizarCedo("C"), "C cedo").hipotese)

    iv = Intervalo(2, 5)
    print("Protocolos:", 3 in iv, list(iv), len(iv), len(inv), inv[1].motivo)
    x, y = Cronologia({"A": 0, "B": 2}), Cronologia({"A": 0, "B": 2})
    print("Igualdade x identidade:", x == y, x is y, "| str:", x, "| repr:", repr(x))
    try:
        x < 3
    except TypeError as erro:
        print("Comparação com tipo incompatível:", erro)


if __name__ == "__main__":
    main()
