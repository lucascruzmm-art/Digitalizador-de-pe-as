"""Regras nominais; a classificação nunca depende de similaridade aproximada."""
import re
from .grade import nome_normalizado
BLOQUEADOS={'NÃO MINUTADO — FALECIDO','NÃO MINUTADO — MASSA FALIDA'}
def situacao(nome):
    s=nome_normalizado(nome)
    if re.search(r'\bfalecid[oa]s?\b',s):return 'NÃO MINUTADO — FALECIDO',''
    if re.search(r'\bmassa\s+falid[ao]s?\b|\bfalenci[ao]\b|\bfalid[ao]s?\b',s):return 'NÃO MINUTADO — MASSA FALIDA',''
    if re.search(r'\b(?:recuperacao|rec)\s+(?:em\s+)?judicial\b',s):return '', 'RECUPERAÇÃO JUDICIAL'
    return '', ''
def resultado_exibicao(r):
    resultado=r['resultado']
    if resultado=='MINUTADO':
        from datetime import datetime
        data=r.get('data_protocolo') or r.get('data_hora')
        if data:
            try:resultado+=' '+datetime.fromisoformat(str(data)).strftime('%d/%m')
            except (TypeError,ValueError):pass
    return resultado+(' | '+r['avisos'] if r.get('avisos') else '')
