from sqlalchemy import text
from app.database import db

def listar():
    return db.session.execute(text('SELECT c.id_campanha,c.nome,c.slug,c.status,c.total_elegiveis, v.emitidos,v.disponiveis,v.invalidados,v.expirados,v.andamento,v.finalizados FROM pesquisa.campanhas c LEFT JOIN participacao.vw_totais_tokens_13 v USING(id_campanha) ORDER BY c.id_campanha DESC')).mappings().all()

def lotes(cid):
    return db.session.execute(text('SELECT * FROM participacao.vw_lotes_13 WHERE id_campanha=:cid ORDER BY id_lote DESC'),{'cid':cid}).mappings().all()

def emitir(cid,ator,h,r):
    return db.session.execute(text('SELECT participacao.fn_emitir_lote_13(:cid,:ator,CAST(:h AS text[]),CAST(:r AS text[]))'),dict(cid=cid,ator=ator,h=h,r=r)).scalar_one()

def invalidar(cid,lote,ator):
    return db.session.execute(text('SELECT participacao.fn_invalidar_lote_13(:cid,:lote,:ator)'),dict(cid=cid,lote=lote,ator=ator)).scalar_one()
