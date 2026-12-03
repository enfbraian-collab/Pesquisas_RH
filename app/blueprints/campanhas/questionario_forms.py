from flask_wtf import FlaskForm
from wtforms import StringField, TextAreaField, IntegerField, DecimalField, BooleanField, SelectField, SubmitField
from wtforms.validators import InputRequired, Optional, Length, NumberRange, Regexp


def texto(label, limite=500, obrigatorio=True, longo=False):
    return (TextAreaField if longo else StringField)(label, validators=[InputRequired() if obrigatorio else Optional(), Length(max=limite)], filters=[lambda x: x.strip() if x else None])

def inteiro(label, minimo=1, maximo=32767, opcional=False):
    return IntegerField(label, validators=[Optional() if opcional else InputRequired(), NumberRange(min=minimo,max=maximo)])

def escolha(label, valores):
    return SelectField(label, choices=[(x,x.replace('_',' ').capitalize()) for x in valores.split()], validators=[InputRequired()])

def referencia(label, opcional=False):
    return SelectField(label, coerce=int, choices=[], validators=[Optional() if opcional else InputRequired()])

def decimal(label):
    return DecimalField(label, places=None, validators=[Optional(), NumberRange(min=-1000000000,max=1000000000)])

class Base(FlaskForm):
    submit = SubmitField('Salvar')

class BlocoForm(Base):
    codigo=texto('Código',50)
    nome=texto('Nome',150)
    descricao=texto('Descrição',4000,False,True)
    mensagem_transicao=texto('Mensagem de transição',4000,False,True)
    ordem=inteiro('Ordem')

class DimensaoForm(Base):
    codigo=texto('Código',50)
    nome=texto('Nome',100)
    descricao=texto('Descrição',4000,False,True)
    ordem=inteiro('Ordem')
    compoe_indicador=BooleanField('Compõe indicador',default=True)

class EscalaForm(Base):
    codigo=texto('Código',50)
    nome=texto('Nome',150)
    descricao=texto('Descrição',4000,False,True)
    tipo_escala=escolha('Tipo','LIKERT ORDINAL BINARIA')
    ativo=BooleanField('Ativa',default=True)

class ItemForm(Base):
    id_escala=referencia('Escala')
    codigo=texto('Código',50)
    descricao=texto('Descrição',250)
    valor_numerico=decimal('Valor numérico')
    ordem=inteiro('Ordem')
    classificacao=escolha('Classificação','FAVORAVEL NEUTRA DESFAVORAVEL NAO_APLICAVEL')
    compoe_calculo=BooleanField('Compõe cálculo',default=True)
    cor_hex=StringField('Cor hexadecimal',validators=[Optional(),Regexp(r'^#[0-9a-fA-F]{6}$')])

class PerguntaForm(Base):
    id_bloco=referencia('Bloco')
    id_dimensao=referencia('Dimensão',True)
    numero_original=inteiro('Número original',maximo=2147483647)
    ordem=inteiro('Ordem dentro do bloco')
    enunciado=texto('Enunciado',10000,True,True)
    texto_apoio=texto('Texto de apoio',4000,False,True)
    categoria=escolha('Categoria','AFIRMATIVA_GPTW DEMOGRAFICA EXPERIENCIA_PROFISSIONAL ABERTA')
    tipo_resposta=escolha('Tipo de resposta','LIKERT SELECAO_UNICA SELECAO_MULTIPLA ESCALA_NUMERICA LISTA_SELECAO TEXTO_LIVRE')
    obrigatoria=BooleanField('Obrigatória',default=True)
    compoe_indicador=BooleanField('Compõe indicador',default=True)

class AlternativaForm(Base):
    id_pergunta=referencia('Pergunta')
    codigo=texto('Código',50)
    descricao=texto('Descrição',500)
    valor_numerico=decimal('Valor numérico')
    ordem=inteiro('Ordem')
    permite_complemento=BooleanField('Permite complemento')
    exclusiva=BooleanField('Exclusiva')
    ativo=BooleanField('Ativa',default=True)

class ConfigForm(Base):
    id_pergunta=referencia('Pergunta')
    id_escala=referencia('Escala',True)
    valor_minimo=decimal('Valor mínimo')
    valor_maximo=decimal('Valor máximo')
    intervalo=decimal('Intervalo')
    minimo_selecoes=inteiro('Mínimo de seleções',0,opcional=True)
    maximo_selecoes=inteiro('Máximo de seleções',opcional=True)
    minimo_caracteres=inteiro('Mínimo de caracteres',0,2147483647,True)
    maximo_caracteres=inteiro('Máximo de caracteres',1,2147483647,True)
    rotulo_minimo=texto('Rótulo mínimo',150,False)
    rotulo_maximo=texto('Rótulo máximo',150,False)
    placeholder=texto('Texto de orientação',250,False)

FORMS={'blocos':BlocoForm,'dimensoes':DimensaoForm,'escalas':EscalaForm,'escalas_itens':ItemForm,'perguntas':PerguntaForm,'perguntas_alternativas':AlternativaForm,'perguntas_configuracoes':ConfigForm}
