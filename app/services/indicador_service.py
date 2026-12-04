from io import BytesIO
from datetime import datetime
from decimal import Decimal
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from app.repositories import indicador_repository as repo

def carregar(cid):
    if not 1 <= cid <= 9223372036854775807: raise ValueError('Campanha inválida')
    d=repo.consultar(cid)
    if not d['participacao']: raise ValueError('Campanha inexistente')
    return d

def seguro(v):
    if isinstance(v,str) and v.lstrip().startswith(('=','+','-','@')): return "'"+v
    if isinstance(v,datetime) and v.tzinfo: return v.isoformat()
    if isinstance(v,Decimal): return float(v)
    return v

def exportar(d):
    wb=Workbook(); wb.remove(wb.active)
    for nome,linhas in d.items():
        ws=wb.create_sheet(nome)
        if not linhas: ws.append(['Resultado indisponível']); continue
        cols=list(linhas[0]); ws.append(cols)
        for linha in linhas: ws.append([seguro(linha.get(c)) for c in cols])
        for cell in ws[1]: cell.font=Font(bold=True,color='FFFFFF'); cell.fill=PatternFill('solid',fgColor='102C4D')
        ws.freeze_panes='A2'; ws.auto_filter.ref=ws.dimensions
        for col in ws.columns: ws.column_dimensions[col[0].column_letter].width=min(65,max(16,len(str(col[0].value))+2))
    out=BytesIO(); wb.save(out); out.seek(0); return out
