"""STUB, HEADING og UNITS i en fil med flere spraak.

PxWeb avviser en flerspraaklig fil der STUB eller HEADING mangler for et av spraakene i
LANGUAGES. Motoren skrev dem foer bare én gang, uten spraakmerke og med hovedspraakets
etiketter, og UNITS paa tabellnivaa var "flere" ogsaa paa engelsk naar tabellen hadde flere
maaltall. Fila skal ha ett sett per spraak, merket som de andre spraakavhengige keywordene.

En fil med ett spraak er uendret: STUB og HEADING uten spraakmerke, og UNITS="flere". Det
gjelder ogsaa naar tabellen bygges paa flere spraak med én fil per spraak.

Tabellen er den syntetiske fra `test_cellemerking.py`: en kodet dimensjon, en tekstdimensjon,
tid og to maaltall.
"""
import re

import pytest
from test_cellemerking import TABELL, _bygg, _linjer

from pxbuild.controll import from_pxmetadata_file

BEGGE = ("no", "en")

# Uten ett av disse paa hvert spraak avvises fila. SUBJECT-AREA kommer fra pxmetadata.
# Motoren skriver TITLE og ikke DESCRIPTION. Det holder med DESCRIPTIONDEFAULT=NO, som er
# standarden i pxbuildconfig. Med descriptionDefault: true avviser PxWebApi v2.8.0 en fil som
# mangler DESCRIPTION paa ett av spraakene, og da maa den som kaller motoren, skrive den.
PAAKREVD = ["STUB", "HEADING", "CONTENTS", "UNITS", "SUBJECT-AREA", "VALUES", "TITLE"]


def _akser(px):
    return _linjer(px, "STUB") + _linjer(px, "HEADING")


def _tabell_units(px):
    """UNITS paa tabellnivaa, altsaa uten maaltall i noekkelen."""
    return re.findall(r"^UNITS(?:\[\w+\])?=.*$", px, re.M)


class TestStubOgHeading:
    def test_ett_sett_per_spraak(self, tmp_path):
        assert _akser(_bygg(tmp_path, spraak=BEGGE)) == [
            'STUB[no]="region","kjønn";',
            'STUB[en]="region","sex";',
            'HEADING[no]="statistikkvariabel","år";',
            'HEADING[en]="contents","year";',
        ]

    def test_stubOrder_gjelder_alle_spraak(self, tmp_path):
        px = _bygg(tmp_path, spraak=BEGGE, dataset={"stubOrder": ["Tid", "kjonn"]})
        assert _akser(px) == [
            'STUB[no]="år","kjønn";',
            'STUB[en]="year","sex";',
            'HEADING[no]="region","statistikkvariabel";',
            'HEADING[en]="region","contents";',
        ]

    def test_stubOrder_med_alle_dimensjonene_gir_ingen_heading(self, tmp_path):
        alle = ["Tid", "region", "kjonn", "ContentsCode"]
        px = _bygg(tmp_path, spraak=BEGGE, dataset={"stubOrder": alle})
        assert _akser(px) == [
            'STUB[no]="år","region","kjønn","statistikkvariabel";',
            'STUB[en]="year","region","sex","contents";',
        ]

    def test_hovedspraaket_er_det_foerste(self, tmp_path):
        px = _bygg(tmp_path, spraak=("en", "no"))
        assert 'LANGUAGE="en";' in px
        assert _linjer(px, "STUB") == ['STUB[en]="region","sex";', 'STUB[no]="region","kjønn";']


class TestUnits:
    def test_flere_maaltall_gir_ordet_paa_hvert_spraak(self, tmp_path):
        assert _tabell_units(_bygg(tmp_path, spraak=BEGGE)) == ['UNITS[no]="flere";', 'UNITS[en]="various";']

    def test_units_i_pxmetadata_gaar_foran(self, tmp_path):
        units = {"no": "personer og prosent", "en": "persons and per cent"}
        px = _bygg(tmp_path, spraak=BEGGE, dataset={"units": units})
        assert _tabell_units(px) == ['UNITS[no]="personer og prosent";', 'UNITS[en]="persons and per cent";']

    def test_spraak_uten_ord_feiler(self, tmp_path, monkeypatch):
        monkeypatch.delitem(from_pxmetadata_file.SEVERAL_UNITS, "en")
        with pytest.raises(ValueError, match="dataset.units for 'en'"):
            _bygg(tmp_path / "uten", spraak=BEGGE)
        px = _bygg(tmp_path / "med", spraak=BEGGE, dataset={"units": {"en": "mixed"}})
        assert _tabell_units(px) == ['UNITS[no]="flere";', 'UNITS[en]="mixed";']


def test_paakrevde_keyword_finnes_paa_begge_spraak(tmp_path):
    omraade = {"subjectCode": "X", "subjectarea": {"no": "Emne", "en": "Subject"}}
    px = _bygg(tmp_path, spraak=BEGGE, dataset=omraade)
    for keyword in PAAKREVD:
        antall = {s: len(re.findall(rf"^{keyword}\[{s}\]", px, re.M)) for s in BEGGE}
        assert antall["no"] == antall["en"] > 0, (keyword, antall)
        assert not re.search(rf"^{keyword}[=(]", px, re.M), f"{keyword} uten spraakmerke"


class TestEttSpraakErUendret:
    NORSK = ['STUB="region","kjønn";', 'HEADING="statistikkvariabel","år";']
    ENGELSK = ['STUB="region","sex";', 'HEADING="contents","year";']

    def test_ett_spraak(self, tmp_path):
        px = _bygg(tmp_path)
        assert _akser(px) == self.NORSK
        assert _tabell_units(px) == ['UNITS="flere";']

    def test_ett_spraak_bygget_som_samlet_fil(self, tmp_path):
        px = _bygg(tmp_path, samlet_fil=True)
        assert _akser(px) == self.NORSK
        assert _tabell_units(px) == ['UNITS[no]="flere";']

    def test_én_fil_per_spraak(self, tmp_path):
        norsk = _bygg(tmp_path, spraak=BEGGE, samlet_fil=False)
        engelsk = (tmp_path / "out" / f"tab_{TABELL}_en.px").read_text(encoding="cp1252")
        assert _akser(norsk) == self.NORSK
        assert _akser(engelsk) == self.ENGELSK
        assert _tabell_units(norsk) == ['UNITS[no]="flere";']
        assert _tabell_units(engelsk) == ['UNITS[en]="flere";']
