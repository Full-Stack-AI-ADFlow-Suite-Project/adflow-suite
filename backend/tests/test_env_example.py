"""`backend/.env.example` ha una riga per ogni impostazione (costituzione §3)."""

from pathlib import Path
import re

from app.core.config import Impostazioni

ESEMPIO = Path(__file__).resolve().parents[1] / ".env.example"


def test_ogni_impostazione_ha_la_sua_riga_in_env_example():
    # Vale anche una riga commentata (`# NOME=…`): un esempio da attivare.
    chiavi = set(
        re.findall(
            r"^\s*#?\s*([A-Z][A-Z0-9_]*)\s*=",
            ESEMPIO.read_text("utf-8"),
            flags=re.M,
        )
    )
    mancanti = sorted(
        nome.upper() for nome in Impostazioni.model_fields if nome.upper() not in chiavi
    )
    assert not mancanti, f"In backend/.env.example mancano: {', '.join(mancanti)}"
