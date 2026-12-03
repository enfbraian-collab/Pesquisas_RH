import secrets
from hashlib import sha256
from io import BytesIO
from openpyxl import Workbook
from app.database import db
from app.repositories import token_repository as repo

def gerar(cid,ator,n):
    if not 1 <= n <= 10000: raise ValueError('Quantidade inválida')
    pares=[(secrets.token_urlsafe(32),secrets.token_urlsafe(24)) for _ in range(n)]
    digest=lambda s: sha256(s.encode('ascii')).hexdigest()
    try:
        lote=repo.emitir(cid,ator,[digest(t) for t,r in pares],[digest(r) for t,r in pares])
        wb=Workbook(write_only=True)
        ws=wb.create_sheet('Credenciais')
        ws.append(['Campanha ID','Lote','Token','Código de recuperação'])
        for t,r in pares: ws.append([cid,lote,t,r])
        buf=BytesIO(); wb.save(buf); buf.seek(0)
        db.session.commit()
        return lote,buf
    except Exception:
        db.session.rollback(); raise

def invalidar(cid,lote,ator):
    try:
        n=repo.invalidar(cid,lote,ator); db.session.commit(); return n
    except Exception:
        db.session.rollback(); raise
