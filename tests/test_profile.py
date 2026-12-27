import unittest
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import verify_profile  # noqa: E402


class ProfileVerificationTests(unittest.TestCase):
    def test_svgs_are_valid_and_standalone(self) -> None:
        self.assertEqual(verify_profile.check_svgs(), [])

    def test_readme_assets_and_privacy_guards(self) -> None:
        self.assertEqual(verify_profile.check_readme(), [])

    def test_workflows_pin_shas_and_enforce_least_privilege(self) -> None:
        self.assertEqual(verify_profile.check_workflows(), [])


if __name__ == "__main__":
    unittest.main()
