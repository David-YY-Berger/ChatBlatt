import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from streamlit.testing.v1 import AppTest

from frontend.tests.helpers import query_param_values
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "frontend"))

from backend.app.controllers.entity_search import entity_search_controller
from backend.models_db.EntityObjects.ENation import ENation
from backend.models_db.EntityObjects.EPerson import EPerson
from backend.models_db.EntityObjects.EPlace import EPlace
from backend.models_db.EntityObjects.ETribeOfIsrael import ETribeOfIsrael
from backend.models_db.Enums import RelType
from backend.models_db.Rel import Rel
from backend.models_dto.EntitySelectOption import EntitySelectOption
from backend.models_dto.PersonSelectOption import PersonSelectOption
from backend.models_dto.PlaceSelectOption import PlaceSelectOption
from components.facets import renderers
from pages import entity_search


def _options():
    return [
        SimpleNamespace(
            key="person0001", display_en_name="Alice", display_heb_name="",
            isNonJew=False, isWoman=True, isGroup=False, roles=[], timePeriod=None,
        ),
        SimpleNamespace(
            key="person0002", display_en_name="Bob", display_heb_name="",
            isNonJew=False, isWoman=False, isGroup=False, roles=[], timePeriod=None,
        ),
    ]


@patch("backend.monitoring.audit.get_action_log", new=MagicMock())
class SelectorFragmentTests(unittest.TestCase):
    def test_each_visible_entity_page_selects_and_displays_relationships(self):
        person = EPerson(key="p", display_en_name="david", display_heb_name="דוד")
        place = EPlace(key="l", display_en_name="jerusalem")
        nation = ENation(key="n", display_en_name="israel")
        tribe = ETribeOfIsrael(key="t", display_en_name="judah")
        entities = {entity.key: entity for entity in (person, place, nation, tribe)}
        relationships = [
            Rel(key="visit", term1="p", term2="l", rel_type=RelType.visited),
            Rel(key="nation", term1="p", term2="n", rel_type=RelType.personBelongsToNation),
            Rel(key="tribe", term1="p", term2="t", rel_type=RelType.personToTribeOfIsrael),
        ]
        db = MagicMock()
        db.getPersonSelectOptions.return_value = [PersonSelectOption(key="p", display_en_name="david")]
        db.getPlaceSelectOptions.return_value = [PlaceSelectOption(key="l", display_en_name="jerusalem")]
        db.getNationSelectOptions.return_value = [EntitySelectOption(key="n", display_en_name="israel")]
        db.getTribeOfIsraelSelectOptions.return_value = [EntitySelectOption(key="t", display_en_name="judah")]
        db.get_entity_by_key.side_effect = lambda key: entities[key].model_copy(deep=True)
        db.get_entities_by_keys.side_effect = lambda keys: [entities[key] for key in keys]
        db.get_rels_for_entity.side_effect = lambda key: [
            rel for rel in relationships if key in (rel.term1, rel.term2)
        ]
        cases = (
            ("people", "david", "p", "visited"),
            ("places", "jerusalem", "l", "personsVisited"),
            ("nations", "israel", "n", "personsBelongTo"),
            ("tribes", "judah", "t", "membersOfTribeIsrael"),
        )
        with patch("backend.db.DBFactory.DBFactory.get_prod_db_mongo", return_value=db), \
             patch.object(entity_search, "_has_places_visited", return_value=False):
            for tab, name, key, field in cases:
                with self.subTest(tab=tab):
                    app = AppTest.from_string(
                        f'from pages.entity_search import render\nrender("en", "{tab}")'
                    ).run()
                    self.assertFalse(app.exception)
                    app.selectbox[0].select(name).run()
                    app.button(key=f"go_btn_{tab}").click().run()
                    self.assertFalse(app.exception)
                    self.assertEqual(query_param_values(app, "id"), [key])
                    self.assertTrue(any(name in item.value for item in app.markdown))
                    app.button(key=f"relationship_menu_{field}").click().run()
                    self.assertFalse(app.exception)
                    expected = "jerusalem" if tab == "people" else "david"
                    self.assertTrue(any(expected in popover.proto.popover.label
                                        for popover in app.get("popover")))

    def test_source_selections_are_available_to_search(self):
        app = AppTest.from_string("""
import streamlit as st
from components.facets.renderers import _render_entity_select_panel, get_selected_entity_ids
from pages.source_search_logic import sync_url_with_search
_render_entity_select_panel({"label": "Person", "key": "person", "entity_tab": "people", "implemented": True})
if st.button("Find Sources"):
    st.session_state["searched_ids"] = get_selected_entity_ids()
    sync_url_with_search()
""", default_timeout=30)
        with patch.object(renderers, "_load_entity_select_options", return_value=_options()):
            app.run()
            app.multiselect[0].set_value(["Alice", "Bob"]).run()
            self.assertEqual(app.multiselect[0].value, ["Alice", "Bob"])
            next(button for button in app.button if button.label == "✔").click().run()
            self.assertEqual(app.session_state["entity_filter_selected_person"], ["Alice", "Bob"])
            next(button for button in app.button if button.label == "Find Sources").click().run()
            self.assertEqual(app.session_state["searched_ids"], ["person0001", "person0002"])
            self.assertEqual(query_param_values(app, "ent"), ["person0001,person0002"])
            self.assertFalse(app.exception)

    def test_entity_selection_requires_go_and_filter_clears_selection(self):
        app = AppTest.from_string("""
import streamlit as st
from pages.entity_search import _render_entity_search_tab
_render_entity_search_tab("people", "en")
""")
        handler = SimpleNamespace(get_select_options=_options)
        with patch.object(entity_search_controller, "get_entity_search_handler", return_value=handler), \
             patch.object(entity_search, "_render_entity_detail") as detail:
            app.run()
            self.assertTrue(app.button[0].disabled)
            app.selectbox[0].select("Alice").run()
            self.assertFalse(app.button[0].disabled)
            self.assertEqual(detail.call_count, 0)
            app.button[0].click().run()
            self.assertEqual(query_param_values(app, "id"), ["person0001"])
            self.assertEqual(detail.call_args.args[1], "person0001")
            app.selectbox[0].select("Bob").run()
            self.assertEqual(query_param_values(app, "id"), ["person0001"])
            app.button[0].click().run()
            self.assertEqual(query_param_values(app, "id"), ["person0002"])
            self.assertEqual(detail.call_args.args[1], "person0002")
            app.selectbox[0].select("Alice").run()
            app.session_state["filter_person_gender"] = "men"
            app.run()
            self.assertIsNone(app.selectbox[0].value)
            self.assertTrue(app.button[0].disabled)
            self.assertEqual(query_param_values(app, "id"), ["person0002"])
            self.assertFalse(app.exception)

    def test_tree_selection_requires_go_and_filter_clears_selection(self):
        app = AppTest.from_string("""
import streamlit as st
from components.person_selector import render_person_selector
person = render_person_selector("en", "test_center")
st.write(person or "none")
""")
        handler = SimpleNamespace(get_select_options=_options)
        with patch.object(entity_search_controller, "get_entity_search_handler", return_value=handler):
            app.run()
            app.selectbox[0].select("Alice").run()
            self.assertNotIn("test_center", app.session_state)
            app.button[0].click().run()
            self.assertEqual(app.session_state["test_center"], "person0001")
            app.session_state["person_selector_filter_test_center_gender"] = "men"
            app.run()
            self.assertIsNone(app.selectbox[0].value)
            self.assertTrue(app.button[0].disabled)
            self.assertEqual(app.session_state["test_center"], "person0001")
            self.assertFalse(app.exception)

    def test_duplicate_labels_remain_disambiguated(self):
        options = _options()
        options[1].display_en_name = "Alice"
        self.assertEqual(renderers._unique_option_labels(options), ["Alice (#0001)", "Alice (#0002)"])


if __name__ == "__main__":
    unittest.main()
