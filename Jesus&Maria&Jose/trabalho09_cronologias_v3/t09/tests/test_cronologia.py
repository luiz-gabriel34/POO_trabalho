import itertools
import unittest

from cronologia import (Acontecimento, Cronologia, ErroDominio, EvidenciaHorario,
                        EvidenciaRelacao, Intervalo, Investigacao, Motor, Status,
                        politica_maior_peso, politica_termino_cedo)
from cronologia.busca import (comparar, explicar, pares_incompativeis, verificar)
from cronologia.cli import App


def cenario():
    return Investigacao.cenario_pratico()


def simples(h=7, ids="AB", iv=None):
    inv = Investigacao("t", h)
    for i in ids:
        inv.adicionar_acontecimento(Acontecimento(i, i, iv or Intervalo(0, h)))
    return inv


class CenarioObrigatorio(unittest.TestCase):
    def resolver(self, politica):
        return Motor().resolver(cenario().atual, politica)

    def test_termino_cedo(self):
        r = self.resolver(politica_termino_cedo)
        self.assertEqual(r.status, Status.OTIMA)
        self.assertEqual(dict(r.hipotese.cronologia), {"A": 0, "B": 2, "C": 4})
        self.assertEqual(r.hipotese.pontuacao, 2)

    def test_maior_peso(self):
        h = self.resolver(politica_maior_peso).hipotese
        self.assertEqual(h.cronologia.vetor(), (2, 5, 7))
        self.assertEqual(h.pontuacao, 7)
        self.assertEqual([e.id for e in h.contrariadas], ["P1", "P3"])
        self.assertEqual(len(explicar(h)), 3)

    def test_incompativeis(self):
        self.assertEqual(pares_incompativeis(cenario().atual),
                         [("P1", "P2"), ("P2", "P3")])

    def test_alternativa_inexistente_e_original_intacta(self):
        original = cenario()
        antes = original.atual
        alt = original.derivar("alt")
        alt.adicionar_restricao("B", "C", 4, 4)
        r = Motor().resolver(alt.atual, politica_maior_peso)
        self.assertEqual((r.status, r.hipotese), (Status.INEXISTENTE, None))
        self.assertIs(original.atual, antes)
        self.assertEqual(len(alt.atual.restricoes), 3)  # configuração preservada


class Validacao(unittest.TestCase):
    def rejeita(self, inv, operacao):
        antes, n = inv.atual, len(inv)
        with self.assertRaises(ErroDominio):
            operacao()
        self.assertIs(inv.atual, antes)
        self.assertEqual(len(inv), n)

    def test_entradas_invalidas_nao_alteram(self):
        inv = cenario()
        casos = [
            lambda: inv.alterar_intervalo("A", Intervalo(3, 1)),
            lambda: inv.alterar_intervalo("A", Intervalo(0, 8)),
            lambda: inv.alterar_intervalo("A", Intervalo(-1, 2)),
            lambda: inv.adicionar_acontecimento(Acontecimento("A", "x", Intervalo(0, 1))),
            lambda: inv.adicionar_restricao("A", "Z", 0, 1),
            lambda: inv.adicionar_restricao("A", "A", 0, 1),
            lambda: inv.adicionar_restricao("A", "B", 2, 1),
            lambda: inv.adicionar_restricao("A", "B", -8, 0),
            lambda: inv.alterar_peso("P1", 0),
            lambda: inv.alterar_peso("P1", 1.5),
            lambda: inv.adicionar_evidencia(
                EvidenciaHorario("P1", "A", Intervalo.ponto(0), 1)),
            lambda: inv.adicionar_evidencia(
                EvidenciaRelacao("P9", "A", "Z", 0, 1, 1)),
            lambda: inv.remover("A", "acontecimentos"),  # ainda referenciado
        ]
        for i, caso in enumerate(casos):
            with self.subTest(i):
                self.rejeita(inv, caso)

    def test_horizonte_invalido(self):
        for h in (-1, 2.0, True):
            with self.assertRaises(ErroDominio):
                Investigacao("x", h)

    def test_verificar(self):
        v = cenario().atual
        self.assertEqual(verificar(v, {"A": 0, "B": 2, "C": 4}), [])
        self.assertTrue(verificar(v, {"A": 0, "B": 2}))           # parcial
        self.assertTrue(verificar(v, {"A": 3, "B": 5, "C": 7}))   # fora
        self.assertTrue(verificar(v, {"A": 0, "B": 5, "C": 7}))   # relação
        self.assertTrue(verificar(v, {"A": 0, "B": 2, "C": 4, "Z": 1}))


