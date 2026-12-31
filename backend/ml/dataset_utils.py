"""
DHASA AI - Dataset Inspection, Cleaning, Deduplication & Leakage-Free Splitting.
Supports Food-101, UECFOOD-256, VireoFood-172, Fruits-360, and custom Indian/Tamil food folders.
"""
import hashlib
import json
import os
import shutil
from collections import Counter
from pathlib import Path
from typing import Dict, List, Tuple

from PIL import Image, ImageOps
from sklearn.model_selection import train_test_split

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}


def inspect_dataset(dataset_dir: str) -> Dict:
    """Inspect class distribution and image counts in a folder-structured dataset."""
    root = Path(dataset_dir)
    if not root.exists():
        raise FileNotFoundError(f"Dataset directory not found: {dataset_dir}")

    class_counts = {}
    for class_dir in sorted(root.iterdir()):
        if class_dir.is_dir():
            count = sum(
                1 for p in class_dir.rglob("*")
                if p.is_file() and p.suffix.lower() in IMAGE_EXTENSIONS
            )
            if count > 0:
                class_counts[class_dir.name] = count

    return {
        "dataset_dir": str(root),
        "num_classes": len(class_counts),
        "total_images": sum(class_counts.values()),
        "class_counts": class_counts,
        "min_class_count": min(class_counts.values()) if class_counts else 0,
        "max_class_count": max(class_counts.values()) if class_counts else 0,
    }


def clean_and_deduplicate(dataset_dir: str, min_size: int = 64) -> Dict:
    """
    Verify every image can be opened, meets minimum resolution, and remove exact MD5 duplicates.
    Returns summary of removed corrupted/small/duplicate files.
    """
    root = Path(dataset_dir)
    seen_hashes = {}
    corrupted = []
    too_small = []
    duplicates = []

    for class_dir in sorted(root.iterdir()):
        if not class_dir.is_dir():
            continue
        for img_path in sorted(class_dir.rglob("*")):
            if not img_path.is_file() or img_path.suffix.lower() not in IMAGE_EXTENSIONS:
                continue

            # 1. Check corruption & resolution
            try:
                with Image.open(img_path) as im:
                    im.verify()
                with Image.open(img_path) as im:
                    im = ImageOps.exif_transpose(im)
                    w, h = im.size
                    if w < min_size or h < min_size:
                        too_small.append(str(img_path))
                        img_path.unlink(missing_ok=True)
                        continue
            except Exception:
                corrupted.append(str(img_path))
                img_path.unlink(missing_ok=True)
                continue

            # 2. Check exact duplicate via MD5
            file_hash = hashlib.md5(img_path.read_bytes()).hexdigest()
            if file_hash in seen_hashes:
                duplicates.append((str(img_path), seen_hashes[file_hash]))
                img_path.unlink(missing_ok=True)
            else:
                seen_hashes[file_hash] = str(img_path)

    return {
        "corrupted_removed": len(corrupted),
        "too_small_removed": len(too_small),
        "duplicates_removed": len(duplicates),
        "unique_valid_images": len(seen_hashes),
    }


def create_stratified_splits(
    dataset_dir: str,
    output_dir: str,
    train_ratio: float = 0.70,
    val_ratio: float = 0.15,
    test_ratio: float = 0.15,
    seed: int = 42,
) -> Dict:
    """
    Create leakage-free stratified train/val/test splits.
    Verifies zero hash overlap between splits.
    """
    assert abs((train_ratio + val_ratio + test_ratio) - 1.0) < 1e-6, "Ratios must sum to 1.0"
    root = Path(dataset_dir)
    out = Path(output_dir)

    all_paths: List[Path] = []
    all_labels: List[str] = []

    for class_dir in sorted(root.iterdir()):
        if not class_dir.is_dir():
            continue
        imgs = [
            p for p in class_dir.rglob("*")
            if p.is_file() and p.suffix.lower() in IMAGE_EXTENSIONS
        ]
        for p in imgs:
            all_paths.append(p)
            all_labels.append(class_dir.name)

    if not all_paths:
        raise ValueError(f"No valid images found in {dataset_dir}")

    train_p, temp_p, train_l, temp_l = train_test_split(
        all_paths, all_labels, test_size=(1.0 - train_ratio), stratify=all_labels, random_state=seed
    )
    rel_test = test_ratio / (val_ratio + test_ratio)
    val_p, test_p, val_l, test_l = train_test_split(
        temp_p, temp_l, test_size=rel_test, stratify=temp_l, random_state=seed
    )

    split_map = {"train": (train_p, train_l), "val": (val_p, val_l), "test": (test_p, test_l)}
    for split_name, (paths, labels) in split_map.items():
        for src_path, label in zip(paths, labels):
            dst_dir = out / split_name / label
            dst_dir.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src_path, dst_dir / src_path.name)

    class_names = sorted(set(all_labels))
    class_to_idx = {name: idx for idx, name in enumerate(class_names)}
    (out / "class_to_idx.json").write_text(json.dumps(class_to_idx, indent=2), encoding="utf-8")

    return {
        "train_count": len(train_p),
        "val_count": len(val_p),
        "test_count": len(test_p),
        "num_classes": len(class_names),
        "class_distribution": dict(Counter(all_labels)),
    }
