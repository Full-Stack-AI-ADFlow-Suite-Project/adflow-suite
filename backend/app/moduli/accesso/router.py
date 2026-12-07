"""Endpoint del modulo accesso: chiamano service.py, senza logica di business."""

from datetime import datetime
from collections.abc import Awaitable, Callable
from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.routing import APIRoute
from sqlalchemy.orm import Session
from starlette.concurrency import run_in_threadpool

from app.core.db import get_db
from app.core.orologio import adesso
from app.core.limite_login import prenota, prenota_invito
from app.core.eventi_sicurezza import registra, id_richiesta

from . import service
from .models import Utente
from .schemas import Attivazione, InvitoValido, Login, TokenInvito, UtentePubblico
from .email import identita_login


def cookie_sicuro(request: Request) -> bool:
    return service.cookie_sicuro(request)


class RottaAccesso(APIRoute):
    """Non riflette dati del login nei dettagli degli errori di validazione."""

    def get_route_handler(self) -> Callable[[Request], Awaitable[Response]]:
        originale = super().get_route_handler()

        async def senza_credenziali(request: Request) -> Response:
            ip = request.client.host if request.client else "assente"
            if request.method == "POST" and request.url.path == "/api/auth/login":
                await run_in_threadpool(prenota, "ip", ip, adesso())
            elif request.method == "POST" and request.url.path in (
                "/api/auth/invito",
                "/api/auth/attiva",
            ):
                await run_in_threadpool(prenota_invito, ip, adesso())
            try:
                return await originale(request)
            except RequestValidationError:
                registra("auth_invalid_input", id_richiesta(request))
                return JSONResponse(
                    status_code=422,
                    content={"detail": "Dati di accesso non validi."},
                    headers={"Cache-Control": "no-store"},
                )

        return senza_credenziali


router = APIRouter(tags=["accesso"], route_class=RottaAccesso)


@router.post("/auth/login", response_model=UtentePubblico)
def login(
    dati: Login,
    request: Request,
    response: Response,
    db: Annotated[Session, Depends(get_db, scope="function")],
    ora: Annotated[datetime, Depends(adesso)],
) -> Utente:
    prenota("account", identita_login(dati.email), ora)
    utente, token = service.login(
        db, dati.email, dati.password, ora, request.cookies.get(service.COOKIE_SESSIONE)
    )
    response.set_cookie(
        service.COOKIE_SESSIONE,
        token,
        max_age=int(service.durata_sessione(utente.ruolo).total_seconds()),
        httponly=True,
        secure=cookie_sicuro(request),
        samesite="lax",
        path="/",
    )
    response.headers["Cache-Control"] = "no-store"
    return utente


@router.post("/auth/logout", status_code=204)
def logout(
    request: Request, db: Annotated[Session, Depends(get_db, scope="function")]
) -> Response:
    service.logout(db, request.cookies.get(service.COOKIE_SESSIONE))
    response = Response(status_code=204, headers={"Cache-Control": "no-store"})
    response.delete_cookie(
        service.COOKIE_SESSIONE,
        path="/",
        httponly=True,
        secure=cookie_sicuro(request),
        samesite="lax",
    )
    return response


@router.get("/auth/me", response_model=UtentePubblico)
def me(
    response: Response, utente: Annotated[Utente, Depends(service.utente_corrente)]
) -> Utente:
    response.headers["Cache-Control"] = "no-store"
    return utente


@router.post("/auth/invito", response_model=InvitoValido)
def invito(
    dati: TokenInvito,
    request: Request,
    response: Response,
    db: Annotated[Session, Depends(get_db, scope="function")],
    ora: Annotated[datetime, Depends(adesso)],
) -> Utente:
    """Dice se il link di attivazione vale ancora, senza consumarlo (ADR-128)."""
    response.headers["Cache-Control"] = "no-store"
    try:
        return service.verifica_invito(db, dati.token, ora)
    except service.InvitoNonValido:
        registra("invite_invalid", id_richiesta(request))
        raise


@router.post("/auth/attiva", response_model=InvitoValido)
def attiva(
    dati: Attivazione,
    request: Request,
    response: Response,
    db: Annotated[Session, Depends(get_db, scope="function")],
    ora: Annotated[datetime, Depends(adesso)],
) -> Utente:
    """L'artigiano sceglie la password; poi entra dalla pagina di accesso."""
    response.headers["Cache-Control"] = "no-store"
    try:
        return service.attiva_accesso(db, dati.token, dati.password, ora)
    except service.InvitoNonValido:
        registra("invite_invalid", id_richiesta(request))
        raise
