from flask import render_template, request, redirect, url_for, abort, flash, current_app
from app.blueprints.campanhas import campanhas_bp
from app.blueprints.auth.forms import LogoutForm
from app.utils.decorators import gestor_required
from app.repositories.questionario_repository import QuestionarioRepository as Repo, ENTIDADES
from app.services.questionario_service import QuestionarioService as Service
from app.blueprints.campanhas.questionario_forms import FORMS

TITULOS={'perguntas':'Perguntas','blocos':'Blocos','dimensoes':'Dimensões','escalas':'Escalas','escalas_itens':'Itens de escala','perguntas_alternativas':'Alternativas','perguntas_configuracoes':'Configurações de resposta'}

def campanha_ou_404(cid):
    if not 1<=cid<=9223372036854775807: abort(404)
    c=Repo.campanha(cid)
    if not c: abort(404)
    return c

@campanhas_bp.get('/<int:id_campanha>/questionario')
@gestor_required
def questionario(id_campanha):
    c=campanha_ou_404(id_campanha)
    aba=request.args.get('aba','perguntas')
    if aba not in TITULOS and aba!='validacao': abort(404)
    dados={k:Repo.listar(id_campanha,k) for k in ENTIDADES}
    return render_template('campanhas/questionario.html',campanha=c,aba=aba,dados=dados,titulos=TITULOS,entidades=ENTIDADES,inconsistencias=Repo.inconsistencias(id_campanha),logout_form=LogoutForm())

@campanhas_bp.route('/<int:id_campanha>/questionario/<entidade>/novo',methods=['GET','POST'])
@campanhas_bp.route('/<int:id_campanha>/questionario/<entidade>/<int:rid>/editar',methods=['GET','POST'])
@gestor_required
def questionario_form(id_campanha,entidade,rid=None):
    c=campanha_ou_404(id_campanha)
    if entidade not in FORMS: abort(404)
    if c['status']!='RASCUNHO': abort(403)
    if rid is not None and not 1<=rid<=9223372036854775807: abort(404)
    registro=Repo.buscar(id_campanha,entidade,rid) if rid is not None else None
    if rid is not None and registro is None: abort(404)
    form=FORMS[entidade]()
    campos=ENTIDADES[entidade][1].split()
    for campo,tabela,pk,label in [('id_bloco','blocos','id_bloco','nome'),('id_dimensao','dimensoes','id_dimensao','nome'),('id_escala','escalas','id_escala','nome'),('id_pergunta','perguntas','id_pergunta','enunciado')]:
        if campo in campos:
            opcoes=[(r[pk],str(r[label])) for r in Repo.listar(id_campanha,tabela)]
            if campo=='id_dimensao' or (campo=='id_escala' and entidade=='perguntas_configuracoes'): opcoes.insert(0,(0,'Não se aplica'))
            getattr(form,campo).choices=opcoes
    if request.method=='GET' and registro:
        for campo in campos:
            valor=registro[campo]
            getattr(form,campo).data=0 if valor is None and campo in ('id_dimensao','id_escala') else valor
    if form.validate_on_submit():
        try:
            Service.salvar(id_campanha,entidade,{k:getattr(form,k).data for k in campos},rid)
            flash('Registro salvo com sucesso.','success')
            return redirect(url_for('campanhas.questionario',id_campanha=id_campanha,aba=entidade))
        except ValueError as erro: flash(str(erro),'warning')
        except Exception:
            current_app.logger.error('Falha ao salvar estrutura do questionário.')
            flash('Não foi possível salvar. Confira os dados e permissões.','danger')
    template={'perguntas':'pergunta_form','blocos':'bloco_form','dimensoes':'dimensao_form','escalas':'escala_form'}.get(entidade,'editor_form')
    return render_template('campanhas/'+template+'.html',campanha=c,form=form,campos=campos,entidade=entidade,titulo=TITULOS[entidade],rid=rid,logout_form=LogoutForm())
