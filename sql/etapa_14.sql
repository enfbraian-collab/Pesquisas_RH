BEGIN;
CREATE OR REPLACE FUNCTION participacao.fn_contexto_14(h text) RETURNS bigint LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE qid bigint;
BEGIN
 PERFORM 1 FROM participacao.sessoes_135 WHERE segredo_hash=h AND expira_em>clock_timestamp() FOR UPDATE;
 IF NOT FOUND THEN RAISE EXCEPTION 'Sessão indisponível' USING ERRCODE='28000'; END IF;
 SELECT id_questionario INTO qid FROM participacao.fn_sessao_135(h);
 IF qid IS NULL THEN RAISE EXCEPTION 'Sessão indisponível' USING ERRCODE='28000'; END IF;
 RETURN qid;
END $$;
CREATE OR REPLACE FUNCTION participacao.fn_carregar_questionario_14(h text) RETURNS jsonb LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE qid bigint; cid bigint; resultado jsonb;
BEGIN
 qid:=participacao.fn_contexto_14(h);
 SELECT id_campanha INTO cid FROM participacao.questionarios WHERE id_questionario=qid;
 SELECT jsonb_build_object('campanha',c.nome,'agradecimento',c.mensagem_agradecimento,'por_tela',c.perguntas_por_tela,'pagina',q.pagina_atual,'respondidas',q.perguntas_respondidas,'perguntas',COALESCE((SELECT jsonb_agg(jsonb_build_object('id',p.id_pergunta::text,'numero',p.numero_original,'enunciado',p.enunciado,'apoio',p.texto_apoio,'tipo',p.tipo_resposta,'obrigatoria',p.obrigatoria,'bloco',b.nome,'transicao',b.mensagem_transicao,'config',to_jsonb(pc),'opcoes',CASE WHEN p.tipo_resposta='LIKERT' THEN (SELECT jsonb_agg(jsonb_build_object('id',i.id_item::text,'descricao',i.descricao) ORDER BY i.ordem) FROM pesquisa.escalas_itens i WHERE i.id_campanha=cid AND i.id_escala=pc.id_escala) ELSE (SELECT jsonb_agg(jsonb_build_object('id',a.id_alternativa::text,'descricao',a.descricao,'exclusiva',a.exclusiva) ORDER BY a.ordem) FROM pesquisa.perguntas_alternativas a WHERE a.id_campanha=cid AND a.id_pergunta=p.id_pergunta AND a.ativo) END,'resposta',CASE WHEN r.id_resposta IS NULL THEN NULL WHEN p.tipo_resposta='LIKERT' THEN to_jsonb(r.id_item_escala::text) WHEN p.tipo_resposta='ESCALA_NUMERICA' THEN to_jsonb(r.valor_numerico::text) WHEN p.tipo_resposta='TEXTO_LIVRE' THEN to_jsonb(r.texto_resposta) ELSE (SELECT jsonb_agg(a.id_alternativa::text ORDER BY a.id_alternativa) FROM respostas.respostas_alternativas a WHERE a.id_resposta=r.id_resposta) END) ORDER BY b.ordem,p.ordem,p.id_pergunta) FROM pesquisa.perguntas p JOIN pesquisa.blocos b USING(id_campanha,id_bloco) LEFT JOIN pesquisa.perguntas_configuracoes pc USING(id_campanha,id_pergunta) LEFT JOIN respostas.respostas_questionarios r ON r.id_questionario=qid AND r.id_pergunta=p.id_pergunta WHERE p.id_campanha=cid),'[]'::jsonb)) INTO resultado FROM participacao.questionarios q JOIN pesquisa.campanhas c USING(id_campanha) WHERE q.id_questionario=qid;
 RETURN resultado;
