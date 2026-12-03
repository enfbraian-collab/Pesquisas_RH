BEGIN;
CREATE TABLE IF NOT EXISTS participacao.lotes_tokens (
 id_lote bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 id_campanha bigint NOT NULL REFERENCES pesquisa.campanhas(id_campanha),
 quantidade integer NOT NULL CHECK (quantidade BETWEEN 1 AND 10000),
 criado_por bigint NOT NULL REFERENCES autenticacao.usuarios(id_usuario),
 criado_em timestamptz NOT NULL DEFAULT now(), UNIQUE(id_campanha,id_lote)
);
ALTER TABLE participacao.tokens ADD COLUMN IF NOT EXISTS id_lote bigint;
DO $$ BEGIN IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname='fk_tokens_lote_13' AND conrelid='participacao.tokens'::regclass) THEN ALTER TABLE participacao.tokens ADD CONSTRAINT fk_tokens_lote_13 FOREIGN KEY(id_campanha,id_lote) REFERENCES participacao.lotes_tokens(id_campanha,id_lote); END IF; END $$;
CREATE TABLE IF NOT EXISTS participacao.invalidacoes_tokens (id_token bigint PRIMARY KEY REFERENCES participacao.tokens(id_token), id_usuario bigint NOT NULL REFERENCES autenticacao.usuarios(id_usuario), criado_em timestamptz NOT NULL DEFAULT now());
CREATE OR REPLACE FUNCTION participacao.fn_emitir_lote_13(cid bigint, ator bigint, hashes text[], recuperacoes text[]) RETURNS bigint LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE c pesquisa.campanhas%ROWTYPE; n integer; lote bigint;
BEGIN
 n:=cardinality(hashes);
 IF n IS NULL OR n NOT BETWEEN 1 AND 10000 OR cardinality(recuperacoes) IS DISTINCT FROM n THEN RAISE EXCEPTION 'Quantidade inválida'; END IF;
 IF NOT EXISTS (SELECT 1 FROM autenticacao.usuarios u JOIN autenticacao.perfis p USING(id_perfil) WHERE u.id_usuario=ator AND u.ativo AND p.ativo AND NOT u.alterar_senha AND p.nome IN ('ROOT','GESTOR_RH')) THEN RAISE EXCEPTION 'Acesso negado'; END IF;
 SELECT * INTO c FROM pesquisa.campanhas WHERE id_campanha=cid FOR UPDATE;
 IF NOT FOUND OR c.status NOT IN ('PROGRAMADA','ATIVA') OR c.publicado_em IS NULL OR c.data_fim IS NULL OR c.data_fim<=clock_timestamp() OR c.total_elegiveis IS NULL THEN RAISE EXCEPTION 'Campanha indisponível'; END IF;
 IF (SELECT count(*) FROM participacao.tokens WHERE id_campanha=cid AND status IN ('ATIVO','UTILIZADO'))+n>c.total_elegiveis THEN RAISE EXCEPTION 'Limite de emissão excedido'; END IF;
 INSERT INTO participacao.lotes_tokens(id_campanha,quantidade,criado_por) VALUES(cid,n,ator) RETURNING id_lote INTO lote;
 INSERT INTO participacao.tokens(id_campanha,id_lote,token_hash,codigo_recuperacao_hash,expira_em) SELECT cid,lote,h,r,c.data_fim FROM unnest(hashes,recuperacoes) AS x(h,r);
 RETURN lote;
END $$;
CREATE OR REPLACE FUNCTION participacao.fn_invalidar_lote_13(cid bigint,lote bigint,ator bigint) RETURNS integer LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE n integer;
BEGIN
 IF NOT EXISTS (SELECT 1 FROM autenticacao.usuarios u JOIN autenticacao.perfis p USING(id_perfil) WHERE u.id_usuario=ator AND u.ativo AND p.ativo AND NOT u.alterar_senha AND p.nome IN ('ROOT','GESTOR_RH')) THEN RAISE EXCEPTION 'Acesso negado'; END IF;
 WITH alterados AS (UPDATE participacao.tokens SET status='INVALIDADO' WHERE id_campanha=cid AND id_lote=lote AND status='ATIVO' AND (expira_em IS NULL OR expira_em>clock_timestamp()) RETURNING id_token) INSERT INTO participacao.invalidacoes_tokens(id_token,id_usuario) SELECT id_token,ator FROM alterados;
 GET DIAGNOSTICS n=ROW_COUNT; RETURN n;
END $$;
CREATE OR REPLACE VIEW participacao.vw_lotes_13 AS SELECT l.id_lote,l.id_campanha,l.quantidade,l.criado_em,count(t.id_token) FILTER(WHERE t.status='ATIVO' AND (t.expira_em IS NULL OR t.expira_em>now())) AS disponiveis,count(t.id_token) FILTER(WHERE t.status='UTILIZADO') AS utilizados,count(t.id_token) FILTER(WHERE t.status='INVALIDADO') AS invalidados FROM participacao.lotes_tokens l LEFT JOIN participacao.tokens t USING(id_campanha,id_lote) GROUP BY l.id_lote;
CREATE OR REPLACE VIEW participacao.vw_totais_tokens_13 AS SELECT t.id_campanha,count(*) AS emitidos,count(*) FILTER(WHERE t.status='ATIVO' AND (t.expira_em IS NULL OR t.expira_em>now())) AS disponiveis,count(*) FILTER(WHERE t.status='INVALIDADO') AS invalidados,count(*) FILTER(WHERE t.status='EXPIRADO' OR (t.status='ATIVO' AND t.expira_em<=now())) AS expirados,count(*) FILTER(WHERE q.status='EM_ANDAMENTO') AS andamento,count(*) FILTER(WHERE q.status='FINALIZADO') AS finalizados FROM participacao.tokens t LEFT JOIN participacao.questionarios q USING(id_campanha,id_token) GROUP BY t.id_campanha;
REVOKE ALL ON FUNCTION participacao.fn_emitir_lote_13(bigint,bigint,text[],text[]),participacao.fn_invalidar_lote_13(bigint,bigint,bigint) FROM PUBLIC;
GRANT USAGE ON SCHEMA participacao TO gptw_app;
GRANT SELECT ON participacao.vw_lotes_13,participacao.vw_totais_tokens_13 TO gptw_app;
GRANT EXECUTE ON FUNCTION participacao.fn_emitir_lote_13(bigint,bigint,text[],text[]),participacao.fn_invalidar_lote_13(bigint,bigint,bigint) TO gptw_app;
COMMIT;
