from pathlib import Path
import ast
ROOT=Path(__file__).resolve().parents[1]
def test_sintaxe_python():
    for p in (ROOT/'app').rglob('*.py'): ast.parse(p.read_text(encoding='utf8'))
def test_sql_protege_funcoes():
    s=(ROOT/'sql/etapa_14.sql').read_text(encoding='utf8')
    assert 'FOR UPDATE' in s and 'REVOKE EXECUTE' in s and 'fn_contexto_14(h)' in s
