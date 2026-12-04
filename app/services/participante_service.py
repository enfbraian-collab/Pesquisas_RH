import hashlib
import hmac
import re
import secrets
from flask import current_app
from sqlalchemy.exc import DBAPIError
from app.database import db
from app.repositories import participante_repository as repo

def digest(valor):
    return hashlib.sha256(valor.encode('ascii')).hexdigest()

def limitar(ip):
    chave=hmac.new(str(current_app.secret_key).encode(), ('gptw135:'+ip).encode(), hashlib.sha256).hexdigest()
    try:
        ok=repo.limite(chave); db.session.commit(); return ok
    except Exception:
        db.session.rollback(); raise

def autenticar(modo,cid,cred):
    tamanho=43 if modo=='iniciar' else 32
    if modo not in ('iniciar','recuperar') or not re.fullmatch(r'[A-Za-z0-9_-]{'+str(tamanho)+r'}',cred):
        return None
    segredo=secrets.token_urlsafe(32)
    try:
        ok=repo.acesso(modo,cid,digest(cred),digest(segredo))
        db.session.commit(); return segredo if ok else None
    except DBAPIError as exc:
        db.session.rollback()
        if getattr(exc.orig,'sqlstate',None)=='P0001': return None
        raise
    except Exception:
        db.session.rollback(); raise

def consultar(segredo):
    if not re.fullmatch(r'[A-Za-z0-9_-]{43}',segredo or ''): return None
    return repo.sessao(digest(segredo))

def sair(segredo):
    if re.fullmatch(r'[A-Za-z0-9_-]{43}',segredo or ''):
        try:
            repo.sair(digest(segredo)); db.session.commit()
        except Exception:
            db.session.rollback(); raise

def emitir_publica(cid):
    token=secrets.token_urlsafe(32)
    codigo=secrets.token_urlsafe(24)
    segredo=secrets.token_urlsafe(32)
    try:
        ok=repo.emitir_publica(cid,digest(token),digest(codigo),digest(segredo))
        db.session.commit()
        return (codigo,segredo) if ok else None
    except Exception:
        db.session.rollback(); raise
