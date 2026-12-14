"""DATASYMBOL1-6 og DATASYMBOLNIL per tabell, fra `dataset` i pxmetadata.

Foer endringen leste motoren tegnene bare fra pxbuildconfig. Den fila er felles for alle
tabellene som bygges med den, mens en tabell kan vise et eget tegn paa en plass: kildens
`*` for et skjult tall paa plassen til tre punktum, eller et tegn med ny betydning paa fire
til seks punktum. Feltene paa `dataset` overstyrer configen per tegn, som `source` gjoer for
SOURCE. Uten feltene er fila uendret.

Tabellen er den syntetiske fra `test_cellemerking`.
"""
import re

import pytest
from pydantic import ValidationError

from test_cellemerking import _bygg, _paa

CONFIG = {
    "datasymbol1": {"no": "."},
    "datasymbol2": {"no": ".."},
    "datasymbol3": {"no": ":"},
    "datasymbolNil": {"no": "-"},
    "datasymbolSum": {"no": "."},
}


def _symboler(px):
    return dict(re.findall(r'^(DATASYMBOL(?:\d|NIL|SUM))="([^"]*)";$', px, re.M))


class TestUtenFeltene:

    def test_configens_tegn_som_foer(self, tmp_path):
        px = _bygg(tmp_path, config_felt=CONFIG)
        assert _symboler(px) == {"DATASYMBOL1": ".", "DATASYMBOL2": "..", "DATASYMBOL3": ":",
                                 "DATASYMBOLNIL": "-", "DATASYMBOLSUM": "."}

    def test_ingen_tegn_uten_config(self, tmp_path):
        assert _symboler(_bygg(tmp_path)) == {}

    def test_fila_er_lik_med_tomme_felt(self, tmp_path):
        """`None` paa feltet er det samme som at feltet mangler."""
        uten = _bygg(tmp_path / "a", config_felt=CONFIG)
        med = _bygg(tmp_path / "b", config_felt=CONFIG,
                    dataset={"datasymbol3": None, "datasymbolNil": None})
        assert uten == med


class TestDatasettetOverstyrer:

    def test_plass_tre_vist_som_tabellens_tegn(self, tmp_path):
        px = _bygg(tmp_path, config_felt=CONFIG, dataset={"datasymbol3": {"no": "*"}})
        s = _symboler(px)
        assert s["DATASYMBOL3"] == "*"
        assert (s["DATASYMBOL1"], s["DATASYMBOL2"], s["DATASYMBOLNIL"]) == (".", "..", "-")

    def test_plass_fire_til_seks_uten_config(self, tmp_path):
        px = _bygg(tmp_path, config_felt=CONFIG,
                   dataset={"datasymbol4": {"no": "x"}, "datasymbol5": {"no": "–"},
                            "datasymbol6": {"no": "ab"}})
        s = _symboler(px)
        assert (s["DATASYMBOL4"], s["DATASYMBOL5"], s["DATASYMBOL6"]) == ("x", "–", "ab")
        assert s["DATASYMBOL3"] == ":"

    def test_nil(self, tmp_path):
        px = _bygg(tmp_path, config_felt=CONFIG, dataset={"datasymbolNil": {"no": "–"}})
        assert _symboler(px)["DATASYMBOLNIL"] == "–"

    def test_rekkefoelgen_i_fila_er_motorens(self, tmp_path):
        """Et tegn fra datasettet staar paa samme plass i fila som et fra configen."""
        fra_config = _bygg(tmp_path / "a", config_felt={**CONFIG, "datasymbol4": {"no": "x"}})
        fra_datasett = _bygg(tmp_path / "b", config_felt=CONFIG,
                             dataset={"datasymbol4": {"no": "x"}})
        assert fra_config == fra_datasett

    def test_flerspraklig(self, tmp_path):
        spraak = ("no", "en")
        px = _bygg(tmp_path, spraak=spraak,
                   config_felt={k: {s: v["no"] for s in spraak} for k, v in CONFIG.items()},
                   dataset={"datasymbol3": _paa(spraak, {"no": "*", "en": "*"})})
        assert 'DATASYMBOL3[no]="*";' in px
        assert 'DATASYMBOL3[en]="*";' in px
        assert 'DATASYMBOL2[en]="..";' in px

    def test_for_langt_tegn_avvises(self, tmp_path):
        """Samme grense som i configen: 20 tegn."""
        with pytest.raises(ValidationError, match="datasymbol4"):
            _bygg(tmp_path, config_felt=CONFIG, dataset={"datasymbol4": {"no": "x" * 21}})
