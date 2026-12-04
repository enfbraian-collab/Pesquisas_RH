from sqlalchemy import text
from app.database import db

VIEWS = {'participacao':'vw_participacao_campanhas','extra':'vw_participacao_extra_15','geral':'vw_favorabilidade_campanhas','dimensoes':'vw_favorabilidade_dimensoes','perguntas':'vw_favorabilidade_perguntas','evolucao':'vw_evolucao_participacao','demografia':'vw_distribuicao_demografica','experiencia':'vw_indicadores_experiencia'}
ORDENS = {'dimensoes':'ordem','perguntas':'numero_original','evolucao':'dia','demografia':'numero_original, alternativa','experiencia':'numero_original'}

def campanhas():
    return [dict(x) for x in db.session.execute(text('SELECT id_campanha,campanha,status_campanha FROM analytics.vw_participacao_campanhas ORDER BY id_campanha DESC')).mappings()]

def consultar(cid):
    dados={}
    for chave,view in VIEWS.items():
        ordem=ORDENS.get(chave,'id_campanha')
        dados[chave]=[dict(x) for x in db.session.execute(text(f'SELECT * FROM analytics.{view} WHERE id_campanha=:cid ORDER BY {ordem}'),{'cid':cid}).mappings()]
    return dados
