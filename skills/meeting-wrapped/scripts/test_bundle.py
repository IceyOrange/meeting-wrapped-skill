import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from zipfile import ZipFile
from base64 import b64decode
from report_bundle import IMAGES, paths, publish, verify


class BundleTests(unittest.TestCase):
    def test_exact_files_and_missing_or_changed_image(self):
        def capture(html, folder):
            # Header-only fixtures exercise the packaging checks without a browser.
            for name in IMAGES:
                (folder/name).write_bytes(b64decode('iVBORw0KGgoAAAANSUhEUgAAAMgAAADI')+b'IEND\xaeB`\x82')
        with TemporaryDirectory() as tmp, patch('report_bundle.capture',capture):
            report=Path(tmp)/'回顾.html'
            images, archive=paths(report)
            images.mkdir()
            (images/'private.json').write_text('private')
            publish(report,'<html>demo</html>')
            with ZipFile(archive) as z:
                self.assertEqual(len(z.namelist()),9)
                self.assertNotIn('private.json',z.namelist())
            last=images/IMAGES[-1]
            last.write_bytes(b'bad')
            with self.assertRaises(ValueError):
                verify(report)
            last.unlink()
            with self.assertRaises(FileNotFoundError):
                verify(report)
