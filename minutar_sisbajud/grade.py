"""Pure classification of the structured SISBAJUD grid. No I/O."""
import re
import unicodedata
from difflib import SequenceMatcher
from .planilha import digits

def norm(value):
    return " ".join("".join(c for c in unicodedata.normalize("NFKD",str(value).casefold()) if not unicodedata.combining(c)).split()).strip(" :.")

def nome_normalizado(value):
    return " ".join(re.findall(r"[a-z0-9]+",norm(value)))

def similaridade_nome(esperado,observado):
    a,b=nome_normalizado(esperado),nome_normalizado(observado)
    return SequenceMatcher(None,a,b,autojunk=False).ratio() if a and b else 0.0

def nome_da_celula(label,documento):
    if len(documento) not in (8,11,14):
        return None
    pattern=r"(?<![0-9])"+r"[.\-/\s]*".join(re.escape(d) for d in documento)+r"(?![0-9])"
    if len(documento)==8:
        pattern=pattern.replace(r'(?![0-9])',r'(?:[.\-/\s]*[0-9]){6}(?![0-9])')+'|'+pattern
    matches=list(re.finditer(pattern,str(label)))
    if len(matches)!=1:
        return None
    m=matches[0]
    before=str(label)[:m.start()]
    after=str(label)[m.end():]
    before=re.sub(r"\b(?:CPF(?:\s*/\s*CNPJ)?|CNPJ)\s*[:\-]?\s*$","",before,flags=re.I)
    before=re.sub(r"^\s*(?:Identificação|Nome(?: do executado)?)\s*:\s*","",before,flags=re.I)
    name=before.strip(" \t\r\n:;-|")
    if digits(after) or re.search(r"[A-Za-zÀ-ÿ]",after):
        return None
    if not re.search(r"[A-Za-zÀ-ÿ]",name):
        return None
    return name

def classify(tables,documento,nome,*,raiz_cnpj=False,contexto_minutar=False):
    contexto_minutar=contexto_minutar or raiz_cnpj
    expected=digits(documento)
    if raiz_cnpj and len(expected)==14:
        resultado,motivo=classify(tables,expected,nome,contexto_minutar=True)
        return (resultado,motivo) if resultado is not None else classify(tables,expected[:8],nome,contexto_minutar=True)
    if len(expected) not in (8,11,14) or not nome_normalizado(nome):
        return None,"dados de referência inválidos"
    matches=[]
    for table_index,table in enumerate(tables):
        for idx,header in enumerate(table):
            labels=[norm(c["text"]) for c in header]
            required=("relacionamentos","atingidas","acoes")
            if not all(labels.count(x)==1 for x in required):
                continue
            if not all(c["header"] and c["span"]==1 for c in header):
                continue
            rel,hit,actions=(labels.index(x) for x in required)
            if not 0<rel<hit<actions:
                continue
            for row_index,row in enumerate(table[idx+1:],idx+1):
                if len(row)!=len(header) or any(c["header"] or c["span"]!=1 for c in row):
                    continue
                # Match the exact document in the identification cells only.
                identities=[]
                for col,c in enumerate(row[:rel]):
                    text=c["text"]
                    observed=nome_da_celula(text,expected)
                    if observed:
                        identities.append(observed)
                    elif (digits(text)==expected or len(expected)==8 and len(digits(text))==14 and digits(text).startswith(expected)) and re.fullmatch(r"[\d.\-/\s]+",text):
                        # A separate name cell is accepted only if explicitly
                        # identified by its corresponding header.
                        names=[other["text"] for j,other in enumerate(row[:rel]) if j!=col and labels[j] in ("nome","nome do executado","nome do reu/executado","reu/executado","executado") and nome_normalizado(other["text"]) and not digits(other["text"])]
                        identities.append(names[0] if len(names)==1 else None)
                if identities:
                    matches.append((identities,row,rel,hit,table_index,row_index,actions))
    if len(matches)!=1:
        return None,"linha do documento ausente ou ambígua"
    identities,row,rel,hit,table_index,row_index,actions=matches[0]
    if len(identities)!=1 or not identities[0]:
        return None,"nome vinculado ao documento não identificado"
    comparado=identities[0]
    if contexto_minutar:
        def sem_recuperacao(v):return re.sub(r'\b(?:em\s+)?(?:recuperacao|rec)\s+judicial\b','',nome_normalizado(v)).strip()
        score=similaridade_nome(sem_recuperacao(nome),sem_recuperacao(comparado))
    else:score=similaridade_nome(nome,comparado)
    if score<=.75:
        return {"score":score,"observado":identities[0],"outcome":"NOME DIVERGENTE"},""
    values=[row[i]["text"].strip() for i in (rel,hit)]
    if not all(re.fullmatch(r"[0-9]+",x) for x in values):
        return None,"indicadores não identificados"
    r,a=map(int,values)
    return {"score":score,"observado":identities[0],"relacionamentos":r,"atingidas":a,"table_index":table_index,"row_index":row_index,"actions_index":actions,"outcome":"SEM RELACIONAMENTO" if (r,a)==(0,0) else "COM RELACIONAMENTO"},""

def read_tables(page):
    return page.evaluate(r"""
    () => {
        const visible=e=>{const r=e.getBoundingClientRect();return !!(r.width&&r.height)&&getComputedStyle(e).visibility!=="hidden";};
        return Array.from(document.querySelectorAll('table,[role=grid],[role=table]')).filter(visible).map(t=>Array.from(t.querySelectorAll('tr,[role=row]')).filter(r=>visible(r)&&r.closest('table,[role=grid],[role=table]')===t).map(r=>Array.from(r.querySelectorAll('th,td,[role=columnheader],[role=cell],[role=gridcell]')).filter(c=>visible(c)&&c.closest('tr,[role=row]')===r).map(c=>({text:(c.innerText||'').trim(),header:c.matches('th,[role=columnheader]'),span:Number(c.getAttribute('colspan')||'1')}))));
    }
    """)
