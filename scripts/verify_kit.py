"""Сверяет SHA-256 исходника и обоих файлов выданного комплекта."""
import argparse
import hashlib
import json
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description="Сверить версию комплекта СПУРВ")
    parser.add_argument("step", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        report = json.loads((args.output / "report.json").read_text(encoding="utf-8"))
        files = [(args.step, report["source_sha256"])]
        files += [(args.output / name, report["output_sha256"][name]) for name in ("drawing.FCStd", "drawing.pdf")]
        for path, digest in files:
            with path.open("rb") as stream:
                actual = hashlib.file_digest(stream, "sha256").hexdigest()
            if actual != digest:
                raise ValueError(f"{path.name} изменён либо относится к другому комплекту.")
        print("Исходник, FCStd и PDF совпадают с протоколом. Это не разрешение на производство.")
    except (OSError, ValueError, KeyError) as exc:
        parser.exit(2, f"Проверка комплекта не пройдена: {exc}\n")


if __name__ == "__main__":
    main()
