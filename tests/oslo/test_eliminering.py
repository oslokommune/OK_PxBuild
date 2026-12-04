"""ELIMINATION fra `eliminationPossible` og `eliminationCode`, paa kodede og tekstdimensjoner.

Foer rettingen sto det `if not n_var.elimination_possible:` i `from_pxmetadata_file.py`.
`elimination_possible` er en metode paa begge dimensjonstypene, og `not` paa et
metodeobjekt er alltid usant. Grenen som skriver `NO`, ble derfor aldri kjoert, og hver
dimensjon uten `eliminationCode` fikk `ELIMINATION=YES`, ogsaa naar inndata sa
`eliminationPossible: false`. I PxWeb betyr `YES` at verdiene summeres naar dimensjonen
velges bort, ogsaa naar de er andeler.

Regelen etter rettingen, for begge dimensjonstypene:

| eliminationPossible | eliminationCode | ELIMINATION |
|---|---|---|
| false               | (ingen)         | NO          |
| true                | (ingen)         | YES         |
| true                | en kode         | etiketten til koden |

Tabellen er syntetisk og bygges i `tmp_path`: en kodet dimensjon der kode og etikett er
ulike, en tekstdimensjon, tid og ett maaltall.
"""
import csv
import itertools
import json
import re


import pxbuild

TABELL = "T2"
REGION = {"00": "Hele landet", "01": "Nord", "02": "Vest"}
KJONN = ["Begge kjønn", "Kvinner", "Menn"]
AAR = ["2023", "2024"]


def _bygg(tmp_path, *, region_mulig, region_kode=None, kjonn_mulig, kjonn_kode=None):
    """Skriv tabellen, bygg den og returner .px-fila som tekst."""
    fx = tmp_path / "fx"
    (fx / "pxcodes").mkdir(parents=True)
    out = tmp_path / "out"
    out.mkdir()

    with open(fx / "data.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["region", "kjonn", "aar", "antall"])
        for i, (r, k, a) in enumerate(itertools.product(REGION, KJONN, AAR)):
            w.writerow([r, k, a, 100 + i])

    pxcodes = {
        "id": f"{TABELL}_region",
        "sortValueitemsOn": "rank",
        "label": {"no": "region"},
        "valueitems": [{"code": kode, "label": {"no": navn}, "rank": {"no": f"{i:04d}"}}
                       for i, (kode, navn) in enumerate(REGION.items())],
        "eliminationPossible": region_mulig,
        "eliminationCode": region_kode,
    }
    (fx / "pxcodes" / f"{TABELL}_region.json").write_text(
        json.dumps(pxcodes, ensure_ascii=False), encoding="utf-8")

    kjonn = {"columnName": "kjonn", "code": "kjonn", "label": {"no": "kjønn"}}
    if kjonn_mulig is not None:
        kjonn["eliminationPossible"] = kjonn_mulig
    if kjonn_kode is not None:
        kjonn["eliminationCode"] = kjonn_kode
    meta = {"dataset": {
        "tableId": TABELL,
        "dataFile": "data.csv",
        "baseTitle": {"no": "Syntetisk tabell"},
        "title": {"no": "Syntetisk tabell"},
        "searchKeywords": {"no": []},
        "timeDimension": {"columnName": "aar", "timePeriodFormat": "åååå",
                          "label": {"no": "år"}},
        "codedDimensions": [{"columnName": "region", "code": "region",
                             "codelistId": f"{TABELL}_region", "label": {"no": "region"}}],
        "dimensions": [kjonn],
        "measurements": [
            {"columnName": "antall", "code": "Antall", "showDecimals": 0,
             "aggregationAllowed": True, "label": {"no": "antall"},
             "unitOfMeasure": {"no": "personer"}},
        ],
    }}
    (fx / f"pxmetadata_{TABELL}.json").write_text(
        json.dumps(meta, ensure_ascii=False), encoding="utf-8")

    config = {
        "admin": {
            "validLanguages": ["no"],
            "buildMultilingualFiles": False,
            "theWordAnd": {"no": "og"},
            "theWordBy": {"no": "etter"},
            "pxMetadataResource": {"adressFormat": f"{fx.as_posix()}/pxmetadata_{{id}}.json"},
            "pxStatisticsResource": {"adressFormat": f"{fx.as_posix()}/pxstatistics_{{id}}.json"},
            "pxCodesResource": {"adressFormat": f"{fx.as_posix()}/pxcodes/{{id}}.json"},
            "pxDataResource": {"adressFormat": f"{fx.as_posix()}/{{id}}"},
            "outputDestination": {"pxFolderFormat": out.as_posix(),
                                  "aggFolderFormat": out.as_posix()},
            "skipCreationDate": True,
        },
        "charset": "ANSI",
        "axisVersion": "2013",
        "codePage": "windows-1252",
        "contvariable": {"no": "statistikkvariabel"},
        "contvariableCode": "ContentsCode",
        "timevariableCode": "Tid",
        "source": {"no": "Kilde"},
    }
    config_sti = tmp_path / "config.json"
    config_sti.write_text(json.dumps(config, ensure_ascii=False), encoding="utf-8")

    pxbuild.LoadFromPxmetadata(TABELL, str(config_sti))
    return (out / f"tab_{TABELL}_no.px").read_text(encoding="cp1252")


class TestKodetDimensjon:

    def test_ikke_mulig_gir_no(self, tmp_path):
        px = _bygg(tmp_path, region_mulig=False, kjonn_mulig=True)
        assert 'ELIMINATION("region")=NO;' in px

    def test_mulig_uten_kode_gir_yes(self, tmp_path):
        px = _bygg(tmp_path, region_mulig=True, kjonn_mulig=True)
        assert 'ELIMINATION("region")=YES;' in px

    def test_mulig_med_kode_gir_etiketten(self, tmp_path):
        px = _bygg(tmp_path, region_mulig=True, region_kode="00", kjonn_mulig=True)
        assert 'ELIMINATION("region")="Hele landet";' in px


class TestTekstdimensjon:

    def test_ikke_mulig_gir_no(self, tmp_path):
        px = _bygg(tmp_path, region_mulig=True, kjonn_mulig=False)
        assert 'ELIMINATION("kjønn")=NO;' in px

    def test_mulig_uten_kode_gir_yes(self, tmp_path):
        px = _bygg(tmp_path, region_mulig=True, kjonn_mulig=True)
        assert 'ELIMINATION("kjønn")=YES;' in px

    def test_mulig_med_kode_gir_etiketten(self, tmp_path):
        px = _bygg(tmp_path, region_mulig=True, kjonn_mulig=True, kjonn_kode="Begge kjønn")
        assert 'ELIMINATION("kjønn")="Begge kjønn";' in px

    def test_uten_feltet_gir_no(self, tmp_path):
        # `eliminationPossible` er valgfritt for en tekstdimensjon, med `false` som standard.
        px = _bygg(tmp_path, region_mulig=True, kjonn_mulig=None)
        assert 'ELIMINATION("kjønn")=NO;' in px


def test_ingen_yes_naar_ingen_dimensjon_kan_elimineres(tmp_path):
    """Begge dimensjonene faar NO, og ingen ELIMINATION=YES staar igjen i fila."""
    px = _bygg(tmp_path, region_mulig=False, kjonn_mulig=False)
    assert 'ELIMINATION("region")=NO;' in px
    assert 'ELIMINATION("kjønn")=NO;' in px
    assert not re.search(r'^ELIMINATION\("[^"]*"\)=YES;', px, re.M)
