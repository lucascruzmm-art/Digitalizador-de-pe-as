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
    return r['resultado']+(' | '+r['avisos'] if r.get('avisos') else '')
