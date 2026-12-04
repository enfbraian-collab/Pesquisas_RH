from flask_wtf import FlaskForm
from wtforms import PasswordField, IntegerField
from wtforms.validators import DataRequired, Length, InputRequired, NumberRange
class IniciarForm(FlaskForm):
    token=PasswordField('Token de acesso',validators=[DataRequired(),Length(min=43,max=43)])
class RecuperarForm(FlaskForm):
    campanha=IntegerField('ID da campanha',validators=[InputRequired(),NumberRange(min=1,max=9223372036854775807)])
    codigo=PasswordField('Código de recuperação',validators=[DataRequired(),Length(min=32,max=32)])
class SairForm(FlaskForm):
    pass

class PublicoForm(FlaskForm):
    pass

class RecuperarPublicoForm(FlaskForm):
    codigo=PasswordField('Código de recuperação',validators=[DataRequired(),Length(min=32,max=32)])
