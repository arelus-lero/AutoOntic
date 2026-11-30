# AutoOntic

AutoOntic builds an ontology and a canonical entity vocabulary from typed triplets extracted from text. It groups equivalent relations and types, organizes types into a subclass hierarchy, merges entity mentions, and infers which subject and object types each relation can connect. You can start with an empty hierarchy or supply seed classes to guide induction.

The core pipeline lives in `src/ontodisco/`. It uses local transformer embeddings to propose candidate groups and an OpenAI-compatible chat model to verify semantic decisions. Open [the interactive demo](demo_animation/index.html) for a walkthrough.

## Quick start

### 1. Set up the environment

Set the API key for your chat endpoint in the environment or a local `.env` file. The example below uses `OPENAI_API_KEY`. The first run also needs access to the embedding model files unless they are already cached locally. The default model is `facebook/contriever`. 

### 2. Create a typed triplet file

Save these two lines as `data/example_triplets.jsonl`. Create `data/` if needed.

```jsonl
{"subject":"City Library","subject_type":"public library","relation":"located in","object":"Riverton","object_type":"city","qualifiers":[{"relation":"point in time","object":"2024","object_type":"year"}],"source_document_id":"doc-1"}
{"subject":"Riverton History Museum","subject_type":"museum","relation":"located in","object":"Riverton","object_type":"city","source_document_id":"doc-2"}
```

Each line is one JSON object with five string fields: `subject`, `subject_type`, `relation`, `object`, and `object_type`. A qualifier is an optional statement attached to a triplet, with its own `relation`, `object`, and `object_type`. By default, qualifier predicates and values also contribute to the canonical vocabularies. Keep source IDs if you need to trace exported statements back to documents.

