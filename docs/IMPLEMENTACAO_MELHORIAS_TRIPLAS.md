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
| 1 proveniência por dispositivo | 1 | feito | 100% das triplas das janelas dev com 1 dispositivo, todas atribuídas pelo LLM |
| 2 remissões | 2 | feito | C5 passa; referências nuas nas janelas dev: 73 → 23; 2.061 triplas `remete a` no piloto |
| 3 vigência e versões | 3 | feito | Obra/Expressão no export (flag); 100% das ocorrências do piloto ligadas; C14 passa no teste, mas a fusão de entidades entre revisões continua (ver texto) |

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

## Fase 1 — proveniência por dispositivo (§4.2, passo 1; R6)

- `to_corpus --marcadores-dispositivo` (padrão: `provenance.per_dispositivo`, desligado): cada chunk recebe uma linha
  `[[Dn]]` no `content`; `meta.dispositivo_marcadores` (Dn → chunk_id) e `meta.dispositivo_spans`. O tamanho dos
  marcadores entra no limite de 6.000 / 3.000 caracteres.
- Prompt `prompts/pt/dispositivo_rules.txt` (também `en/`, e `ru/` com o texto em inglês), anexado só quando o corpo
  tem marcadores. A saída ganha `"dispositivo": "Dn"`, validado em `parse_response` (string) e resolvido em
  `corpus_extraction.work` contra os marcadores da janela.
- `src/ontodisco/provenance.py`: `atribuir_dispositivos` grava `dispositivo` (chunk_id), `dispositivo_origem`
  (`llm` | `heuristica` | `nao_atribuido`), `dispositivo_char_start/end` (span do chunk no documento),
  `evidencia_char_start/end` (objeto dentro do chunk, relativo ao chunk) e `schema_version: 2`. O fallback usa
  `gatilhos.attribute`, que se apoia em `triplas.present`.
- `scripts/pt_eval/build_dev_corpus.py`: monta o corpus das 10 janelas dev.

**[Decisão] Rótulos curtos `[[Dn]]` em vez de `[[chunk_id]]`.** Um chunk_id como
`REN_1000_2021-12-07::art-104-caput-a-2o::1` custa ~15 tokens de saída por tripla; `D3` custa ~3. Com 46 triplas por
janela, a diferença seria ~550 tokens de saída por janela (~10% do custo de extração). O mapeamento Dn → chunk_id fica
na `meta` da janela, e a tripla final traz o chunk_id completo.

**[Decisão] O campo `dispositivo` é preenchido na extração**, não num passo posterior. Assim o chunk_id já sai no
JSONL bruto, que o filtro de groundedness e o pipeline leem sem mudança.

**[Decisão] `src` importa `scripts.regulatory_chunking.gatilhos` só dentro da função de fallback**, para reusar a
heurística de `triplas.py` sem duplicá-la. Até então nenhum módulo de `src` importava `scripts`.

**Verificação (rodada real, 10 janelas dev, modo legacy + marcadores, Sonnet 5.5 via `claude_cli`):**
- 449 triplas. 449 (100%) com exatamente 1 dispositivo, todas com `dispositivo_origem: llm`; heurística 0%.
- Nenhum marcador vazou para sujeito ou objeto.
- Custo: 63.258 tokens de entrada, 47.168 de saída, US$ 0,61 (US$ 0,061 por janela). Saída por janela: p50 5.032,
  máx. 5.778 tokens.
- Observação: a rodada legacy de dezembro tinha 678 triplas nessas janelas. Com uma rodada de cada lado não dá para
  separar o efeito dos marcadores da variância do modelo.
- **Regressão encontrada:** o controle de C1 (art. 45, "desde que") passava no legacy e perdeu a condição nesta
  rodada. Ficou em `xfail` apontando a Fase 4. N1–N4 continuam passando.

## Fase 2 — remissões (§4.2, passo 2)

- `to_corpus --remissoes` (padrão: `provenance.remissoes`, desligado): `meta.remissoes` e `meta.hierarquia` por chunk,
  e uma linha "Remissões de <dispositivo>: …" no `context`, contada no orçamento. Reusa `chunker.remissoes()` sem
  alterá-lo (§1.3).