class Busca(unittest.TestCase):
    def test_simultaneos_e_negativos(self):
        inv = simples()
        inv.adicionar_restricao("A", "B", 0, 0)
        self.assertEqual(verificar(inv.atual, {"A": 3, "B": 3}), [])
        outro = simples()
        outro.adicionar_restricao("A", "B", -7, -7)
        h = Motor().resolver(outro.atual, politica_termino_cedo).hipotese
        self.assertEqual(h.cronologia.vetor(), (7, 0))

    def test_ciclo_contraditorio(self):
        inv = simples(12, "ABC")
        for a, b in (("A", "B"), ("B", "C"), ("C", "A")):
            inv.adicionar_restricao(a, b, 1, 12)
        self.assertEqual(Motor().resolver(inv.atual, politica_maior_peso).status,
                         Status.INEXISTENTE)

    def test_igual_a_forca_bruta(self):
        inv = cenario()
        inv.adicionar_evidencia(EvidenciaRelacao("P4", "A", "C", 5, 5, 3))
        v = inv.atual
        todas = [dict(zip("ABC", t)) for t in itertools.product(range(8), repeat=3)]
        validas = [c for c in todas if not verificar(v, c)]
        self.assertEqual([dict(c) for c in Motor().gerar(v)], validas)
        for pol in (politica_termino_cedo, politica_maior_peso):
            esperado = min(validas, key=lambda c: (pol(c, v), tuple(c.values())))
            self.assertEqual(dict(Motor().resolver(v, pol).hipotese.cronologia), esperado)

    def test_desempate(self):
        inv = simples(3)
        h = Motor().resolver(inv.atual, politica_maior_peso).hipotese
        self.assertEqual(h.cronologia.vetor(), (0, 0))

    def test_horarios_possiveis(self):
        v = cenario().atual
        self.assertEqual(Motor.horarios_possiveis(v, "A"), (0, 1, 2))
        self.assertEqual(Motor.horarios_possiveis(v, "C"), (4, 5, 6, 7))

    def test_limite_em_cenario_maior(self):
        v = simples(20, "ABCDEFG").atual
        parcial = Motor(limite=30).resolver(v, politica_maior_peso)
        self.assertEqual(parcial.status, Status.PARCIAL)
        self.assertEqual(verificar(v, parcial.hipotese.cronologia), [])
        nada = Motor(limite=3).resolver(v, politica_maior_peso)
        self.assertEqual((nada.status, nada.hipotese), (Status.INCONCLUSIVA, None))

    def test_pequeno_ignora_limite(self):
        r = Motor(limite=1).resolver(cenario().atual, politica_maior_peso)
        self.assertEqual(r.status, Status.OTIMA)

    def test_politica_substituivel(self):
        r = Motor().resolver(cenario().atual, lambda c, v: -c["A"])
        self.assertEqual(r.hipotese.cronologia["A"], 2)
        with self.assertRaises(ErroDominio):
            Motor().resolver(cenario().atual, "cedo")


