import unittest
import server


class TopEntitiesAndServerTests(unittest.TestCase):
    def test_get_top_entities_descending_and_ties(self):
        records = [
            {"employment": {"employer": "Zeta Co"}},
            {"employment": {"employer": "Alpha Co"}},
            {"employment": {"employer": "Zeta Co"}},
            {"employment": {"employer": "Alpha Co"}},
            {"employment": {"employer": "Beta Co"}},
            {"employment": {"employer": "Beta Co"}},
            {"employment": {"employer": "Beta Co"}},
        ]
        res = server.get_top_entities(records, "employer")
        self.assertEqual(
            res,
            [
                {"name": "Beta Co", "count": 3},
                {"name": "Alpha Co", "count": 2},
                {"name": "Zeta Co", "count": 2},
            ],
        )

    def test_get_top_entities_limits_10_and_20(self):
        records = []
        for i in range(1, 26):
            for _ in range(26 - i):
                records.append({"recruiting_agency": {"name": f"Agency {i:02d}"}})
        self.assertEqual(len(server.get_top_entities(records, "recruiting_agency", limit=10)), 10)
        top20 = server.get_top_entities(records, "recruiting_agency", limit=20)
        self.assertEqual(len(top20), 20)
        self.assertEqual(top20[0], {"name": "Agency 01", "count": 25})
        self.assertEqual(top20[19], {"name": "Agency 20", "count": 6})

    def test_get_top_entities_normalization_and_nulls(self):
        records = [
            None,
            {},
            {"employment": None},
            {"employment": {"employer": "   "}},
            {"employment": {"employer": "  Acme   Ltd "}},
            {"employment": {"employer": "ACME LTD"}},
            {"recruiting_agency": {"name": None}},
            {"recruiting_agency": {"name": "  Prime  Agency  "}},
            {"recruiting_agency": {"name": "prime agency"}},
        ]
        emps = server.get_top_entities(records, "employer")
        self.assertEqual(len(emps), 1)
        self.assertEqual(emps[0]["count"], 2)

        ags = server.get_top_entities(records, "recruiting_agency")
        self.assertEqual(len(ags), 1)
        self.assertEqual(ags[0]["count"], 2)

        self.assertEqual(server.get_top_entities([], "employer"), [])
        self.assertEqual(server.get_top_entities(records, "employer", limit=0), [])

    def test_handle_get_cards_includes_top_entities_and_countries_sorted(self):
        handler = server.DirectoryAPIHandler.__new__(server.DirectoryAPIHandler)
        responses = []
        handler.send_json = lambda payload, status_code=200: responses.append((status_code, payload))

        handler.handle_get_countries({})
        status, countries_payload = responses.pop()
        self.assertEqual(status, 200)
        counts = [c["total_valid_records"] for c in countries_payload["countries"]]
        self.assertEqual(counts, sorted(counts, reverse=True))

        for code in ("RS", "CY", "PT"):
            handler.handle_get_cards({"country": [code], "year": ["2026"], "limit": ["25"]})
            status, cards_payload = responses.pop()
            self.assertEqual(status, 200)
            self.assertTrue(1 <= len(cards_payload["top_employers"]) <= 20)
            self.assertTrue(1 <= len(cards_payload["top_agencies"]) <= 20)
            emp_counts = [e["count"] for e in cards_payload["top_employers"]]
            ag_counts = [a["count"] for a in cards_payload["top_agencies"]]
            self.assertEqual(emp_counts, sorted(emp_counts, reverse=True))
            self.assertEqual(ag_counts, sorted(ag_counts, reverse=True))


if __name__ == "__main__":
    unittest.main()
