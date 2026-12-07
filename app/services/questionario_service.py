from app.database import db
from app.repositories.questionario_repository import QuestionarioRepository as Repo, ENTIDADES
from sqlalchemy.exc import IntegrityError

class QuestionarioService:
    @staticmethod
    def salvar(cid, entidade, dados, rid=None):
        try:
            campanha=Repo.campanha(cid, bloquear=True)
            if not campanha or campanha['status']!='RASCUNHO':
                raise ValueError('Somente rascunhos podem ser alterados.')
            if rid is not None and not Repo.buscar(cid, entidade, rid):
                raise ValueError('Registro não encontrado nesta campanha.')
            for campo, tabela in [('id_bloco','blocos'),('id_dimensao','dimensoes'),('id_escala','escalas'),('id_pergunta','perguntas')]:
                if campo in dados:
                    dados[campo]=dados[campo] or None
                    if dados[campo] is not None and not Repo.buscar(cid,tabela,dados[campo]):
                        raise ValueError('Referência inválida nesta campanha.')
            for campo, valor in dados.items():
                if isinstance(valor,str): dados[campo]=valor.strip() or None
            if entidade=='perguntas':
                afirmativa=dados['categoria']=='AFIRMATIVA_GPTW'
                if afirmativa and (not dados['id_dimensao'] or dados['tipo_resposta']!='LIKERT'):
                    raise ValueError('Afirmativas FUNFARME exigem dimensão e escala Likert.')
                if dados['categoria']=='ABERTA' and dados['tipo_resposta']!='TEXTO_LIVRE':
                    raise ValueError('Perguntas abertas exigem texto livre.')
                dados['obrigatoria']=afirmativa
                if dados['compoe_indicador'] and not dados['id_dimensao']:
                    raise ValueError('Selecione uma dimensão para compor o indicador.')
            if entidade=='perguntas_configuracoes':
                p=Repo.buscar(cid,'perguntas',dados['id_pergunta'])
                tipo=p['tipo_resposta']
                if tipo=='LIKERT':
                    escala=Repo.buscar(cid,'escalas',dados['id_escala']) if dados['id_escala'] else None
                    if not escala or not escala['ativo'] or escala['tipo_escala']!='LIKERT':
                        raise ValueError('Selecione uma escala Likert ativa.')
                elif dados['id_escala']:
                    raise ValueError('Escala vinculada é reservada a perguntas Likert nesta interface.')
                nums=[dados[k] for k in ('valor_minimo','valor_maximo','intervalo')]
                if tipo=='ESCALA_NUMERICA' or any(x is not None for x in nums):
                    if tipo!='ESCALA_NUMERICA' or any(x is None for x in nums) or nums[1]<=nums[0] or nums[2]<=0 or (nums[1]-nums[0])%nums[2]!=0:
                        raise ValueError('Informe mínimo, máximo e intervalo numérico válidos e divisíveis.')
            if entidade=='perguntas_alternativas':
                p=Repo.buscar(cid,'perguntas',dados['id_pergunta'])
                if p['tipo_resposta'] not in ('SELECAO_UNICA','SELECAO_MULTIPLA','LISTA_SELECAO'):
                    raise ValueError('Alternativas específicas exigem pergunta de seleção.')
            resultado=Repo.salvar(cid,entidade,dados,rid)
            if resultado is None: raise ValueError('Registro não encontrado.')
            db.session.commit()
            return resultado
        except IntegrityError as erro:
            db.session.rollback()
            if getattr(erro.orig,'sqlstate',None)=='23505':
                raise ValueError('Código, número, ordem ou configuração já existente.') from None
            raise ValueError('Dados incompatíveis com as regras do banco.') from None
        except Exception:
            db.session.rollback()
            raise