class ObjetosEHistorico(unittest.TestCase):
    def test_equivalentes_com_identidades_distintas(self):
        inv = cenario()
        copia = EvidenciaHorario("P4", "C", Intervalo.ponto(7), 7)
        inv.adicionar_evidencia(copia)
        p2 = inv.atual.evidencias[1]
        self.assertTrue(p2.equivalente_a(copia))
        self.assertNotEqual(p2, copia)
        self.assertEqual(
            Motor().resolver(inv.atual, politica_maior_peso).hipotese.pontuacao, 14)

    def test_historico_e_independencia(self):
        inv = cenario()
        h = Motor().resolver(inv.atual, politica_maior_peso).hipotese
        inv.hipoteses.append(h)
        alt = inv.derivar("alt")
        alt.alterar_peso("P2", 1)
        inv.alterar_peso("P2", 50)
        self.assertEqual(h.pontuacao, 7)
        self.assertEqual(h.versao.evidencias[1].peso, 7)
        self.assertEqual(inv[h.versao.numero], h.versao)
        self.assertEqual(alt.hipoteses, [])
        self.assertEqual(alt.atual.evidencias[1].peso, 1)

    def test_comparacao_e_protocolos(self):
        a, b = Cronologia({"B": 1, "A": 0}), Cronologia({"A": 0, "B": 2})
        self.assertLess(a, b)
        self.assertEqual(a, Cronologia({"A": 0, "B": 1}))
        with self.assertRaises(TypeError):
            a < 1
        self.assertIn(3, Intervalo(2, 4))
        self.assertEqual((list(Intervalo(2, 4)), len(Intervalo(2, 4))), ([2, 3, 4], 3))
        self.assertIn("Cronologia(", repr(a))

    def test_consultas_nao_alteram(self):
        inv = cenario()
        antes = inv.atual
        h1 = Motor().resolver(antes, politica_termino_cedo).hipotese
        h2 = Motor().resolver(antes, politica_maior_peso).hipotese
        self.assertIn("P2", comparar(h1, h2))
        self.assertIs(inv.atual, antes)


class Interface(unittest.TestCase):
    def rodar(self, *entradas):
        fila, saida = iter(entradas), []
        App(lambda _: next(fila), saida.append).executar()
        return "\n".join(map(str, saida))

    def test_fluxo(self):
        texto = self.rodar("2", "E", "11", "cedo", "11", "peso", "14", "1", "2",
                           "16", "Alt", "6", "B", "C", "4", "4", "11", "peso", "0")
        self.assertIn("(A=0, B=2, C=4)", texto)
        self.assertIn("(A=2, B=5, C=7)", texto)
        self.assertIn("comprovado", texto)

    def test_erros_nao_derrubam(self):
        texto = self.rodar("4", "99", "1", "x", "abc", "0")
        self.assertEqual(texto.count("ERRO"), 2)
        self.assertIn("Encerrado", texto)

    def test_duplicado_rejeitado_pelo_menu(self):
        texto = self.rodar("2", "", "5", "A", "4", "0")
        self.assertIn("duplicado", texto)
        self.assertIn("versão 9", texto)
        self.assertNotIn("versão 10", texto)

    def test_politica_em_maiusculas(self):
        self.assertIn("(A=2, B=5, C=7)", self.rodar("2", "", "11", "PESO", "0"))

    def test_limite_pelo_menu(self):
        entradas = ["1", "G", "20"]
        for i in "ABCDEFG":
            entradas += ["5", i, i, "0", "20"]
        texto = self.rodar(*entradas, "18", "3", "11", "peso", "0")
        self.assertIn("INCONCLUSIVA", texto)

    def test_opcao_6_avisa_contradicao(self):
        texto = self.rodar("2", "", "6", "B", "C", "4", "4", "0")
        self.assertIn("4 <= C - B <= 4", texto)
        self.assertIn("NÃO EXISTE CRONOLOGIA POSSÍVEL", texto)

    def test_pausa_apos_resultado(self):
        pedidos, fila = [], iter(["2", "", "", "0"])

        def ler(mensagem):
            pedidos.append(mensagem)
            return next(fila)

        App(ler, lambda _: None, pausar=True).executar()
        self.assertEqual(sum("Pressione Enter" in p for p in pedidos), 1)


if __name__ == "__main__":
    unittest.main()
