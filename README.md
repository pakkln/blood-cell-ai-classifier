# Blood Cell AI Classifier

A PyTorch CNN that classifies microscope images of blood cells into 8 types, plus a tested data pipeline around it: raw-data ingestion with checksum, validation, Parquet metadata staging, DuckDB quality checks, pytest, and GitHub Actions CI.

**Test accuracy: 87.96%** on the official BloodMNIST test set (3,421 images). Reproduce with `python -m scripts.evaluate_test`.

## Dataset
[BloodMNIST](https://medmnist.com/) (MedMNIST v3): 17,092 RGB images at 28×28 px, 8 classes.

| Split | Images |
|---|---|
| Train | 11,959 |
| Validation | 1,712 |
| Test | 3,421 |

Classes: basophil, eosinophil, erythroblast, immature granulocytes, lymphocyte, monocyte, neutrophil, platelet. The classes are imbalanced (849–2,330 training images per class).

## Model
1. **Linear baseline:** flatten 3×28×28 → 8 logits, to get a reference result.
2. **CNN:** 2 conv blocks (Conv 3×3 → ReLU → MaxPool), 16 → 32 channels, then Linear(1568 → 8).
3. **Training:** Adam (lr 0.001), CrossEntropyLoss, batch size 32, 10 epochs. The checkpoint with the lowest validation loss is kept.
4. **Evaluation:** test set used once, after model selection.

## Results
![Confusion matrix](results/confusion_matrix.png)

Full metrics (per-class precision/recall/F1, confusion matrix, checkpoint SHA-256): [`results/bloodmnist_test_results.json`](results/bloodmnist_test_results.json)

## Error analysis
Most errors involve **immature granulocytes**, and they mostly go one way: monocytes and basophils are predicted as immature granulocytes.
- The class merges three maturation stages (myelocytes, metamyelocytes, promyelocytes), so it covers a wide range of appearances.
- It shares visual traits with monocytes (large cells, irregular nuclei) and basophils (granular cytoplasm).
- At 28×28 px, the granule and nucleus details that separate these cells are mostly lost.

## Data pipeline & testing
| Step | Script | What it does |
|---|---|---|
| Ingest | `scripts/ingest_raw.py` | Downloads the raw `.npz` and verifies its MD5 checksum |
| Validate | `scripts/validate_raw.py` | Checks required arrays, shapes and labels |
| Stage | `scripts/stage_metadata.py` | Builds per-image metadata as Parquet |
| Quality checks | `scripts/check_metadata_quality.py` | DuckDB SQL checks (duplicates, invalid values) |
| Evaluate | `scripts/evaluate_test.py` | Test-set metrics + confusion matrix from the committed checkpoint |

`tests/` holds pytest regression tests (empty splits, duplicate or invalid metadata, staging cleanup). GitHub Actions runs ingest → stage → pytest on every push.

## Limitations & next steps
- Small CNN at low resolution. Published MedMNIST baselines (ResNet) reach mid-90s accuracy.
- Next: higher resolution (64/128 px), a pretrained ResNet, data augmentation, class-weighted loss.
- Educational project. **Not for clinical use.**

## Run it
```bash
pip install -r requirements.txt
python -m scripts.ingest_raw        # download + verify data
python -m scripts.evaluate_test     # reproduce test metrics
python verify_inference.py          # predict one test image
python -m pytest -v                 # run tests
```
