"""Test della simulazione di accettazione dell'MVP (ADR-120).

Provano l'MVP come prima di una produzione: permessi, concorrenza, guasti,
input estremi, intestazioni, origine delle richieste, prompt injection.

I rimandi nei docstring di questa cartella:
- "piano §N" è il piano della simulazione,
  ``docs/archivio/accettazione/accettazione-post-mvp.md``;
- "rischio R-NN" è un rischio della tabella del suo §3, non una regola;
- "costituzione §N" è ``docs/sdd/constitution.md``, "prodotto §N"
  ``docs/prodotto.md``;
- R-NN da solo è una regola di ``docs/prodotto.md`` (o di
  ``docs/archivio/fuori-mvp.md``), RL-NNN un rilievo di
  ``docs/archivio/accettazione/rilievi.md``.
"""
