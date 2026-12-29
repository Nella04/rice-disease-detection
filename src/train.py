from pathlib import Path
import argparse
import json
import os
import random

import mlflow
import torch
from torch import nn
from torch.utils.data import DataLoader
from torchvision import datasets, models, transforms


def run_epoch(model, loader, criterion, device, optimizer=None):
    training = optimizer is not None
    model.train(training)

    total_loss = 0.0
    total_correct = 0
    total_examples = 0

    with torch.set_grad_enabled(training):
        for images, labels in loader:
            images = images.to(device)
            labels = labels.to(device)

            if training:
                optimizer.zero_grad()

            logits = model(images)
            loss = criterion(logits, labels)

            if training:
                loss.backward()
                optimizer.step()

            batch_size = labels.size(0)
            total_loss += loss.item() * batch_size
            total_correct += (logits.argmax(dim=1) == labels).sum().item()
            total_examples += batch_size

    return (
        total_loss / total_examples,
        total_correct / total_examples,
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-dir", default="data")
    parser.add_argument("--output", default="model.pth")
    parser.add_argument("--epochs", type=int, default=15)
    parser.add_argument("--lr", type=float, default=0.001)
    parser.add_argument("--batch-size", type=int, default=32)
    parser.add_argument("--pretrained", action="store_true")
    args = parser.parse_args()

    if args.epochs < 1:
        parser.error("--epochs doit être supérieur à 0")

    random.seed(42)
    torch.manual_seed(42)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(42)

    data_dir = Path(args.data_dir)

    normalize = transforms.Normalize(
        mean=[0.485, 0.456, 0.406],
        std=[0.229, 0.224, 0.225],
    )

    train_transform = transforms.Compose([
        transforms.Resize((224, 224)),
        transforms.RandomHorizontalFlip(),
        transforms.ToTensor(),
        normalize,
    ])

    val_transform = transforms.Compose([
        transforms.Resize((224, 224)),
        transforms.ToTensor(),
        normalize,
    ])

    train_dataset = datasets.ImageFolder(
        data_dir / "train",
        transform=train_transform,
    )
    val_dataset = datasets.ImageFolder(
        data_dir / "val",
        transform=val_transform,
    )

    expected_classes = ["pyriculariose", "saine"]

    if (
        train_dataset.classes != expected_classes
        or val_dataset.classes != expected_classes
    ):
        raise RuntimeError(
            "Classes inattendues : "
            f"train={train_dataset.classes}, val={val_dataset.classes}. "
            f"Classes attendues : {expected_classes}"
        )

    train_loader = DataLoader(
        train_dataset,
        batch_size=args.batch_size,
        shuffle=True,
        num_workers=0,
    )
    val_loader = DataLoader(
        val_dataset,
        batch_size=args.batch_size,
        shuffle=False,
        num_workers=0,
    )

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"Appareil utilisé : {device}")

    weights = "DEFAULT" if args.pretrained else None
    model = models.resnet18(weights=weights)
    model.fc = nn.Linear(
        model.fc.in_features,
        len(expected_classes),
    )
    model.to(device)

    criterion = nn.CrossEntropyLoss()
    optimizer = torch.optim.Adam(model.parameters(), lr=args.lr)

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    tracking_uri = os.getenv(
        "MLFLOW_TRACKING_URI",
        "sqlite:///mlflow.db",
    )
    mlflow.set_tracking_uri(tracking_uri)

    best_val_accuracy = -1.0
    best_epoch = 0

    with mlflow.start_run(run_name="rice-resnet18"):
        mlflow.log_params({
            "epochs": args.epochs,
            "learning_rate": args.lr,
            "batch_size": args.batch_size,
            "pretrained": args.pretrained,
            "classes": ",".join(expected_classes),
        })

        for epoch in range(1, args.epochs + 1):
            train_loss, train_accuracy = run_epoch(
                model,
                train_loader,
                criterion,
                device,
                optimizer,
            )
            val_loss, val_accuracy = run_epoch(
                model,
                val_loader,
                criterion,
                device,
            )

            mlflow.log_metrics(
                {
                    "train_loss": train_loss,
                    "train_accuracy": train_accuracy,
                    "val_loss": val_loss,
                    "val_accuracy": val_accuracy,
                },
                step=epoch,
            )

            print(
                f"Époque {epoch}/{args.epochs} | "
                f"train loss={train_loss:.4f} | "
                f"train acc={train_accuracy:.4f} | "
                f"val loss={val_loss:.4f} | "
                f"val acc={val_accuracy:.4f}"
            )

            if val_accuracy > best_val_accuracy:
                best_val_accuracy = val_accuracy
                best_epoch = epoch
                torch.save(model.state_dict(), output_path)

        metrics = {
            "best_val_accuracy": best_val_accuracy,
            "best_epoch": best_epoch,
            "epochs": args.epochs,
        }

        Path("metrics.json").write_text(
            json.dumps(metrics, indent=2),
            encoding="utf-8",
        )

        mlflow.log_metrics(metrics)
        mlflow.log_artifact(str(output_path), artifact_path="models")

    print(f"Meilleure précision de validation : {best_val_accuracy:.4f}")
    print(f"Modèle sauvegardé dans : {output_path}")


if __name__ == "__main__":
    main()