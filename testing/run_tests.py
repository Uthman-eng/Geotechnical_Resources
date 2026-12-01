"""
Checks that the scripts run and that their results make sense.

Usage:
    1. python testing/run_tests.py          offline checks
    2. python testing/run_tests.py --live   also checks the BGS API and web links

Needs Python 3.10+. Run before every commit. Uses fictional data in testing/data/ only.
AutoCAD is replaced by a fake one, so real drawing still needs a check in AutoCAD.
"""

import ast
import contextlib
import io
import json
import os
import re
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import pyproj  # noqa: F401 - load before sys.modules is patched below

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "testing" / "data"
SCRIPTS = sorted((ROOT / "scripts").rglob("*.py"))
LIVE = "--live" in sys.argv

for folder in {p.parent for p in SCRIPTS}:
    sys.path.insert(0, str(folder))

# Import name -> pip name, where they differ
PIP_NAMES = {"python_ags4": "python-ags4"}


def quiet(func, *args):
    """Run func and return (result, printed text)."""
    text = io.StringIO()
    with contextlib.redirect_stdout(text):
        result = func(*args)
    return result, text.getvalue()


class TestCoordinates(unittest.TestCase):
    # Published by BGS for borehole SK37NE1: lon, lat, easting, northing
    BGS = (-1.4266302478, 53.2777112906, 438330.0, 375790.0)

    def test_matches_bgs_published_position(self):
        from pyproj import Transformer

        lon, lat, e, n = self.BGS
        x, y = Transformer.from_crs("EPSG:4326", "EPSG:27700", always_xy=True).transform(lon, lat)
        self.assertLess(((x - e) ** 2 + (y - n) ** 2) ** 0.5, 5)  # metres

    def test_kml(self):
        import kml_to_csv

        df, _ = quiet(kml_to_csv.kml_to_points_dataframe, str(DATA / "sample_locations.kml"))
        self.assertEqual(list(df["Name"]), ["BH01", "BH02", "BH03", "TP01", "TP02"])  # both folders
        self.assertEqual(set(df["folder"]), {"Boreholes", "Trial Pits"})
        self.assertTrue(df["easting"].between(438000, 438400).all())
        self.assertTrue(df["northing"].between(375900, 376200).all())
        self.assertTrue(df["lat"].between(53, 54).all())  # lat/lon not swapped


class FakeEntity:
    def __init__(self):
        self.Layer = None
        self.tag = types.SimpleNamespace(TagString="BH_No", TextString="")

    def GetAttributes(self):
        return [self.tag]


class FakeModel:
    def __init__(self):
        self.circles, self.texts, self.blocks = [], [], []

    def AddCircle(self, centre, radius):
        self.circles.append((centre, radius, FakeEntity()))
        return self.circles[-1][-1]

    def AddText(self, text, point, height):
        self.texts.append((text, point, FakeEntity()))
        return self.texts[-1][-1]

    def InsertBlock(self, centre, name, *scale_rotation):
        self.blocks.append((centre, name, FakeEntity()))
        return self.blocks[-1][-1]


class TestAutocadPlotting(unittest.TestCase):
    def setUp(self):
        import plot_points_to_autocad as plot

        self.plot = plot
        fake = types.SimpleNamespace(APoint=lambda x, y, z=0: (x, y, z))
        for patch in (
            mock.patch.dict(sys.modules, {"pyautocad": fake}),
            mock.patch.multiple(plot, NAME_COLUMN="Name", X_COLUMN="easting", Y_COLUMN="northing",
                                INPUT_CRS="EPSG:27700", DRAWING_CRS="EPSG:27700", DRY_RUN=False,
                                DRAW_CIRCLE=True, DRAW_TEXT=True, INSERT_BLOCK=True,
                                LAYER_NAME="TEST", TEXT_OFFSET=(1.5, 1.5)),
        ):
            patch.start()
            self.addCleanup(patch.stop)

    def test_draws_every_point_in_the_right_place(self):
        names, xs, ys = self.plot.load_points(DATA / "sample_points_bng.csv")
        model, doc = FakeModel(), mock.MagicMock()
        errors, _ = quiet(self.plot.plot_points, names, xs, ys, doc, model)
        self.assertEqual(errors, 0)
        self.assertEqual([len(model.circles), len(model.texts), len(model.blocks)], [5, 5, 5])
        self.assertEqual(model.circles[0][0], (438103.276, 376042.819, 0))
        self.assertEqual(model.texts[0][0], "BH01")
        self.assertAlmostEqual(model.texts[0][1][0], 438103.276 + 1.5)
        self.assertEqual([b[2].tag.TextString for b in model.blocks], list(names))
        self.assertEqual({c[2].Layer for c in model.circles}, {"TEST"})

    def test_dry_run_draws_nothing(self):
        self.plot.DRY_RUN = True
        model = FakeModel()
        quiet(self.plot.plot_points, ["BH01"], [1.0], [2.0], None, model)
        self.assertEqual(model.circles, [])

    def test_latlon_csv_gives_same_points_as_bng_csv(self):
        _, e, n = self.plot.load_points(DATA / "sample_points_bng.csv")
        self.plot.X_COLUMN, self.plot.Y_COLUMN, self.plot.INPUT_CRS = "lon", "lat", "EPSG:4326"
        _, x, y = self.plot.load_points(DATA / "sample_points_latlon.csv")
        for a, b in zip([*e, *n], [*x, *y]):
            self.assertAlmostEqual(a, b, delta=5)  # 5 m allows for with/without OSTN15

    def test_template_loads(self):
        names, _, _ = self.plot.load_points(ROOT / "scripts/autocad-plotting/templates/points_template.csv")
        self.assertGreater(len(names), 0)

    def test_wrong_column_is_reported(self):
        self.plot.X_COLUMN = "wrong"
        with self.assertRaisesRegex(KeyError, "wrong"):
            self.plot.load_points(DATA / "sample_points_bng.csv")


