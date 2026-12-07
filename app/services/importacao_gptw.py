from io import BytesIO
from zipfile import ZipFile
from openpyxl import load_workbook
from app.database import db
from app.repositories.questionario_repository import QuestionarioRepository as Repo, ENTIDADES

ESCALA = [('Nunca','DESFAVORAVEL'),('Raramente','DESFAVORAVEL'),('Às vezes','NEUTRA'),('Frequentemente','FAVORAVEL'),('Sempre','FAVORAVEL')]
BLOCOS = ['Afirmativas FUNFARME','Demografias FUNFARME','Questões Abertas FUNFARME']
DIMENSOES = ['Credibilidade','Respeito','Imparcialidade','Orgulho','Camaradagem']

def ler_planilha(conteudo):
    if len(conteudo)>2_000_000: raise ValueError('Arquivo excede 2 MB.')
    try:
        with ZipFile(BytesIO(conteudo)) as z:
            if sum(i.file_size for i in z.infolist())>20_000_000: raise ValueError('Arquivo descompactado muito grande.')
        wb=load_workbook(BytesIO(conteudo),read_only=True,data_only=False,keep_links=False)
        try:
            s=wb['Questionário FUNFARME' if 'Questionário FUNFARME' in wb.sheetnames else 'Questionário GPTW']
            s.reset_dimensions()
            linhas=[]
            for linha in s.values:
                linha=tuple(v.strip() or None if isinstance(v,str) else v for v in linha)
                if all(v is None for v in linha): continue
                if any(v is not None for v in linha[5:]): raise ValueError('Colunas adicionais preenchidas.')
                linhas.append((linha[:5]+(None,)*5)[:5])
        finally: wb.close()
    except ValueError: raise
    except Exception: raise ValueError('Planilha inválida ou aba de questionário ausente.') from None
    if not linhas or tuple(linhas[0])!=('Nº','Bloco','Dimensão','Pergunta ou afirmativa','Opções de resposta no PDF'): raise ValueError('Cabeçalhos incompatíveis.')
    esperados=set(range(1,83))-{71,78}
    registros=[]
    for n,b,d,e,a in linhas[1:]:
        if isinstance(n,str) and n.isdecimal(): n=int(n)
        if isinstance(n,float) and n.is_integer(): n=int(n)
        if type(n) is not int: raise ValueError(f'Número inválido: {n}')
        registros.append((n,b,d,e,a))
    numeros=[r[0] for r in registros]
    if len(numeros)!=80 or set(numeros)!=esperados:
        raise ValueError(f'Numeração incompatível. Ausentes: {sorted(esperados-set(numeros))}; extras: {sorted(set(numeros)-esperados)}; total: {len(numeros)}.')
    resultado=[]
    for n,b,d,e,a in sorted(registros,key=lambda r:r[0]):
        i=n
        bloco=BLOCOS[0 if i<=63 else 1 if i<=80 else 2]
        if isinstance(b,str): b=b.replace('GPTW','FUNFARME')
        if n!=i or b!=bloco or not isinstance(e,str) or not e.strip() or e.startswith('='): raise ValueError(f'Linha inválida: questão {i}.')
        if i<=63 and d not in DIMENSOES or i>63 and d is not None: raise ValueError(f'Dimensão inválida: {i}.')
        opcoes=[x.strip() for x in a.split('•')] if isinstance(a,str) else []
        tipo='LIKERT' if i<=63 else 'TEXTO_LIVRE' if i>=81 else 'ESCALA_NUMERICA' if i==73 else 'SELECAO_UNICA'
        if i==80:
            if a!='Setores planilha': raise ValueError('Questão 80: marcador de setores inesperado.')
            tipo='LISTA_SELECAO'
            opcoes=[]
        if tipo=='SELECAO_UNICA' and (len(opcoes)<2 or len(set(opcoes))!=len(opcoes) or any(not x or len(x)>500 for x in opcoes)): raise ValueError(f'Alternativas inválidas: {i}.')
        if tipo=='ESCALA_NUMERICA' and opcoes!=list(map(str,range(11))): raise ValueError('Questão 73 deve conter 0 a 10.')
        if tipo in ('LIKERT','TEXTO_LIVRE') and a is not None: raise ValueError(f'Opções inesperadas: {i}.')
        resultado.append(dict(numero=i,bloco=b,dimensao=d,enunciado=e,tipo=tipo,opcoes=opcoes))
    alvo = "Acredito que a quantia que recebo como participação nos resultados da empresa é justa"
    excluidas = [p for p in resultado if p["enunciado"].strip().rstrip(".").casefold() == alvo.casefold() and p["tipo"] == "LIKERT"]
    if len(excluidas) != 1: raise ValueError("A afirmativa a excluir não foi localizada de forma única na planilha original.")
    return [p for p in resultado if p is not excluidas[0]]

