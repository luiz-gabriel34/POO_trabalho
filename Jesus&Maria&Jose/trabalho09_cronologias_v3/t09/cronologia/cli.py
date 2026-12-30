"""Interface textual. Nenhuma regra de negócio fica aqui."""
from .busca import (Motor, POLITICAS, Status, comparar, explicar,
                    pares_incompativeis, verificar,
                    dominios_iniciais, propagar)
from .dominio import (Acontecimento, ErroDominio, EvidenciaHorario,
                      EvidenciaRelacao, Intervalo)
from .investigacao import Investigacao

MENU = """
--- Cenários ---
 1  Nova investigação
 2  Carregar cenário prático do trabalho
 3  Trocar de investigação
 16 Derivar investigação alternativa
--- Dados ---
 4  Mostrar investigação
 5  Criar acontecimento
 17 Alterar intervalo de acontecimento
 6  Criar restrição obrigatória
 7  Criar evidência opcional
 8  Alterar peso de evidência
 9  Remover item
--- Consultas ---
 10 Verificar cronologia proposta
 11 Buscar melhor hipótese
 12 Listar cronologias admissíveis
 13 Horários possíveis de um acontecimento
 14 Comparar hipóteses
 15 Histórico de versões
 18 Definir limite de busca (cenários grandes)
 0  Sair"""


