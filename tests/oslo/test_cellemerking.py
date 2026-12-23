"""DATANOTECELL fra `dataset.dataNoteCells`, og VALUENOTE paa tid og paa tekstdimensjoner.

Begge keywordene fantes i keyword-modellen, men ingen inndata naadde dem:

- `DATANOTECELL` hadde ingen inndata i det hele tatt.
- `VALUENOTE` ble bare skrevet for kodede dimensjoner, fra `notes` paa verdiene i
  pxcodes. En tekstdimensjon ga ingen (`RegularDim.get_valuenotes` returnerte `None`),
  og tidsdimensjonen hadde ingen kobling.

Felt motoren ikke kjenner, overses av inndatamodellen uten melding. Foer endringen
forsvant derfor `dataNoteCells` og `valueNotes` stille, og fila ble bygget uten dem.

`dataNoteCells` har samme form som `cellNotes` og samme omforming: kode per dimensjon
inn, etiketter i STUB/HEADING-rekkefoelge ut, og `*` for en dimensjon uten kode. Forskjellen
er at en dimensjonskode eller verdikode motoren ikke kjenner, er en feil, og det samme er en
dimensjon to ganger i én oppfoering og to oppfoeringer for samme celler. `cellNotes`
valideres fortsatt ikke: en ukjent dimensjon gir `*`, og en ukjent verdi gir tom etikett paa
en kodet dimensjon, koden selv paa en tekstdimensjon eller tid, og KeyError paa
statistikkvariabelen. Den ukjente dimensjonen er laast i `TestCellNotesErUendret`.

Tabellen er syntetisk og bygges i `tmp_path`: en kodet dimensjon der kode og etikett er
ulike, en tekstdimensjon, tid og to maaltall.
"""
import csv
import itertools
import json
import re

import pytest

import pxbuild

TABELL = "T1"

# Kode -> etikett per spraak. Kodene er ulike etikettene, saa en test som faar
# koden der etiketten skulle staatt, feiler.
REGION = {"01": {"no": "Nord", "en": "North"}, "02": {"no": "Vest", "en": "West"}}
KJONN = ["Kvinner", "Menn"]
AAR = ["2023", "2024"]

ETIKETT = {
    "region": {"no": "region", "en": "region"},
    "kjonn": {"no": "kjønn", "en": "sex"},
    "tid": {"no": "år", "en": "year"},
    "contents": {"no": "statistikkvariabel", "en": "contents"},
    "antall": {"no": "antall", "en": "number"},
    "andel": {"no": "andel", "en": "share"},
}


def _paa(spraak, tekst):
    return {s: tekst[s] for s in spraak}


def _note(tekst, obligatorisk=False):
    return {"text": {"no": tekst}, "isMandatory": obligatorisk}