- Prompt `prompts/pt/remissoes_rules.txt` (e `en/`, `ru/`), anexado só quando o Context traz remissões.
- `src/ontodisco/remissoes.py`, sem LLM:
  - `resolver_objeto` transforma uma referência nua na forma resolvida, escolhendo entre as remissões do dispositivo
    e depois as da janela. Se houver ambiguidade, devolve None.
  - `aplicar_remissoes` grava `*_remissao` / `*_eli`, e roda em `corpus_extraction` quando a janela traz remissões.
  - `triplas_remissao` gera as triplas derivadas `<dispositivo> remete a <alvo>`, com ids ELI-like.
- Gramática dos ids: `docs/GRAMATICA_ID_ELI.md`.

**[Decisão] O sujeito e o objeto extraídos nunca são reescritos.** A forma resolvida vai para campos novos, porque o
prompt proíbe renomear ou remover os campos existentes.

**[Decisão] Valor que é referência × valor que menciona uma.** "o disposto no § 2º do art. 89" é a própria
referência e recebe `object_remissao`. "suspender os prazos do art. 89" é um fato que só menciona o artigo e recebe
`object_remissao_mencionada`. Valores com mais de 80 caracteres não são tratados como referência.

**[Decisão] PRODIST/PRORET:** o alvo carrega a revisão só quando a remissão cita o próprio módulo (ver a gramática).

**Verificação:**
- Sem LLM, sobre as triplas que já existiam:
  - no piloto, 1.022 valores são referências nuas; 522 (51,1%) foram resolvidos (336 puros, 186 menções);
  - numa amostra de 20 resoluções (seed 7), conferida à mão contra as remissões do chunk, os 20 alvos estão corretos e
    5 dos 20 eram menções;
  - o piloto gera 2.061 triplas `remete a` (1.061 chunks, 928 alvos distintos).
- Rodada real nas janelas dev com marcadores e remissões no Context (12 janelas, US$ 0,69):
  - referências nuas: 73 na fase 1 → 23 nesta rodada;
  - o LLM escreveu 24 referências já na forma resolvida. 19 constam das remissões do chunker. As outras 5 também estão
    corretas: 4 nomeiam o próprio dispositivo e 1 é o "§ 6º" citado pelo § 7º do art. 96.
  - Com as remissões no Context, as 10 janelas viram 12, porque o Context entra no orçamento de 6.000 caracteres.

**[Divergência] O chunker não registra a remissão a um parágrafo irmão.** No § 7º do art. 96, "A obrigação de que trata
o § 6º" não está em `remissoes`. O LLM resolveu esse caso corretamente pelo Context hierárquico. Não alterei o chunker,
porque o §1.3 manda mantê-lo; fica como pendência.

## Fase 3 — vigência e versões (§4.2, passo 3)

- `scripts/export_kg_formats.py`:
  - `obra_expressao(doc_id)` → (Obra, Expressão). A Obra é o ato ou módulo; a Expressão é uma versão datada:
    `PRODIST_M03_r10_2018-12-28` → (`prodist/mod_3`, `prodist/mod_3/rev_10@2018-12-28`). Retificações
    (`-retN`) são Expressões próprias.
  - `--obra-expressao` (desligado por padrão): cada Occurrence ganha a aresta `expression` para sua Expressão, e cada
    Expressão a aresta `realizes` para a Obra. A Expressão traz `documento`, `dataVersao`, `statusVigencia` e
    `ultimaExpressao`.
- Com a flag desligada, o TTL e o Cypher são idênticos byte a byte aos da versão anterior. Conferi importando o
  exportador do commit anterior e renderizando a mesma fixture; as declarações de prefixo, classe e anotação só
  aparecem quando há nós de versão.

**[Decisão] A versão fica na Occurrence, não no fato deduplicado.** O fato `(s, r, o)` continua único. Cada ocorrência
diz de qual Expressão veio, e quem consulta filtra por versão ou por `ultimaExpressao`. Fatiar o fato por versão
multiplicaria os fatos por 6 a 11 revisões e é uma mudança de semântica do grafo que pede autorização.