If you are starting with text, see [Extraction and evaluation](#extraction-and-evaluation) for the available adapters.

### 3. Configure and run

Save this as `configs/example.yaml`. Set `llm.model`, `llm.base_url`, and `llm.api_key_env` to match your provider. Paths are relative to the working directory.

```yaml
corpus_id: example
input_path: data/example_triplets.jsonl
output_dir: output/example

llm:
  model: gpt-4o-mini
  base_url: https://api.openai.com/v1
  api_key_env: OPENAI_API_KEY

embedding:
  contriever_model: facebook/contriever
  device: cpu
```

```bash
python -m src.ontodisco.pipeline --config configs/example.yaml
```

Use the same input and config when resuming an interrupted run:

```bash
python -m src.ontodisco.pipeline --config configs/example.yaml --resume
```

A fresh run creates a new numbered directory under `output/example/checkpoints/`. With `--resume`, the pipeline uses the highest-numbered run and skips stages that already have checkpoints. Start a fresh run after changing the input, model, or stage settings so that all outputs come from the new configuration.

## Pipeline and outputs

For the first run in the example, the files below are written to `output/example/checkpoints/run_1/`.

| Stage | Checkpoint | What it contains |
| --- | --- | --- |
| Relation canonicalization | `relation_dedup.pkl` | Canonical predicates and their surface forms. |
| Type canonicalization | `type_dedup.pkl` | Canonical types and their surface forms. Relation context can help distinguish types that have similar names. |
| Hierarchy induction | `hierarchy_induction.pkl` | Subclass edges, roots, and any new parent types introduced during induction. |
| Entity deduplication and class assignment | `entity_dedup.pkl` | Canonical entities, mention mappings, and assigned types. Type and hierarchy information constrain candidate merges. |
| Domain and range induction | `constraints.pkl` | Inferred subject and object type pairs for canonical predicates, with confidence and strength labels. |

On completion, `run_metadata.json` records the resolved configuration, counts, stage runtimes, LLM usage, and structural quality metrics. Checkpoints are Python pickle files. Load them only from trusted runs.

### View or export a run

Select a run to browse its hierarchy, relation constraints, and entity graph. The viewer discovers checkpoints under the repository's `output/` tree. The Graph page uses the original triplet file recorded in the run metadata. The Ontology Lab lets you edit a working copy of the ontology and save it as a new run.

For standalone HTML views or canonicalized JSONL, run:

```bash
python -m scripts.visualize_hierarchy --output-dir output/example --run 1
python -m scripts.visualize_constraints --output-dir output/example --run 1
python -m scripts.export_refined_triplets \
  --triplets data/example_triplets.jsonl --output-dir output/example --run 1
```

The HTML files go directly in `output/example/`. The exporter writes `refined_triplets.jsonl` inside the selected run directory. It adds canonical IDs and labels, preserves supported provenance fields such as `source_document_id`, and flags partially resolved rows. Use `--only-resolved` to keep just the fully resolved rows. For a graph JSON with entities and edges, use [`scripts.mine_benchmark.build_kg_graph`](scripts/mine_benchmark/build_kg_graph.py).

## Configuration

[configs/default.yaml](configs/default.yaml) shows the available stage settings. The checked-in presets point to local datasets and particular inference providers, so check both the input path and provider settings before using a preset.

- **Provider.** `llm.api_key_env` names the variable holding the key. Set `llm.proxy_key_env` to the name of a variable containing an HTTP(S) proxy URL if the provider requires one.
- **Embeddings.** Set `embedding.device` to `cpu`, `cuda`, or `null` for automatic selection. Reduce `embedding.embed_batch_size` if embedding batches exceed available memory.
- **Canonicalization.** Each canonicalization section controls clustering, merge rounds, and verifier concurrency. Reduce `max_parallel_workers` if the provider throttles requests.
- **Hierarchy.** The default starts from the types in the corpus. Supply `hierarchy.seed_roots` as a list of labels or nested `label` and `children` entries. To reuse a seed file, set `hierarchy.seed_roots_path`, which takes precedence over inline seeds. See [configs/seeds/](configs/seeds/) for DOLCE, Wikidata, and BIE/UMLS examples. Set `hierarchy.max_depth` to cap depth or `hierarchy.skip: true` for a flat-hierarchy ablation.
- **Language.** Set `language: ru` to load prompts from `src/ontodisco/utils/prompts/ru/`. Missing translations fall back to `prompts/en/`, the default language folder. 
- **Constraints.** The `hard_threshold`, `soft_threshold`, and `hint_threshold` settings control how inferred domain and range pairs are classified.

## Extraction and evaluation

The core pipeline reads typed JSONL. Use a corpus adapter to produce it from text or supply triplets from your own extractor. Corpus data and generated runs under `data/` and `output/` are ignored by Git.

For example, save a document collection as `data/documents.json` using the format below. Use the same provider configuration as in the quick start.

```json
[
  {"id": "doc-1", "topic": "City Library", "content": "The City Library is a public library in Riverton."}
]
```

```bash
python -m scripts.mine_benchmark.extract_triplets \
  --essays data/documents.json --output data/document_triplets.jsonl \
  --config configs/example.yaml
```

Set `input_path: data/document_triplets.jsonl` in your pipeline config before running induction on the extracted statements.

| Workflow | Entry point |
| --- | --- |
| Extract from your own documents | [MINE extractor](scripts/mine_benchmark/extract_triplets.py). Pass `--essays` pointing to a JSON array of records with unique `id`, `topic`, and `content` fields, plus `--output` and `--config`. It resumes by source ID, so use a fresh output path when changing the source text or extraction model. |
| MINE | [MINE runner](scripts/mine_benchmark/run_all.sh). Downloads essays and queries, extracts triplets, induces the ontology, builds a graph, and evaluates graph retrieval with an LLM judge. Use `--limit N` for a pilot. The wrapper expects a separate Conda environment named `mine_eval` with Python 3.10 or newer and `kg-gen`, `openai`, `httpx`, and `python-dotenv`. |
| Text2KGBench | [Text2KGBench runner](scripts/text2kgbench_eval/run_all.sh). Selects a source and ontology, runs extraction and induction, then matches predictions against benchmark triples with an LLM judge. |
| BIE-Bench | [BIE extractor](scripts/bie_benchmark/extract_triplets.py). Takes the prepared BIE input JSON. Use [the UMLS-seeded preset](configs/bie_gptoss_umls_seeded.yaml) to induce a hierarchy from the resulting triplets. |

Use `python -m scripts.<module> --help` for the Python entry points. The shell wrappers list their arguments in their opening comments.

## Repository layout

| Path | Contents |
| --- | --- |
| [`src/ontodisco/`](src/ontodisco/) | Pipeline orchestration, canonicalization, hierarchy induction, constraints, metrics, and LLM prompts. |
| [`configs/`](configs/) | Pipeline presets and reusable seed hierarchies. |
| [`scripts/`](scripts/) | Extraction, evaluation, export, and visualization tools. |
| [`tests/unit/`](tests/unit/) | Unit tests for the pipeline and viewer logic. |
| [`demo_animation/`](demo_animation/) | Browser-based method walkthrough. |
