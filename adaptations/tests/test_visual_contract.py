from copy import deepcopy
from django.core.exceptions import ValidationError
from django.test import SimpleTestCase
from adaptations.schemas import validate_activity_content
from adaptations.services.evaluation import public_content
from .content_fixtures import activity_content


def tokens(count=3, **changes):
    return {"kind":"tokens","count":count,"shape":"circle","layout":"row",
        "description":"Fichas circulares para observar.",**changes}


class VisualContractTests(SimpleTestCase):
    def test_four_formats_and_legacy_remain_valid(self):
        for kind in ("relacionar","clasificar","elegir","ordenar"):
            original=activity_content(kind)
            self.assertEqual(validate_activity_content(original)["schema_version"],1)
            content=deepcopy(original);content["schema_version"]=2
            content["items"][0]["visual"]=tokens()
            saved=validate_activity_content(content)
            self.assertEqual(saved["items"][0]["visual"]["count"],3)
            self.assertEqual(public_content(saved)["items"][0]["visual"]["count"],3)
            for key in ("solution_pairs","solution_categories","correct_order","correct_option_id"):
                self.assertNotIn(key,public_content(saved)["items"][0])

    def test_bad_counts_positions_and_references_fail(self):
        invalid=[tokens(-1),tokens(65),tokens(2,layout="grid",rows=1,columns=1),
            tokens(2,layout="positions",positions=[{"row":0,"column":0},{"row":0,"column":0}]),
            {"kind":"image","resource_key":"ajeno","description":"Figura."},
            {"kind":"tokens","count":True,"description":"Figura."}]
        for visual in invalid:
            with self.subTest(visual=visual),self.assertRaises(ValidationError):
                data=activity_content();data["schema_version"]=2;data["items"][0]["visual"]=visual
                validate_activity_content(data)

    def test_hollow_square_has_eight_positions_not_nine(self):
        cells=[{"row":r,"column":c} for r in range(3) for c in range(3) if (r,c)!=(1,1)]
        data=activity_content();data["schema_version"]=2
        data["items"][0]["visual"]=tokens(8,layout="positions",rows=3,columns=3,positions=cells)
        result=validate_activity_content(data)
        self.assertEqual(len(result["items"][0]["visual"]["positions"]),8)
