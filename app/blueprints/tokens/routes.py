from flask import render_template, request, abort, send_file, flash, redirect, url_for, current_app
from flask_login import current_user
from app.blueprints.tokens import tokens_bp
from app.blueprints.tokens.forms import GerarForm, InvalidarForm
from app.blueprints.auth.forms import LogoutForm
from app.utils.decorators import gestor_required
from app.repositories import token_repository as repo
from app.services import token_service as service

@tokens_bp.get('/')
@gestor_required
def index():
    campanhas=repo.listar(); cid=request.args.get('id_campanha',type=int)
    c=next((x for x in campanhas if x['id_campanha']==cid),None) if cid is not None else next(iter(campanhas),None)
    if cid is not None and c is None: abort(404)
    return render_template('tokens/index.html',campanhas=campanhas,c=c,lotes=repo.lotes(c['id_campanha']) if c else [],form=GerarForm(),invalidar=InvalidarForm(),logout_form=LogoutForm())

@tokens_bp.post('/<int:cid>/gerar')
@gestor_required
def gerar(cid):
    form=GerarForm()
    if not form.validate_on_submit(): abort(400)
    try:
        lote,buf=service.gerar(cid,current_user.id_usuario,form.quantidade.data)
        resp=send_file(buf,as_attachment=True,download_name=f'funfarme_lote_{lote}.xlsx',mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',max_age=0)
        resp.headers['Cache-Control']='no-store, private'; return resp
    except Exception:
        current_app.logger.error('Falha na emissão de lote, campanha %s',cid)
        flash('Emissão não concluída ou download interrompido. Confira os lotes antes de repetir. Verifique período, publicação e limite de elegíveis.','warning')
        return redirect(url_for('tokens.index',id_campanha=cid))

@tokens_bp.post('/<int:cid>/lotes/<int:lote>/invalidar')
@gestor_required
def invalidar(cid,lote):
    if not InvalidarForm().validate_on_submit(): abort(400)
    try:
        n=service.invalidar(cid,lote,current_user.id_usuario); flash(f'{n} tokens invalidados.','success')
    except Exception:
        current_app.logger.error('Falha na invalidação do lote %s',lote); flash('Não foi possível invalidar.','warning')
    return redirect(url_for('tokens.index',id_campanha=cid))
