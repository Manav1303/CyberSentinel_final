import unittest

from prepare_report_examples import build, unseen_counts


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

    def test_unseen(self):
        rows = list(unseen_counts())
        self.assertEqual(len(rows), 5090)
        self.assertEqual(len(set(rows)), len(rows))
        self.assertTrue(all(n > 10 and n == r + o and min(r, o) >= 0 for n, r, o in rows))
