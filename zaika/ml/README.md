# ML (Person B)

Trains and serves the NLU model: text + language + state -> intent + slots + confidence.

## Structure
- `data/raw/` collected utterances (git-ignored)
- `data/synthetic/` template and LLM-generated data
- `data/processed/` cleaned, labeled data
- `data/splits/` train / val / gold test (gold test is never trained on)
- `notebooks/` exploration and experiments
- `training/` training pipeline, `configs/` one file per run
- `evaluation/` metrics, `reports/` error analysis and results tables
- `serving/` FastAPI app with `/predict` and `/health`
- `models/` checkpoints (git-ignored, link in this README)
- `tests/` model and API tests

## Contract
Must match `docs/intent-schema.md` and `docs/api-contract.md` exactly.

## Results
Add the baseline vs trained model table here.
