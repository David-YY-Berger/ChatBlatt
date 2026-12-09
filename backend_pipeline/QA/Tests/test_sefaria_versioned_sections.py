import unittest
from unittest.mock import Mock, patch

from backend.models_db.SourceClasses.SectionSorting import get_section_sort_key
from backend_pipeline.data_pipeline.data_fetchers.SefariaVersionedSections import SefariaVersionedSections


def response_data():
    return {
        "ref": "Mishnah Berakhot 1", "sections": ["1"], "toSections": ["1"],
        "textDepth": 2, "warnings": [],
        "versions": [
            {"actualLanguage": "he", "versionTitle": "Hebrew", "text": ["a", "", "c"], "license": "PD"},
            {"actualLanguage": "en", "versionTitle": "English", "text": ["A", "B", "C"], "license": "CC0"},
        ],
    }


class VersionedSectionsTests(unittest.TestCase):
    def setUp(self):
        self.session = Mock()
        self.response = self.session.get.return_value
        self.response.status_code = 200
        self.response.json.return_value = response_data()
        self.reader = SefariaVersionedSections(self.session)

    def test_alignment_and_edition_metadata(self):
        result = self.reader.fetch_section("Mishnah Berakhot.1", "Hebrew", "English")
        self.assertEqual([s["ref"] for s in result["segments"]], ["Mishnah Berakhot 1:1", "Mishnah Berakhot 1:3"])
        self.assertEqual(result["segments"][1]["content"], ["C", "c"])
        self.assertEqual(result["omissions"], [{"ref": "Mishnah Berakhot 1:2", "missing": ["he"]}])
        self.assertEqual(result["versions"]["en"]["license"], "CC0")
        self.assertEqual(self.session.get.call_args.kwargs["params"][:2],
                         [("version", "hebrew|Hebrew"), ("version", "english|English")])

    def test_invalid_or_unexpected_responses_are_not_silently_accepted(self):
        for mutation in ("wrong_version", "warning", "length", "nested", "wrong_ref", "higher_level"):
            with self.subTest(mutation=mutation):
                data = response_data()
                if mutation == "wrong_version":
                    data["versions"][0]["versionTitle"] = "Other"
                elif mutation == "warning":
                    data["warnings"] = ["missing"]
                elif mutation == "length":
                    data["versions"][0]["text"].pop()
                elif mutation == "nested":
                    data["versions"][0]["text"] = [["nested"]]
                elif mutation == "wrong_ref":
                    data["ref"] = "Mishnah Berakhot 2"
                else:
                    data["textDepth"] = 3
                self.response.json.return_value = data
                with self.assertRaises(ValueError):
                    self.reader.fetch_section("Mishnah Berakhot.1", "Hebrew", "English")

    @patch("backend_pipeline.data_pipeline.data_fetchers.SefariaVersionedSections.time.sleep")
    def test_retry_after_is_honored(self, sleep):
        retry = Mock(status_code=429, headers={"Retry-After": "3"})
        self.session.get.side_effect = [retry, self.response]
        self.reader.fetch_section("Mishnah Berakhot 1", "Hebrew", "English")
        sleep.assert_called_once_with(3.0)

    def test_yerushalmi_three_level_sort(self):
        self.assertLess(get_section_sort_key("JT", "1:2:9"), get_section_sort_key("JT", "1:10:1"))
        self.assertLess(get_section_sort_key("JT", "1:2:9"), get_section_sort_key("JT", "1:2:10"))

    def test_kehati_is_separate_and_pinned(self):
        self.response.json.return_value = {
            "ref": "Kehati on Mishnah Berakhot 1:1", "warnings": [],
            "versions": [{"actualLanguage": "he", "versionTitle": "Kehati Commentary; Jerusalem, 2016",
                          "text": ["comment one", "comment two"], "license": "Copyright"}],
        }
        commentary = self.reader.fetch_kehati("Mishnah Berakhot 1:1")
        self.assertEqual(commentary["text"], ["comment one", "comment two"])
        self.assertEqual(commentary["version"]["license"], "Copyright")
        with self.assertRaises(ValueError):
            self.reader.fetch_kehati("Genesis 1:1")


if __name__ == "__main__":
    unittest.main()
