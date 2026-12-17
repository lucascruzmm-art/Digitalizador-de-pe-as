"""Correspondência nominal conservadora entre a planilha e opções do site."""
import re,unicodedata
from difflib import SequenceMatcher

def normalizar(nome):
    texto=''.join(c for c in unicodedata.normalize('NFKD',str(nome)) if not unicodedata.combining(c)).casefold()
    tokens=re.findall(r'[a-z]+',texto)
    while tokens and tokens[0] in ('dr','dra','doutor','doutora','juiz','juiza'):tokens.pop(0)
    return ' '.join(tokens)

def escolher(nome,opcoes):
    esperado=normalizar(nome);exatos=[i for i,v in enumerate(opcoes) if normalizar(v)==esperado]
    if len(exatos)==1:return exatos[0]
    if exatos:return None
    a=[t for t in esperado.split() if t not in ('de','da','do','das','dos','e')]
    candidatos=[]
    for i,v in enumerate(opcoes):
        b=[t for t in normalizar(v).split() if t not in ('de','da','do','das','dos','e')]
        if len(a)<3 or len(b)<3 or a[0]!=b[0] or a[-1]!=b[-1]:continue
        score=SequenceMatcher(None,' '.join(a),' '.join(b),autojunk=False).ratio()
        # Abreviações intermediárias são aceitas somente na mesma posição.
        abreviado=len(a)==len(b) and all(x==y or min(len(x),len(y))==1 and x[0]==y[0] for x,y in zip(a,b))
        if abreviado:score=max(score,.96)
        if score>=.92:candidatos.append((score,i))
    candidatos.sort(reverse=True)
    if not candidatos or len(candidatos)>1 and candidatos[0][0]-candidatos[1][0]<.08:return None
    return candidatos[0][1]
