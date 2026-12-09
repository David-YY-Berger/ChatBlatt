import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "frontend"))

from backend.app.logic.places_visited_logic import build_rows, load_options_and_relationships
from backend.models_db.Enums import RelType
from backend.models_db.Rel import Rel
from backend.models_db.SourceClasses.SourceContent import SourceContent
from backend.models_db.SourceClasses.SourceMetadata import SourceMetadata
from frontend.pages.places_visited import _results_html
from streamlit.testing.v1 import AppTest

from frontend.tests.helpers import query_param_values

def option(key, name, heb=""):
    return SimpleNamespace(key=key, display_en_name=name, display_heb_name=heb)


def source(key, rels, en="English summary", heb="תקציר"):
    return SourceMetadata(key=key, rel_keys=set(rels), summary_en=en, summary_heb=heb)


@patch.dict("os.environ", {"DEPLOYMENT_SETUP": "railway_prod"})
@patch("backend.monitoring.audit.get_action_log", new=MagicMock())
class PlacesVisitedTests(unittest.TestCase):
    def setUp(self):
        self.people = [option("p", "David", "דוד"), option("unused", "Unused")]
        self.places = [option("a", "Alpha", "אלף"), option("b", "Beta"), option("c", "Gamma")]
        self.rels = [
            Rel(key="r1", term1="p", term2="a", rel_type=RelType.visited),
            Rel(key="r2", term1="p", term2="b", rel_type=RelType.bornIn),
            Rel(key="r2-duplicate", term1="p", term2="b", rel_type=RelType.bornIn),
            Rel(key="r3", term1="p", term2="c", rel_type=RelType.diedIn),
            Rel(key="bad", term1="a", term2="p", rel_type=RelType.visited),
            Rel(key="other", term1="p", term2="a", rel_type=RelType.prayedAt),
        ]
        self.sources = [
            source("TN_II Chronicles_0_1:1", ["r1"]),
            source("BT_Berakhot_0_2a:1", ["r2"]),
            source("BT_Berakhot_0_3a:1", ["r3"]),
            source("TN_Genesis_0_12:1", ["r2"]),
            source("TN_Genesis_0_2:1", ["r2", "r2-duplicate"]),
        ]
        self.db = MagicMock()
        self.db.getPersonSelectOptions.return_value = self.people
        self.db.getPlaceSelectOptions.return_value = self.places
        self.db.get_rels_by_type_for_entities.return_value = self.rels
        self.db.get_source_metadata_filtered.return_value = self.sources

    def test_selectors_and_rows_for_both_directions(self):
        people, places, rels = load_options_and_relationships(self.db)
        self.assertEqual([o.key for o in people], ["p"])
        self.assertEqual([o.key for o in places], ["a", "b", "c"])
        self.assertEqual([r.key for r in rels], ["r1", "r2", "r2-duplicate", "r3"])
        rows = build_rows(self.db, "p", True, rels, places)
        self.assertEqual([row.other.key for row in rows], ["b", "a", "c"])
        self.assertEqual([s.key for s in rows[0].sources], [
            "TN_Genesis_0_2:1", "TN_Genesis_0_12:1", "BT_Berakhot_0_2a:1",
        ])
        reverse = build_rows(self.db, "a", False, rels, people)
        self.assertEqual([(row.other.key, row.rel_type) for row in reverse], [("p", RelType.visited)])
        self.assertEqual([s.key for s in reverse[0].sources], ["TN_II Chronicles_0_1:1"])

    def test_localized_html_escapes_text_and_opens_source(self):
        people, places, rels = load_options_and_relationships(self.db)
        rows = build_rows(self.db, "p", True, rels, places)
        key = "TN_Genesis_0_2:1"
        contents = {key: SourceContent(key, ["<p>Text</p>", "<p>טקסט</p>"])}
        rendered = _results_html(rows, contents, "he")
        self.assertIn("dir='rtl'", rendered)
        self.assertIn("תקציר", rendered)
        self.assertIn("בראשית", rendered)
        self.assertIn("spOpen('visit-source-0', event)", rendered)
        self.assertIn('id="sp-visit-source-0"', rendered)
        rows[-1].sources = []
        self.assertIn("לא נרשמו מקורות", _results_html(rows, contents, "he"))
        rows[0].other.display_heb_name = "<unsafe>"
        self.assertIn("&lt;unsafe&gt;", _results_html(rows, contents, "he"))

    def test_page_switches_modes_and_submits(self):
        app = AppTest.from_string("""
from pages.places_visited import render
render("en")
""")
        with patch("backend.db.DBFactory.DBFactory.get_prod_db_mongo", return_value=self.db):
            app.run()
            self.assertFalse(app.exception)
            self.assertEqual(len(app.selectbox[0].options), 1)
            app.selectbox[0].select(app.selectbox[0].options[0])
            self.db.find_one_source_content.side_effect = lambda key: SourceContent(key, ["en", "he"])
            app.button[0].click().run()
            self.assertFalse(app.exception)
            self.assertEqual(app.subheader[0].value, "David")
            app.radio[0].set_value("place").run()
            self.assertEqual(len(app.selectbox[0].options), 3)
            app.selectbox[0].select(app.selectbox[0].options[0])
            app.button[0].click().run()
            self.assertFalse(app.exception)
            self.assertEqual(app.subheader[0].value, "Alpha")

    def test_relationship_filters_and_place_mentions(self):
        app = AppTest.from_string("""
from pages.places_visited import render
render("en")
""")
        mention = source("TN_Exodus_0_1:1", [])
        self.db.get_source_metadata_by_entity_key.return_value = [mention, mention]
        self.db.find_one_source_content.side_effect = lambda key: SourceContent(key, ["en", "he"])
        with patch("backend.db.DBFactory.DBFactory.get_prod_db_mongo", return_value=self.db):
            app.run()
            self.assertEqual([box.value for box in app.checkbox], [True, True, True])
            self.assertTrue(any("partially corrupted" in warning.value for warning in app.warning))
            app.selectbox[0].select(app.selectbox[0].options[0])
            app.checkbox[0].uncheck()
            app.checkbox[1].uncheck()
            app.button[0].click().run()
            _, rows, mentioned, _, _ = app.session_state["places_visited_result_person"]
            self.assertEqual([row.rel_type for row in rows], [RelType.visited])
            self.assertIsNone(mentioned)
            self.db.get_source_metadata_by_entity_key.assert_not_called()

            app.radio[0].set_value("place").run()
            self.assertEqual([box.value for box in app.checkbox], [True, True, True, False])
            app.selectbox[0].select(app.selectbox[0].options[0])
            for box in app.checkbox[:3]:
                box.uncheck()
            app.checkbox[3].check()
            app.button[0].click().run()
            _, rows, mentioned, contents, _ = app.session_state["places_visited_result_place"]
            self.assertEqual(rows, [])
            self.assertEqual([item.key for item in mentioned], [mention.key])
            self.db.get_source_metadata_by_entity_key.assert_called_once_with("a")
            self.assertIn(mention.key, contents)
            rendered = _results_html(rows, contents, "en", mentioned)
            self.assertIn("Sources mentioning this place", rendered)
            self.assertIn("badge-mentioned", rendered)
            self.assertIn("spOpen('visit-source-0', event)", rendered)
            self.assertFalse(app.exception)

    def test_search_url_contains_selected_entity_and_filters(self):
        app = AppTest.from_string("""
from pages.places_visited import render
render("en")
""")
        app.query_params["lang"] = "he"
        app.query_params["admin"] = "false"
        self.db.find_one_source_content.side_effect = lambda key: SourceContent(key, ["en", "he"])
        with patch("backend.db.DBFactory.DBFactory.get_prod_db_mongo", return_value=self.db):
            app.run()
            app.selectbox[0].select(app.selectbox[0].options[0])
            app.checkbox[1].uncheck()
            app.button[0].click().run()

        self.assertEqual(query_param_values(app, "pv_mode"), ["person"])
        self.assertEqual(query_param_values(app, "pv_id"), ["p"])
        self.assertEqual(query_param_values(app, "pv_rel"), ["diedIn,visited"])
        self.assertEqual(query_param_values(app, "pv_mentioned"), ["0"])
        self.assertEqual(query_param_values(app, "lang"), ["he"])
        self.assertEqual(query_param_values(app, "admin"), ["false"])
        self.assertFalse(app.exception)

    def test_shareable_url_restores_place_filters_and_runs_once(self):
        app = AppTest.from_string("""
from pages.places_visited import render
render("en")
""")
        app.query_params["pv_mode"] = "place"
        app.query_params["pv_id"] = "a"
        app.query_params["pv_rel"] = "none"
        app.query_params["pv_mentioned"] = "1"
        mention = source("TN_Exodus_0_1:1", [])
        self.db.get_source_metadata_by_entity_key.return_value = [mention]
        self.db.find_one_source_content.side_effect = lambda key: SourceContent(key, ["en", "he"])
        with patch("backend.db.DBFactory.DBFactory.get_prod_db_mongo", return_value=self.db):
            app.run()
            self.assertFalse(app.exception)
            self.assertEqual(app.radio[0].value, "place")
            self.assertEqual(app.selectbox[0].value, app.selectbox[0].options[0])
            self.assertEqual([box.value for box in app.checkbox], [False, False, False, True])
            _, rows, mentioned, _, _ = app.session_state["places_visited_result_place"]
            self.assertEqual(rows, [])
            self.assertEqual([item.key for item in mentioned], [mention.key])
            app.run()

        self.db.get_source_metadata_by_entity_key.assert_called_once_with("a")
        self.assertFalse(app.exception)

    def test_mention_and_relationship_share_source_popup(self):
        people, places, rels = load_options_and_relationships(self.db)
        rows = build_rows(self.db, "a", False, rels, people)
        shared = rows[0].sources[0]
        contents = {shared.key: SourceContent(shared.key, ["en", "he"])}
        rendered = _results_html(rows, contents, "en", [shared])
        self.assertEqual(rendered.count('id="sp-visit-source-0"'), 1)
        self.assertEqual(rendered.count("spOpen('visit-source-0', event)"), 2)
        self.assertIn(shared.get_sefaria_url(), rendered)

    def test_relationship_badges_have_distinct_classes(self):
        people, places, rels = load_options_and_relationships(self.db)
        rows = build_rows(self.db, "p", True, rels, places)
        rendered = _results_html(rows, {}, "en")
        for rel_type in ("visited", "bornIn", "diedIn"):
            self.assertIn(f"class='badge badge-{rel_type}'", rendered)

    def test_missing_source_warning_survives_rerun(self):
        app = AppTest.from_string("""
import streamlit as st
from pages.places_visited import render
lang = st.radio("Language", ["en", "he"])
render(lang)
""")
        self.db.find_one_source_content.side_effect = RuntimeError("missing content")
        with patch("backend.db.DBFactory.DBFactory.get_prod_db_mongo", return_value=self.db):
            app.run()
            app.selectbox[0].select(app.selectbox[0].options[0])
            app.button[0].click().run()
            self.assertTrue(any("missing content" in warning.value for warning in app.warning))
            app.radio[0].set_value("he").run()
            self.assertTrue(any("missing content" in warning.value for warning in app.warning))
            self.assertFalse(app.exception)

    def test_search_metrics_for_both_modes_and_reruns(self):
        app = AppTest.from_string("""
import streamlit as st
from pages.places_visited import render
lang = st.radio("Language", ["en", "he"])
render(lang)
""")
        self.db.find_one_source_content.side_effect = lambda key: SourceContent(key, ["en", "he"])
        with patch("backend.db.DBFactory.DBFactory.get_prod_db_mongo", return_value=self.db):
            app.run()
            app.button[0].click().run()
            self.assertNotIn("_metrics_events", app.session_state)
            app.selectbox[0].select(app.selectbox[0].options[0])
            app.button[0].click().run()
            events = app.session_state["_metrics_events"]
            self.assertEqual(len(events), 1)
            self.assertEqual(
                {key: events[0][key] for key in ("name", "app_language", "search_type",
                                                 "tree_type", "entity_type", "entity_id", "entity_name")},
                {"name": "app_search", "app_language": "en", "search_type": "tree",
                 "tree_type": "places_visited", "entity_type": "person", "entity_id": "p",
                 "entity_name": "David"},
            )
            app.radio[0].set_value("he").run()
            app.radio[1].set_value("place").run()
            self.assertEqual(len(app.session_state["_metrics_events"]), 1)
            app.selectbox[0].select("Alpha (אלף)")
            app.button[0].click().run()
            event = app.session_state["_metrics_events"][1]
            self.assertEqual((event["app_language"], event["tree_type"], event["entity_type"],
                              event["entity_id"], event["entity_name"]),
                             ("he", "places_visited", "place", "a", "Alpha"))
            app.button[0].click().run()
            self.assertEqual(len(app.session_state["_metrics_events"]), 3)
            self.assertFalse(app.exception)

    def test_search_metrics_respects_admin_opt_out(self):
        app = AppTest.from_string("""
import metrics
from pages.places_visited import render
metrics.init_admin()
render("en")
""")
        app.query_params["admin"] = "true"
        self.db.find_one_source_content.side_effect = lambda key: SourceContent(key, ["en", "he"])
        with patch("backend.db.DBFactory.DBFactory.get_prod_db_mongo", return_value=self.db):
            app.run()
            app.selectbox[0].select(app.selectbox[0].options[0])
            app.button[0].click().run()
            self.assertNotIn("_metrics_events", app.session_state)
            self.assertEqual(app.subheader[0].value, "David")
            self.assertFalse(app.exception)


if __name__ == "__main__":
    unittest.main()
