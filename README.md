# Geotechnical Resources

A quick scripting and resource library of digital tools for ground engineering (GE) practitioners: APIs, data sources, Python libraries and short scripts. UK-focused.

Basic knowledge of Python and the terminal is helpful.

## APIs and data

| Resource | What you get |
|---|---|
| BGS OGC API [\[1\]][1] ([guide](resources/bgs-api.md)) | Boreholes, AGS index, geology, landslides, mine plans |
| BGS GeoIndex [\[2\]][2] | Map viewer: boreholes, geology and other layers |
| BGS Geology Viewer [\[3\]][3] | Map viewer: bedrock and superficial geology |
| DEFRA Survey Data [\[4\]][4] | LiDAR for England |
| AGS4 data format [\[5\]][5] | Meaning of every AGS group and heading |
| Grid Reference Finder [\[6\]][6] | Quick coordinate checks |

**Quick start:** open this in a browser to download BGS borehole records as a CSV. Change the `bbox` (west, south, east, north in lat/long) to your area.

```
https://ogcapi.bgs.ac.uk/collections/onshoreboreholeindex/items?f=csv&limit=100&bbox=-1.47,53.27,-1.37,53.29
```

## Python libraries

Short examples are in [Python libraries](resources/python-libraries.md).

| Task | Library |
|---|---|
| Convert coordinates | pyproj [\[7\]][7] |
| Google Earth (KML) and GIS data | GeoPandas [\[8\]][8] |
| AGS data | python-ags4 [\[9\]][9] |
| AutoCAD (Windows) | pyautocad [\[10\]][10], AutoCAD docs [\[11\]][11] |
| DXF, KML output, web maps, geotechnical calcs, Excel | [Other libraries](resources/python-libraries.md#other-useful-libraries) |

## Script library

Instructions are at the top of each script. Change the values marked `# <--` in the **SETTINGS block** to your project needs.

| Script | What it does |
|---|---|
| [bgs_borehole_search.py](scripts/bgs-data/bgs_borehole_search.py) | Site area -> BGS borehole list and logs as one PDF |
| [download_pdfs.py](scripts/bgs-data/download_pdfs.py) | List of links -> PDFs |
| [kml_to_csv.py](scripts/autocad-plotting/kml_to_csv.py) | Google Earth KML -> CSV with eastings/northings |
| [plot_points_to_autocad.py](scripts/autocad-plotting/plot_points_to_autocad.py) | CSV of coordinates -> AutoCAD |
| [check_autocad_connection.py](scripts/autocad-plotting/check_autocad_connection.py) | Test the Python to AutoCAD connection |
| [ags_summary.py](scripts/ags-analysis/ags_summary.py) | AGS4 file -> groups and a preview of the key data |

Blank templates to fill in: [points CSV](scripts/autocad-plotting/templates/points_template.csv) (opens in Excel), [links list](scripts/bgs-data/templates/links_template.txt).

To run a script, install Python [\[12\]][12] 3.9 or newer and download this repo, then:

```bash
pip install -r requirements.txt
cd scripts/bgs-data
python bgs_borehole_search.py
```

## Testing

[run_tests.py](testing/run_tests.py) checks that the scripts run and their results make sense, using fictional data. It needs Python 3.10 or newer.

```bash
python testing/run_tests.py
```

## Plans

- More scripts for routine desk study and GI tasks
- More AGS analysis, e.g. lab test results
- More APIs, libraries and data sources

## How this was made

A mix of my own work and AI. The ideas, original notes and first versions of most scripts are mine, based on tools I have used in practice. Claude Code was used to restructure and extend them, tidy the documentation and write the tests. It also wrote `bgs_borehole_search.py` and `ags_summary.py` from my API notes and AGS notebook.

## Disclaimer

These tools are provided 'as-is' and are not checked or certified software. **Always check the outputs** against the original data. Third-party data (e.g. BGS) remains subject to its owner's terms.

[MIT licence](LICENSE)

## References

1. [BGS OGC API: list of collections][1]
2. [BGS GeoIndex Onshore][2]
3. [BGS Geology Viewer][3]
4. [DEFRA Survey Data][4]
5. [AGS4 data format standard][5]
6. [Grid Reference Finder][6]
7. [pyproj documentation][7]
8. [GeoPandas documentation][8]
9. [python-ags4 source and documentation][9]
10. [pyautocad documentation][10]
11. [AutoCAD developer documentation][11]
12. [Python downloads][12]

[1]: https://ogcapi.bgs.ac.uk/collections
[2]: https://www.bgs.ac.uk/map-viewers/geoindex-onshore/
[3]: https://www.bgs.ac.uk/map-viewers/bgs-geology-viewer/
[4]: https://environment.data.gov.uk/survey
[5]: https://www.ags.org.uk/data-format/ags4-data-format/
[6]: https://gridreferencefinder.com/
[7]: https://pyproj4.github.io/pyproj/stable/
[8]: https://geopandas.org/
[9]: https://gitlab.com/ags-data-format-wg/ags-python-library
[10]: https://pyautocad.readthedocs.io/
[11]: https://help.autodesk.com/view/OARX/2025/ENU/
[12]: https://www.python.org/downloads/
