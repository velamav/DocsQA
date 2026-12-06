import tempfile
import unittest
from pathlib import Path

from docs_qa.answer import AnswerAgent
from docs_qa.ingest import build_index
from docs_qa.retrieval import Retriever


class AgentTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        docs = Path(self.temp_dir.name)
        (docs / "docs.json").write_text(
            '{"docs": [{"doc_id": "D-TEST", "title": "Account Administration", "content": "Admins can reset a password from Settings > Security. Exports are limited to 10,000 rows."}]}',
            encoding="utf-8",
        )
        self.agent = AnswerAgent(Retriever(build_index(docs)))

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_answers_from_documentation(self) -> None:
        result = self.agent.ask("Where can admins reset a password?")
        self.assertFalse(result.abstained)
        self.assertIn("Settings", result.answer)

    def test_abstains_when_documentation_has_no_answer(self) -> None:
        result = self.agent.ask("How do I change my company logo?")
        self.assertTrue(result.abstained)


if __name__ == "__main__":
    unittest.main()
