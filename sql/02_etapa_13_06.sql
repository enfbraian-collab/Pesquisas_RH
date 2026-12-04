BEGIN;
CREATE OR REPLACE FUNCTION participacao.fn_emitir_credencial_publica_136(cid bigint, th text, rh text, sh text) RETURNS boolean
LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE c pesquisa.campanhas%ROWTYPE;
BEGIN
 IF th IS NULL OR rh IS NULL OR sh IS NULL OR th !~ '^[0-9a-f]{64}$' OR rh !~ '^[0-9a-f]{64}$' OR sh !~ '^[0-9a-f]{64}$' THEN RETURN false; END IF;
 SELECT * INTO c FROM pesquisa.campanhas WHERE id_campanha=cid FOR SHARE;
 IF NOT FOUND OR c.status <> 'ATIVA' OR c.publicado_em IS NULL OR c.publicado_em > clock_timestamp() OR c.data_inicio IS NULL OR c.data_inicio > clock_timestamp() OR c.data_fim IS NULL OR c.data_fim <= clock_timestamp() THEN RETURN false; END IF;
 INSERT INTO participacao.tokens(id_campanha,token_hash,codigo_recuperacao_hash,expira_em) VALUES(cid,th,rh,c.data_fim);
 IF NOT participacao.fn_acesso_135('iniciar',cid,th,sh) THEN RAISE EXCEPTION 'Participação indisponível'; END IF;
 RETURN true;
END $$;
REVOKE ALL ON FUNCTION participacao.fn_emitir_credencial_publica_136(bigint,text,text,text) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION participacao.fn_emitir_credencial_publica_136(bigint,text,text,text) TO gptw_app;
COMMIT;