def _bygg(tmp_path, *, dataset=None, kjonn=None, tid=None, region=None,
          region_noter=None, spraak=("no",), config_felt=None, samlet_fil=None):
    """Skriv den syntetiske tabellen, bygg den og returner .px-fila som tekst.

    `dataset`, `kjonn`, `tid` og `region` er felt som legges paa henholdsvis
    `dataset`, tekstdimensjonen, `timeDimension` og den kodede dimensjonen i
    pxmetadata. `region_noter` er noter paa verdiene i pxcodes (kode -> noter).
    `config_felt` er felt som legges paa pxbuildconfig. `samlet_fil` er
    `buildMultilingualFiles`; uten den er den sann naar det er flere spraak. Med én fil per
    spraak returneres fila for det foerste spraaket.
    """
    fx = tmp_path / "fx"
    (fx / "pxcodes").mkdir(parents=True)
    out = tmp_path / "out"
    out.mkdir()

    with open(fx / "data.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["region", "kjonn", "aar", "antall", "andel"])
        for i, (r, k, a) in enumerate(itertools.product(REGION, KJONN, AAR)):
            w.writerow([r, k, a, 100 + i, f"{10 + i}.5"])

    region_noter = region_noter or {}
    pxcodes = {
        "id": f"{TABELL}_region",
        "sortValueitemsOn": "rank",
        "label": _paa(spraak, ETIKETT["region"]),
        "valueitems": [
            {"code": kode, "label": _paa(spraak, navn), "rank": {s: f"{i:04d}" for s in spraak},
             "notes": region_noter.get(kode)}
            for i, (kode, navn) in enumerate(REGION.items())],
        "eliminationPossible": False,
        "eliminationCode": None,
    }
    (fx / "pxcodes" / f"{TABELL}_region.json").write_text(json.dumps(pxcodes, ensure_ascii=False),
                                                          encoding="utf-8")

    meta = {"dataset": {
        "tableId": TABELL,
        "dataFile": "data.csv",
        "baseTitle": _paa(spraak, {"no": "Syntetisk tabell", "en": "Synthetic table"}),
        "title": _paa(spraak, {"no": "Syntetisk tabell", "en": "Synthetic table"}),
        "searchKeywords": {s: [] for s in spraak},
        "timeDimension": {"columnName": "aar", "timePeriodFormat": "åååå",
                          "label": _paa(spraak, ETIKETT["tid"])},
        "codedDimensions": [{"columnName": "region", "code": "region",
                             "codelistId": f"{TABELL}_region",
                             "label": _paa(spraak, ETIKETT["region"])}],
        "dimensions": [{"columnName": "kjonn", "code": "kjonn",
                        "label": _paa(spraak, ETIKETT["kjonn"])}],
        "measurements": [
            {"columnName": "antall", "code": "Antall", "showDecimals": 0,
             "aggregationAllowed": True, "label": _paa(spraak, ETIKETT["antall"]),
             "unitOfMeasure": _paa(spraak, {"no": "personer", "en": "persons"})},
            {"columnName": "andel", "code": "Andel", "showDecimals": 1,
             "aggregationAllowed": False, "label": _paa(spraak, ETIKETT["andel"]),
             "unitOfMeasure": _paa(spraak, {"no": "prosent", "en": "per cent"})},
        ],
    }}
    meta["dataset"].update(dataset or {})
    meta["dataset"]["dimensions"][0].update(kjonn or {})
    meta["dataset"]["timeDimension"].update(tid or {})
    meta["dataset"]["codedDimensions"][0].update(region or {})
    (fx / f"pxmetadata_{TABELL}.json").write_text(json.dumps(meta, ensure_ascii=False),
                                                 encoding="utf-8")

    flerspraklig = len(spraak) > 1 if samlet_fil is None else samlet_fil
    config = {
        "admin": {
            "validLanguages": list(spraak),
            "buildMultilingualFiles": flerspraklig,
            "theWordAnd": {s: "og" for s in spraak},
            "theWordBy": {s: "etter" for s in spraak},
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
        "contvariable": _paa(spraak, ETIKETT["contents"]),
        "contvariableCode": "ContentsCode",
        "timevariableCode": "Tid",
        "source": {s: "Kilde" for s in spraak},
    }
    config.update(config_felt or {})
    config_sti = tmp_path / "config.json"
    config_sti.write_text(json.dumps(config, ensure_ascii=False), encoding="utf-8")

    pxbuild.LoadFromPxmetadata(TABELL, str(config_sti))

    navn = f"tab_{TABELL}.px" if flerspraklig else f"tab_{TABELL}_{spraak[0]}.px"
    return (out / navn).read_text(encoding="cp1252")


def _celle(**koder):
    """En oppfoering i dataNoteCells med teksten `*`; dimensjonskode -> verdikode."""
    return {"attachment": [{"dimensionCode": d, "valueCode": v} for d, v in koder.items()],
            "text": {"no": "*"}}


def _linjer(px, keyword):
    return re.findall(rf"^{keyword}\b.*$", px, re.M)


class TestTabellen:
    """Vakt for testene selv: rekkefoelgen DATANOTECELL-nokklene skal foelge."""

    def test_stub_og_heading(self, tmp_path):
        px = _bygg(tmp_path)
        assert 'STUB="region","kjønn";' in px
        assert 'HEADING="statistikkvariabel","år";' in px
        # Kode og etikett er ulike paa den kodede dimensjonen.
        assert 'CODES("region")="01","02";' in px
        assert 'VALUES("region")="Nord","Vest";' in px


class TestDataNoteCells:
    """`dataset.dataNoteCells` -> DATANOTECELL, med etikettene i STUB/HEADING-rekkefoelge."""

    def test_uten_feltet_ingen_linje(self, tmp_path):
        assert "DATANOTECELL" not in _bygg(tmp_path)

    def test_alle_dimensjoner_gir_etikettene_i_rekkefoelge(self, tmp_path):
        # Attachment i en annen rekkefoelge enn STUB/HEADING: utdata foelger aksene.
        celle = _celle(Tid="2024", ContentsCode="Andel", kjonn="Menn", region="02")
        px = _bygg(tmp_path, dataset={"dataNoteCells": [celle]})
        assert _linjer(px, "DATANOTECELL") == ['DATANOTECELL("Vest","Menn","andel","2024")="*";']

    def test_dimensjon_uten_kode_gir_stjerne(self, tmp_path):
        px = _bygg(tmp_path, dataset={"dataNoteCells": [_celle(region="01", Tid="2023")]})
        assert _linjer(px, "DATANOTECELL") == ['DATANOTECELL("Nord","*","*","2023")="*";']

    def test_en_linje_per_oppfoering(self, tmp_path):
        """Et kallested som sammenligner antall linjer med antall oppfoeringer, skal
        kunne stole paa at motoren verken slaar sammen eller dropper noen."""
        celler = [_celle(region=r, kjonn=k, ContentsCode="Andel", Tid=a)
                  for r, k, a in itertools.product(REGION, KJONN, AAR)]
        px = _bygg(tmp_path, dataset={"dataNoteCells": celler})
        assert len(_linjer(px, "DATANOTECELL")) == len(celler) == 8

    def test_teksten_skrives_som_den_er(self, tmp_path):
        celle = {**_celle(region="01", kjonn="Kvinner", ContentsCode="Antall", Tid="2023"),
                 "text": {"no": "e"}}
        px = _bygg(tmp_path, dataset={"dataNoteCells": [celle]})
        assert 'DATANOTECELL("Nord","Kvinner","antall","2023")="e";' in px

    def test_flerspraklig_fil_gir_en_linje_per_spraak(self, tmp_path):
        celle = {**_celle(region="02", kjonn="Menn", ContentsCode="Andel", Tid="2024"),
                 "text": {"no": "*", "en": "*"}}
        px = _bygg(tmp_path, dataset={"dataNoteCells": [celle]}, spraak=("no", "en"))
        assert 'DATANOTECELL[no]("Vest","Menn","andel","2024")="*";' in px
        assert 'DATANOTECELL[en]("West","Menn","share","2024")="*";' in px

    def test_ukjent_dimensjonskode_feiler(self, tmp_path):
        celle = _celle(region="01", bydel="01")
        with pytest.raises(ValueError, match="bydel"):
            _bygg(tmp_path, dataset={"dataNoteCells": [celle]})

    @pytest.mark.parametrize("dimensjon,verdi", [
        ("region", "Nord"),        # etiketten der koden skulle staatt
        ("region", "03"),          # kode som ikke finnes i pxcodes
        ("kjonn", "Begge"),        # verdi som ikke finnes i dataene
        ("Tid", "2022"),           # periode som ikke finnes i dataene
        ("ContentsCode", "andel"), # etiketten der maaltallskoden skulle staatt
    ])
    def test_ukjent_verdikode_feiler(self, dimensjon, verdi, tmp_path):
        with pytest.raises(ValueError, match=re.escape(verdi)):
            _bygg(tmp_path, dataset={"dataNoteCells": [_celle(**{dimensjon: verdi})]})

    def test_samme_dimensjon_to_ganger_feiler(self, tmp_path):
        """Med to koder for samme dimensjon er det uklart hvilken celle som menes."""
        celle = {"attachment": [{"dimensionCode": "region", "valueCode": "01"},
                                {"dimensionCode": "region", "valueCode": "02"}],
                 "text": {"no": "*"}}
        with pytest.raises(ValueError, match="region"):
            _bygg(tmp_path, dataset={"dataNoteCells": [celle]})

    def test_to_oppfoeringer_for_samme_celle_feiler(self, tmp_path):
        """To merker paa samme celle er like uklart: hvilket gjelder? Et kallested som teller
        linjer mot oppfoeringer, ser ikke feilen, fordi begge linjene skrives."""
        celler = [_celle(region="01", Tid="2023"),
                  {**_celle(Tid="2023", region="01"), "text": {"no": "e"}}]
        with pytest.raises(ValueError, match="same cell"):
            _bygg(tmp_path, dataset={"dataNoteCells": celler})

    def test_overlappende_oppfoeringer_er_lov(self, tmp_path):
        """Bare like oppfoeringer avvises. En hel rad og én celle i den er to ulike noekler."""
        celler = [_celle(region="01", Tid="2023"),
                  _celle(region="01", kjonn="Menn", ContentsCode="Andel", Tid="2023")]
        px = _bygg(tmp_path, dataset={"dataNoteCells": celler})
        assert _linjer(px, "DATANOTECELL") == ['DATANOTECELL("Nord","*","*","2023")="*";',
                                               'DATANOTECELL("Nord","Menn","andel","2023")="*";']


class TestCellNotesErUendret:
    """`cellNotes` beholder oppfoerselen fra foer: ukjente koder gir ingen feil."""

    def test_ukjent_dimensjonskode_gir_stjerne(self, tmp_path):
        note = {**_celle(region="01", bydel="01"), "isMandatory": False}
        px = _bygg(tmp_path, dataset={"cellNotes": [note]})
        assert 'CELLNOTE("Nord","*","*","*")="*";' in px


class TestVerdinoterPaaTid:
    """`timeDimension.valueNotes` (periode -> noter) -> VALUENOTE("<tid>","<periode>")."""

    def test_uten_feltet_ingen_linje(self, tmp_path):
        assert "VALUENOTE" not in _bygg(tmp_path)

    def test_note_paa_en_periode(self, tmp_path):
        px = _bygg(tmp_path, tid={"valueNotes": {"2024": [_note("Brudd i serien.")]}})
        assert _linjer(px, "VALUENOTE") == ['VALUENOTE("år","2024")="Brudd i serien.";']

    def test_obligatorisk_gir_VALUENOTEX(self, tmp_path):
        px = _bygg(tmp_path, tid={"valueNotes": {"2023": [_note("Maa leses.", True)]}})
        assert _linjer(px, "VALUENOTEX") == ['VALUENOTEX("år","2023")="Maa leses.";']
        assert _linjer(px, "VALUENOTE") == []

    def test_flere_noter_paa_samme_periode(self, tmp_path):
        px = _bygg(tmp_path, tid={"valueNotes": {"2024": [_note("En."), _note("To.")]}})
        assert _linjer(px, "VALUENOTE") == ['VALUENOTE("år","2024")="En.";',
                                            'VALUENOTE("år","2024")="To.";']

    def test_flerspraklig_fil(self, tmp_path):
        note = {"text": {"no": "Brudd.", "en": "Break."}, "isMandatory": False}
        px = _bygg(tmp_path, tid={"valueNotes": {"2024": [note]}}, spraak=("no", "en"))
        assert 'VALUENOTE[no]("år","2024")="Brudd.";' in px
        assert 'VALUENOTE[en]("year","2024")="Break.";' in px

    def test_ukjent_periode_feiler(self, tmp_path):
        with pytest.raises(ValueError, match="2022"):
            _bygg(tmp_path, tid={"valueNotes": {"2022": [_note("Finnes ikke.")]}})


class TestVerdinoterPaaTekstdimensjon:
    """`dimensions[].valueNotes` (verdi -> noter) -> VALUENOTE("<dimensjon>","<verdi>")."""

    def test_note_paa_en_verdi(self, tmp_path):
        px = _bygg(tmp_path, kjonn={"valueNotes": {"Menn": [_note("Definisjonen er endret.")]}})
        assert _linjer(px, "VALUENOTE") == ['VALUENOTE("kjønn","Menn")="Definisjonen er endret.";']

    def test_obligatorisk_gir_VALUENOTEX(self, tmp_path):
        px = _bygg(tmp_path, kjonn={"valueNotes": {"Kvinner": [_note("Maa leses.", True)]}})
        assert _linjer(px, "VALUENOTEX") == ['VALUENOTEX("kjønn","Kvinner")="Maa leses.";']
        assert _linjer(px, "VALUENOTE") == []

    def test_ukjent_verdi_feiler(self, tmp_path):
        with pytest.raises(ValueError, match="Begge"):
            _bygg(tmp_path, kjonn={"valueNotes": {"Begge": [_note("Finnes ikke.")]}})


class TestVerdinoterPaaKodetDimensjon:
    """En kodet dimensjon faar verdinoter fra pxcodes, som foer.

    Et `valueNotes`-felt paa en kodet dimensjon i pxmetadata leses ikke. Laast fordi et
    kallested kan skrive feltet der i tillegg til noten i pxcodes; leste motoren begge,
    ville hver note staatt to ganger.
    """

    def test_note_fra_pxcodes(self, tmp_path):
        px = _bygg(tmp_path, region_noter={"02": [_note("Fra pxcodes.")]})
        assert _linjer(px, "VALUENOTE") == ['VALUENOTE("region","Vest")="Fra pxcodes.";']

    def test_valueNotes_i_pxmetadata_leses_ikke(self, tmp_path):
        px = _bygg(tmp_path, region_noter={"02": [_note("Fra pxcodes.")]},
                   region={"valueNotes": {"02": [_note("Fra pxcodes.")]}})
        assert _linjer(px, "VALUENOTE") == ['VALUENOTE("region","Vest")="Fra pxcodes.";']


class TestAlleTreTyperSammen:
    def test_en_note_per_verdinote(self, tmp_path):
        """Antall VALUENOTE-linjer er antall verdinoter, paa tvers av dimensjonstypene."""
        px = _bygg(tmp_path,
                   tid={"valueNotes": {"2024": [_note("Tid.")]}},
                   kjonn={"valueNotes": {"Menn": [_note("Tekst.")]}},
                   region_noter={"01": [_note("Kodet.")]})
        assert sorted(_linjer(px, "VALUENOTE")) == sorted([
            'VALUENOTE("år","2024")="Tid.";',
            'VALUENOTE("kjønn","Menn")="Tekst.";',
            'VALUENOTE("region","Nord")="Kodet.";',
        ])
