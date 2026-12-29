from pathlib import Path
import argparse
import random
import shutil

CLASS_MAP = {
    "blast": "pyriculariose",
    "healthy": "saine",
}

EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--raw", default="data/raw")
    parser.add_argument("--out", default="data")
    parser.add_argument("--val-ratio", type=float, default=0.2)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    if not 0 < args.val_ratio < 1:
        raise ValueError("--val-ratio doit être compris entre 0 et 1")

    raw = Path(args.raw)
    out = Path(args.out)

    # Régénère uniquement train/val. data/raw n'est jamais modifié.
    for split in ("train", "val"):
        destination = out / split
        if destination.exists():
            shutil.rmtree(destination)

    for index, (source_class, target_class) in enumerate(CLASS_MAP.items()):
        source = raw / source_class

        if not source.is_dir():
            raise FileNotFoundError(f"Dossier introuvable : {source}")

        images = sorted(
            path for path in source.iterdir()
            if path.is_file() and path.suffix.lower() in EXTENSIONS
        )

        if len(images) < 2:
            raise ValueError(f"Pas assez d'images dans : {source}")

        random.Random(args.seed + index).shuffle(images)

        n_val = max(1, round(len(images) * args.val_ratio))
        n_val = min(n_val, len(images) - 1)

        splits = {
            "train": images[n_val:],
            "val": images[:n_val],
        }

        for split, files in splits.items():
            destination = out / split / target_class
            destination.mkdir(parents=True, exist_ok=True)

            for image in files:
                shutil.copy2(image, destination / image.name)

        print(
            f"{source_class} -> {target_class} : "
            f"{len(splits['train'])} images train, "
            f"{len(splits['val'])} images validation"
        )


if __name__ == "__main__":
    main()