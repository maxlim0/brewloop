import unittest
from pathlib import Path

from coffee.cli import lot_folder_error


class LotFolder(unittest.TestCase):
    def test_lot_name_passes(self):
        self.assertIsNone(lot_folder_error(Path("recordings/LaCava Black Art/espresso")))

    def test_lot_id_refused(self):  # 29-12: the id put a brew beside the lot's archive
        self.assertIn("LaCava Black Art", lot_folder_error(Path("recordings/lacava-black-art/espresso")))

    def test_outside_recordings_free(self):
        self.assertIsNone(lot_folder_error(Path("/tmp/x")))


if __name__ == "__main__":
    unittest.main()
