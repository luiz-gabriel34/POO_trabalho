# Trabalho 09 — Motor de reconstrução de cronologias

Python 3.10 ou superior (testado em 3.12). Só biblioteca padrão; nada a instalar.

## Como executar (na pasta deste arquivo)

    python -m cronologia          # interface interativa
    python -m unittest -v         # testes automatizados
    python -m cronologia.demo     # demonstração dos conceitos
    python -m cronologia.roteiro  # casos das seções 5 e 6 do enunciado

No Windows, use `py` se `python` não funcionar.

## Funcionalidades
Criar investigações, acontecimentos, restrições e evidências; verificar cronologia
completa; listar cronologias admissíveis; buscar a melhor por duas políticas
(`cedo`, `peso`); explicar evidências contrariadas e pares incompatíveis; contar
horários possíveis; derivar alternativas; consultar versões; comparar hipóteses.

## Roteiro de teste manual (cenário obrigatório)
| Passo | Digite | Esperado |
|---|---|---|
| Carregar | 2, `Estacao` | investigação ativa |
| Política cedo | 11, `cedo` | (A=0, B=2, C=4), pontuação 2 |
| Política peso | 11, `peso` | (A=2, B=5, C=7), pontuação 7; P1-P2 e P2-P3 incompatíveis |
| Comparar | 14, `1`, `2` | as duas lado a lado |
| Derivar | 16, `Alt` | nova investigação |
| Contradição | 6, `B`, `C`, `4`, `4` e depois 11, `peso` | inexistência comprovada |
| Original intacta | 3, `Estacao`, 11, `peso` | (A=2, B=5, C=7) |
| Parcial | 10, `s`, `0`, `s`, `2`, `n` | falta o horário de C |
| Horários | 13, `C` (na Estacao) | 4 possíveis: 4, 5, 6, 7 |
| Duplicado | 5, `A` | ERRO: acontecimento duplicado |
| Entrada inválida | 5, `D`, `x`, `5`, `1` | ERRO: intervalo invertido; nada é inserido |

No menu, após cada resultado, pressione Enter para continuar.

## Regras adotadas
- Desempate: vetor de horários com os identificadores em ordem de `str` do Python
  (maiúsculas antes de minúsculas; "E10" antes de "E2"); vence o menor.
- Limites de relações devem estar em [-H, H].
- Cenário pequeno (até 6 acontecimentos e H <= 12): busca sempre exaustiva.
- Cenário maior: limite de 200.000 nós (`Motor(limite=...)`).

## Limitações
- Dados apenas em memória.
- No pior caso pequeno (6 acontecimentos, H=12, sem restrições) há cerca de
  4,8 milhões de cronologias; a busca leva vários segundos (cerca de 13 s no
  ambiente de desenvolvimento).
- Em casos maiores, o resultado parcial privilegia o início da ordem lexicográfica.
- O horizonte é fixo depois de criada a investigação.
- O cenário prático pode ser carregado como dados de exemplo; nenhuma resposta é
  codificada.
