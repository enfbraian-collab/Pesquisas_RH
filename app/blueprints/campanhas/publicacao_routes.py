from flask import render_template, abort, redirect, url_for, flash, current_app
from flask_wtf import FlaskForm
from wtforms import BooleanField, SubmitField
from wtforms.validators import DataRequired
from app.blueprints.campanhas import campanhas_bp
from app.blueprints.auth.forms import LogoutForm
from app.utils.decorators import gestor_required
from app.services.publicacao_service import carregar, pendencias, publicar

class PublicacaoForm(FlaskForm):
    confirmar = BooleanField('Revisei o conteúdo, a escala Likert e as regras de confidencialidade.', validators=[DataRequired()])
    submit = SubmitField('Publicar campanha')

def obter(cid):
    if not 1 <= cid <= 9223372036854775807: abort(404)
    try: return carregar(cid)
    except LookupError: abort(404)

@campanhas_bp.get('/<int:id_campanha>/previsualizar')
@gestor_required
def previsualizar(id_campanha):
    c, paginas, erros = obter(id_campanha)
    return render_template('campanhas/previa_colaborador.html', campanha=c, paginas=paginas, erros=erros, total=sum(len(p['perguntas']) for p in paginas))

@campanhas_bp.route('/<int:id_campanha>/publicacao', methods=['GET','POST'])
@gestor_required
def publicacao(id_campanha):
    c, paginas, erros = obter(id_campanha)
    bloqueios = pendencias(c, erros)
    form = PublicacaoForm()
    if form.validate_on_submit():
        try:
            status = publicar(id_campanha, form.confirmar.data)
            flash(f'Campanha publicada: {status}.','success')
            return redirect(url_for('campanhas.detalhes', id_campanha=id_campanha))
        except ValueError as e: flash(str(e),'warning')
        except Exception:
            current_app.logger.error('Falha na publicação da campanha %s', id_campanha)
            flash('Não foi possível publicar a campanha.','danger')
    return render_template('campanhas/publicacao.html', campanha=c, bloqueios=bloqueios, form=form, logout_form=LogoutForm())
