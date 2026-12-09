import unittest

from backend.db.data_names.Parashot import parasha_component_for_segment_refs
from backend.models_db.Enums import SourceType
from backend.models_db.SourceClasses.SourceClass import SourceClass
from backend_pipeline.data_pipeline.one_time_scripts.plan_tanakh_parasha_keys import plan_keys


class ParashaKeyTests(unittest.TestCase):
    def test_inclusive_cross_boundary_and_non_torah(self):
        self.assertEqual(parasha_component_for_segment_refs(["Genesis 6:8", "Genesis 6:9"]),
                         "Bereshit+Noach")
        self.assertEqual(parasha_component_for_segment_refs(["Joshua 1:1"]), "0")
        with self.assertRaises(ValueError):
            parasha_component_for_segment_refs(["Genesis 6:0"])

    def test_key_compatibility_and_order_validation(self):
        key = SourceClass.get_key_from_parasha_details(SourceType.TN, "Genesis", "Bereshit+Noach", "6:8-9")
        source = SourceClass(key)
        self.assertEqual(source.get_chapter(), 0)
        self.assertEqual(source.get_parasha(), "Bereshit+Noach")
        self.assertEqual(source.get_section(), "6:8-9")
        self.assertEqual(SourceClass("TN_Genesis_0_1:1").get_parasha(), "0")
        with self.assertRaises(ValueError):
            SourceClass.get_key_from_parasha_details(SourceType.TN, "Genesis", "Noach+Bereshit", "6:8-9")

    def test_inventory_and_collisions_are_checked(self):
        row = {"key": "TN_Genesis_0_6:8-9", "ref_list": ["Genesis 6:8", "Genesis 6:9"]}
        plan = plan_keys([row], [row["key"]])
        self.assertEqual(plan["mapping"][0]["new"], "TN_Genesis_Bereshit+Noach_6:8-9")
        with self.assertRaisesRegex(ValueError, "same TN keys"):
            plan_keys([row], [row["key"], "TN_Genesis_0_1:1"])
        other = {"key": "TN_Genesis_Bereshit+Noach_6:8-9", "ref_list": row["ref_list"]}
        with self.assertRaisesRegex(ValueError, "same target"):
            plan_keys([row, other], [row["key"], other["key"]])

    def test_unknown_refs_are_reported(self):
        key = "TN_Genesis_0_1"
        result = plan_keys([{"key": key}], [key])
        self.assertEqual(result["unresolved"][0]["key"], key)


if __name__ == "__main__":
    unittest.main()
