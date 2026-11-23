import tempfile
import unittest
from pathlib import Path
from src.pipeline import run, metrics, dictionary_predict


class PipelineTests(unittest.TestCase):
    def test_unknown_does_not_count_as_wrong(self):
        result = metrics([{'known_gender': 2, 'predicted_gender': -1},
                          {'known_gender': 1, 'predicted_gender': 1}], 'predicted_gender')
        self.assertEqual(result['coverage'], 0.5)
        self.assertEqual(result['accuracy_on_classified'], 1.0)

    def test_no_lookup(self):
        self.assertEqual(dictionary_predict('Unknown Name', {})['gender'], -1)

    def test_end_to_end(self):
        with tempfile.TemporaryDirectory() as path:
            report = run('data', path)
            self.assertEqual(report['external_backtest']['records'], 20)
            self.assertTrue((Path(path) / 'evaluation.csv').exists())
            blinded = (Path(path) / 'blinded_input.csv').read_text()
            self.assertNotIn('known_gender', blinded)
            final = (Path(path) / 'final_enriched.csv').read_text()
            self.assertNotIn('known_gender', final)


if __name__ == '__main__':
    unittest.main()
