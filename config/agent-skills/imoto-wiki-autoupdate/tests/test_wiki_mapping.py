import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import imoto_wiki_repo_scan as scanner


class WikiMappingTests(unittest.TestCase):
    def test_alias_conflict_and_shared_index(self):
        with tempfile.TemporaryDirectory() as temp, patch.object(scanner, "VAULT_PROJECTS", Path(temp)):
            page = scanner.title_to_project_page("Driver Shield 360")
            page.parent.mkdir()
            page.write_text("# Driver Shield")
            index = Path(temp) / "Projects.md"
            index.write_text("Imoto-Labs/driver-shield")
            other = Path(temp) / "Other.md"
            other.write_text("Imoto-Labs/driver-shield-tools")
            args = ("driver-shield", Path("/repos/driver-shield"), [], [index, page, other])
            self.assertEqual(scanner.page_for_repo(*args)["path"], str(page))
            other.write_text("https://github.com/Imoto-Labs/driver-shield.git")
            result = scanner.page_for_repo(*args)
            self.assertIsNone(result["path"])
            self.assertEqual(result["status"], "unmapped")
            self.assertCountEqual(result["candidates"], map(str, (page, other)))
