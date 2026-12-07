from flask import render_template,request,abort,send_file,current_app
from app.blueprints.indicadores import indicadores_bp as bp
from app.blueprints.auth.forms import LogoutForm
from app.utils.decorators import analista_required,gestor_required
from app.repositories import indicador_repository as repo
from app.services import indicador_service as service

@bp.after_request
def privado(response):
    response.headers['Cache-Control']='no-store, private'
    return response

@bp.get('/')
@analista_required
def index():
    campanhas=repo.campanhas()
    cid=request.args.get('id_campanha',type=int)
    if 'id_campanha' in request.args and cid is None: abort(400)
    if cid is None and campanhas: cid=campanhas[0]['id_campanha']
    try: d=service.carregar(cid) if cid is not None else None
    except ValueError: abort(404)
    return render_template('indicadores/index.html',campanhas=campanhas,cid=cid,d=d,logout_form=LogoutForm())

@bp.get('/<int:cid>/excel')
@analista_required
def excel(cid):
    try: d=service.carregar(cid)
    except ValueError: abort(404)
    return send_file(service.exportar(d),as_attachment=True,download_name=f'funfarme_indicadores_{cid}.xlsx',mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',max_age=0)

@bp.get('/abertas')
@gestor_required
def abertas():
    return render_template('indicadores/abertas.html',logout_form=LogoutForm())
