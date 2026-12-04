from sqlalchemy import text
from app.database import db

def executar(sql, **params):
    return db.session.execute(text(sql), params)

def limite(chave):
    return executar('SELECT participacao.fn_limite_135(:k)', k=chave).scalar_one()

def acesso(modo, cid, cred, segredo):
    return executar('SELECT participacao.fn_acesso_135(:m, CAST(:c AS bigint), :t, :h)', m=modo,c=cid,t=cred,h=segredo).scalar_one()

def sessao(h):
    return executar('SELECT * FROM participacao.fn_sessao_135(:h)', h=h).mappings().one_or_none()

def sair(h):
    executar('SELECT participacao.fn_sair_135(:h)', h=h)

def campanha_publica(slug):
    return executar("""SELECT id_campanha,nome,slug,mensagem_boas_vindas,video_url,
        (status='ATIVA' AND publicado_em<=clock_timestamp() AND data_inicio<=clock_timestamp() AND data_fim>clock_timestamp()) IS TRUE AS aberta
        FROM pesquisa.campanhas WHERE slug=:slug AND publicado_em IS NOT NULL""", slug=slug).mappings().one_or_none()

def emitir_publica(cid,th,rh,sh):
    return executar('SELECT participacao.fn_emitir_credencial_publica_136(:cid,:th,:rh,:sh)',cid=cid,th=th,rh=rh,sh=sh).scalar_one()