class TestAgs(unittest.TestCase):
    def test_summary(self):
        import ags_summary

        with mock.patch.object(ags_summary, "AGS_FILE", str(DATA / "sample.ags")):
            _, text = quiet(ags_summary.main)
        for group, rows in {"LOCA": 4, "GEOL": 11, "ISPT": 13}.items():
            self.assertRegex(text, rf"{group}\s+{rows} rows")
        self.assertIn("GEOL_DESC", text)
        self.assertRegex(text, r"WSTD - Water strikes =+\nnot in file")

    def test_sample_data_makes_sense(self):
        from python_ags4 import AGS4

        tables, _ = AGS4.AGS4_to_dataframe(str(DATA / "sample.ags"))
        geol = AGS4.convert_to_numeric(tables["GEOL"])
        loca = AGS4.convert_to_numeric(tables["LOCA"]).set_index("LOCA_ID")
        self.assertTrue((geol["GEOL_BASE"] > geol["GEOL_TOP"]).all())
        for hole, layers in geol.groupby("LOCA_ID"):
            self.assertEqual(layers["GEOL_BASE"].max(), loca.loc[hole, "LOCA_FDEP"])
            self.assertEqual(list(layers["GEOL_TOP"])[1:], list(layers["GEOL_BASE"])[:-1])  # no gaps


class TestBgs(unittest.TestCase):
    def setUp(self):
        import bgs_borehole_search as bgs

        self.bgs = bgs

    def test_area_contains_known_borehole(self):
        west, south, east, north = self.bgs.bbox_to_wgs84((437500, 375000, 439000, 376500), "EPSG:27700")
        lon, lat, _, _ = TestCoordinates.BGS
        self.assertTrue(west < lon < east and south < lat < north)

    def test_gets_every_page(self):
        pages = [{"features": [1, 2], "numberMatched": 3}, {"features": [3], "numberMatched": 3}]
        with mock.patch.object(self.bgs, "fetch_json", side_effect=pages) as fetch:
            found, _ = quiet(self.bgs.search_collection, "test", (0, 0, 1, 1))
        self.assertEqual(found, [1, 2, 3])
        self.assertIn("offset=2", fetch.call_args[0][0])

    def test_downloads_only_real_scans(self):
        rows = [{"reference": "A1/E", "name": "X", "bgs_id": 1.0, "scan_url": "https://example.com/1"},
                {"reference": "A2", "name": "Y", "bgs_id": 2.0, "scan_url": "Not Available"},
                {"reference": "A3", "name": "Z", "bgs_id": 3.0, "scan_url": None}]
        with tempfile.TemporaryDirectory() as tmp, \
                mock.patch.object(self.bgs, "DELAY_SECONDS", 0), \
                mock.patch.object(self.bgs, "download_pdf") as download:
            found, _ = quiet(self.bgs.download_scans, rows, Path(tmp))
        self.assertEqual(download.call_count, 1)
        self.assertEqual([p.name for _, p in found], ["A1_E_1.pdf"])

    def test_merge_counts_only_good_pdfs(self):
        from pypdf import PdfReader, PdfWriter

        with tempfile.TemporaryDirectory() as tmp:
            good, bad, out = (Path(tmp) / n for n in ("good.pdf", "bad.pdf", "out.pdf"))
            writer = PdfWriter()
            writer.add_blank_page(100, 100)
            writer.write(str(good))
            bad.write_text("not a pdf")
            _, text = quiet(self.bgs.merge_pdfs, [("BH1", good), ("BH2", bad)], out)
            self.assertIn("merged 1 logs", text)
            self.assertEqual([o.title for o in PdfReader(str(out)).outline], ["BH1"])

    def test_links_file(self):
        import download_pdfs

        links = download_pdfs.read_links(ROOT / "scripts/bgs-data/templates/links_template.txt")
        self.assertTrue(links and all(x.startswith("http") for x in links))
        resp = types.SimpleNamespace(headers={"Content-Disposition": 'inline; filename="BGS 1 (A/B).pdf"'})
        self.assertEqual(download_pdfs.filename_for("https://x.com/1", resp, 1), "BGS 1 (A_B).pdf")