class App:
    def __init__(self, entrada=input, saida=print, pausar=False):
        self.pausar = pausar  # espera Enter antes de repetir o menu
        self.ler, self.out = entrada, saida
        self.investigacoes = {}  # nome -> Investigacao (estado da instância)
        self.atual = None
        self.motor = Motor()

    def _int(self, texto):
        bruto = self.ler(texto).strip()
        try:
            return int(bruto)
        except ValueError:
            raise ErroDominio(f"'{bruto}' não é um número inteiro.") from None

    def _txt(self, texto):
        return self.ler(texto).strip()

    def _inv(self):
        if self.atual is None:
            raise ErroDominio("Crie (1) ou carregue (2) uma investigação primeiro.")
        return self.atual

    def _registrar(self, inv):
        if inv.nome in self.investigacoes:
            raise ErroDominio("Já existe investigação com esse nome.")
        self.investigacoes[inv.nome] = self.atual = inv
        self.out(f"Investigação ativa: {inv}")

    def op_1(self):
        self._registrar(Investigacao(self._txt("Nome: "), self._int("Horizonte H: ")))

    def op_2(self):
        nome = self._txt("Nome (Enter = Estacao): ") or "Estacao"
        self._registrar(Investigacao.cenario_pratico(nome))

    def op_3(self):
        for inv in self.investigacoes.values():
            self.out(f" - {inv}")
        nome = self._txt("Nome: ")
        if nome not in self.investigacoes:
            raise ErroDominio("Investigação não encontrada.")
        self.atual = self.investigacoes[nome]

    def _mostrar(self, v):
        self.out(f"H={v.horizonte} | versão {v.numero} ({v.motivo})")
        for titulo, itens in (("Acontecimentos", v.acontecimentos),
                              ("Restrições", v.restricoes), ("Evidências", v.evidencias)):
            self.out(f"{titulo}:")
            for item in itens:
                self.out(f"  {item}")

    def op_4(self):
        self._mostrar(self._inv().atual)

    def op_5(self):
        inv = self._inv()
        ident = self._txt("Id: ")
        if ident in inv.atual.ids:
            raise ErroDominio(f"Acontecimento duplicado: {ident} já existe "
                              "(use a opção 17 para alterar o intervalo).")
        desc = self._txt("Descrição: ")
        iv = Intervalo(self._int("Início: "), self._int("Fim: "))
        inv.adicionar_acontecimento(Acontecimento(ident, desc, iv))
        self.out("Acontecimento criado.")

    def op_17(self):
        inv = self._inv()
        ident = self._txt("Id: ")
        if ident not in inv.atual.ids:
            raise ErroDominio(f"Acontecimento inexistente: {ident}.")
        inv.alterar_intervalo(ident, Intervalo(self._int("Início: "), self._int("Fim: ")))
        self.out("Intervalo alterado.")
        self._situacao(inv)

    def op_18(self):
        self.motor = Motor(self._int("Limite de nós: "))
        self.out("Limite definido (só vale para mais de 6 acontecimentos ou H > 12).")

    def _relacao(self):
        a, b = self._txt("Acontecimento A: "), self._txt("Acontecimento B: ")
        return a, b, self._int("Mínimo de B-A: "), self._int("Máximo de B-A: ")

    def op_6(self):
        inv = self._inv()
        ident = inv.adicionar_restricao(*self._relacao())
        self.out(f"Restrição criada -> {inv.atual.restricoes[-1]}")
        self._situacao(inv)

    def _situacao(self, inv):
        """Informa na hora se as obrigatórias ainda admitem alguma cronologia."""
        v = inv.atual
        self.out("Restrições obrigatórias atuais:")
        for r in v.restricoes:
            self.out(f"  {r}")
        if propagar(dominios_iniciais(v), v.restricoes) is None:
            self.out("ATENÇÃO: NÃO EXISTE CRONOLOGIA POSSÍVEL (restrições contraditórias).")
            self.out("A configuração foi mantida para análise; remova uma restrição (opção 9).")
        else:
            self.out("Ainda existe pelo menos uma cronologia possível.")

    def op_7(self):
        inv = self._inv()
        ident = self._txt("Id da evidência: ")
        tipo = self._txt("Tipo (h=horário, r=relação): ").lower()
        if tipo == "h":
            ac = self._txt("Acontecimento: ")
            iv = Intervalo(self._int("Início: "), self._int("Fim: "))
            inv.adicionar_evidencia(EvidenciaHorario(ident, ac, iv, self._int("Peso: ")))
        elif tipo == "r":
            dados = self._relacao()
            inv.adicionar_evidencia(EvidenciaRelacao(ident, *dados, self._int("Peso: ")))
        else:
            raise ErroDominio("Tipo inválido.")
        self.out("OK.")

    def op_8(self):
        self._inv().alterar_peso(self._txt("Id da evidência: "), self._int("Novo peso: "))
        self.out("OK.")

    def op_9(self):
        inv = self._inv()
        grupos = {"a": "acontecimentos", "r": "restricoes", "e": "evidencias"}
        g = self._txt("Remover (a=acontecimento, r=restrição, e=evidência): ").lower()
        inv.remover(self._txt("Id: "), grupos.get(g, ""))
        self.out("OK.")

    def op_10(self):
        v = self._inv().atual
        horarios = {}
        for i in v.ids:
            if self._txt(f"Informar horário de {i}? (s/n) ").lower() == "s":
                horarios[i] = self._int(f"Horário de {i}: ")
        problemas = verificar(v, horarios)
        self.out("\n".join(problemas) if problemas else "Cronologia ADMISSÍVEL.")

    def op_11(self):
        inv = self._inv()
        nome = self._txt("Política (cedo/peso): ").lower()
        if nome not in POLITICAS:
            raise ErroDominio("Política desconhecida.")
        res = self.motor.resolver(inv.atual, POLITICAS[nome], nome)
        self.out(f"Resultado: {res.status.value} | nós visitados: {res.nos}")
        if res.hipotese is None:
            return
        inv.hipoteses.append(res.hipotese)
        self.out(f"Hipótese #{len(inv.hipoteses)}: {res.hipotese}")
        for linha in explicar(res.hipotese):
            self.out(linha)
        for a, b in pares_incompativeis(inv.atual):
            self.out(f"  Evidências mutuamente incompatíveis: {a} e {b}")

    def op_12(self):
        v = self._inv().atual
        maximo = self._int("Quantas mostrar no máximo? ")
        contador, n = [0, False], 0
        for cron in self.motor.gerar(v, contador):
            if n >= maximo:
                self.out("(há mais cronologias)")
                break
            self.out(f"  {cron}")
            n += 1
        if n == 0 and maximo > 0:
            self.out(Status.INCONCLUSIVA.value if contador[1] else Status.INEXISTENTE.value)

    def op_13(self):
        v = self._inv().atual
        horarios = self.motor.horarios_possiveis(v, self._txt("Id: "))
        self.out(f"{len(horarios)} horário(s) possível(is): {list(horarios)}")

    def op_14(self):
        hips = [(inv.nome, h) for inv in self.investigacoes.values() for h in inv.hipoteses]
        if len(hips) < 2:
            raise ErroDominio("Gere pelo menos duas hipóteses (opção 11).")
        for n, (nome, h) in enumerate(hips, 1):
            self.out(f" #{n} [{nome}] {h}")
        i, j = self._int("Primeira: "), self._int("Segunda: ")
        if not (1 <= i <= len(hips) and 1 <= j <= len(hips)):
            raise ErroDominio("Número de hipótese inválido.")
        self.out(comparar(hips[i - 1][1], hips[j - 1][1]))

    def op_15(self):
        inv = self._inv()
        for v in inv:
            self.out(f"  v{v.numero}: {v.motivo}")
        n = self._int("Ver detalhes de qual versão (0 = nenhuma)? ")
        if n:
            self._mostrar(inv[n])

    def op_16(self):
        self._registrar(self._inv().derivar(self._txt("Nome da alternativa: ")))

    def executar(self):
        while True:
            self.out(MENU)
            try:
                op = self._txt(f"[{self.atual or 'sem investigação'}] Opção: ")
                if op == "0":
                    break
                acao = getattr(self, f"op_{op}", None)
                if acao is None:
                    self.out("Opção inválida.")
                else:
                    acao()
            except (ErroDominio, IndexError) as erro:
                self.out(f"ERRO: {erro}")
            except (EOFError, KeyboardInterrupt):
                break
            try:
                if self.pausar:
                    self.ler("\n>>> Pressione Enter para voltar ao menu...")
            except (EOFError, KeyboardInterrupt):
                break
        self.out("Encerrado.")


def main():
    App(pausar=True).executar()
