from sqlalchemy import text
from app.database import db


class CampanhaRepository:
    @staticmethod
    def listar():
        return db.session.execute(text('''SELECT c.*, (SELECT count(*) FROM pesquisa.perguntas p WHERE p.id_campanha=c.id_campanha) AS total_perguntas FROM pesquisa.campanhas c ORDER BY ano_referencia DESC, id_campanha DESC''')).mappings().all()

    @staticmethod
    def buscar(id_campanha, bloquear=False):
        sql = 'SELECT * FROM pesquisa.campanhas WHERE id_campanha=:id'
        if bloquear:
            sql += ' FOR UPDATE'
        return db.session.execute(text(sql), {'id': id_campanha}).mappings().one_or_none()

    @staticmethod
    def criar(dados):
        return db.session.execute(text('''INSERT INTO pesquisa.campanhas (nome,slug,descricao,ano_referencia,data_inicio,data_fim,video_url,mensagem_boas_vindas,mensagem_agradecimento,perguntas_por_tela,total_elegiveis,minimo_respondentes,criado_por,status) VALUES (:nome,:slug,:descricao,:ano_referencia,:data_inicio,:data_fim,:video_url,:mensagem_boas_vindas,:mensagem_agradecimento,:perguntas_por_tela,:total_elegiveis,:minimo_respondentes,:criado_por,'RASCUNHO') RETURNING id_campanha'''), dados).scalar_one()

    @staticmethod
    def atualizar(id_campanha, dados):
        return db.session.execute(text('''UPDATE pesquisa.campanhas SET nome=:nome,descricao=:descricao,ano_referencia=:ano_referencia,data_inicio=:data_inicio,data_fim=:data_fim,video_url=:video_url,mensagem_boas_vindas=:mensagem_boas_vindas,mensagem_agradecimento=:mensagem_agradecimento,perguntas_por_tela=:perguntas_por_tela,total_elegiveis=:total_elegiveis,minimo_respondentes=:minimo_respondentes,atualizado_em=NOW() WHERE id_campanha=:id AND status='RASCUNHO' RETURNING id_campanha'''), {**dados,'id':id_campanha}).scalar_one_or_none()

    @staticmethod
    def cancelar(id_campanha):
        return db.session.execute(text("UPDATE pesquisa.campanhas SET status='CANCELADA', atualizado_em=NOW() WHERE id_campanha=:id AND status='RASCUNHO' RETURNING id_campanha"), {'id':id_campanha}).scalar_one_or_none()