class TestRepo(unittest.TestCase):
    def test_every_script_has_the_standard_layout(self):
        for path in SCRIPTS:
            with self.subTest(path.name):
                source = path.read_text(encoding="utf-8")
                doc = ast.get_docstring(ast.parse(source)) or ""
                self.assertIn("Status:", doc)
                self.assertIn("Reviewed by:", doc)
                if path.name != "check_autocad_connection.py":  # nothing to set
                    self.assertIn(" SETTINGS ", source)

    def test_libraries_are_in_requirements(self):
        """A new library must be agreed first, then added to requirements.txt."""
        allowed = (ROOT / "requirements.txt").read_text()
        local = {p.stem for p in SCRIPTS}
        for path in SCRIPTS:
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
                names = [a.name for a in node.names] if isinstance(node, ast.Import) else \
                        [node.module or ""] if isinstance(node, ast.ImportFrom) else []
                for name in (n.split(".")[0] for n in names):
                    if name not in sys.stdlib_module_names and name not in local:
                        self.assertRegex(allowed, rf"\b{re.escape(PIP_NAMES.get(name, name))}\b", path.name)

    def links(self):
        pages = [p for p in ROOT.rglob("*.md") if p.name not in ("CLAUDE.md", "feature.md")]
        for page in pages + list((ROOT / "scripts").rglob("*.ipynb")):
            text = page.read_text(encoding="utf-8")
            if page.suffix == ".ipynb":
                text = "\n".join("".join(c["source"]) for c in json.loads(text)["cells"]
                                 if c["cell_type"] == "markdown")
            found = re.findall(r"\]\(([^)\s]+)\)", text) + re.findall(r"^\[[^\]]+\]: (\S+)", text, re.M)
            for used in re.findall(r"\]\[(\d+)\]", text):
                self.assertRegex(text, rf"(?m)^\[{used}\]: ", f"{page.name}: reference {used} missing")
            for link in found:
                yield page, link

    def test_local_links(self):
        for page, link in self.links():
            if not link.startswith(("http", "#")):
                self.assertTrue((page.parent / link.split("#")[0]).exists(), f"{page.name}: {link}")

    @unittest.skipUnless(LIVE, "needs --live")
    def test_live_web_links(self):
        for url in sorted({x for _, x in self.links() if x.startswith("http")}):
            with self.subTest(url):
                try:
                    status = urlopen(Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=30).status
                except HTTPError as e:
                    status = e.code
                self.assertNotIn(status, (404, 410))

    @unittest.skipUnless(LIVE, "needs --live")
    def test_live_bgs_search(self):
        import bgs_borehole_search as bgs

        bbox = bgs.bbox_to_wgs84((437500, 375000, 439000, 376500), "EPSG:27700")
        rows, _ = quiet(lambda: [bgs.flatten(f) for f in bgs.search_collection("onshoreboreholeindex", bbox)])
        known = [r for r in rows if r["reference"] == "SK37NE1"]
        self.assertEqual(len(known), 1)
        self.assertEqual((known[0]["easting"], known[0]["northing"]), (438330, 375790))
        self.assertTrue(set(bgs.SOBI_FIELDS) <= set(rows[0]))
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "scan.pdf"
            bgs.download_pdf(known[0]["scan_url"], path)
            self.assertEqual(path.read_bytes()[:4], b"%PDF")


if __name__ == "__main__":
    os.chdir(ROOT)
    unittest.main(argv=[sys.argv[0], "-v"])
