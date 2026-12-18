"""Unit tests for jpg_organizer.py."""

import os
import shutil
import tempfile
import unittest
from unittest.mock import patch

from jpg_organizer import main, organize_jpg_files, resolve_unique_destination


class TestJpgOrganizer(unittest.TestCase):
    """Tests covering missing folders, empty folders, duplicates, and error handling."""

    def setUp(self) -> None:
        self.temp_dir = tempfile.mkdtemp(prefix="jpg_org_test_")
        self.source_dir = os.path.join(self.temp_dir, "source")
        self.dest_dir = os.path.join(self.temp_dir, "dest")
        os.makedirs(self.source_dir, exist_ok=True)

    def tearDown(self) -> None:
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def _create_file(self, directory: str, filename: str, content: bytes = b"data") -> str:
        os.makedirs(directory, exist_ok=True)
        path = os.path.join(directory, filename)
        with open(path, "wb") as handle:
            handle.write(content)
        return path

    def test_missing_source_folder_raises_file_not_found(self) -> None:
        missing_source = os.path.join(self.temp_dir, "does_not_exist")
        with self.assertRaises(FileNotFoundError):
            organize_jpg_files(missing_source, self.dest_dir)
        self.assertFalse(os.path.exists(self.dest_dir))

    def test_source_path_is_file_raises_not_a_directory(self) -> None:
        file_path = self._create_file(self.temp_dir, "not_a_dir.txt", b"hello")
        with self.assertRaises(NotADirectoryError):
            organize_jpg_files(file_path, self.dest_dir)

    def test_same_source_and_destination_raises_value_error(self) -> None:
        with self.assertRaises(ValueError):
            organize_jpg_files(self.source_dir, self.source_dir)

    def test_empty_source_folder_succeeds_with_zero_moves(self) -> None:
        result = organize_jpg_files(self.source_dir, self.dest_dir)
        self.assertEqual(result["total_found"], 0)
        self.assertEqual(result["moved_count"], 0)
        self.assertEqual(result["renamed_count"], 0)
        self.assertEqual(result["error_count"], 0)
        self.assertTrue(os.path.isdir(self.dest_dir))

    def test_source_with_only_non_jpg_files(self) -> None:
        self._create_file(self.source_dir, "notes.txt")
        self._create_file(self.source_dir, "diagram.png")
        self._create_file(self.source_dir, "archive.zip")

        result = organize_jpg_files(self.source_dir, self.dest_dir)
        self.assertEqual(result["total_found"], 0)
        self.assertEqual(result["moved_count"], 0)
        self.assertEqual(sorted(os.listdir(self.source_dir)), ["archive.zip", "diagram.png", "notes.txt"])
        self.assertEqual(os.listdir(self.dest_dir), [])

    def test_moves_jpg_and_jpeg_case_insensitively(self) -> None:
        self._create_file(self.source_dir, "a.jpg", b"1")
        self._create_file(self.source_dir, "b.JPG", b"2")
        self._create_file(self.source_dir, "c.jpeg", b"3")
        self._create_file(self.source_dir, "d.JPEG", b"4")
        self._create_file(self.source_dir, "keep.png", b"5")

        result = organize_jpg_files(self.source_dir, self.dest_dir)
        self.assertEqual(result["total_found"], 4)
        self.assertEqual(result["moved_count"], 4)
        self.assertEqual(result["renamed_count"], 0)
        self.assertEqual(result["error_count"], 0)
        self.assertEqual(os.listdir(self.source_dir), ["keep.png"])
        self.assertEqual(
            sorted(os.listdir(self.dest_dir)),
            ["a.jpg", "b.JPG", "c.jpeg", "d.JPEG"],
        )

    def test_duplicate_filenames_are_renamed_without_overwriting(self) -> None:
        self._create_file(self.dest_dir, "photo.jpg", b"existing-0")
        self._create_file(self.dest_dir, "photo_1.jpg", b"existing-1")
        self._create_file(self.source_dir, "photo.jpg", b"incoming")

        result = organize_jpg_files(self.source_dir, self.dest_dir)
        self.assertEqual(result["moved_count"], 1)
        self.assertEqual(result["renamed_count"], 1)
        self.assertEqual(result["error_count"], 0)

        with open(os.path.join(self.dest_dir, "photo.jpg"), "rb") as f:
            self.assertEqual(f.read(), b"existing-0")
        with open(os.path.join(self.dest_dir, "photo_1.jpg"), "rb") as f:
            self.assertEqual(f.read(), b"existing-1")
        with open(os.path.join(self.dest_dir, "photo_2.jpg"), "rb") as f:
            self.assertEqual(f.read(), b"incoming")

    def test_recursive_mode_handles_duplicate_names_and_skips_nested_dest(self) -> None:
        nested_dest = os.path.join(self.source_dir, "organized")
        self._create_file(nested_dest, "already.jpg", b"dest-existing")
        self._create_file(os.path.join(self.source_dir, "album1"), "pic.jpg", b"one")
        self._create_file(os.path.join(self.source_dir, "album2"), "pic.jpg", b"two")

        result = organize_jpg_files(self.source_dir, nested_dest, recursive=True)
        self.assertEqual(result["total_found"], 2)
        self.assertEqual(result["moved_count"], 2)
        self.assertEqual(result["renamed_count"], 1)
        self.assertEqual(
            sorted(os.listdir(nested_dest)),
            ["already.jpg", "pic.jpg", "pic_1.jpg"],
        )

    def test_resolve_unique_destination_preserves_extension(self) -> None:
        self._create_file(self.dest_dir, "banner.jpeg", b"x")
        path, renamed = resolve_unique_destination(self.dest_dir, "banner.jpeg")
        self.assertTrue(renamed)
        self.assertTrue(path.endswith("banner_1.jpeg"))

    def test_move_permission_error_is_recorded_without_crashing(self) -> None:
        self._create_file(self.source_dir, "bad.jpg", b"bad")
        self._create_file(self.source_dir, "good.jpg", b"good")

        real_move = shutil.move

        def flaky_move(src: str, dst: str) -> str:
            if os.path.basename(src) == "bad.jpg":
                raise PermissionError("Locked file")
            return real_move(src, dst)

        with patch("jpg_organizer.shutil.move", side_effect=flaky_move):
            result = organize_jpg_files(self.source_dir, self.dest_dir)

        self.assertEqual(result["total_found"], 2)
        self.assertEqual(result["moved_count"], 1)
        self.assertEqual(result["error_count"], 1)
        self.assertEqual(os.listdir(self.dest_dir), ["good.jpg"])
        self.assertTrue(os.path.exists(os.path.join(self.source_dir, "bad.jpg")))

    def test_cli_returns_nonzero_on_missing_folder(self) -> None:
        missing = os.path.join(self.temp_dir, "missing_cli")
        exit_code = main(["--source", missing, "--dest", self.dest_dir])
        self.assertEqual(exit_code, 1)


if __name__ == "__main__":
    unittest.main()
