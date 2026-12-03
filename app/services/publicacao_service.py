from datetime import datetime, timezone
from sqlalchemy import text
from app.database import db
from app.repositories.questionario_repository import QuestionarioRepository as Repo, ENTIDADES


def carregar(cid, bloquear=False):
    c = Repo.campanha(cid, bloquear=bloquear)
    if c is None:
        raise LookupError('Campanha não encontrada.')
    dados = {t: Repo.listar(cid, t) for t in ENTIDADES}
    erros = [f"Questão {r['numero_original']}: {r['inconsistencia']}" for r in Repo.inconsistencias(cid)]
    cfg = {r['id_pergunta']: r for r in dados['perguntas_configuracoes']}
    escalas = {r['id_escala']: r for r in dados['escalas'] if r['ativo']}
    paginas = []
    tamanho = max(1, min(10, c['perguntas_por_tela']))
    for bloco in dados['blocos']:
        perguntas = []
        for p in sorted(dados['perguntas'], key=lambda r: (r['ordem'], r['id_pergunta'])):
            if p['id_bloco'] != bloco['id_bloco']:
                continue
            q = dict(p)
            conf = dict(cfg.get(p['id_pergunta'], {}))
            q['cfg'] = conf
            tipo = p['tipo_resposta']
            if tipo == 'LIKERT':
                eid = conf.get('id_escala')
                q['opcoes'] = [dict(id=r['id_item'], rotulo=r['descricao']) for r in dados['escalas_itens'] if r['id_escala']==eid and eid in escalas]
            else:
                q['opcoes'] = [dict(id=r['id_alternativa'], rotulo=r['descricao']) for r in dados['perguntas_alternativas'] if r['id_pergunta']==p['id_pergunta'] and r['ativo']]
            if not conf:
                erros.append(f"Questão {p['numero_original']}: configuração ausente.")
            if tipo in ('LIKERT','SELECAO_UNICA','SELECAO_MULTIPLA','LISTA_SELECAO') and len(q['opcoes']) < 2:
                erros.append(f"Questão {p['numero_original']}: alternativas insuficientes.")
            if tipo == 'ESCALA_NUMERICA' and (conf.get('valor_minimo') is None or conf.get('valor_maximo') is None or not conf.get('intervalo')):
                erros.append(f"Questão {p['numero_original']}: escala numérica incompleta.")
            perguntas.append(q)
        for i in range(0, len(perguntas), tamanho):
            paginas.append(dict(bloco=bloco['nome'], transicao=bloco['mensagem_transicao'] if i==0 else None, perguntas=perguntas[i:i+tamanho]))
    if not paginas:
        erros.append('Nenhuma pergunta cadastrada.')
    if sum(len(p['perguntas']) for p in paginas) != len(dados['perguntas']):
        erros.append('Existem perguntas sem bloco válido.')
    return c, paginas, list(dict.fromkeys(erros))


def pendencias(c, erros):
    erros = list(erros)
    inicio, fim = c['data_inicio'], c['data_fim']
    if c['status'] != 'RASCUNHO': erros.append('Somente rascunhos podem ser publicados.')
    if not inicio or not fim or fim <= inicio or fim <= datetime.now(timezone.utc):
        erros.append('Defina um período válido, com encerramento futuro.')
    if not c['total_elegiveis']: erros.append('Informe o total de elegíveis.')
    if not c['video_url']: erros.append('Informe o vídeo institucional.')
    return erros


def publicar(cid, escala_confirmada):
    try:
        c, paginas, erros = carregar(cid, bloquear=True)
        erros = pendencias(c, erros)
        if not escala_confirmada: erros.append('Confirme a revisão da escala e do conteúdo.')
        if erros: raise ValueError(' '.join(erros[:10]))
        status = db.session.execute(text('''UPDATE pesquisa.campanhas SET status=CASE WHEN data_inicio > NOW() THEN 'PROGRAMADA' ELSE 'ATIVA' END, publicado_em=NOW(), atualizado_em=NOW() WHERE id_campanha=:cid AND status='RASCUNHO' AND data_fim>NOW() RETURNING status'''), {'cid':cid}).scalar_one_or_none()
        if not status: raise ValueError('Campanha indisponível para publicação.')
        db.session.commit()
        return status
    except Exception:
        db.session.rollback()
        raise
