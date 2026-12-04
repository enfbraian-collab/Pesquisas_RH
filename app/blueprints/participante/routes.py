from flask import render_template, request, redirect, url_for, make_response, current_app
from app.blueprints.participante import participante_bp as bp
from app.blueprints.participante.forms import IniciarForm, RecuperarForm, SairForm
from app.services import participante_service as svc
from app.database import db
COOKIE='gptw_participante'
@bp.after_request
def proteger(resp):
    resp.headers['Cache-Control']='no-store, private'
    resp.headers['Referrer-Policy']='no-referrer'
    resp.headers['X-Content-Type-Options']='nosniff'
    resp.headers['X-Frame-Options']='DENY'
    resp.headers['Content-Security-Policy']="default-src 'self'; frame-ancestors 'none'; form-action 'self'; base-uri 'none'"
    return resp

def tela(erro=None,status=200):
    return render_template('participante/index.html', iniciar=IniciarForm(), recuperar=RecuperarForm(), erro=erro),status

@bp.get('/')
def index():
    return tela()

def entrar(modo):
    try:
        if not svc.limitar(request.remote_addr or 'desconhecido'):
            return tela('Muitas tentativas. Aguarde um minuto.',429)
        form=IniciarForm() if modo=='iniciar' else RecuperarForm()
        if not form.validate_on_submit(): return tela('Confira os dados informados.',400)
        segredo=svc.autenticar(modo,None if modo=='iniciar' else form.campanha.data,(form.token.data if modo=='iniciar' else form.codigo.data).strip())
        if not segredo: return tela('Credencial inválida ou participação indisponível.',400)
        resp=redirect(url_for('participante.painel'),code=303)
        resp.set_cookie(COOKIE,segredo,max_age=1800,httponly=True,secure=current_app.config['SESSION_COOKIE_SECURE'],samesite='Lax',path='/pesquisa')
        return resp
    except Exception:
        db.session.rollback()
        current_app.logger.error('Falha no acesso participante (13.05).')
        return tela('Serviço temporariamente indisponível.',503)
@bp.post('/iniciar')
def iniciar(): return entrar('iniciar')
@bp.post('/recuperar')
def recuperar(): return entrar('recuperar')
@bp.get('/participacao')
def painel():
    try:
        dados=svc.consultar(request.cookies.get(COOKIE))
        if not dados:
            resp=redirect(url_for('participante.index')); resp.delete_cookie(COOKIE,path='/pesquisa'); return resp
        return render_template('participante/painel.html',dados=dados,sair=SairForm())
    except Exception:
        db.session.rollback(); return tela('Serviço temporariamente indisponível.',503)
@bp.post('/sair')
def sair():
    if not SairForm().validate_on_submit(): return tela('Solicitação inválida.',400)
    try: svc.sair(request.cookies.get(COOKIE))
    except Exception: return tela('Não foi possível encerrar a sessão. Tente novamente.',503)
    resp=redirect(url_for('participante.index'),code=303); resp.delete_cookie(COOKIE,path='/pesquisa'); return resp

# Etapa 13.06: rotas por campanha, preservando o acesso manual anterior.
from app.blueprints.participante.forms import PublicoForm, RecuperarPublicoForm
from app.repositories import participante_repository as repo
from flask import abort
from urllib.parse import urlsplit

def campanha(slug):
    c=repo.campanha_publica(slug)
    if not c: abort(404)
    return c

def publico(c,erro=None,status=200):
    video=c['video_url'] or ''
    try:
        u=urlsplit(video)
        if u.scheme!='https' or not u.hostname or u.username or u.password: video=''
    except ValueError: video=''
    return render_template('participante/publico.html',c=c,video=video,iniciar=PublicoForm(),recuperar=RecuperarPublicoForm(),erro=erro),status

def cookie_publico(resp,segredo):
    resp.set_cookie(COOKIE,segredo,max_age=1800,httponly=True,secure=current_app.config['SESSION_COOKIE_SECURE'],samesite='Lax',path='/pesquisa')
    return resp

@bp.get('/<slug>')
def publico_index(slug):
    return publico(campanha(slug))

@bp.post('/<slug>/iniciar')
def publico_iniciar(slug):
    c=campanha(slug)
    if not c['aberta']: return publico(c,'Campanha indisponível.',403)
    if not PublicoForm().validate_on_submit(): return publico(c,'Solicitação inválida.',400)
    try:
        if not svc.limitar(request.remote_addr or 'desconhecido'): return publico(c,'Muitas tentativas. Aguarde um minuto.',429)
        atual=svc.consultar(request.cookies.get(COOKIE))
        if atual:
            if atual['id_campanha']==c['id_campanha']: return redirect(url_for('participante.painel'),303)
            return publico(c,'Encerre a participação atual antes de iniciar outra.',409)
        resultado=svc.emitir_publica(c['id_campanha'])
        if not resultado: return publico(c,'Campanha indisponível.',403)
        codigo,segredo=resultado
        resp=make_response(render_template('participante/credencial.html',c=c,codigo=codigo))
        return cookie_publico(resp,segredo)
    except Exception:
        db.session.rollback(); current_app.logger.error('Falha na emissão pública 13.06')
        return publico(c,'Serviço temporariamente indisponível. Confira se já existe uma participação antes de repetir.',503)

@bp.post('/<slug>/recuperar')
def publico_recuperar(slug):
    c=campanha(slug)
    if not c['aberta']: return publico(c,'Campanha indisponível.',403)
    try:
        if not svc.limitar(request.remote_addr or 'desconhecido'): return publico(c,'Muitas tentativas. Aguarde um minuto.',429)
        form=RecuperarPublicoForm()
        if not form.validate_on_submit(): return publico(c,'Confira o código informado.',400)
        segredo=svc.autenticar('recuperar',c['id_campanha'],form.codigo.data.strip())
        if not segredo: return publico(c,'Credencial inválida ou participação indisponível.',400)
        return cookie_publico(redirect(url_for('participante.painel'),303),segredo)
    except Exception:
        db.session.rollback(); current_app.logger.error('Falha na recuperação pública 13.06')
        return publico(c,'Serviço temporariamente indisponível.',503)
