import unittest

from prepare_report_examples import build


class ReportExamplesTest(unittest.TestCase):
    def test_splits(self):
        data = build()
        self.assertEqual(data, build())
        self.assertEqual([len(data[k]) for k in ("train", "validation")], [50, 15])
        train, validation = [{row["input"]["total"] for row in data[k]} for k in data]
        self.assertTrue(train.isdisjoint(validation))

    def test_counts_and_limits(self):
        for rows in build().values():
            for row in rows:
                facts = row["input"]
                self.assertEqual(facts["total"], facts["open"] + facts["resolved"])
                self.assertIn(f'{facts["resolved"]} are marked resolved', row["output"])
                self.assertIn(f'{facts["open"]} remain open', row["output"])
                self.assertIn("Independent verification is pending", row["output"])