def importar(cid, linhas):
    def inserir(t, **dados):
        return Repo.salvar(cid,t,{k:dados.get(k) for k in ENTIDADES[t][1].split()})
    try:
        c=Repo.campanha(cid,bloquear=True)
        if not c or c['status']!='RASCUNHO': raise ValueError('Somente campanhas em rascunho.')
        if any(Repo.listar(cid,t) for t in ENTIDADES): raise ValueError('Importação exige questionário vazio. Nenhum registro foi alterado.')
        blocos={b:inserir('blocos',codigo=f'B{i}',nome=b,ordem=i) for i,b in enumerate(BLOCOS,1)}
        dims={d:inserir('dimensoes',codigo=f'D{i}',nome=d,ordem=i,compoe_indicador=True) for i,d in enumerate(DIMENSOES,1)}
        escala=inserir('escalas',codigo='LIKERT_GPTW',nome='Escala FUNFARME',tipo_escala='LIKERT',ativo=True)
        for i,(rotulo,classe) in enumerate(ESCALA,1):
            inserir('escalas_itens',id_escala=escala,codigo=f'L{i}',descricao=rotulo,valor_numerico=i,ordem=i,classificacao=classe,compoe_calculo=True)
        for p in linhas:
            n=p['numero']; tipo=p['tipo']; afirmativa=tipo=='LIKERT'
            pid=inserir('perguntas',id_bloco=blocos[p['bloco']],id_dimensao=dims.get(p['dimensao']),numero_original=n,ordem=n,enunciado=p['enunciado'],categoria='AFIRMATIVA_GPTW' if afirmativa else 'ABERTA' if tipo=='TEXTO_LIVRE' else 'DEMOGRAFICA',tipo_resposta=tipo,obrigatoria=afirmativa,compoe_indicador=afirmativa)
            cfg={'id_pergunta':pid}
            if afirmativa: cfg['id_escala']=escala
            elif tipo=='ESCALA_NUMERICA': cfg.update(valor_minimo=0,valor_maximo=10,intervalo=1)
            elif tipo in ('SELECAO_UNICA','LISTA_SELECAO'):
                cfg.update(minimo_selecoes=0,maximo_selecoes=1)
                for i,opcao in enumerate(p['opcoes'],1): inserir('perguntas_alternativas',id_pergunta=pid,codigo=f'A{i}',descricao=opcao,ordem=i,permite_complemento=False,exclusiva=False,ativo=True)
            else: cfg.update(minimo_caracteres=0,maximo_caracteres=4000)
            inserir('perguntas_configuracoes',**cfg)
        erros=Repo.inconsistencias(cid)
        # A questão 80 fica pendente de alternativas; revisar antes de publicar.
        erros=[r for r in erros if r['numero_original']!=80]
        if erros: raise ValueError('Importação revertida: '+ '; '.join(f"Questão {r['numero_original']}: {r['inconsistencia']}" for r in erros[:10]))
        db.session.commit()
    except Exception:
        db.session.rollback(); raise
