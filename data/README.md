# data/ (ignorado pelo git)

Dados brutos e intermediários. Só este README é versionado.

- `raw/` — documentos-fonte (PDFs ANEEL, antes em `nos-fontes/`). Para migrar:
  `mkdir -p data/raw && mv nos-fontes/*.pdf data/raw/`
- demais subpastas (`pilot/`, `mine/`, `bie/`, …) — corpora, chunks e triplas geradas.

Para usar outro disco, defina `AUTOONTIC_DATA_DIR` / `AUTOONTIC_RAW_DIR`
(ver `src/ontodisco/paths.py`).
