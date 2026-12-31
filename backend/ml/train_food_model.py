"""
DHASA AI - Transfer Learning & Fine-Tuning Pipeline for Food Recognition.
Supports Food-101, UECFOOD-256, VireoFood-172, Fruits-360, and custom Indian/Tamil food datasets.

Usage:
    python -m ml.train_food_model --data_dir ./data/splits --epochs 15 --batch_size 32 --arch efficientnet_b0
"""
import argparse
import json
import time
from pathlib import Path
from typing import Dict, Tuple

import numpy as np


def train_and_evaluate(
    data_dir: str,
    output_dir: str = "./ml/weights",
    arch: str = "efficientnet_b0",
    epochs: int = 15,
    batch_size: int = 32,
    lr: float = 3e-4,
    img_size: int = 224,
) -> Dict:
    import torch
    import torch.nn as nn
    from torch.utils.data import DataLoader
    from torchvision import datasets, models, transforms
    from sklearn.metrics import precision_recall_fscore_support

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    data_path = Path(data_dir)
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)

    # Data augmentation for training; deterministic normalization for val/test
    train_tf = transforms.Compose([
        transforms.RandomResizedCrop(img_size, scale=(0.7, 1.0)),
        transforms.RandomHorizontalFlip(p=0.5),
        transforms.RandomRotation(degrees=15),
        transforms.ColorJitter(brightness=0.25, contrast=0.25, saturation=0.25, hue=0.05),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
    ])
    eval_tf = transforms.Compose([
        transforms.Resize(int(img_size * 1.14)),
        transforms.CenterCrop(img_size),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
    ])

    train_ds = datasets.ImageFolder(data_path / "train", transform=train_tf)
    val_ds = datasets.ImageFolder(data_path / "val", transform=eval_tf)
    test_ds = datasets.ImageFolder(data_path / "test", transform=eval_tf)

    num_classes = len(train_ds.classes)
    class_to_idx = train_ds.class_to_idx
    idx_to_class = {v: k for k, v in class_to_idx.items()}
    (out_path / "class_to_idx.json").write_text(json.dumps(class_to_idx, indent=2), encoding="utf-8")

    train_loader = DataLoader(train_ds, batch_size=batch_size, shuffle=True, num_workers=2, pin_memory=torch.cuda.is_available())
    val_loader = DataLoader(val_ds, batch_size=batch_size, shuffle=False, num_workers=2)
    test_loader = DataLoader(test_ds, batch_size=batch_size, shuffle=False, num_workers=2)

    # Pretrained backbone
    if arch == "efficientnet_b0":
        model = models.efficientnet_b0(weights=models.EfficientNet_B0_Weights.DEFAULT)
        in_features = model.classifier[1].in_features
        model.classifier[1] = nn.Sequential(nn.Dropout(0.3), nn.Linear(in_features, num_classes))
    elif arch == "resnet50":
        model = models.resnet50(weights=models.ResNet50_Weights.DEFAULT)
        in_features = model.fc.in_features
        model.fc = nn.Sequential(nn.Dropout(0.3), nn.Linear(in_features, num_classes))
    else:
        raise ValueError(f"Unsupported architecture: {arch}")

    model = model.to(device)
    criterion = nn.CrossEntropyLoss(label_smoothing=0.1)
    optimizer = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=1e-4)
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=epochs)

    best_val_acc = 0.0
    history = []

    def evaluate_loader(loader) -> Tuple[float, float, float, float, float, float]:
        model.eval()
        total_loss = 0.0
        all_preds, all_targets = [], []
        top1_correct, top5_correct, total = 0, 0, 0
        k = min(5, num_classes)
        with torch.no_grad():
            for x, y in loader:
                x, y = x.to(device), y.to(device)
                logits = model(x)
                loss = criterion(logits, y)
                total_loss += loss.item() * x.size(0)
                _, topk_idx = logits.topk(k, dim=1, largest=True, sorted=True)
                top1_correct += (topk_idx[:, 0] == y).sum().item()
                top5_correct += sum(y[i].item() in topk_idx[i].tolist() for i in range(y.size(0)))
                total += y.size(0)
                all_preds.extend(topk_idx[:, 0].cpu().numpy())
                all_targets.extend(y.cpu().numpy())

        avg_loss = total_loss / max(total, 1)
        top1 = top1_correct / max(total, 1)
        top5 = top5_correct / max(total, 1)
        prec, rec, f1, _ = precision_recall_fscore_support(
            all_targets, all_preds, average="weighted", zero_division=0
        )
        return avg_loss, top1, top5, float(prec), float(rec), float(f1)

    for epoch in range(1, epochs + 1):
        t0 = time.time()
        model.train()
        running_loss = 0.0
        seen = 0
        for x, y in train_loader:
            x, y = x.to(device), y.to(device)
            optimizer.zero_grad()
            logits = model(x)
            loss = criterion(logits, y)
            loss.backward()
            optimizer.step()
            running_loss += loss.item() * x.size(0)
            seen += x.size(0)

        scheduler.step()
        train_loss = running_loss / max(seen, 1)
        val_loss, val_top1, val_top5, val_prec, val_rec, val_f1 = evaluate_loader(val_loader)

        epoch_metrics = {
            "epoch": epoch,
            "train_loss": round(train_loss, 4),
            "val_loss": round(val_loss, 4),
            "val_top1_acc": round(val_top1, 4),
            "val_top5_acc": round(val_top5, 4),
            "val_precision": round(val_prec, 4),
            "val_recall": round(val_rec, 4),
            "val_f1": round(val_f1, 4),
            "elapsed_sec": round(time.time() - t0, 1),
        }
        history.append(epoch_metrics)
        print(json.dumps(epoch_metrics))

        if val_top1 > best_val_acc:
            best_val_acc = val_top1
            torch.save({
                "arch": arch,
                "num_classes": num_classes,
                "idx_to_class": idx_to_class,
                "state_dict": model.state_dict(),
                "val_top1_acc": best_val_acc,
            }, out_path / "dhasa_food_model.pt")

    test_loss, test_top1, test_top5, test_prec, test_rec, test_f1 = evaluate_loader(test_loader)
    summary = {
        "arch": arch,
        "num_classes": num_classes,
        "best_val_top1_acc": round(best_val_acc, 4),
        "test_loss": round(test_loss, 4),
        "test_top1_acc": round(test_top1, 4),
        "test_top5_acc": round(test_top5, 4),
        "test_precision": round(test_prec, 4),
        "test_recall": round(test_rec, 4),
        "test_f1": round(test_f1, 4),
        "history": history,
    }
    (out_path / "training_metrics.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--data_dir", required=True)
    parser.add_argument("--output_dir", default="./ml/weights")
    parser.add_argument("--arch", default="efficientnet_b0")
    parser.add_argument("--epochs", type=int, default=15)
    parser.add_argument("--batch_size", type=int, default=32)
    parser.add_argument("--lr", type=float, default=3e-4)
    args = parser.parse_args()
    train_and_evaluate(**vars(args))
