"""Uma única origem para a versão exibida e consultada pelo atualizador."""
import json,re
from pathlib import Path

def ler_versao(caminho=None):
    caminho=Path(caminho) if caminho is not None else Path(__file__).with_name('VERSAO.json')
    try:
        titulo=json.loads(caminho.read_text(encoding='utf-8'))['titulo']
        m=re.search(r'Versão\s+(\d+(?:\.\d+)+)\s*$',titulo)
        if m:return titulo,m[1]
    except (OSError,ValueError,KeyError,TypeError):pass
    return 'Robô Sisbajud TJSP - Integrado - Versão não identificada','não identificada'

TITULO,VERSAO=ler_versao()
