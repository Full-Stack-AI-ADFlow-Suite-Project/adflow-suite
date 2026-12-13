"""R-51: il riquadro di orari e chiusure che il codice mette in fondo al post."""
from datetime import date

from app.moduli.artigiani import service

_DUE_FASCE = [
    {"apre": "09:00", "chiude": "13:00"},
    {"apre": "15:30", "chiude": "19:30"},
]
ORARI = {
    "lun": [],
    "mar": _DUE_FASCE,
    "mer": _DUE_FASCE,
    "gio": _DUE_FASCE,
    "ven": _DUE_FASCE,
    "sab": [{"apre": "09:00", "chiude": "13:00"}],
    "dom": [],
}


def test_senza_orari_non_c_e_riquadro():
    assert not service.ha_orari({})
    assert not service.ha_orari({"orari_settimana": None})
    assert not service.ha_orari({"orari_settimana": {g: [] for g in ORARI}})
    assert service.testo_degli_orari({}, date(2030, 3, 1)) is None


def test_giorni_di_fila_con_gli_stessi_orari_stanno_su_una_riga():
    testo = service.testo_degli_orari({"orari_settimana": ORARI}, date(2030, 3, 1))
    assert testo == (
        "I nostri orari:\n"
        "lunedì: chiuso\n"
        "da martedì a venerdì: 9:00–13:00 e 15:30–19:30\n"
        "sabato: 9:00–13:00\n"
        "domenica: chiuso"
    )


def test_le_festivita_sono_quelle_fino_alla_fine_del_mese_dopo():
    dati = {
        "orari_settimana": ORARI,
        "festivita": [
            {"nome": "Ferragosto", "dal": "08-15", "al": None},
            {"nome": "Ferie estive", "dal": "08-01", "al": "08-20"},
            {"nome": "Natale", "dal": "12-25", "al": None},
            {"nome": "Patrono", "dal": "06-29", "al": None},
        ],
    }
    testo = service.testo_degli_orari(dati, date(2030, 7, 10))
    assert testo.endswith(
        "Chiusure in arrivo:\n"
        "Ferie estive: dal 1° al 20 agosto\n"
        "Ferragosto: 15 agosto"
    )
    assert "Natale" not in testo and "Patrono" not in testo


def test_un_periodo_a_cavallo_dell_anno_si_trova_anche_a_gennaio():
    dati = {
        "orari_settimana": ORARI,
        "festivita": [{"nome": "Feste", "dal": "12-24", "al": "01-06"}],
    }
    assert "Feste: dal 24 dicembre al 6 gennaio" in service.testo_degli_orari(
        dati, date(2030, 12, 1)
    )
    assert "Feste: dal 24 dicembre al 6 gennaio" in service.testo_degli_orari(
        dati, date(2031, 1, 3)
    )
    assert "Chiusure" not in service.testo_degli_orari(dati, date(2031, 3, 1))


def test_senza_orari_toglie_il_riquadro_e_lascia_il_resto():
    dati = {
        "orari_settimana": ORARI,
        "festivita": [{"nome": "Ferragosto", "dal": "08-15", "al": None}],
    }
    riquadro = service.testo_degli_orari(dati, date(2030, 7, 10))
    assert "Chiusure in arrivo:" in riquadro
    testo = f"Vi aspettiamo in bottega.\n\n{riquadro}\n\nImmagine creata con AI"
    assert service.senza_orari(testo) == (
        "Vi aspettiamo in bottega.\n\nImmagine creata con AI"
    )
    solo_orari = service.testo_degli_orari({"orari_settimana": ORARI}, date(2030, 3, 1))
    assert service.senza_orari(f"Ciao.\n\n{solo_orari}") == "Ciao."


def test_senza_orari_lascia_com_e_un_testo_senza_riquadro():
    testo = "Vi aspettiamo in bottega.\n\nImmagine creata con AI"
    assert service.senza_orari(testo) == testo
