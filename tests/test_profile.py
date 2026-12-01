import ast
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]

class ProfileTest(unittest.TestCase):
    def test_roles(self):
        self.assertEqual({p.stem for p in (ROOT / "agents").glob("*.md")},
                         {"strategist", "risk-manager", "execution-trader"})
        self.assertEqual({p.stem for p in (ROOT / "unused-bots").glob("*.md") if p.stem != "README"},
                         {"desk-lead", "market-analyst", "research-analyst", "trade-reviewer"})
        for p in (ROOT / "agents").glob("*.md"):
            self.assertIn("writes_to_exchange: false", p.read_text())

    def test_skills(self):
        self.assertEqual({p.parent.name for p in (ROOT / "skills").glob("*/SKILL.md")},
                         {"k9-bootstrap","k9-quant-research","k9-risk-audit","k9-paper-operations"})

    def test_config(self):
        c = json.loads((ROOT / "paper/config.json").read_text())
        self.assertIs(c["dry_run"], True)
        self.assertEqual(c["dry_run_wallet"], 15)
        self.assertEqual(c["trading_mode"], "spot")
        self.assertEqual(c["stake_currency"], "EUR")
        self.assertEqual(c["max_open_trades"], 1)
        self.assertEqual(c["exchange"]["key"], "")
        self.assertEqual(c["exchange"]["secret"], "")
        for key in ("api_server", "telegram", "discord", "webhook", "external_message_consumer"):
            self.assertNotIn(key, c)

    def test_python_syntax(self):
        for p in (ROOT / "paper").rglob("*.py"):
            ast.parse(p.read_text(), filename=str(p))

if __name__ == "__main__":
    unittest.main()
