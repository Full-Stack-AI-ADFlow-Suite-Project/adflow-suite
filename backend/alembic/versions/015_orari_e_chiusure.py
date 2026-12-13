"""015: orari strutturati del profilo e uscita su orari e chiusure (R-51, ADR-131).

`profilo_bottega.orari_settimana` e `profilo_bottega.festivita` prendono il
posto delle note libere `orari` e `chiusure`, che restano per i profili scritti
prima. `uscita.informativa` segna l'uscita che comunica orari e chiusure: al più
una al mese per bottega.
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision = "015"
down_revision = "014"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "profilo_bottega", sa.Column("orari_settimana", JSONB(), nullable=True)
    )
    op.add_column("profilo_bottega", sa.Column("festivita", JSONB(), nullable=True))
    op.add_column(
        "uscita",
        sa.Column(
            "informativa", sa.Boolean(), nullable=False, server_default=sa.false()
        ),
    )


def downgrade() -> None:
    op.drop_column("uscita", "informativa")
    op.drop_column("profilo_bottega", "festivita")
    op.drop_column("profilo_bottega", "orari_settimana")
