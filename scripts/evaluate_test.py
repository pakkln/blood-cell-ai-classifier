"""Evaluate the committed checkpoint on the official BloodMNIST test split.

Run from the repo root (after `python -m scripts.ingest_raw`):
    python -m scripts.evaluate_test

Writes:
    results/bloodmnist_test_results.json
    results/confusion_matrix.png
"""
import hashlib
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")  # save figures without opening a window
import matplotlib.pyplot as plt
import numpy as np
import torch
from sklearn.metrics import ConfusionMatrixDisplay, classification_report, confusion_matrix
from torchvision.transforms import ToTensor

from model import create_cnn

ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = ROOT / "model_config.json"
RAW_PATH = ROOT / "data/raw/bloodmnist.npz"
RESULTS_DIR = ROOT / "results"

SHORT_NAMES = ["basophil", "eosinophil", "erythroblast", "immature gran.",
               "lymphocyte", "monocyte", "neutrophil", "platelet"]


def load_model(config):
    checkpoint_path = ROOT / config["checkpoint"]
    model = create_cnn()
    model.load_state_dict(torch.load(checkpoint_path, map_location="cpu", weights_only=True))
    model.eval()
    sha256 = hashlib.sha256(checkpoint_path.read_bytes()).hexdigest()
    return model, sha256


def load_test_split():
    with np.load(RAW_PATH, allow_pickle=False) as data:
        images = data["test_images"]          # (N, 28, 28, 3) uint8
        labels = data["test_labels"].ravel()  # (N,)
    to_tensor = ToTensor()                    # same preprocessing as training
    x = torch.stack([to_tensor(img) for img in images])
    y = torch.from_numpy(labels.astype(np.int64))
    return x, y


def main():
    config = json.loads(CONFIG_PATH.read_text())
    assert config["preprocessing"] == "ToTensor"

    model, sha256 = load_model(config)
    x, y = load_test_split()

    criterion = torch.nn.CrossEntropyLoss()
    with torch.no_grad():
        scores = model(x)
        test_loss = criterion(scores, y).item()
        y_pred = scores.argmax(dim=1)

    y_true = y.tolist()
    y_pred = y_pred.tolist()
    accuracy = sum(t == p for t, p in zip(y_true, y_pred)) / len(y_true)
    cm = confusion_matrix(y_true, y_pred, labels=list(range(8)))

    results = {
        "checkpoint": config["checkpoint"],
        "checkpoint_sha256": sha256,
        "dataset": "BloodMNIST",
        "split": "test",
        "num_samples": len(y_true),
        "test_loss": test_loss,
        "test_accuracy": accuracy,
        "classification_report": classification_report(
            y_true, y_pred, target_names=SHORT_NAMES, output_dict=True, zero_division=0
        ),
        "confusion_matrix": cm.tolist(),
    }

    RESULTS_DIR.mkdir(exist_ok=True)
    (RESULTS_DIR / "bloodmnist_test_results.json").write_text(json.dumps(results, indent=2))

    fig, ax = plt.subplots(figsize=(8, 7))
    ConfusionMatrixDisplay(cm, display_labels=SHORT_NAMES).plot(
        ax=ax, cmap="Blues", xticks_rotation=45, colorbar=False
    )
    ax.set_title(f"BloodMNIST test set (n={len(y_true):,}), accuracy {accuracy:.2%}")
    plt.tight_layout()
    plt.savefig(RESULTS_DIR / "confusion_matrix.png", dpi=150)

    print(f"Checkpoint SHA256: {sha256}")
    print(f"Test accuracy:     {accuracy:.2%}")
    print(f"Test loss:         {test_loss:.4f}")
    print("Saved results/bloodmnist_test_results.json and results/confusion_matrix.png")


if __name__ == "__main__":
    main()
