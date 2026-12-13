# Congelato: attivo ma fermo al perimetro dell'MVP (docs/roadmap.md); esteso solo
# con cifratura e credenziali per l'invito dell'artigiano (ADR-128).
"""Implementazione SMTP dell'adattatore email: in sviluppo spedisce al catcher
locale (Mailpit), in produzione al server configurato (architettura §1)."""

import smtplib
import ssl
from email.message import EmailMessage
from email.utils import formataddr, formatdate, make_msgid

from app.core.config import leggi_impostazioni

from .base import Email, EmailAdapter, ErroreInvio


class EmailSmtp(EmailAdapter):
    """Invia via SMTP verso ``SMTP_HOST``/``SMTP_PORT`` (Mailpit in locale).

    Mittente e firma sono quelli del consorzio in configurazione. Nessun dato
    del messaggio finisce nei log: l'errore risale come ``ErroreInvio`` e chi
    chiama decide come registrarlo.

    Per un server vero (ADR-128) ``SMTP_TLS`` sceglie la cifratura
    (``starttls`` sulla porta 587, ``ssl`` sulla 465) e ``SMTP_UTENTE`` con
    ``SMTP_PASSWORD`` l'autenticazione. Con ``nessuno`` e credenziali vuote si
    comporta come prima: il catcher locale non chiede altro.
    """

    def __init__(self, host: str | None = None, porta: int | None = None) -> None:
        impostazioni = leggi_impostazioni()
        self._host = host if host is not None else impostazioni.smtp_host
        self._porta = porta if porta is not None else impostazioni.smtp_port
        self._mittente = impostazioni.consorzio_email or "adflow@localhost"
        self._nome_mittente = impostazioni.consorzio_nome or "AdFlow"
        self._tls = impostazioni.smtp_tls
        self._utente = impostazioni.smtp_utente
        self._password = impostazioni.smtp_password

    def _connetti(self) -> smtplib.SMTP:
        contesto = ssl.create_default_context()
        if self._tls == "ssl":
            return smtplib.SMTP_SSL(
                self._host, self._porta, timeout=10, context=contesto
            )
        smtp = smtplib.SMTP(self._host, self._porta, timeout=10)
        if self._tls == "starttls":
            try:
                smtp.starttls(context=contesto)
            except BaseException:
                smtp.close()
                raise
        return smtp

    def invia(self, email: Email) -> None:
        messaggio = EmailMessage()
        messaggio["From"] = formataddr((self._nome_mittente, self._mittente))
        messaggio["To"] = email.destinatario
        messaggio["Subject"] = email.oggetto
        # Data e identificativo: un server vero e i filtri anti-spam li vogliono.
        messaggio["Date"] = formatdate(localtime=True)
        dominio = self._mittente.rpartition("@")[2] or "localhost"
        messaggio["Message-ID"] = make_msgid(domain=dominio)
        messaggio.set_content(email.corpo)
        for allegato in email.allegati:
            tipo, _, sottotipo = allegato.mime.partition("/")
            messaggio.add_attachment(
                allegato.contenuto,
                maintype=tipo or "application",
                subtype=sottotipo or "octet-stream",
                filename=allegato.nome,
            )
        try:
            with self._connetti() as smtp:
                if self._utente:
                    smtp.login(self._utente, self._password)
                smtp.send_message(messaggio)
        except (OSError, smtplib.SMTPException) as errore:
            # Il messaggio dell'eccezione può contenere dati del destinatario:
            # non lo facciamo propagare, il chiamante logga solo il tipo.
            raise ErroreInvio(type(errore).__name__) from None
