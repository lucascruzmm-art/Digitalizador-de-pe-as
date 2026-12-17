"""Regras da versão separada. Não importa nem altera o robô integrado."""
import re
from pathlib import Path
if not __package__:
    import sys
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from decimal import Decimal

CNJ = re.compile(r'(?<!\d)(\d{7})\s*-\s*(\d{2})\s*\.\s*(\d{4})\s*\.\s*(\d)\s*\.\s*(\d{2})\s*\.\s*(\d{4})(?!\d)')
DINHEIRO = re.compile(r'(?<![\d.,])(?:\d{1,3}(?:\.\d{3})+|\d+),\d{2}(?!\d)')

def numero_processo(valor):
    from processos import corrigir_processo
    texto = str(corrigir_processo(valor)).strip()
    digitos = re.sub(r'\D', '', texto)
    if not re.fullmatch(r'\d{20}', digitos):
        raise ValueError('Número de processo deve conter exatamente 20 dígitos: '+texto)
    return f'{digitos[:7]}-{digitos[7:9]}.{digitos[9:13]}.{digitos[13]}.{digitos[14:16]}.{digitos[16:]}'

def processos_no_texto(texto):
    return [numero_processo(''.join(m.groups())) for m in CNJ.finditer(texto)]

def dinheiro(texto):
    if re.search(r'[-−]\s*(?:R\$\s*)?\d',texto):
        raise ValueError('Valor negativo inesperado; conferir manualmente.')
    valores = DINHEIRO.findall(texto)
    if len(valores) != 1:
        raise ValueError('Esperado um único valor monetário legível; encontrado: '+repr(texto))
    return Decimal(valores[0].replace('.','').replace(',','.'))

def classificar(bloqueado, divida):
    if divida < Decimal('150.00') or bloqueado < 0:
        raise ValueError('Valores fora das regras ensinadas; conferir manualmente.')
    if bloqueado < Decimal('150.00'):
        return 'IRRISÓRIO'
    if bloqueado < divida:
        return 'PARCIAL'
    if bloqueado == divida:
        return 'INTEGRAL'
    return 'INTEGRAL COM EXCESSO'

def carregar_excel(caminho):
    from openpyxl import load_workbook
    wb=load_workbook(caminho,read_only=True,data_only=True)
    try:
        linhas=list(wb.active.iter_rows(values_only=True))
        saida=[]; vistos=set()
        for indice,linha in enumerate(linhas,1):
            valores=[x for x in linha if x is not None and str(x).strip()]
            if not valores: continue
            if len(valores)!=1:
                raise ValueError(f'Linha {indice}: a planilha inicial deve ter somente uma coluna preenchida.')
            from processos import corrigir_processo
            v=corrigir_processo(valores[0])
            if not saida and isinstance(v,str) and v.strip().casefold() in ('processo','número do processo','numero do processo','processos','num_proc'):
                continue
            if not isinstance(v,str):
                raise ValueError(f'Linha {indice}: salve o número do processo como TEXTO no Excel para preservar os 20 dígitos.')
            p=numero_processo(v)
            if p in vistos: raise ValueError(f'Processo repetido na linha {indice}: {p}')
            vistos.add(p); saida.append(p)
        if not saida: raise ValueError('Planilha sem processos.')
        return saida
    finally: wb.close()

def exportar_excel(caminho,linhas):
    caminho=Path(caminho).with_suffix('.xlsx')
    from openpyxl import Workbook
    wb=Workbook(); ws=wb.active; ws.title='Processos'
    ws.append(['Processo','Status','Código','Resultado','Valor bloqueado','Valor da dívida','PDF'])
    for linha in linhas:
        ws.append([str(linha.get(k,'')) for k in ('processo','status','codigo','resultado','bloqueado','divida','pdf')])
    ws.column_dimensions['A'].width=29; ws.column_dimensions['B'].width=25
    ws.column_dimensions['D'].width=65; ws.column_dimensions['G'].width=65
    ws.freeze_panes='A2'; ws.auto_filter.ref=ws.dimensions
    wb.save(caminho)
