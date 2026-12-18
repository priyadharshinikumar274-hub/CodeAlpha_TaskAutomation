# CodeAlpha Task 3: JPG File Organizer

A Python 3 task automation script that moves all `.jpg` and `.jpeg` files from a source folder into a destination folder using the built-in `os` and `shutil` modules, with duplicate-filename protection and exception handling.

## Features

- **Automatic JPG/JPEG Detection**: Matches `.jpg` and `.jpeg` files case-insensitively (`.jpg`, `.JPG`, `.jpeg`, `.JPEG`) while leaving other file types untouched.
- **Auto-Created Destination**: Automatically creates the destination directory if it does not already exist.
- **Duplicate Filename Safety**: Prevents overwriting existing files by appending an incrementing numeric suffix (e.g., `photo.jpg` -> `photo_1.jpg`, `photo_2.jpg`).
- **Missing & Empty Folder Handling**: Reports clear errors if the source folder is missing or invalid, and exits cleanly with a summary if the folder is empty or contains no JPG files.
- **Optional Recursive Scan**: Supports scanning subdirectories (`--recursive` / `-r`) and skips the destination folder if it is nested inside the source folder.
- **Exception Handling**: Catches `FileNotFoundError`, `NotADirectoryError`, `PermissionError`, `ValueError`, `shutil.Error`, and `OSError` safely.

## Requirements

- Python 3.8+ (uses only Python standard library modules: `os`, `shutil`, `argparse`, `sys`, `typing`)

## Project Structure

- `jpg_organizer.py` — Main JPG file organizer script and reusable `organize_jpg_files()` function
- `test_jpg_organizer.py` — Unit tests covering missing folders, empty folders, duplicate filenames, case-insensitive extensions, recursive mode, and error handling
- `README.md` — Project documentation
- `.gitignore` — Git ignore rules for Python cache and environment files

## Usage

### 1. Command-Line Mode

```bash
python jpg_organizer.py --source "path/to/source_folder" --dest "path/to/destination_folder"
```

To also include `.jpg`/`.jpeg` files from subdirectories:

```bash
python jpg_organizer.py --source "path/to/source_folder" --dest "path/to/destination_folder" --recursive
```

### 2. Interactive Mode

Run without arguments and enter the paths when prompted:

```bash
python jpg_organizer.py
```

## Running Tests

Run the unit test suite with:

```bash
python -m unittest -v test_jpg_organizer.py
```
