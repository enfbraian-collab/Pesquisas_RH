import re
from app.services.participante_service import digest
from app.repositories import resposta_repository as repo
from app.database import db

def executar(segredo,operacao,*args):
    if not re.fullmatch(r'[A-Za-z0-9_-]{43}',segredo or ''):
        raise PermissionError()
    try:
        resultado=operacao(digest(segredo),*args)
        db.session.commit()
        return resultado
    except Exception:
        db.session.rollback()
        raise

def paginas(dados):
    n=dados['por_tela']
    return [dados['perguntas'][i:i+n] for i in range(0,len(dados['perguntas']),n)]
