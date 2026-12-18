"""CodeAlpha Task 3: JPG File Organizer.

Automates moving .jpg and .jpeg files from a source directory into a
destination directory using Python's os and shutil modules with safe
duplicate-filename handling and basic exception handling.
"""

import argparse
import os
import shutil
import sys
from typing import Dict, List, Optional, Tuple

JPG_EXTENSIONS = (".jpg", ".jpeg")


def is_jpg_file(filename: str) -> bool:
    """Return True if the filename has a .jpg or .jpeg extension (case-insensitive)."""
    return filename.lower().endswith(JPG_EXTENSIONS)


def resolve_unique_destination(dest_dir: str, filename: str) -> Tuple[str, bool]:
    """Return a non-colliding destination path and whether the file was renamed."""
    candidate_path = os.path.join(dest_dir, filename)
    if not os.path.exists(candidate_path):
        return candidate_path, False

    stem, ext = os.path.splitext(filename)
    counter = 1
    while True:
        new_filename = f"{stem}_{counter}{ext}"
        candidate_path = os.path.join(dest_dir, new_filename)
        if not os.path.exists(candidate_path):
            return candidate_path, True
        counter += 1


def _collect_jpg_files(source_abs: str, dest_abs: str, recursive: bool) -> List[str]:
    """Collect absolute paths of JPG/JPEG files from source_abs."""
    jpg_files: List[str] = []

    if not recursive:
        with os.scandir(source_abs) as entries:
            for entry in entries:
                if entry.is_file() and is_jpg_file(entry.name):
                    jpg_files.append(entry.path)
        jpg_files.sort()
        return jpg_files

    for root, dirs, files in os.walk(source_abs):
        # Skip the destination directory if it lives inside source_abs so we
        # do not re-scan files that are already in the target folder.
        dirs[:] = sorted(
            d for d in dirs
            if os.path.abspath(os.path.join(root, d)) != dest_abs
        )
        for name in sorted(files):
            if is_jpg_file(name):
                full_path = os.path.join(root, name)
                if os.path.isfile(full_path):
                    jpg_files.append(full_path)

    return jpg_files


def organize_jpg_files(
    source_dir: str,
    dest_dir: str,
    recursive: bool = False,
) -> Dict[str, object]:
    """Move all .jpg/.jpeg files from source_dir to dest_dir safely.

    Raises:
        FileNotFoundError: If source_dir does not exist.
        NotADirectoryError: If source_dir is not a directory.
        ValueError: If source_dir and dest_dir resolve to the same directory.
        OSError: If dest_dir cannot be created or source_dir cannot be read.
    """
    if not source_dir or not dest_dir:
        raise ValueError("Both source and destination directory paths are required.")

    source_abs = os.path.abspath(source_dir)
    dest_abs = os.path.abspath(dest_dir)

    if not os.path.exists(source_abs):
        raise FileNotFoundError(f"Source folder not found: {source_abs}")
    if not os.path.isdir(source_abs):
        raise NotADirectoryError(f"Source path is not a directory: {source_abs}")
    if source_abs == dest_abs:
        raise ValueError("Source and destination folders must be different.")

    if os.path.exists(dest_abs) and not os.path.isdir(dest_abs):
        raise NotADirectoryError(f"Destination path is not a directory: {dest_abs}")

    os.makedirs(dest_abs, exist_ok=True)

    jpg_files = _collect_jpg_files(source_abs, dest_abs, recursive=recursive)
    moved_files: List[Tuple[str, str]] = []
    errors: List[Tuple[str, str]] = []
    renamed_count = 0

    for src_path in jpg_files:
        filename = os.path.basename(src_path)
        try:
            target_path, was_renamed = resolve_unique_destination(dest_abs, filename)
            shutil.move(src_path, target_path)
            moved_files.append((src_path, target_path))
            if was_renamed:
                renamed_count += 1
        except (PermissionError, shutil.Error, OSError) as exc:
            errors.append((src_path, str(exc)))

    return {
        "source_dir": source_abs,
        "dest_dir": dest_abs,
        "total_found": len(jpg_files),
        "moved_count": len(moved_files),
        "renamed_count": renamed_count,
        "error_count": len(errors),
        "moved_files": moved_files,
        "errors": errors,
    }


def _parse_args(argv: List[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Move .jpg and .jpeg files from a source folder to a destination folder."
    )
    parser.add_argument(
        "-s",
        "--source",
        help="Path to the source folder containing JPG files.",
    )
    parser.add_argument(
        "-d",
        "--dest",
        help="Path to the destination folder where JPG files will be moved.",
    )
    parser.add_argument(
        "-r",
        "--recursive",
        action="store_true",
        help="Also scan subdirectories inside the source folder.",
    )
    return parser.parse_args(argv)


def _prompt_if_missing(value: str, prompt_text: str) -> str:
    if value:
        return value.strip()
    return input(prompt_text).strip().strip('"').strip("'")


def main(argv: Optional[List[str]] = None) -> int:
    """CLI entry point for the JPG File Organizer."""
    args = _parse_args(argv if argv is not None else sys.argv[1:])

    try:
        source_dir = _prompt_if_missing(args.source, "Enter source folder path: ")
        dest_dir = _prompt_if_missing(args.dest, "Enter destination folder path: ")

        result = organize_jpg_files(
            source_dir=source_dir,
            dest_dir=dest_dir,
            recursive=args.recursive,
        )
    except KeyboardInterrupt:
        print("\nOperation cancelled by user.")
        return 1
    except (FileNotFoundError, NotADirectoryError, PermissionError, ValueError, OSError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    if result["total_found"] == 0:
        print(f"No .jpg or .jpeg files found in '{result['source_dir']}'.")
        return 0

    print(f"Source folder:      {result['source_dir']}")
    print(f"Destination folder: {result['dest_dir']}")
    print(f"JPG files found:    {result['total_found']}")
    print(f"Files moved:        {result['moved_count']}")
    print(f"Duplicates renamed: {result['renamed_count']}")
    print(f"Errors:             {result['error_count']}")

    for src_path, dst_path in result["moved_files"]:
        print(f"  Moved: {os.path.basename(src_path)} -> {os.path.basename(dst_path)}")

    for src_path, err_msg in result["errors"]:
        print(f"  Failed: {src_path} ({err_msg})", file=sys.stderr)

    return 1 if result["error_count"] > 0 else 0


if __name__ == "__main__":
    sys.exit(main())