END $$;
CREATE OR REPLACE FUNCTION participacao.fn_salvar_resposta_14(h text,pid bigint,v jsonb) RETURNS integer LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE qid bigint; cid bigint; p pesquisa.perguntas%ROWTYPE; cfg pesquisa.perguntas_configuracoes%ROWTYPE; item bigint; num numeric; txt text; ids bigint[]; n integer; exclusivas integer;
BEGIN
 qid:=participacao.fn_contexto_14(h);
 SELECT id_campanha INTO cid FROM participacao.questionarios WHERE id_questionario=qid;
 SELECT * INTO p FROM pesquisa.perguntas WHERE id_campanha=cid AND id_pergunta=pid;
 IF NOT FOUND THEN RAISE EXCEPTION 'Pergunta inválida'; END IF;
 SELECT * INTO cfg FROM pesquisa.perguntas_configuracoes WHERE id_campanha=cid AND id_pergunta=pid;
 IF v IS NULL OR v='null'::jsonb THEN
  PERFORM respostas.fn_remover_resposta(qid,pid);
 ELSE
 CASE p.tipo_resposta
 WHEN 'LIKERT' THEN
  item:=(v#>>'{}')::bigint;
  IF NOT EXISTS(SELECT 1 FROM pesquisa.escalas_itens WHERE id_campanha=cid AND id_escala=cfg.id_escala AND id_item=item) THEN RAISE EXCEPTION 'Escala inválida'; END IF;
 WHEN 'ESCALA_NUMERICA' THEN
  num:=(v#>>'{}')::numeric;
  IF num IS NULL OR num::text IN ('NaN','Infinity','-Infinity') OR cfg.valor_minimo IS NULL OR cfg.valor_maximo IS NULL OR num NOT BETWEEN cfg.valor_minimo AND cfg.valor_maximo OR (cfg.intervalo>0 AND mod(num-cfg.valor_minimo,cfg.intervalo)<>0) THEN RAISE EXCEPTION 'Valor inválido'; END IF;
 WHEN 'TEXTO_LIVRE' THEN
  txt:=trim(v#>>'{}');
  IF jsonb_typeof(v)<>'string' OR length(txt)<greatest(1,coalesce(cfg.minimo_caracteres,1)) OR length(txt)>least(20000,coalesce(cfg.maximo_caracteres,4000)) THEN RAISE EXCEPTION 'Texto inválido'; END IF;
 WHEN 'SELECAO_UNICA','LISTA_SELECAO','SELECAO_MULTIPLA' THEN
  SELECT array_agg(DISTINCT x::bigint) INTO ids FROM jsonb_array_elements_text(v) x;
  n:=coalesce(cardinality(ids),0);
  IF n=0 OR n<>jsonb_array_length(v) OR (p.tipo_resposta<>'SELECAO_MULTIPLA' AND n<>1) OR n<coalesce(cfg.minimo_selecoes,1) OR n>coalesce(cfg.maximo_selecoes,1000) THEN RAISE EXCEPTION 'Seleção inválida'; END IF;
  SELECT count(*),count(*) FILTER(WHERE exclusiva) INTO item,exclusivas FROM pesquisa.perguntas_alternativas WHERE id_campanha=cid AND id_pergunta=pid AND ativo AND id_alternativa=ANY(ids);
  IF item<>n OR (exclusivas>0 AND n>1) THEN RAISE EXCEPTION 'Alternativa inválida'; END IF; item:=NULL;
 ELSE RAISE EXCEPTION 'Tipo inválido'; END CASE;
 PERFORM respostas.fn_salvar_resposta(qid,pid,CASE WHEN p.tipo_resposta='LIKERT' THEN cfg.id_escala END,item,num,txt,ids,NULL);
 END IF;
 RETURN (SELECT perguntas_respondidas FROM participacao.questionarios WHERE id_questionario=qid);
END $$;
CREATE OR REPLACE FUNCTION participacao.fn_navegar_questionario_14(h text,pagina integer) RETURNS integer LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE qid bigint; limite integer;
BEGIN
 qid:=participacao.fn_contexto_14(h);
 SELECT ceil(q.total_perguntas::numeric/c.perguntas_por_tela)::integer INTO limite FROM participacao.questionarios q JOIN pesquisa.campanhas c USING(id_campanha) WHERE q.id_questionario=qid;
 IF pagina IS NULL OR pagina NOT BETWEEN 1 AND limite THEN RAISE EXCEPTION 'Página inválida'; END IF;
 RETURN participacao.fn_recalcular_progresso(qid,pagina);
END $$;
CREATE OR REPLACE FUNCTION participacao.fn_finalizar_questionario_14(h text) RETURNS boolean LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE qid bigint;
BEGIN
 qid:=participacao.fn_contexto_14(h);
 PERFORM participacao.fn_finalizar_questionario(qid);
 DELETE FROM participacao.sessoes_135 WHERE id_questionario=qid;
 RETURN true;
END $$;
REVOKE ALL ON FUNCTION participacao.fn_contexto_14(text),participacao.fn_carregar_questionario_14(text),participacao.fn_salvar_resposta_14(text,bigint,jsonb),participacao.fn_navegar_questionario_14(text,integer),participacao.fn_finalizar_questionario_14(text) FROM PUBLIC,gptw_app;
GRANT EXECUTE ON FUNCTION participacao.fn_carregar_questionario_14(text),participacao.fn_salvar_resposta_14(text,bigint,jsonb),participacao.fn_navegar_questionario_14(text,integer),participacao.fn_finalizar_questionario_14(text) TO gptw_app;
REVOKE EXECUTE ON FUNCTION respostas.fn_salvar_resposta(bigint,bigint,bigint,bigint,numeric,text,bigint[],integer),respostas.fn_remover_resposta(bigint,bigint),participacao.fn_recalcular_progresso(bigint,integer),participacao.fn_finalizar_questionario(bigint) FROM PUBLIC,gptw_app;
COMMIT;
