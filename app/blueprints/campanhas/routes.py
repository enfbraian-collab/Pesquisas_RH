from flask import render_template, request, redirect, url_for, flash, abort, current_app
from flask_login import current_user
from app.blueprints.campanhas import campanhas_bp
from app.blueprints.campanhas.forms import CampanhaForm, CancelarCampanhaForm
from app.blueprints.auth.forms import LogoutForm
from app.utils.decorators import gestor_required
from app.repositories.campanha_repository import CampanhaRepository as Repo
from app.services.campanha_service import CampanhaService as Service, FUSO


def buscar_ou_404(id_campanha):
    if not 1 <= id_campanha <= 9223372036854775807:
        abort(404)
    campanha = Repo.buscar(id_campanha)
    if campanha is None:
        abort(404)
    return campanha


@campanhas_bp.get('/')
@gestor_required
def index():
    campanhas = Repo.listar()
    indicadores = {'total':len(campanhas)}
    for status in ('RASCUNHO','PROGRAMADA','ATIVA','ENCERRADA','CANCELADA'):
        indicadores[status.lower()] = sum(c['status']==status for c in campanhas)
    return render_template('campanhas/index.html', campanhas=campanhas, indicadores=indicadores, logout_form=LogoutForm())


@campanhas_bp.route('/nova', methods=['GET','POST'])
@gestor_required
def nova():
    form = CampanhaForm()
    if form.validate_on_submit():
        try:
            id_campanha = Service.criar(form.dados(),current_user.id_usuario)
            flash('Campanha cadastrada com sucesso.','success')
            return redirect(url_for('campanhas.detalhes',id_campanha=id_campanha))
        except ValueError as erro:
            flash(str(erro),'warning')
        except Exception:
            current_app.logger.error('Falha ao cadastrar campanha.')
            flash('Não foi possível cadastrar a campanha.','danger')
    return render_template('campanhas/form.html',form=form,campanha=None,titulo='Nova campanha',modo='criar',logout_form=LogoutForm())


@campanhas_bp.get('/<int:id_campanha>')
@gestor_required
def detalhes(id_campanha):
    return render_template('campanhas/detalhes.html',campanha=buscar_ou_404(id_campanha),cancelar_form=CancelarCampanhaForm(),logout_form=LogoutForm())


@campanhas_bp.route('/<int:id_campanha>/editar',methods=['GET','POST'])
@gestor_required
def editar(id_campanha):
    campanha = buscar_ou_404(id_campanha)
    if campanha['status'] != 'RASCUNHO':
        abort(403)
    form = CampanhaForm()
    if request.method == 'GET':
        for campo in form.dados():
            valor = campanha[campo]
            if campo in ('data_inicio','data_fim') and valor is not None:
                valor = valor.astimezone(FUSO).replace(tzinfo=None)
            getattr(form,campo).data = valor
    if form.validate_on_submit():
        try:
            Service.editar(id_campanha,form.dados())
            flash('Campanha atualizada com sucesso.','success')
            return redirect(url_for('campanhas.detalhes',id_campanha=id_campanha))
        except ValueError as erro:
            flash(str(erro),'warning')
        except Exception:
            current_app.logger.error('Falha ao editar campanha.')
            flash('Não foi possível atualizar a campanha.','danger')
    return render_template('campanhas/form.html',form=form,campanha=campanha,titulo='Editar campanha',modo='editar',logout_form=LogoutForm())


@campanhas_bp.post('/<int:id_campanha>/cancelar')
@gestor_required
def cancelar(id_campanha):
    buscar_ou_404(id_campanha)
    if not CancelarCampanhaForm().validate_on_submit():
        abort(400)
    try:
        Service.cancelar(id_campanha)
        flash('Campanha cancelada.','success')
    except ValueError as erro:
        flash(str(erro),'warning')
    except Exception:
        current_app.logger.error('Falha ao cancelar campanha.')
        flash('Não foi possível cancelar a campanha.','danger')
    return redirect(url_for('campanhas.detalhes',id_campanha=id_campanha))
