from flask import render_template, request, redirect, url_for, flash, abort, current_app
from flask_wtf import FlaskForm
from flask_wtf.file import FileField, FileRequired, FileAllowed
from wtforms import BooleanField, SubmitField
from wtforms.validators import DataRequired
from app.blueprints.campanhas import campanhas_bp
from app.blueprints.auth.forms import LogoutForm
from app.utils.decorators import gestor_required
from app.blueprints.campanhas.questionario_routes import campanha_ou_404
from app.services.importacao_gptw import ler_planilha, importar, ESCALA
from app.database import db

class ImportacaoForm(FlaskForm):
    arquivo=FileField('Planilha FUNFARME',validators=[FileRequired(),FileAllowed(['xlsx'],'Selecione um Excel .xlsx')])
    confirmar=BooleanField('Conferi a prévia e aceito a escala de respostas')
    previa=SubmitField('Pré-visualizar')
    gravar=SubmitField('Importar 79 questões')

@campanhas_bp.route('/<int:id_campanha>/questionario/importar',methods=['GET','POST'])
@gestor_required
def importar_questionario(id_campanha):
    campanha=campanha_ou_404(id_campanha)
    if campanha['status']!='RASCUNHO': abort(403)
    form=ImportacaoForm(); linhas=[]
    if form.validate_on_submit():
        try:
            linhas=ler_planilha(form.arquivo.data.stream.read(2_000_001))
            if form.gravar.data:
                if not form.confirmar.data: raise ValueError('Confirme a revisão antes de importar.')
                importar(id_campanha,linhas)
                flash('79 questões importadas com sucesso. Questão 80 pendente de unidades. Revise a escala antes da publicação.','success')
                return redirect(url_for('campanhas.questionario',id_campanha=id_campanha))
        except ValueError as e: db.session.rollback(); flash(str(e),'warning')
        except Exception: db.session.rollback(); current_app.logger.error('Falha na importação FUNFARME.'); flash('Importação não concluída. Nenhum registro gravado. Confira as permissões e regras do banco.','danger')
    return render_template('campanhas/importacao.html',campanha=campanha,form=form,linhas=linhas,escala=ESCALA,logout_form=LogoutForm())
