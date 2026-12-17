"""Valores monetários exatos e classificação do bloqueio, sem operações bancárias."""
from pathlib import Path
if not __package__:
    import sys
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import re
import unicodedata
from decimal import Decimal


def normalizar(texto):
    return re.sub(r'[^A-Z0-9]','',unicodedata.normalize('NFKD',str(texto or '')).encode('ascii','ignore').decode().upper())


def processo_cnj(valor):
    from processos import corrigir_processo
    valor=corrigir_processo(valor)
    if not isinstance(valor,str):raise ValueError('Número do processo deve estar como Texto no Excel para preservar os 20 dígitos.')
    valor=valor.strip()
    if not re.fullmatch(r'\d{20}|\d{7}-\d{2}\.\d{4}\.\d\.\d{2}\.\d{4}',valor,flags=re.ASCII):raise ValueError('Número de processo inválido: '+valor)
    d=re.sub(r'\D','',valor)
    return f'{d[:7]}-{d[7:9]}.{d[9:13]}.{d[13]}.{d[14:16]}.{d[16:]}'


def dinheiro(valor):
    if isinstance(valor,Decimal):d=valor
    else:
        s=str(valor).replace('R$','').replace('\xa0','').replace(' ','').strip()
        if not re.fullmatch(r'(?:\d+|\d{1,3}(?:\.\d{3})+),\d{2}',s,flags=re.ASCII):raise ValueError('Valor monetário não reconhecido: '+str(valor))
        d=Decimal(s.replace('.','').replace(',','.'))
    if not d.is_finite() or d<0:raise ValueError('Valor monetário inválido.')
    return d


def classificar(bloqueado,divida=None):
    bloqueado=dinheiro(bloqueado)
    if bloqueado==0:return 'NEGATIVO'
    if bloqueado<Decimal('150'):return 'IRRISÓRIO'
    if divida is None:raise ValueError('Não foi possível identificar o valor da dívida.')
    divida=dinheiro(divida)
    if divida<=0:raise ValueError('Dívida deve ser maior que zero.')
    return 'PARCIAL' if bloqueado<divida else 'INTEGRAL'


def periodo_valido(inicial,final):
    from datetime import datetime
    datas=[]
    for valor in (inicial,final):
        if not isinstance(valor,str) or not re.fullmatch(r'\d{2}/\d{2}/\d{4}',valor,flags=re.ASCII):raise ValueError('Preencha as duas datas no formato DD/MM/AAAA.')
        try:datas.append(datetime.strptime(valor,'%d/%m/%Y').date())
        except ValueError as exc:raise ValueError('Data inválida: '+valor) from exc
    if datas[0]>datas[1]:raise ValueError('A data inicial deve ser anterior ou igual à data final.')
    return tuple(datas)


def validar_filtro_periodo(periodo):
    if not isinstance(periodo,(tuple,list)) or len(periodo)!=2:raise ValueError('Informe duas datas ou selecione Sem restrição de período.')
    if tuple(periodo)==('',''):return None
    return periodo_valido(*periodo)
