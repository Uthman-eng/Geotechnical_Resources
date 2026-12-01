[← Back to main README](../README.md)

# Python libraries for geotechnical engineering / engineering geology

Short notes and starter snippets for each library. The official documentation is very good, so for full details follow the links. Most of these work alongside the standard data libraries (`numpy`, `pandas`, `matplotlib`).

## Coordinate conversion: pyproj [\[1\]][1]

Converts between coordinate systems, e.g. lat/long ↔ British National Grid eastings/northings.

```python
from pyproj import Transformer

# lat/long (WGS84) -> eastings/northings (British National Grid)
t = Transformer.from_crs("EPSG:4326", "EPSG:27700", always_xy=True)
easting, northing = t.transform(lon, lat)       # note: longitude first

# and back again
t_back = Transformer.from_crs("EPSG:27700", "EPSG:4326", always_xy=True)
lon, lat = t_back.transform(easting, northing)
```

- Use `always_xy=True` so the order is always (x, y) = (longitude, latitude) or (easting, northing). Without it, the axis order changes between coordinate systems and is easy to get wrong.
- By default pyproj doesn't have the OSTN15 grid, and results were **2-4 m out** at five GB test points. To use it (downloads when needed): `pyproj.network.set_network_enabled(True)`, run **before** creating the Transformer.
- Rounding coordinates (fewer decimal places) also adds small errors.

## Geospatial data / Google Earth: GeoPandas [\[2\]][2]

Reads and writes KML, shapefiles, GeoJSON, GeoPackage, etc. into a pandas-like table with a geometry column. Google Earth files must be `.kml`, not `.kmz` (a `.kmz` is a zipped `.kml`).

```python
import geopandas as gpd

gi = gpd.read_file("GI_Data.kml")            # reads the FIRST folder only
layers = gpd.list_layers("GI_Data.kml")      # list all folders in the file

print("Rows & columns:", gi.shape)
print("Columns:", list(gi.columns))
print(gi.isnull().sum())

gi_bng = gi.to_crs("EPSG:27700")             # convert the whole layer to BNG
```

Full example: [`kml_to_csv.py`](../scripts/autocad-plotting/kml_to_csv.py)

## AGS data: python-ags4 [\[3\]][3] (source [\[4\]][4])

Reads AGS4 files into clean pandas tables without OpenGround or gINT. It can also check files against the AGS rules and write AGS files.

```python
from python_ags4 import AGS4

tables, headings = AGS4.AGS4_to_dataframe("data.ags")
loca = AGS4.convert_to_numeric(tables["LOCA"])   # drops UNIT/TYPE rows, makes numbers numeric

errors = AGS4.check_file("data.ags")             # AGS4 rule checker
```

Full example: [`ags_summary.py`](../scripts/ags-analysis/ags_summary.py). AGS format: AGS4 data format standard [\[5\]][5]

## AutoCAD: pyautocad [\[6\]][6]

Controls a running AutoCAD (Windows, full AutoCAD, not LT) from Python. Reference: AutoCAD ActiveX documentation [\[7\]][7]. The connection can sometimes be unreliable, so wrap calls in `try/except`.

```python
from pyautocad import Autocad, APoint

acad = Autocad(create_if_not_exists=False)   # use the AutoCAD that's already open
model = acad.ActiveDocument.ModelSpace
model.AddCircle(APoint(438100, 376040), 1.0)
model.AddText("BH01", APoint(438101.5, 376041.5), 2.5)
```

Connection test: [`check_autocad_connection.py`](../scripts/autocad-plotting/check_autocad_connection.py)

## Other useful libraries

| Library | Use |
|---|---|
| ezdxf [\[8\]][8] | Writes DXF drawings **without AutoCAD** (works on Mac/Linux, no COM issues) |
| simplekml [\[9\]][9] | Creates KML files, e.g. to view BGS boreholes or GI locations in Google Earth |
| folium [\[10\]][10] | Interactive web maps (HTML) of site data |
| groundhog [\[11\]][11] | Geotechnical calculations and correlations library |
| openpyxl [\[12\]][12] | Reads and writes Excel files (used by `pandas.to_excel`) |

## References

1. [pyproj documentation][1]
2. [GeoPandas documentation][2]
3. [python-ags4 on PyPI][3]
4. [python-ags4 source and documentation][4]
5. [AGS4 data format standard][5]
6. [pyautocad documentation][6]
7. [AutoCAD developer documentation][7]
8. [ezdxf documentation][8]
9. [simplekml documentation][9]
10. [folium documentation][10]
11. [groundhog documentation][11]
12. [openpyxl documentation][12]

[1]: https://pyproj4.github.io/pyproj/stable/
[2]: https://geopandas.org/
[3]: https://pypi.org/project/python-ags4/
[4]: https://gitlab.com/ags-data-format-wg/ags-python-library
[5]: https://www.ags.org.uk/data-format/ags4-data-format/
[6]: https://pyautocad.readthedocs.io/
[7]: https://help.autodesk.com/view/OARX/2025/ENU/
[8]: https://ezdxf.readthedocs.io/
[9]: https://simplekml.readthedocs.io/
[10]: https://python-visualization.github.io/folium/
[11]: https://groundhog.readthedocs.io/
[12]: https://openpyxl.readthedocs.io/
