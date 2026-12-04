BEGIN;
CREATE TABLE IF NOT EXISTS participacao.sessoes_135 (
 id_questionario bigint PRIMARY KEY REFERENCES participacao.questionarios(id_questionario),
 segredo_hash varchar(64) NOT NULL UNIQUE CHECK(segredo_hash ~ '^[0-9a-f]{64}$'),
 expira_em timestamptz NOT NULL
);
CREATE TABLE IF NOT EXISTS participacao.limites_135 (
 chave varchar(64) PRIMARY KEY, janela timestamptz NOT NULL, tentativas integer NOT NULL
);
REVOKE ALL ON participacao.sessoes_135, participacao.limites_135 FROM PUBLIC, gptw_app;
CREATE OR REPLACE FUNCTION participacao.fn_limite_135(k text) RETURNS boolean LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE n integer;
BEGIN
 IF k IS NULL OR k !~ '^[0-9a-f]{64}$' THEN RETURN false; END IF;
 DELETE FROM participacao.limites_135 WHERE janela < clock_timestamp()-interval '1 hour';
 INSERT INTO participacao.limites_135 AS l VALUES(k,clock_timestamp(),1)
 ON CONFLICT(chave) DO UPDATE SET tentativas=CASE WHEN l.janela <= clock_timestamp()-interval '1 minute' THEN 1 ELSE LEAST(l.tentativas+1,61) END, janela=CASE WHEN l.janela <= clock_timestamp()-interval '1 minute' THEN clock_timestamp() ELSE l.janela END RETURNING tentativas INTO n;
 RETURN n<=60;
END $$;
CREATE OR REPLACE FUNCTION participacao.fn_sessao_135(h text) RETURNS TABLE(id_questionario bigint,id_campanha bigint,campanha text,pagina_atual integer,total_perguntas integer,perguntas_respondidas integer) LANGUAGE sql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
 SELECT q.id_questionario,q.id_campanha,c.nome::text,q.pagina_atual,q.total_perguntas,q.perguntas_respondidas
 FROM participacao.sessoes_135 s JOIN participacao.questionarios q USING(id_questionario)
 JOIN participacao.tokens t ON t.id_token=q.id_token AND t.id_campanha=q.id_campanha
 JOIN pesquisa.campanhas c ON c.id_campanha=q.id_campanha
 WHERE s.segredo_hash=h AND s.expira_em>clock_timestamp() AND q.status='EM_ANDAMENTO' AND t.status='UTILIZADO' AND (t.expira_em IS NULL OR t.expira_em>clock_timestamp()) AND c.status='ATIVA' AND c.publicado_em<=clock_timestamp() AND c.data_inicio<=clock_timestamp() AND c.data_fim>clock_timestamp();
$$;
CREATE OR REPLACE FUNCTION participacao.fn_acesso_135(modo text,cid bigint,cred text,h text) RETURNS boolean LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE qid bigint;
BEGIN
 IF cred IS NULL OR h IS NULL OR cred !~ '^[0-9a-f]{64}$' OR h !~ '^[0-9a-f]{64}$' THEN RETURN false; END IF;
 IF modo='iniciar' THEN
  qid:=participacao.fn_iniciar_questionario(cred::varchar);
 ELSIF modo='recuperar' THEN
  SELECT r.id_questionario INTO qid FROM participacao.fn_recuperar_questionario(cid,cred::varchar) r JOIN participacao.tokens t ON t.id_token=r.id_token WHERE t.expira_em IS NULL OR t.expira_em>clock_timestamp();
 ELSE RETURN false; END IF;
 IF qid IS NULL THEN RETURN false; END IF;
 INSERT INTO participacao.sessoes_135 VALUES(qid,h,clock_timestamp()+interval '30 minutes') ON CONFLICT(id_questionario) DO UPDATE SET segredo_hash=excluded.segredo_hash,expira_em=excluded.expira_em;
 IF NOT EXISTS(SELECT 1 FROM participacao.fn_sessao_135(h)) THEN RAISE EXCEPTION 'Participação indisponível'; END IF;
 RETURN true;
END $$;
CREATE OR REPLACE FUNCTION participacao.fn_sair_135(h text) RETURNS void LANGUAGE sql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$ DELETE FROM participacao.sessoes_135 WHERE segredo_hash=h; $$;
REVOKE ALL ON FUNCTION participacao.fn_limite_135(text),participacao.fn_sessao_135(text),participacao.fn_acesso_135(text,bigint,text,text),participacao.fn_sair_135(text) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION participacao.fn_limite_135(text),participacao.fn_sessao_135(text),participacao.fn_acesso_135(text,bigint,text,text),participacao.fn_sair_135(text) TO gptw_app;
COMMIT;
