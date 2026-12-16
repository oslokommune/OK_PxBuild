"""dataset.stubOrder: which dimensions are in STUB, and in which order.

Without the field the file is unchanged: `timeDimension.axis` decides the side of the time
dimension, and coded dimensions come before uncoded ones. With the field, STUB is the codes in
the list and HEADING is the rest.

The table is synthetic and built in `tmp_path`: one coded dimension, one uncoded, time and two
measurements. Every cell has its own number, so a cell that ends up at the wrong coordinate is
seen.
"""
import csv
import itertools
import json
import re

import pytest

import pxbuild

REGION = {"01": "North", "02": "West", "03": "East"}
SEX = ["Men", "Women"]
YEARS = ["2022", "2023", "2024"]
MEASURES = {"Count": "count", "Share": "share"}

LABEL = {"region": "region", "sex": "sex", "ContentsCode": "contents", "Time": "year"}
VALUES = {"region": list(REGION.values()), "sex": SEX, "contents": list(MEASURES.values()), "year": YEARS}


def _number(region, sex, year, measure):
    """The value of one cell, from its labels."""
    return (
        1000 * (1 + VALUES["region"].index(region))
        + 100 * SEX.index(sex)
        + 10 * YEARS.index(year)
        + VALUES["contents"].index(measure)
    )


