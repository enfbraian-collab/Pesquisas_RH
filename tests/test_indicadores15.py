from pathlib import Path
import ast
from jinja2 import Environment
ROOT=Path(__file__).resolve().parents[1]
def test_python():
    for p in (ROOT / 'app').rglob('*.py'):
        ast.parse(p.read_text(encoding='utf-8'))


def test_templates():
    for p in (ROOT / 'app/templates').rglob('*.html'):
        Environment().parse(p.read_text(encoding='utf-8'))