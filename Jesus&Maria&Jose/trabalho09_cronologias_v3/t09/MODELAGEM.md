# Modelagem e decisões técnicas

## Arquitetura
- `dominio.py`: objetos de valor imutáveis.
- `investigacao.py`: entidade mutável e versões.
- `busca.py`: propagação, busca, políticas e explicações.
- `cli.py`: somente entrada e saída.
- `demo.py`: demonstrações complementares.

## Algoritmo
Cada restrição é uma diferença `min <= B - A <= max`. A propagação aperta os
limites dos intervalos até estabilizar. Termina porque os limites inteiros só
encolhem. Para esse tipo de restrição (rede temporal simples), limites
consistentes garantem solução: atribuir a cada acontecimento o limite inferior
satisfaz tudo. A busca em profundidade fixa um horário por vez, na ordem dos
ids, e propaga; assim não entra em ramos sem saída e gera em ordem lexicográfica.
A melhor hipótese é o mínimo de `(politica(cronologia, versao), vetor)`.
Como a política é uma função arbitrária, a otimização enumera as soluções.

Inconsistência lógica (nenhuma cronologia) é diferente de preferência
conflitante: para a segunda, a evidência é acrescentada temporariamente como
restrição e testada (`compativeis`), sem alterar a investigação.

## Decisões
| Tema | Onde se vê |
|---|---|
| Identidade x equivalência | `id` faz parte da igualdade; `equivalente_a` compara só o conteúdo (sem peso) |
| Estado | só `Investigacao` e `App` mudam |
| Mutabilidade | `Versao` e objetos de domínio são `frozen`; alterar = publicar nova versão |
| Atomicidade | `Versao.__post_init__` valida antes de a versão entrar no histórico |
| Referências | `derivar` compartilha tuplas imutáveis e cria listas novas |
| Cópias | `propagar` usa cópia rasa (valores são tuplas); `demo` contrasta com `deepcopy` |
| Escopos | `descer` (dentro de `gerar`) usa variáveis envolventes; `demo` usa `nonlocal` |
| Atributos | `Motor.LIMITE_PADRAO` e `tipo` são de classe; `limite` e `nome` de instância |
| Métodos | instância (`derivar`), classe (`Intervalo.ponto`, `cenario_pratico`), estático (`horarios_possiveis`, `pequeno`) |
| Protocolos | `Intervalo`: pertinência, iteração, tamanho; `Cronologia`: Mapping; `Investigacao`: indexação, iteração, tamanho; política chamável |
| Comparação | `Cronologia` usa `total_ordering`; ids diferentes ou outro tipo geram `TypeError` |

## Matriz de rastreabilidade
Testes em `tests/test_cronologia.py`.

| Requisito | Implementação | Teste |
|---|---|---|
| RF01 | `Investigacao.__init__` | test_horizonte_invalido |
| RF02 | `Acontecimento`, `Intervalo` | test_entradas_invalidas_nao_alteram |
| RF03 | `Restricao` | test_simultaneos_e_negativos |
| RF04 | `EvidenciaHorario`, `EvidenciaRelacao` | test_equivalentes_com_identidades_distintas |
| RF05 | `Versao.__post_init__` | test_entradas_invalidas_nao_alteram |
| RF06 | `verificar` | test_verificar |
| RF07 | `Motor.gerar` | test_igual_a_forca_bruta |
| RF08 | `Hipotese`, `explicar` | test_maior_peso |
| RF09 | políticas, `Motor.resolver` | test_termino_cedo, test_maior_peso |
| RF10 | `Status.INEXISTENTE` | test_ciclo_contraditorio |
| RF11 | `derivar` | test_historico_e_independencia |
| RF12 | `Versao`, `comparar` | test_consultas_nao_alteram |

| Módulo | Implementação / demonstração |
|---|---|
| 00 Panorama | este documento, `__main__.py` |
| 01 Objetos | `demo.main` (id, tipo, valor) |
| 02 Mutabilidade | `Investigacao._publicar`; test_historico_e_independencia |
| 03 Referências | `derivar`; `demo` (aliasing, cópias) |
| 04 Escopo | `gerar.descer`; `demo.escopos`, `contador_de_chamadas` |
| 05 Atributos | `Motor`; `demo` |
| 06 Funções | políticas, `propagar`; test_politica_substituivel |
| 07 Classes | `dominio.py`, `busca.py` |
| 08 Instâncias | cada `Investigacao` tem suas listas |
| 09 Métodos | tabela de decisões acima |
| 10 Construtores | `__init__`, `__post_init__`; testes de validação |
| 11 Protocolos | test_comparacao_e_protocolos |
| 12 Representação | `__str__` e `__repr__` (dataclass gera o repr técnico); `demo` |
| 13 Comparação | test_comparacao_e_protocolos, test_desempate |
