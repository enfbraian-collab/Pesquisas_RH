BEGIN;
CREATE OR REPLACE FUNCTION pesquisa.fn_proteger_estrutura_rascunho() RETURNS trigger
LANGUAGE plpgsql SET search_path = pg_catalog, pg_temp AS $$
DECLARE cid bigint; situacao text;
BEGIN
    IF TG_OP = 'DELETE' THEN cid := OLD.id_campanha; ELSE cid := NEW.id_campanha; END IF;
    IF TG_OP = 'UPDATE' AND OLD.id_campanha IS DISTINCT FROM NEW.id_campanha THEN
        RAISE EXCEPTION 'Não é permitido mover registros entre campanhas.';
    END IF;
    SELECT status INTO situacao FROM pesquisa.campanhas WHERE id_campanha=cid FOR UPDATE;
    IF situacao IS DISTINCT FROM 'RASCUNHO' THEN RAISE EXCEPTION 'Estrutura protegida: campanha não está em rascunho.'; END IF;
    IF TG_OP = 'DELETE' THEN RETURN OLD; END IF;
    RETURN NEW;
END; $$;
DO $$ DECLARE tabela text; BEGIN
FOREACH tabela IN ARRAY ARRAY['blocos','dimensoes','escalas','escalas_itens','perguntas','perguntas_alternativas','perguntas_configuracoes'] LOOP
EXECUTE format('DROP TRIGGER IF EXISTS trg_proteger_rascunho ON pesquisa.%I', tabela);
EXECUTE format('CREATE TRIGGER trg_proteger_rascunho BEFORE INSERT OR UPDATE OR DELETE ON pesquisa.%I FOR EACH ROW EXECUTE FUNCTION pesquisa.fn_proteger_estrutura_rascunho()', tabela);
END LOOP; END $$;
COMMIT;
