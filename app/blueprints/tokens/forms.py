from flask_wtf import FlaskForm
from wtforms import IntegerField, BooleanField, SubmitField
from wtforms.validators import InputRequired, NumberRange, DataRequired
class GerarForm(FlaskForm):
    quantidade=IntegerField('Quantidade',validators=[InputRequired(),NumberRange(min=1,max=10000)])
    confirmar=BooleanField('Entendo que o Excel é confidencial e não poderá ser recuperado.',validators=[DataRequired()])
    submit=SubmitField('Gerar e baixar Excel')
class InvalidarForm(FlaskForm):
    confirmar=BooleanField('Confirmo a invalidação dos acessos ainda disponíveis deste lote.',validators=[DataRequired()])
    submit=SubmitField('Invalidar disponíveis')
