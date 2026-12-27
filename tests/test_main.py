import unittest
from unittest.mock import patch

import main


class HybridScoreTest(unittest.TestCase):
    def test_score_stays_between_0_and_1(self):
        self.assertAlmostEqual(main.hybrid_score(165, 165, 3000, 3000, 2026, 2021, 2026), 1.0)
        self.assertEqual(main.hybrid_score(None, 1, 0, 1, 0, 2021, 2026), 0)

    def test_citations_and_recency_can_outrank_relevance(self):
        slightly_more_relevant = main.hybrid_score(165, 165, 0, 1000, 2021, 2021, 2026)
        cited_and_recent = main.hybrid_score(150, 165, 1000, 1000, 2026, 2021, 2026)
        self.assertGreater(cited_and_recent, slightly_more_relevant)


class GeminiTest(unittest.TestCase):
    def test_reads_model_output_and_skips_thoughts(self):
        with patch.object(main.requests, "post") as post:
            post.return_value.json.return_value = {"steps": [
                {"type": "thought", "content": [{"type": "text", "text": "hidden"}]},
                {"type": "model_output", "content": [{"type": "text", "text": " A summary. "}]},
            ]}
            self.assertEqual(main.summarize_with_gemini("x"), "A summary.")

    def test_empty_answer_is_an_error(self):
        with patch.object(main.requests, "post") as post:
            post.return_value.json.return_value = {"steps": []}
            with self.assertRaises(main.requests.RequestException):
                main.summarize_with_gemini("x")

    def test_auto_mode_uses_gemini_when_ollama_is_absent(self):
        with patch.object(main, "LLM_PROVIDER", "auto"), patch.object(main, "GEMINI_API_KEY", "k"), \
                patch.object(main, "check_ollama_available", return_value=False):
            self.assertEqual(main.get_active_llm_provider(), "gemini")


if __name__ == "__main__":
    unittest.main()
