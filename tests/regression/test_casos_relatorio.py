"""Regression cases of docs/AVALIACAO_EXTRACAO_TRIPLAS_REGULATORIAS.md (§1.2, §1.3).

No LLM: every case reads recorded outputs in tests/fixtures/regressao/ (see ORIGEM.json and
scripts/pt_eval/build_regression_fixtures.py). The *current* output of each stage is the newest
recorded fixture (``_atual``): the normative extraction once phase 4 records it, else the legacy
pilot output; the canonical groups of phase 5/6 once recorded, else the December run.

Cases still failing are ``xfail(strict=True)`` with the phase that must fix them; the phase that
fixes a case removes its marker. C1-C4 are checked on the few-shot devices and, apart, on control
devices of the same pattern that are not in the prompt (``*_controle``).
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from scripts.regulatory_chunking.gatilhos import attribute, qualifier_kinds
from scripts.regulatory_chunking.triplas import fold

FIX = Path(__file__).resolve().parents[1] / "fixtures" / "regressao"
REN = "REN_1000_2021-12-07::"


def _jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.open(encoding="utf-8") if line.strip()]


def _newest(*names: str) -> Path:
    return next(FIX / n for n in names if (FIX / n).exists())


CHUNKS = {c["chunk_id"]: c for c in _jsonl(FIX / "chunks_casos.jsonl")}
LEGACY = _jsonl(FIX / "extracao_legacy.jsonl")
EXTRACAO = _jsonl(_newest("extracao_normativo.jsonl", "extracao_dev_marcado.jsonl", "extracao_legacy.jsonl"))
GRUPOS_REL = json.loads(_newest("grupos_relacoes_v2.json", "grupos_relacoes.json").read_text(encoding="utf-8"))
GRUPOS_ENT = json.loads(_newest("grupos_entidades_v2.json", "grupos_entidades.json").read_text(encoding="utf-8"))


def xfail(fase: int, motivo: str):
    return pytest.mark.xfail(strict=True, reason=f"corrigido na fase {fase}: {motivo}")


def dispositivo_de(t: dict) -> str | None:
    if t.get("dispositivo"):
        return t["dispositivo"]
    return attribute(t, [CHUNKS[c] for c in t.get("source_regulatory_chunk_ids") or [] if c in CHUNKS])


def no(chunk_id: str, rows: list[dict] | None = None) -> list[dict]:
    return [t for t in (EXTRACAO if rows is None else rows) if dispositivo_de(t) == chunk_id]


def tem(texto: str, *termos: str) -> bool:
    f = fold(texto)
    return all(fold(x) in f for x in termos)


def qual(t: dict, rotulo: str, valor: str = "") -> bool:
    return any(re.search(rotulo, fold(q["relation"])) and fold(valor) in fold(q["object"])
               for q in t.get("qualifiers") or [])


def linha(n: int) -> dict:
    return next(t for t in LEGACY if t["_fixture_linha"] == n)


# ───────────────────────── C1-C4: qualifiers on the main triple ─────────────────────────

@xfail(4, "condição 'desde que' do art. 104 não vira qualificador (linha 18490)")
def test_c1_condicao_art104():
    assert any(tem(t["object"], "conexão gratuita") and "condição" in qualifier_kinds(t)
               for t in no(REN + "art-104-caput-a-2o::1"))


@xfail(4, "passava no legacy; perdeu a condição na rodada marcada da fase 1 (1 rodada: variância ou efeito dos marcadores)")
def test_c1_controle_art45():
    assert any(tem(t["subject"] + " " + t["object"], "compartilhamento") and "condição" in qualifier_kinds(t)
               for t in no(REN + "art-45-caput-a-3o::1"))


@xfail(4, "exceção 'exceto se tratar de' do art. 25 não vira qualificador (linha 17814)")
def test_c2_excecao_art25():
    assert any(tem(t["object"], "via pública") and "exceção" in qualifier_kinds(t)
               for t in no(REN + "art-25-caput-a-inciso-vii::1"))


@xfail(4, "controle de C2 fora do few-shot (art. 63, 'exceto se')")
def test_c2_controle_art63():
    assert any("exceção" in qualifier_kinds(t) for t in no(REN + "art-63::1"))


@xfail(4, "prazo de 30 dias do art. 565 fica em tripla à parte (linhas 21342 e 19437)")
def test_c3_prazo_art565():
    assert any(tem(t["object"], "retorno", "convencional") and qual(t, "prazo", "30")
               for t in no(REN + "art-565::1"))


def test_c3_controle_art97():
    assert any(tem(t["object"], "projeto") and qual(t, "prazo", "10") for t in no(REN + "art-97::1"))


def _alteracao(rows: list[dict], anexo: str) -> bool:
    return any(re.search(r"alter|reda", fold(t["relation"]) + " " + fold(t.get("tipo_enunciado", "")))
               and tem(t["object"] + " " + json.dumps(t.get("qualifiers") or [], ensure_ascii=False), "956", anexo)
               and qual(t, r"nova redacao")
               for t in rows)


@xfail(4, "alteração da REN 956 sem nova redação nem dispositivo alterado (linha 22956)")
def test_c4_alteracao_ren1137_art2():
    assert _alteracao(no("REN_1137_2025-10-21::art-2o::1"), "anexo i")


@xfail(4, "controle de C4 fora do few-shot (art. 3º, Anexo IV)")
def test_c4_controle_ren1137_art3():
    assert _alteracao(no("REN_1137_2025-10-21::art-3o-parte-1-4::1"), "anexo iv")


# ───────────────────────── C5: cross-references ─────────────────────────

@xfail(2, "remissões nuas não são resolvidas (linhas 17951, 18456 e 52)")
@pytest.mark.parametrize("n, esperado", [
    (17951, "REN 1.000/2021, art. 43"),
    (18456, "REN 1.000/2021, art. 89, § 2º"),
    (52, "PRODIST Módulo 5, item 6"),
])
def test_c5_remissao_resolvida(n, esperado):
    from src.ontodisco.remissoes import resolver_objeto

    t = linha(n)
    chunks = [CHUNKS[c] for c in t["source_regulatory_chunk_ids"] if c in CHUNKS]
    assert resolver_objeto(t["object"], chunks) == esperado


# ───────────────────────── C6: per-device provenance ─────────────────────────

def test_c6_um_dispositivo():
    from src.ontodisco.provenance import atribuir_dispositivos

    t = linha(18490)
    (out,) = atribuir_dispositivos([dict(t)], CHUNKS)
    assert out["dispositivo"] == REN + "art-104-caput-a-2o::1"
    assert out["dispositivo_origem"] in ("llm", "heuristica")


# ───────────────────────── C7-C11: relation canonicalization ─────────────────────────

def mesmo_grupo(a: str, b: str) -> bool:
    return GRUPOS_REL.get(a) is not None and GRUPOS_REL.get(a) == GRUPOS_REL.get(b)


@xfail(5, "rel_03459 funde o campo BDGD 'obrigatório' com o dever legal 'obrigação'")
def test_c7_obrigatorio_obrigacao():
    assert not mesmo_grupo("obrigatório", "obrigação")


@xfail(5, "rel_02272 funde o campo 'observação' com 'deve observar'")
def test_c8_observacao_deve_observar():
    assert not mesmo_grupo("observação", "deve observar")


@xfail(5, "rel_00001 e rel_00976 (piloto) fundem polaridades e extremos opostos")
@pytest.mark.parametrize("a, b", [
    ("pode suspender fornecimento com aviso prévio", "pode suspender fornecimento sem aviso prévio"),
    ("faturamento quando não atingido o limite mínimo", "faturamento quando ultrapassado o limite máximo"),
])
def test_c9_polaridade(a, b):
    assert not mesmo_grupo(a, b)


@xfail(5, "rel_03202 junta 'responsável por' (agente→objeto) e 'responsável' (objeto→agente)")
def test_c10_direcao_responsavel():
    assert not mesmo_grupo("responsável por", "responsável")


@xfail(5, "'deve atender' e 'deve atender a' separados; 'tensão de operação' absorvido")
def test_c11_deve_atender():
    assert mesmo_grupo("deve atender", "deve atender a")
    assert not mesmo_grupo("deve atender a", "tensão de operação")


# ───────────────────────── C12-C14: entities and versions ─────────────────────────

def grupo_ent(forma: str) -> str | None:
    return GRUPOS_ENT.get(forma)


@xfail(6, "ent_29892 funde o operador ONS com o encargo ONS e o erro 'NOS'")
def test_c12_ons_encargo():
    assert grupo_ent("ONS [entidade]") is not None
    assert grupo_ent("ONS [entidade]") != grupo_ent("ONS [encargo setorial]")
    assert grupo_ent("ONS [entidade]") != grupo_ent("NOS [encargo setorial]")


@xfail(6, "distribuidora, CCEE e ANEEL espalhadas em várias entidades canônicas")
@pytest.mark.parametrize("formas", [
    ["Distribuidora [organização]", "Distribuidora [agente regulado]", "Concessionária de distribuição [organização]",
     "Agente de distribuição [agente]", "concessionária de distribuição [concessionária]", "Distribuidora [empresa]"],
    ["CCEE [organização]", "Câmara de Comercialização de Energia Elétrica [organização]"],
    ["ANEEL [organização]", "ANEEL [sigla]", "Agência Nacional de Energia Elétrica [organização]"],
])
def test_c13_agentes_convergem(formas):
    grupos = {grupo_ent(f) for f in formas}
    assert None not in grupos and len(grupos) == 1


@xfail(3, "ent_37476 funde a 'seção 3.1 do módulo 3' de todas as revisões do M03")
def test_c14_revisoes_m03_distintas():
    from scripts.export_kg_formats import obra_expressao

    o1, e1 = obra_expressao("PRODIST_M03_r10_2018-12-28")
    o2, e2 = obra_expressao("PRODIST_M03_r11_2021-01-01")
    assert o1 == o2 and e1 != e2


# ───────────────────────── N1-N4: what works today must keep working ─────────────────────────

def test_n1_orcamento_estimado_art56():
    assert any(tem(t["object"], "orçamento estimado") and qual(t, "prazo", "30") and qual(t, "condi")
               for t in no(REN + "art-56::1"))


def test_n2_relatorio_comissionamento_art97():
    assert any(tem(t["object"], "relatório de comissionamento") and qual(t, "prazo", "10")
               for t in no(REN + "art-97::1"))


def test_n3_ressarcimento_art102():
    assert any(tem(t["object"], "proprietário") and qual(t, "prazo", "180") and "exceção" in qualifier_kinds(t)
               for t in no(REN + "art-102::1"))


@pytest.mark.parametrize("revogada", ["414", "470", "901"])
def test_n4_revogacoes_ren1000(revogada):
    assert any(re.search(r"revog", fold(t["relation"]) + " " + fold(t.get("tipo_enunciado", "")))
               and tem(t["subject"], "1.000") and tem(t["object"], revogada)
               for t in EXTRACAO if (t.get("dispositivo") or "").startswith(REN)
               or t["source_chunk_id"] in (REN + "0", "REN_1000_2021-12-07@0::0"))
