# Implementação das melhorias da extração de triplas regulatórias

Branch `feat/triplas-normativas`, a partir do `dev` em `549433a`. O primeiro commit (`8c8ff5e`) apenas registra
como baseline o trabalho ainda não commitado do `pt_aneel_rag`. Fonte das mudanças:
[AVALIACAO_EXTRACAO_TRIPLAS_REGULATORIAS.md](AVALIACAO_EXTRACAO_TRIPLAS_REGULATORIAS.md), §4.2 (o relatório).
Convenções: **[Decisão]** = escolha minha que vai além do relatório; **[Divergência]** = algo citado no relatório que não
bate com o repositório.

## Status por passo do §4.2

| Passo | Fase | Status | Observação |
|---|---|---|---|
| — | 0 linha de base | feito | métricas-proxy, suíte de regressão, pré-registro |

## Fase 0 — linha de base e suíte de regressão

- `scripts/regulatory_chunking/gatilhos.py`: detector de gatilhos normativos, cobertura por qualificador e
  atribuição de uma tripla a um dispositivo (reusado nas fases 1 e 7).
- `scripts/pt_eval/baseline_metrics.py` → `output/eval/baseline_v0.json`, com as seções `piloto`, `run_completo`
  (com checkpoints) e `janelas_dev_legacy`.
- `tests/regression/test_casos_relatorio.py`: casos C1–C14 e N1–N4 sobre fixtures reais
  (`tests/fixtures/regressao/`, geradas por `scripts/pt_eval/build_regression_fixtures.py`).
- `configs/eval/janelas_dev.yaml` (10 janelas) e `configs/eval/criterio_ganho_v1.yaml` (pré-registro).

**[Decisão] Definições das métricas que o relatório não detalha** (o laudo e a auditoria também não detalham):
- *Referência estrutural solta*: entidade canônica cujo rótulo, sem o sufixo de tipo, `triplas.ref_kind()` classifica
  como `rotulo_nu`, `relativa` ou `dispositivo_sem_ato`. É o mesmo critério da ferramenta de auditoria.
- *Rótulo de prazo*: rótulo de qualificador que, normalizado, casa com `\bprazo|antecedenc`.
- *Qualificador de vigência*: rótulo que casa com `vigenc|vigor\b|revogad|revoga`.
- *Entidades de agente*: entidades canônicas que têm ao menos uma forma de superfície (sem o sufixo de tipo) numa
  lista fechada de nomes do agente (`AGENTES` no script).
- *Cobertura de gatilhos*: só conta triplas deônticas (`tipo_enunciado` deôntico, ou relação com
  deve/obriga/pode/vedado/compete/responsável/direito) atribuídas a um único dispositivo. Para cada sentença desse
  dispositivo que tem um gatilho e contém o objeto da tripla, verifica se a tripla traz um qualificador daquele tipo.
- *Atribuição a dispositivo* (`gatilhos.attribute`): pontua cada chunk da janela pela presença do objeto (obrigatória),
  do sujeito, da relação e dos valores dos qualificadores, com `triplas.present` no modo "tokens". Só atribui quando um
  único chunk tem a melhor pontuação.

**[Divergência] Números do relatório × números reproduzidos**

| Métrica | Relatório | Reproduzido | Comentário |
|---|---|---|---|
| Triplas com 1 `source_dispositivos` (piloto) | 58 / 23.908 | 58 / 23.908 (0,24%) | confere |
| Offsets só de janela (piloto) | 100% | 100% | confere |
| Rótulos distintos de prazo (run completo) | 46 | 46 | confere |
| Qualificadores de vigência (run completo) | 125 | 82 | o relatório não diz o critério; com as formas citadas (`data de vigência` 55 + `vigência` 18 + `revogado por` 2) dá 75 |
| Referências estruturais soltas (run completo) | 859 (3.275 ocorr.) | 1.013 (1.707 ocorr.) | critério de origem desconhecido; o número reproduzido vem de `ref_kind` |
| Entidades de "distribuidora" / CCEE / ANEEL | 6 / 2 / 2 | 41 / 2 / 2 | o relatório contou só as 6 maiores; existem 35 grupos menores (`distribuidora [valor padrão]`, `[parte]`…) |
| Heurística de prazos da REN 1.000 | 26 preservados / 3 perdidos | não reproduzida isoladamente | substituída pela cobertura de gatilhos (prazo no piloto: 56/77) |

**[Divergência] Casos de regressão que já passam no legacy:** os controles de C1 (art. 45, "desde que") e de C3
(art. 97, II, prazo de 10 dias) já trazem o qualificador na saída legacy. Ficam como testes normais, sem xfail.

**[Decisão] Ids instáveis:** os casos C7–C14 comparam formas de superfície, não ids `rel_*`/`ent_*`, porque os ids
mudam a cada rodada.

## Métricas-proxy

| Métrica | Linha de base (piloto) | Linha de base (janelas dev, legacy) |
|---|---|---|
| Triplas com 1 dispositivo | 0,24% | 0,0% |
| Offsets só de janela | 100% | 100% |
| Cobertura de gatilhos (pares cobertos/pares) | 55,8% (134/240) | 46,8% (22/47) |
| — condição / exceção / prazo / início | 43,8 / 60,0 / 72,7 / 44,0% | 53,3 / 75,0 / 58,8 / 9,1% |

## Custos de LLM

| Fase | Chamadas | Tokens (entrada/saída) | US$ |
|---|---|---|---|
| 0 | 0 | — | 0 |

## Status dos casos de regressão

Estado após a Fase 0: 8 passam (C1-controle, C3-controle, N1, N2, N3, N4 × 3) e 21 estão em `xfail` (C1–C14).

## Pendências humanas

- Anotação do gold de 600 dispositivos e guia de anotação (§4.3).
- Leitura manual do PDF do NORKE (KGCW 2026), que não foi verificado no relatório.
