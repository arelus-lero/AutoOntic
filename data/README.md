# data/ (ignorado pelo git)

Insumos e corpora derivados. Só este README é versionado. Caminhos canônicos em
`src/ontodisco/paths.py` (`RAW_DIR`, `interim()`, `processed()`, `ANNOTATION_DIR`).

- `raw/` — documentos-fonte (PDFs ANEEL).
- `interim/<corpus>/` — `docs.json`/`docs_struct.json`, `chunks.jsonl`, `triplets.raw.jsonl`
  (+ `.state.sqlite3`, estado de retomada da extração).
- `processed/<corpus>/` — `triplets.jsonl` filtrado (entrada do pipeline), com
  `.groundedness-cache.jsonl`, `.rejected.jsonl` e `.remissoes.jsonl` ao lado.
- `annotation/` — amostras para anotação (gold de passagens e de fusões).
- `mine/`, `bie/`, … — datasets de benchmark baixados pelos scripts de `scripts/benchmarks/`.

`<corpus>` = `pt_aneel`, `pt_aneel_rag`, `pilot`, `pilot_d14`, `probe_3500`, …
Logs vão para `logs/<corpus>/`; relatórios de auditoria, para `output/audit/<corpus>/`.

Para migrar o layout antigo (arquivos planos em `data/`, `nos-fontes/`, `audit/`):
`python scripts/tools/migrar_layout_dados.py . --dry` e, conferido, sem `--dry`.
O manifesto das movimentações fica em `logs/reorg_moves.tsv`.

Para usar outro disco, defina `AUTOONTIC_DATA_DIR` / `AUTOONTIC_RAW_DIR`.
