"""Test della simulazione di accettazione dell'MVP (ADR-120).

Provano l'MVP come prima di una produzione: permessi, concorrenza, guasti,
input estremi, intestazioni, origine delle richieste, prompt injection.

I rimandi senza nome di documento nei docstring di questa cartella:
- §1.N e §3 sono la costituzione (``docs/sdd/constitution.md``): invarianti e
  sicurezza; in ``permessi/`` §4 è ``docs/prodotto.md`` §4, che cosa vede chi;
- §5.4, §6 e §7.4 sono il piano della simulazione
  (``docs/archivio/accettazione/accettazione-post-mvp.md``), e "rischio R-NN"
  i rischi del suo §3;
- gli altri R-NN sono le regole di ``docs/prodotto.md``, i RL-NNN i rilievi di
  ``docs/archivio/accettazione/rilievi.md``.
"""
