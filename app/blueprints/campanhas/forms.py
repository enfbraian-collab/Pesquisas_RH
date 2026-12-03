from flask_wtf import FlaskForm
from wtforms import StringField, TextAreaField, IntegerField, DateTimeLocalField, SubmitField
from wtforms.validators import DataRequired, InputRequired, Optional, Length, NumberRange


class CampanhaForm(FlaskForm):
    nome = StringField('Nome da campanha', validators=[DataRequired(), Length(max=200)])
    descricao = TextAreaField('Descrição', validators=[Optional(), Length(max=10000)])
    ano_referencia = IntegerField('Ano de referência', default=2026, validators=[InputRequired(), NumberRange(2026,2100)])
    data_inicio = DateTimeLocalField('Início', format='%Y-%m-%dT%H:%M', validators=[Optional()])
    data_fim = DateTimeLocalField('Encerramento', format='%Y-%m-%dT%H:%M', validators=[Optional()])
    video_url = StringField('URL do vídeo', validators=[Optional(), Length(max=2048)])
    mensagem_boas_vindas = TextAreaField('Boas-vindas', validators=[Optional(), Length(max=10000)])
    mensagem_agradecimento = TextAreaField('Agradecimento', validators=[Optional(), Length(max=10000)])
    perguntas_por_tela = IntegerField('Perguntas por tela', default=5, validators=[InputRequired(), NumberRange(1,10)])
    total_elegiveis = IntegerField('Colaboradores elegíveis', validators=[Optional(), NumberRange(1,2147483647)])
    minimo_respondentes = IntegerField('Mínimo de respondentes', default=10, validators=[InputRequired(), NumberRange(10,2147483647)])
    submit = SubmitField('Salvar campanha')

    def dados(self):
        return {k:v for k,v in self.data.items() if k not in ('csrf_token','submit')}


class CancelarCampanhaForm(FlaskForm):
    submit = SubmitField('Cancelar campanha')
