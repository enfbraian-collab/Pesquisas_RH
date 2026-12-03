import re
import unicodedata
from uuid import uuid4
from datetime import timezone, timedelta
from urllib.parse import urlsplit
from app.database import db
from app.repositories.campanha_repository import CampanhaRepository as Repo

FUSO = timezone(timedelta(hours=-3))


class CampanhaService:
    @staticmethod
    def validar(dados):
        d = dict(dados)
        for campo in ('nome','descricao','video_url','mensagem_boas_vindas','mensagem_agradecimento'):
            d[campo] = (d.get(campo) or '').strip() or None
        if not d['nome'] or len(d['nome']) > 200:
            raise ValueError('Informe um nome de até 200 caracteres.')
        for campo, minimo, maximo in [('ano_referencia',2026,2100),('perguntas_por_tela',1,10),('minimo_respondentes',10,2147483647)]:
            if not isinstance(d.get(campo),int) or not minimo <= d[campo] <= maximo:
                raise ValueError(f'Valor inválido: {campo}.')
        if d.get('total_elegiveis') is not None and not 1 <= d['total_elegiveis'] <= 2147483647:
            raise ValueError('Total de elegíveis inválido.')
        for campo in ('data_inicio','data_fim'):
            if d.get(campo) is not None:
                dt = d[campo]
                d[campo] = dt.replace(tzinfo=FUSO) if dt.tzinfo is None else dt
        if d.get('data_inicio') and d.get('data_fim') and d['data_fim'] <= d['data_inicio']:
            raise ValueError('O encerramento deve ser posterior ao início.')
        if d['video_url']:
            url = urlsplit(d['video_url'])
            if url.scheme != 'https' or not url.hostname or url.username or url.password or len(d['video_url']) > 2048:
                raise ValueError('Informe uma URL HTTPS válida para o vídeo.')
        return d

    @classmethod
    def criar(cls, dados, criado_por):
        try:
            d = cls.validar(dados)
            base = unicodedata.normalize('NFKD',d['nome']).encode('ascii','ignore').decode().lower()
            base = re.sub(r'[^a-z0-9]+','-',base).strip('-')[:110].rstrip('-') or 'campanha'
            d.update(slug=f'{base}-{uuid4().hex}', criado_por=criado_por)
            id_campanha = Repo.criar(d)
            db.session.commit()
            return id_campanha
        except Exception:
            db.session.rollback()
            raise

    @classmethod
    def editar(cls, id_campanha, dados):
        try:
            d = cls.validar(dados)
            if Repo.atualizar(id_campanha,d) is None:
                raise ValueError('Somente campanhas em rascunho podem ser editadas.')
            db.session.commit()
        except Exception:
            db.session.rollback()
            raise

    @staticmethod
    def cancelar(id_campanha):
        try:
            if Repo.cancelar(id_campanha) is None:
                raise ValueError('Somente rascunhos podem ser cancelados nesta etapa.')
            db.session.commit()
        except Exception:
            db.session.rollback()
            raise
