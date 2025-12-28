"""
Quantum Reducer - Parquet Compression Utility
==============================================
Lossless Parquet compression for all datasets.
Standardizes compression (Zstd + dictionary) across the codebase.
"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Iterable, Optional

import pandas as pd


# Default Parquet compression policy
PARQUET_COMPRESSION = "zstd"          # fast + good ratio
PARQUET_COMPRESSION_LEVEL = 5         # tune if needed
PARQUET_USE_DICTIONARY = True         # better for categorical / repeated vals


def write_parquet(
    df: pd.DataFrame,
    path: Path | str,
    *,
    compression: str = PARQUET_COMPRESSION,
    compression_level: int = PARQUET_COMPRESSION_LEVEL,
    use_dictionary: bool = PARQUET_USE_DICTIONARY,
    index: bool = False,
) -> None:
    """
    Write a DataFrame to Parquet with standard compression settings.

    Args:
        df: DataFrame to write.
        path: Output file path.
        compression: Parquet compression codec (default: "zstd").
        compression_level: Codec compression level.
        use_dictionary: Whether to use dictionary encoding.
        index: Whether to write the DataFrame index.
    """
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)

    df.to_parquet(
        path,
        index=index,
        compression=compression,
        compression_level=compression_level,
        use_dictionary=use_dictionary,
    )


def iter_parquet_files(root: Path, pattern: str = "*.parquet") -> Iterable[Path]:
    """Yield all Parquet files under `root` matching pattern."""
    root = Path(root)
    if not root.exists():
        return []
    return root.rglob(pattern)


def repack_file(
    src: Path,
    dst: Optional[Path] = None,
    *,
    overwrite: bool = True,
) -> dict:
    """
    Repack a single Parquet file using standard compression.

    Returns dict with before/after sizes.
    """
    src = Path(src)
    dst = Path(dst) if dst is not None else src

    if dst.exists() and not overwrite:
        return {"skipped": True, "path": str(dst)}

    original_size = src.stat().st_size

    df = pd.read_parquet(src)
    write_parquet(df, dst)

    new_size = dst.stat().st_size
    reduction = (1 - new_size / original_size) * 100 if original_size > 0 else 0

    return {
        "path": str(dst),
        "original_bytes": original_size,
        "compressed_bytes": new_size,
        "reduction_percent": round(reduction, 2),
    }


def repack_tree(
    data_dir: Path | str,
    *,
    pattern: str = "*.parquet",
    overwrite: bool = True,
) -> dict:
    """
    Repack all Parquet files under `data_dir`.

    Returns summary of all repacked files.
    """
    data_dir = Path(data_dir)
    results = []

    for path in iter_parquet_files(data_dir, pattern):
        result = repack_file(path, overwrite=overwrite)
        results.append(result)

    total_original = sum(r.get("original_bytes", 0) for r in results)
    total_compressed = sum(r.get("compressed_bytes", 0) for r in results)
    total_reduction = (1 - total_compressed / total_original) * 100 if total_original > 0 else 0

    return {
        "files_processed": len(results),
        "total_original_bytes": total_original,
        "total_compressed_bytes": total_compressed,
        "total_reduction_percent": round(total_reduction, 2),
        "files": results,
    }


def main() -> None:
    """CLI entrypoint."""
    parser = argparse.ArgumentParser(description="Quantum Reducer - Parquet Compression")
    parser.add_argument(
        "--data-dir",
        required=True,
        help="Root data directory containing Parquet files to repack.",
    )
    parser.add_argument(
        "--pattern",
        default="*.parquet",
        help="Glob pattern for Parquet files (default: *.parquet).",
    )
    parser.add_argument(
        "--no-overwrite",
        action="store_true",
        help="Do not overwrite existing files at destination.",
    )

    args = parser.parse_args()

    result = repack_tree(
        Path(args.data_dir),
        pattern=args.pattern,
        overwrite=not args.no_overwrite,
    )

    print(f"\nProcessed {result['files_processed']} files")
    print(f"Original: {result['total_original_bytes']:,} bytes")
    print(f"Compressed: {result['total_compressed_bytes']:,} bytes")
    print(f"Reduction: {result['total_reduction_percent']}%")


if __name__ == "__main__":
    main()