**[Decisão] `ultimaExpressao` é derivado e não sobrescreve `statusVigencia`.** É a Expressão mais recente de cada Obra
presente no grafo, pela data do doc_id.

**[Divergência] `status_vigencia` é "vigente" em todos os 153 documentos do corpus de chunks,** inclusive nas
revisões substituídas do M03 (rev. 0 a 7). O relatório trata a vigência como dado de entrada confiável, e ela não é.
A causa provável é o acervo `rag/docs` marcar como vigente tudo o que contém. Fica como pendência humana: confirmar a
fonte da vigência.

**[Divergência] C14 passa, mas só em parte.** O teste pré-registrado verifica que duas revisões do M03 têm a mesma
Obra e Expressões distintas, e isso foi feito. O problema de fundo do relatório (ent_37476 junta a "seção 3.1 do módulo
3" de todas as revisões) não muda nesta fase: a deduplicação de entidades continua fundindo os nomes. O que muda é que
cada ocorrência agora diz de que revisão veio. Separar as entidades por revisão fica para a Fase 5 (veto
determinístico), se o critério de ganho pedir.

**Verificação:**
- Export do run 1 do piloto com `--obra-expressao`:
  - 486.033 triplas RDF lidas pelo rdflib, 10 Obras, 10 Expressões;
  - 23.907 de 23.907 ocorrências ligadas a uma Expressão;
  - 5.000 linhas Cypher validadas pela gramática antlr4-cypher (todas as 23.937 linhas de versão estão no universo
    amostrado, e 3.000 delas na amostra);
  - o export completo (260 MB) não foi versionado.
- O piloto só tem a última revisão de cada ato. No corpus completo (`data/pt_aneel_rag_chunks.jsonl`), a gramática
  reconhece 153 de 153 doc_ids: 55 Obras, 27 com mais de uma Expressão, 125 Expressões nessas 27.
- Esta fase não chamou o LLM.

## Métricas-proxy

| Métrica | Linha de base (piloto) | Janelas dev, legacy | Janelas dev, fase 1 | Janelas dev, fase 2 |
|---|---|---|---|---|
| Triplas | 23.908 | 678 | 449 | 478 |
| Triplas com 1 dispositivo | 0,24% | 0,0% | 100% (llm 100%, heurística 0%) | 100% (llm 100%) |
| Offsets só de janela | 100% | 100% | 0% | 0% |
| Cobertura de gatilhos (pares cobertos/pares) | 55,8% (134/240) | 46,8% (22/47) | 39,1% (18/46) | 56,4% (22/39) |
| — condição / exceção / prazo / início | 43,8 / 60,0 / 72,7 / 44,0% | 53,3 / 75,0 / 58,8 / 9,1% | 33,3 / 33,3 / 63,2 / 0% | 36,4 / 75,0 / 64,7 / 57,1% |
| Referências nuas em sujeito/objeto | 1.022 | — | 73 | 23 |

As janelas dev têm uma rodada por configuração. As variações de cobertura de gatilhos entre fases (39 → 56%) estão dentro
do que uma única rodada não permite separar de variância do modelo, com 39 a 47 pares. A comparação que vale é a do
piloto, com o critério pré-registrado.

## Custos de LLM

| Fase | Chamadas | Tokens (entrada/saída) | US$ |
|---|---|---|---|
| 0 | 0 | — | 0 |
| 1 | 10 janelas (+ reparos) | 63.258 / 47.168 | 0,61 |
| 2 | 12 janelas (+ reparos) | 74.830 / 54.038 | 0,69 |
| 3 | 0 | — | 0 |

## Status dos casos de regressão

Estado após a Fase 0: 8 passam (C1-controle, C3-controle, N1, N2, N3, N4 × 3) e 21 estão em `xfail` (C1–C14).

## Pendências humanas

- Anotação do gold de 600 dispositivos e guia de anotação (§4.3).
- Leitura manual do PDF do NORKE (KGCW 2026), que não foi verificado no relatório.
- Fonte da vigência: `status_vigencia` é "vigente" em todos os 153 documentos, inclusive revisões substituídas (Fase 3).
- Remissão a parágrafo irmão ("o § 6º", dentro do art. 96) não é capturada por `chunker.remissoes()` (Fase 2).
