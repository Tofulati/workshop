import unittest
from unittest.mock import patch

import pipeline
from temp_repo import make_repo


class PipelineTests(unittest.TestCase):
    def run_pipeline(self, review_ok=True, answer="y", new_file="new.txt"):
        repo = make_repo(self)

        def fake_stage(skill, path, task):
            if skill == "execute":
                (path / new_file).write_text("raise SystemExit(1)\n")
                return {"success": True, "summary": "done"}
            return {"success": review_ok, "summary": "reviewed"}

        with patch.object(pipeline, "run_stage", fake_stage), \
             patch("builtins.input", return_value=answer):
            merged = pipeline.run_task(repo, "add a file")
        self.assertEqual(merged, (repo / new_file).exists())
        return merged

    def test_merges_when_everything_passes(self):
        self.assertTrue(self.run_pipeline())

    def test_reviewer_can_block(self):
        self.assertFalse(self.run_pipeline(review_ok=False))

    def test_you_can_block(self):
        self.assertFalse(self.run_pipeline(answer="n"))

    def test_failing_tests_block(self):
        self.assertFalse(self.run_pipeline(new_file="test_broken.py"))


if __name__ == "__main__":
    unittest.main()