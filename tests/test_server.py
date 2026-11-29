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

    def test_2025_and_multi_year_endpoints(self):
        years = server.discover_years()
        self.assertIn("2025", years)
        self.assertIn("2026", years)

        handler = server.DirectoryAPIHandler.__new__(server.DirectoryAPIHandler)
        responses = []
        handler.send_json = lambda payload, status_code=200: responses.append((status_code, payload))

        handler.handle_get_countries({"year": ["2025"]})
        status, c2025 = responses.pop()
        self.assertEqual(status, 200)
        self.assertEqual(len(c2025["countries"]), 12)
        rs_2025 = next(c for c in c2025["countries"] if c["country_code"] == "RS")
        self.assertTrue(rs_2025["total_valid_records"] > 0)
        self.assertTrue(rs_2025["last_record_details"]["candidate_name"])

        handler.handle_get_countries({"year": ["all"]})
        status, c_all = responses.pop()
        self.assertEqual(status, 200)
        pt_all = next(c for c in c_all["countries"] if c["country_code"] == "PT")
        self.assertEqual(
            pt_all["total_valid_records"],
            pt_all["years_breakdown"]["2025"] + pt_all["years_breakdown"]["2026"],
        )
        self.assertEqual(
            len(server.get_country_records("PT", "auto")),
            pt_all["total_valid_records"],
        )

        handler.handle_get_cards({"country": ["PT"], "year": ["2025"], "limit": ["25"]})
        status, cards_2025 = responses.pop()
        self.assertEqual(status, 200)
        self.assertEqual(cards_2025["total_records"], pt_all["years_breakdown"]["2025"])
        self.assertTrue(all("PT-I-2025-" in c["ec_no"] for c in cards_2025["cards"]))
        self.assertTrue(len(cards_2025["top_employers"]) > 0)


if __name__ == "__main__":
    unittest.main()