def _build(tmp_path, *, axis=None, **dataset):
    fx = tmp_path / "fx"
    (fx / "pxcodes").mkdir(parents=True)
    out = tmp_path / "out"
    out.mkdir()

    with open(fx / "data.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["region", "sex", "year", *MEASURES.values()])
        for code, s, y in itertools.product(REGION, SEX, YEARS):
            w.writerow([code, s, y, *(_number(REGION[code], s, y, m) for m in MEASURES.values())])

    (fx / "pxcodes" / "region.json").write_text(
        json.dumps(
            {
                "id": "region",
                "sortValueitemsOn": "code",
                "label": {"en": "region"},
                "valueitems": [{"code": c, "label": {"en": lab}} for c, lab in REGION.items()],
                "eliminationPossible": False,
            }
        ),
        encoding="utf-8",
    )
    meta = {
        "tableId": "T1",
        "dataFile": "data.csv",
        "baseTitle": {"en": "Synthetic table"},
        "title": {"en": "Synthetic table"},
        "searchKeywords": {"en": []},
        "timeDimension": {"columnName": "year", "timePeriodFormat": "yyyy", "label": {"en": "year"}},
        "codedDimensions": [
            {"columnName": "region", "code": "region", "codelistId": "region", "label": {"en": "region"}}
        ],
        "dimensions": [{"columnName": "sex", "code": "sex", "label": {"en": "sex"}}],
        "measurements": [
            {
                "columnName": col,
                "code": code,
                "showDecimals": 0,
                "aggregationAllowed": True,
                "label": {"en": col},
                "unitOfMeasure": {"en": "number"},
            }
            for code, col in MEASURES.items()
        ],
        **dataset,
    }
    if axis:
        meta["timeDimension"]["axis"] = axis
    (fx / "pxmetadata_T1.json").write_text(json.dumps({"dataset": meta}), encoding="utf-8")
    config = {
        "admin": {
            "validLanguages": ["en"],
            "buildMultilingualFiles": False,
            "theWordAnd": {"en": "and"},
            "theWordBy": {"en": "by"},
            "pxMetadataResource": {"adressFormat": f"{fx.as_posix()}/pxmetadata_{{id}}.json"},
            "pxStatisticsResource": {"adressFormat": f"{fx.as_posix()}/pxstatistics_{{id}}.json"},
            "pxCodesResource": {"adressFormat": f"{fx.as_posix()}/pxcodes/{{id}}.json"},
            "pxDataResource": {"adressFormat": f"{fx.as_posix()}/{{id}}"},
            "outputDestination": {"pxFolderFormat": out.as_posix(), "aggFolderFormat": out.as_posix()},
            "skipCreationDate": True,
        },
        "charset": "ANSI",
        "axisVersion": "2013",
        "codePage": "windows-1252",
        "contvariable": {"en": "contents"},
        "contvariableCode": "ContentsCode",
        "timevariableCode": "Time",
        "source": {"en": "Source"},
    }
    (tmp_path / "config.json").write_text(json.dumps(config), encoding="utf-8")
    pxbuild.LoadFromPxmetadata("T1", str(tmp_path / "config.json"))
    return (out / "tab_T1_en.px").read_text(encoding="cp1252")


def _list(px, keyword):
    m = re.search(rf"^{keyword}=(.*?);$", px, re.M | re.S)
    return re.findall(r'"([^"]*)"', m.group(1)) if m else []


def _assert_cells(px):
    """Every cell in DATA has the number its labels give."""
    axes = _list(px, "STUB") + _list(px, "HEADING")
    assert sorted(axes) == sorted(LABEL.values())
    numbers = px.split("DATA=", 1)[1].replace(";", " ").split()
    values = [_list(px, rf'VALUES\("{a}"\)') for a in axes]
    cells = list(itertools.product(*values))
    assert len(cells) == len(numbers) == 36
    for labels, number in zip(cells, numbers):
        at = dict(zip(axes, labels))
        assert int(number) == _number(at["region"], at["sex"], at["year"], at["contents"]), at


# (stubOrder, STUB, HEADING)
LAYOUTS = [
    (["region", "Time"], ["region", "year"], ["sex", "contents"]),
    (["region", "Time", "sex"], ["region", "year", "sex"], ["contents"]),
    (["sex", "region"], ["sex", "region"], ["contents", "year"]),
    (["Time", "sex", "region"], ["year", "sex", "region"], ["contents"]),
    (["ContentsCode"], ["contents"], ["region", "sex", "year"]),
    (["Time", "region", "sex", "ContentsCode"], ["year", "region", "sex", "contents"], []),
]


@pytest.mark.parametrize("order, stub, heading", LAYOUTS)
def test_stub_is_the_list_and_heading_is_the_rest(tmp_path, order, stub, heading):
    px = _build(tmp_path, stubOrder=order)
    assert _list(px, "STUB") == stub
    assert _list(px, "HEADING") == heading
    assert ("HEADING=" in px) == bool(heading)
    _assert_cells(px)


@pytest.mark.parametrize("axis, stub", [
    (None, ["region", "sex"]), ("heading", ["region", "sex"]), ("stub", ["year", "region", "sex"])])
def test_without_the_field_the_layout_is_the_default(tmp_path, axis, stub):
    px = _build(tmp_path, axis=axis)
    assert _list(px, "STUB") == stub
    _assert_cells(px)


@pytest.mark.parametrize("axis, order", [
    ("heading", ["region", "sex"]), ("stub", ["Time", "region", "sex"])])
def test_the_default_layout_as_a_list_gives_the_same_file(tmp_path, axis, order):
    default = _build(tmp_path / "a", axis=axis)
    assert _build(tmp_path / "b", axis=axis, stubOrder=order) == default
    assert _build(tmp_path / "c", axis=axis, stubOrder=None) == default


def test_note_keys_follow_the_order(tmp_path):
    attachment = [
        {"dimensionCode": d, "valueCode": v}
        for d, v in {"region": "02", "sex": "Men", "Time": "2023", "ContentsCode": "Share"}.items()
    ]
    px = _build(
        tmp_path,
        stubOrder=["region", "Time"],
        dataNoteCells=[{"attachment": attachment, "text": {"en": "*"}}],
        cellNotes=[{"attachment": attachment, "text": {"en": "note"}, "isMandatory": False}],
    )
    assert 'DATANOTECELL("West","2023","Men","share")="*";' in px
    assert 'CELLNOTE("West","2023","Men","share")="note";' in px


@pytest.mark.parametrize("order, axis, message", [
    ([], None, "stubOrder is empty"),
    (["region", "year"], None, r"not dimensions in the table: \['year'\]"),
    (["region", "Time", "region"], None, r"more than once: \['region'\]"),
    (["region", "Time"], "heading", "timeDimension.axis is 'heading'"),
    (["region", "sex"], "stub", "timeDimension.axis is 'stub'"),
])
def test_a_list_that_cannot_be_followed_is_an_error(tmp_path, order, axis, message):
    with pytest.raises(ValueError, match=message):
        _build(tmp_path, axis=axis, stubOrder=order)
