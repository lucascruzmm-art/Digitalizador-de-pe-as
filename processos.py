"""Restaura somente um ou dois zeros iniciais de um CNJ de 18/19 dígitos."""
import re,math

def corrigir_processo(valor):
    original=valor
    if isinstance(valor,bool):return original
    if isinstance(valor,int):texto=str(valor)
    elif isinstance(valor,float) and math.isfinite(valor) and valor.is_integer():texto=str(int(valor))
    elif isinstance(valor,str):texto=valor.strip()
    else:return original
    if texto.startswith(('+','-')):return original
    if not re.fullmatch(r'[0-9.\-/\s]+',texto):return original
    d=re.sub(r'[^0-9]','',texto)
    if len(d) not in (18,19):return original
    d=d.zfill(20)
    return f'{d[:7]}-{d[7:9]}.{d[9:13]}.{d[13]}.{d[14:16]}.{d[16:]}'
