"""`valueLabels`: navn per spraak paa verdiene i en tekstdimensjon.

En tekstdimensjon har ingen kodeliste, og verdien er sitt eget navn. I en flerspraaklig fil sto
derfor verdiene paa hovedspraaket ogsaa paa det andre. Med `valueLabels` faar de navn per spraak.
Dimensjonen er fortsatt uten `CODES`: de ville endret verdikodene i API-et for en tabell som alt
er publisert.

Navnet skal staa overalt der verdien er noekkel: `VALUES`, `ELIMINATION`, `VALUENOTE` og
`DATANOTECELL`. Rekkefoelgen er den samme paa alle spraak, for `DATA` skrives én gang.

Tabellen er den syntetiske fra `test_cellemerking.py`.
"""
import re

import pytest
from test_cellemerking import _bygg, _celle, _linjer

BEGGE = ("no", "en")
# Alfabetisk paa engelsk er motsatt av paa norsk, saa en sortering etter navnet ville synes.
NAVN = {"Kvinner": {"en": "Women"}, "Menn": {"en": "Men"}}


def _data(px):
    return px.split("\nDATA=")[1]


def test_navnene_staar_per_spraak_og_uten_koder(tmp_path):
    px = _bygg(tmp_path, spraak=BEGGE, kjonn={"valueLabels": NAVN})
    assert 'VALUES[no]("kjønn")="Kvinner","Menn";' in px
    assert 'VALUES[en]("sex")="Women","Men";' in px
    assert not re.search(r'^CODES\[\w+\]\("(kjønn|sex)"\)', px, re.M)


def test_data_og_den_norske_delen_er_uendret(tmp_path):
    uten = _bygg(tmp_path / "uten", spraak=BEGGE)
    med = _bygg(tmp_path / "med", spraak=BEGGE, kjonn={"valueLabels": NAVN})
    ulike = [(a, b) for a, b in zip(uten.splitlines(), med.splitlines(), strict=True) if a != b]
    assert ulike == [('VALUES[en]("sex")="Kvinner","Menn";', 'VALUES[en]("sex")="Women","Men";')]
    assert _data(uten) == _data(med)


def test_verdien_er_navnet_naar_spraaket_mangler(tmp_path):
    px = _bygg(tmp_path, spraak=BEGGE, kjonn={"valueLabels": {"Menn": {"en": "Men"}}})
    assert 'VALUES[en]("sex")="Kvinner","Men";' in px


def test_navnet_er_noekkelen_i_de_andre_keywordene(tmp_path):
    note = {"text": {"no": "Norsk", "en": "English"}, "isMandatory": False}
    celle = _celle(Tid="2024", ContentsCode="Antall", kjonn="Menn", region="01")
    celle["text"]["en"] = "*"
    px = _bygg(tmp_path, spraak=BEGGE, dataset={"dataNoteCells": [celle]},
               kjonn={"valueLabels": NAVN, "valueNotes": {"Menn": [note]},
                      "eliminationPossible": True, "eliminationCode": "Kvinner"})
    assert 'ELIMINATION[no]("kjønn")="Kvinner";' in px
    assert 'ELIMINATION[en]("sex")="Women";' in px
    assert 'VALUENOTE[no]("kjønn","Menn")="Norsk";' in px
    assert 'VALUENOTE[en]("sex","Men")="English";' in px
    assert 'DATANOTECELL[no]("Nord","Menn","antall","2024")="*";' in px
    assert 'DATANOTECELL[en]("North","Men","number","2024")="*";' in px


@pytest.mark.parametrize("rekkefolge,ventet", [
    ({"valueOrder": "explicit", "explicitValues": ["Menn", "Kvinner"]}, '"Men","Women"'),
    ({"totalFirst": True, "eliminationCode": "Menn"}, '"Men","Women"'),
    ({"valueOrder": "alphabetical"}, '"Women","Men"')])
def test_rekkefoelgen_foelger_verdiene_ikke_navnene(tmp_path, rekkefolge, ventet):
    px = _bygg(tmp_path, spraak=BEGGE, kjonn={"valueLabels": NAVN, **rekkefolge})
    assert f'VALUES[en]("sex")={ventet};' in px


def test_en_fil_med_ett_spraak_er_uendret(tmp_path):
    assert (_bygg(tmp_path / "uten") == _bygg(tmp_path / "med", kjonn={"valueLabels": NAVN}))


@pytest.mark.parametrize("navn,melding", [
    ({"Gutter": {"en": "Boys"}}, r"not in the data: \['Gutter'\]"),
    ({"Kvinner": {"en": "All"}, "Menn": {"en": "All"}}, r"same label in language 'en': \['All'\]"),
    ({"Kvinner": {"en": "Menn"}}, r"same label in language 'en': \['Menn'\]")])
def test_ukjent_verdi_og_like_navn_er_feil(tmp_path, navn, melding):
    with pytest.raises(ValueError, match=melding):
        _bygg(tmp_path, spraak=BEGGE, kjonn={"valueLabels": navn})
