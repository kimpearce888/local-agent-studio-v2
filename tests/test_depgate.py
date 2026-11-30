import unittest
from datetime import date

from studio.depgate import Decision, DependencyGate, RegistryFacts, edit_distance, normalize


class FakeRegistry:
    """Registry facts keyed by normalized name (tests inject this)."""

    def __init__(self, facts: dict):
        self.facts = facts

    def lookup(self, name: str) -> RegistryFacts:
        return self.facts.get(name, RegistryFacts(exists=False))


TODAY = "2026-11-30"


def facts(exists=True, first_published="2020-01-01", weekly=50_000, licence="MIT", version="1.0.0", hashes=None):
    return RegistryFacts(
        exists=exists,
        first_published=first_published,
        weekly_downloads=weekly,
        maintainers=3,
        source_url="https://example.org/pkg",
        licence=licence,
        version=version,
        hashes=hashes or {"pkg.whl": "ab" * 32},
    )


class TestMisspellingGuard(unittest.TestCase):
    """AC-18: invented names, misspellings and young packages never install unasked."""

    def test_edit_distance(self):
        self.assertEqual(0, edit_distance("requests", "requests"))
        self.assertEqual(1, edit_distance("request", "requests"))
        self.assertGreater(2, edit_distance("requestt", "requests"))

    def test_invented_name_blocked(self):
        gate = DependencyGate(FakeRegistry({}), today=TODAY)
        decision = gate.check("chartly-magic-2026")
        self.assertEqual(Decision.BLOCK, decision.decision)

    def test_misspelled_popular_name_blocked_with_suggestion(self):
        gate = DependencyGate(FakeRegistry({"requsts": facts()}), today=TODAY)
        decision = gate.check("requsts")
        self.assertEqual(Decision.BLOCK_MISSPELLING, decision.decision)
        self.assertEqual("requests", decision.suggestion)

    def test_young_package_asks(self):
        gate = DependencyGate(
            FakeRegistry({"newpkg": facts(first_published="2026-11-20")}), today=TODAY
        )
        decision = gate.check("newpkg")
        self.assertEqual(Decision.ASK, decision.decision)
        self.assertIn("10 days", decision.reason)

    def test_little_used_package_asks(self):
        gate = DependencyGate(
            FakeRegistry({"obscure": facts(weekly=50)}), today=TODAY
        )
        self.assertEqual(Decision.ASK, gate.check("obscure").decision)

    def test_care_licence_asks(self):
        gate = DependencyGate(
            FakeRegistry({"copylefted": facts(licence="GPL-3.0")}), today=TODAY
        )
        self.assertEqual(Decision.ASK, gate.check("copylefted").decision)

    def test_established_library_allowed(self):
        gate = DependencyGate(
            FakeRegistry({"flask": facts()}), approved={"flask"}, today=TODAY
        )
        self.assertEqual(Decision.ALLOW, gate.check("flask").decision)

    def test_approved_list_allows_without_registry(self):
        gate = DependencyGate(FakeRegistry({}), approved={"flask"}, today=TODAY)
        self.assertEqual(Decision.ALLOW, gate.check("flask").decision)

    def test_normalize_is_pep503_style(self):
        self.assertEqual("my-pkg-name", normalize("My_Pkg.Name"))
        self.assertEqual("flask", normalize("FLASK"))


class TestPinning(unittest.TestCase):
    def test_pin_records_version_and_hashes(self):
        gate = DependencyGate(
            FakeRegistry({"flask": facts(version="3.1.0")}), today=TODAY
        )
        pinned = gate.pin("Flask")
        self.assertEqual("flask", pinned["name"])
        self.assertEqual("3.1.0", pinned["version"])
        self.assertIn("pkg.whl", pinned["hashes"])

    def test_pin_refuses_unknown(self):
        gate = DependencyGate(FakeRegistry({}), today=TODAY)
        with self.assertRaises(ValueError):
            gate.pin("chartly-magic-2026")


class TestPlainText(unittest.TestCase):
    def test_ask_message_is_plain(self):
        gate = DependencyGate(
            FakeRegistry({"newpkg": facts(first_published="2026-11-20")}), today=TODAY
        )
        text = gate.check("newpkg").plain_text()
        self.assertIn("newpkg", text)
        self.assertIn("Allow it", text)

    def test_misspelling_message_suggests(self):
        gate = DependencyGate(FakeRegistry({"requsts": facts()}), today=TODAY)
        text = gate.check("requsts").plain_text()
        self.assertIn("misspelling", text)
        self.assertIn("requests", text)


if __name__ == "__main__":
    unittest.main()
