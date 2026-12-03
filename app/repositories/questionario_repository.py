from sqlalchemy import text
from app.database import db

# Identificadores SQL exclusivamente definidos no código.
ENTIDADES = {
    'blocos': ('id_bloco', 'codigo nome descricao mensagem_transicao ordem'),
    'dimensoes': ('id_dimensao', 'codigo nome descricao ordem compoe_indicador'),
    'escalas': ('id_escala', 'codigo nome descricao tipo_escala ativo'),
    'escalas_itens': ('id_item', 'id_escala codigo descricao valor_numerico ordem classificacao compoe_calculo cor_hex'),
    'perguntas': ('id_pergunta', 'id_bloco id_dimensao numero_original ordem enunciado texto_apoio categoria tipo_resposta obrigatoria compoe_indicador'),
    'perguntas_alternativas': ('id_alternativa', 'id_pergunta codigo descricao valor_numerico ordem permite_complemento exclusiva ativo'),
    'perguntas_configuracoes': ('id_configuracao', 'id_pergunta id_escala valor_minimo valor_maximo intervalo minimo_selecoes maximo_selecoes minimo_caracteres maximo_caracteres rotulo_minimo rotulo_maximo placeholder'),
}

class QuestionarioRepository:
    @staticmethod
    def campanha(cid, bloquear=False):
        sql = 'SELECT * FROM pesquisa.campanhas WHERE id_campanha=:cid'
        if bloquear:
            sql += ' FOR UPDATE'
        return db.session.execute(text(sql), {'cid':cid}).mappings().one_or_none()

    @staticmethod
    def listar(cid, entidade):
        pk, campos = ENTIDADES[entidade]
        ordem = 'ordem, ' + pk if 'ordem' in campos.split() else pk
        return db.session.execute(text(f'SELECT * FROM pesquisa.{entidade} WHERE id_campanha=:cid ORDER BY {ordem}'), {'cid':cid}).mappings().all()

    @staticmethod
    def buscar(cid, entidade, rid):
        pk, _ = ENTIDADES[entidade]
        return db.session.execute(text(f'SELECT * FROM pesquisa.{entidade} WHERE id_campanha=:cid AND {pk}=:rid'), {'cid':cid,'rid':rid}).mappings().one_or_none()

    @staticmethod
    def salvar(cid, entidade, dados, rid=None):
        pk, campos = ENTIDADES[entidade]
        campos = campos.split()
        if set(dados) != set(campos):
            raise ValueError('Campos incompatíveis.')
        params = dict(dados, cid=cid, rid=rid)
        if rid is None:
            sql = f"INSERT INTO pesquisa.{entidade} (id_campanha, {', '.join(campos)}) VALUES (:cid, {', '.join(':'+c for c in campos)}) RETURNING {pk}"
        else:
            sql = f"UPDATE pesquisa.{entidade} SET {', '.join(c+'=:'+c for c in campos)}, atualizado_em=NOW() WHERE id_campanha=:cid AND {pk}=:rid RETURNING {pk}"
        return db.session.execute(text(sql), params).scalar_one_or_none()

    @staticmethod
    def inconsistencias(cid):
        return db.session.execute(text('SELECT * FROM pesquisa.vw_inconsistencias_perguntas WHERE id_campanha=:cid ORDER BY numero_original'), {'cid':cid}).mappings().all()
