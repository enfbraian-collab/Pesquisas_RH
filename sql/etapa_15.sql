BEGIN;
-- Camada privada: não conceder acesso à aplicação.
CREATE OR REPLACE VIEW analytics.vw_base_clima_15 AS
SELECT r.id_campanha,r.id_questionario,r.id_pergunta,p.id_dimensao,e.classificacao
FROM respostas.respostas_questionarios r
JOIN participacao.questionarios q USING(id_campanha,id_questionario)
JOIN pesquisa.perguntas p USING(id_campanha,id_pergunta)
JOIN pesquisa.dimensoes d ON d.id_campanha=p.id_campanha AND d.id_dimensao=p.id_dimensao
JOIN pesquisa.escalas_itens e ON e.id_campanha=r.id_campanha AND e.id_escala=r.id_escala AND e.id_item=r.id_item_escala
WHERE q.status='FINALIZADO' AND p.compoe_indicador AND d.compoe_indicador AND e.compoe_calculo AND p.tipo_resposta='LIKERT' AND e.classificacao IN ('FAVORAVEL','NEUTRA','DESFAVORAVEL');
REVOKE ALL ON analytics.vw_base_clima_15 FROM PUBLIC,gptw_app;
-- Publicação conservadora: todas as afirmativas devem atingir o mínimo.
CREATE OR REPLACE VIEW analytics.vw_liberacao_15 AS
SELECT c.id_campanha FROM pesquisa.campanhas c WHERE c.status='ENCERRADA'
AND EXISTS (SELECT 1 FROM analytics.vw_base_clima_15 b WHERE b.id_campanha=c.id_campanha)
AND NOT EXISTS (SELECT 1 FROM pesquisa.perguntas p JOIN pesquisa.dimensoes d USING(id_campanha,id_dimensao)
WHERE p.id_campanha=c.id_campanha AND p.compoe_indicador AND d.compoe_indicador AND p.tipo_resposta='LIKERT'
AND (SELECT count(DISTINCT b.id_questionario) FROM analytics.vw_base_clima_15 b WHERE b.id_campanha=p.id_campanha AND b.id_pergunta=p.id_pergunta)<c.minimo_respondentes);
REVOKE ALL ON analytics.vw_liberacao_15 FROM PUBLIC,gptw_app;
CREATE OR REPLACE VIEW analytics.vw_favorabilidade_perguntas AS
SELECT b.id_campanha,b.id_pergunta,b.id_dimensao,p.numero_original,p.enunciado,count(*) AS total_respostas,
count(*) FILTER(WHERE b.classificacao='FAVORAVEL') AS respostas_favoraveis,
count(*) FILTER(WHERE b.classificacao='NEUTRA') AS respostas_neutras,
count(*) FILTER(WHERE b.classificacao='DESFAVORAVEL') AS respostas_desfavoraveis,
round(100.0*count(*) FILTER(WHERE b.classificacao='FAVORAVEL')/nullif(count(*),0),2) AS percentual_favorabilidade,
count(DISTINCT b.id_questionario) AS respondentes,
round(100.0*count(*) FILTER(WHERE b.classificacao='NEUTRA')/nullif(count(*),0),2) AS percentual_neutralidade,
round(100.0*count(*) FILTER(WHERE b.classificacao='DESFAVORAVEL')/nullif(count(*),0),2) AS percentual_desfavorabilidade
FROM analytics.vw_base_clima_15 b JOIN analytics.vw_liberacao_15 l USING(id_campanha) JOIN pesquisa.perguntas p USING(id_campanha,id_pergunta)
GROUP BY b.id_campanha,b.id_pergunta,b.id_dimensao,p.numero_original,p.enunciado;
CREATE OR REPLACE VIEW analytics.vw_favorabilidade_dimensoes AS
SELECT b.id_campanha,b.id_dimensao,d.codigo AS codigo_dimensao,d.nome AS dimensao,d.ordem,count(DISTINCT b.id_pergunta) AS total_perguntas,
count(*)::numeric AS total_respostas,count(*) FILTER(WHERE b.classificacao='FAVORAVEL')::numeric AS respostas_favoraveis,
count(*) FILTER(WHERE b.classificacao='NEUTRA')::numeric AS respostas_neutras,count(*) FILTER(WHERE b.classificacao='DESFAVORAVEL')::numeric AS respostas_desfavoraveis,
round(100.0*count(*) FILTER(WHERE b.classificacao='FAVORAVEL')/nullif(count(*),0),2) AS percentual_favorabilidade,
count(DISTINCT b.id_questionario) AS respondentes
FROM analytics.vw_base_clima_15 b JOIN analytics.vw_liberacao_15 l USING(id_campanha) JOIN pesquisa.dimensoes d USING(id_campanha,id_dimensao)
GROUP BY b.id_campanha,b.id_dimensao,d.codigo,d.nome,d.ordem;
CREATE OR REPLACE VIEW analytics.vw_favorabilidade_campanhas AS
SELECT c.id_campanha,c.nome AS campanha,c.ano_referencia,count(DISTINCT b.id_dimensao) AS total_dimensoes,
count(DISTINCT b.id_pergunta)::numeric AS total_perguntas,count(b.id_pergunta)::numeric AS total_respostas,
count(*) FILTER(WHERE b.classificacao='FAVORAVEL')::numeric AS respostas_favoraveis,count(*) FILTER(WHERE b.classificacao='NEUTRA')::numeric AS respostas_neutras,count(*) FILTER(WHERE b.classificacao='DESFAVORAVEL')::numeric AS respostas_desfavoraveis,
round(100.0*count(*) FILTER(WHERE b.classificacao='FAVORAVEL')/nullif(count(b.id_pergunta),0),2) AS percentual_favorabilidade,
count(DISTINCT b.id_questionario) AS respondentes
FROM pesquisa.campanhas c LEFT JOIN analytics.vw_liberacao_15 l USING(id_campanha) LEFT JOIN analytics.vw_base_clima_15 b ON b.id_campanha=l.id_campanha
GROUP BY c.id_campanha,c.nome,c.ano_referencia;
CREATE OR REPLACE VIEW analytics.vw_participacao_extra_15 AS
SELECT c.id_campanha,count(q.id_questionario) FILTER(WHERE q.status='EXPIRADO') AS expirados,count(q.id_questionario) FILTER(WHERE q.status='INVALIDADO') AS invalidados,
round(100.0*count(q.id_questionario) FILTER(WHERE q.status='EXPIRADO')/nullif(count(q.id_questionario),0),2) AS taxa_abandono
FROM pesquisa.campanhas c LEFT JOIN participacao.questionarios q USING(id_campanha) GROUP BY c.id_campanha;
CREATE OR REPLACE VIEW analytics.vw_evolucao_participacao AS
WITH dias AS (SELECT q.id_campanha,(q.finalizado_em AT TIME ZONE 'America/Sao_Paulo')::date AS dia,count(*) AS finalizados,c.minimo_respondentes
FROM participacao.questionarios q JOIN pesquisa.campanhas c USING(id_campanha) WHERE q.status='FINALIZADO' AND c.status='ENCERRADA'
GROUP BY q.id_campanha,(q.finalizado_em AT TIME ZONE 'America/Sao_Paulo')::date,c.minimo_respondentes)
SELECT id_campanha,dia,finalizados FROM dias d WHERE NOT EXISTS(SELECT 1 FROM dias x WHERE x.id_campanha=d.id_campanha AND x.finalizados<x.minimo_respondentes);
-- Distribuições univariadas: suprimir a pergunta inteira se qualquer categoria observada ou não resposta for pequena.
CREATE OR REPLACE VIEW analytics.vw_distribuicao_demografica AS
WITH base AS (SELECT p.id_campanha,p.id_pergunta,p.numero_original,p.enunciado,p.categoria,coalesce(a.descricao,'Sem resposta') AS alternativa,count(*) AS quantidade,c.minimo_respondentes
FROM pesquisa.perguntas p JOIN pesquisa.campanhas c USING(id_campanha)
JOIN participacao.questionarios q ON q.id_campanha=p.id_campanha AND q.status='FINALIZADO'
LEFT JOIN respostas.respostas_questionarios r ON r.id_questionario=q.id_questionario AND r.id_campanha=p.id_campanha AND r.id_pergunta=p.id_pergunta
LEFT JOIN respostas.respostas_alternativas ra ON ra.id_resposta=r.id_resposta AND ra.id_campanha=r.id_campanha AND ra.id_pergunta=r.id_pergunta
LEFT JOIN pesquisa.perguntas_alternativas a ON a.id_alternativa=ra.id_alternativa AND a.id_campanha=ra.id_campanha AND a.id_pergunta=ra.id_pergunta
WHERE c.status='ENCERRADA' AND p.categoria IN ('DEMOGRAFICA','EXPERIENCIA_PROFISSIONAL') AND p.tipo_resposta IN ('SELECAO_UNICA','LISTA_SELECAO')
GROUP BY p.id_campanha,p.id_pergunta,p.numero_original,p.enunciado,p.categoria,coalesce(a.descricao,'Sem resposta'),c.minimo_respondentes)
SELECT id_campanha,id_pergunta,numero_original,enunciado,categoria,alternativa,quantidade FROM base b
WHERE NOT EXISTS(SELECT 1 FROM base x WHERE x.id_campanha=b.id_campanha AND x.id_pergunta=b.id_pergunta AND x.quantidade<x.minimo_respondentes);
CREATE OR REPLACE VIEW analytics.vw_indicadores_experiencia AS
WITH b AS (SELECT p.id_campanha,p.id_pergunta,p.numero_original,p.enunciado,count(*) AS respondentes,round(avg(r.valor_numerico),2) AS media,c.minimo_respondentes
FROM pesquisa.perguntas p JOIN pesquisa.campanhas c USING(id_campanha) JOIN respostas.respostas_questionarios r USING(id_campanha,id_pergunta) JOIN participacao.questionarios q USING(id_campanha,id_questionario)
WHERE c.status='ENCERRADA' AND q.status='FINALIZADO' AND p.tipo_resposta='ESCALA_NUMERICA' AND r.valor_numerico IS NOT NULL GROUP BY p.id_campanha,p.id_pergunta,p.numero_original,p.enunciado,c.minimo_respondentes)
SELECT id_campanha,id_pergunta,numero_original,enunciado,respondentes,media FROM b WHERE respondentes>=minimo_respondentes;
GRANT SELECT ON analytics.vw_favorabilidade_campanhas,analytics.vw_favorabilidade_dimensoes,analytics.vw_favorabilidade_perguntas,analytics.vw_participacao_extra_15,analytics.vw_evolucao_participacao,analytics.vw_distribuicao_demografica,analytics.vw_indicadores_experiencia TO gptw_app;
COMMIT;
