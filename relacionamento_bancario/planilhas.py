"""Entrada Excel/CSV e saída de três colunas, sem alterar o arquivo de origem."""
import csv
import os
import re
from pathlib import Path
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill, Alignment
if __package__:
    from . import sisbajud_core as core
else:
    import sisbajud_core as core

SUCESSOS={'COM RELACIONAMENTO','SEM RELACIONAMENTO'}

def _colunas(cabecalhos):
    nomes=[core.normalizar_cabecalho(str(v or '')) for v in cabecalhos]
    processos={core.normalizar_cabecalho(v) for v in core.COL_PROCESSO}
    docs={core.normalizar_cabecalho(v) for v in core.COL_DOC}
    p=[i for i,n in enumerate(nomes) if n in processos];d=[i for i,n in enumerate(nomes) if n in docs]
    if len(p)!=1 or len(d)!=1:
        raise ValueError('Use uma coluna Processo (ou Número do Processo) e uma coluna Documento (CPF/CNPJ do executado).')
    return p[0],d[0]

def ler_planilha(caminho):
    caminho=Path(caminho)
    if caminho.suffix.lower()=='.xlsx':
        wb=load_workbook(caminho,read_only=True,data_only=True)
        try:linhas=list(wb.active.values)
        finally:wb.close()
    elif caminho.suffix.lower()=='.csv':
        with caminho.open(encoding='utf-8-sig',newline='') as f:
            amostra=f.read(4096);f.seek(0)
            try:delimitador=csv.Sniffer().sniff(amostra,delimiters=',;\t').delimiter
            except csv.Error:delimitador=';' if amostra.count(';')>amostra.count(',') else ','
            linhas=list(csv.reader(f,delimiter=delimitador))
    else:raise ValueError('Selecione uma planilha .xlsx ou .csv.')
    if not linhas:raise ValueError('Planilha vazia.')
    pc,dc=_colunas(linhas[0]);registros=[]
    for numero,linha in enumerate(linhas[1:],2):
        if not any(v is not None and str(v).strip() for v in linha):continue
        processo=linha[pc] if pc<len(linha) else None;doc=linha[dc] if dc<len(linha) else None
        if not isinstance(processo,str) or not isinstance(doc,str):
            raise ValueError(f'Linha {numero}: Processo e Documento devem estar como Texto no Excel, preservando todos os dígitos e zeros à esquerda.')
        try:
            processo=core.formatar_cnj(processo)
            core.documento_consulta(doc)
            completo=re.sub(r'[.\-/\s]','',doc)
            if len(completo) not in (11,14):raise ValueError('Informe CPF completo (11 dígitos) ou CNPJ completo (14 dígitos).')
        except ValueError as exc:raise ValueError(f'Linha {numero}: {exc}') from exc
        registros.append(dict(linha=numero,processo=processo,documento=completo,documento_original=doc.strip(),resultado='PENDENTE',quantidade='',detalhe='',data_hora=''))
    if not registros:raise ValueError('Nenhum processo encontrado na planilha.')
    return registros

def escrever_csv_core(caminho,registros):
    with Path(caminho).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f,delimiter=';');w.writerow(['processo','cpf_cnpj'])
        w.writerows((r['processo'],r['documento']) for r in registros)

def _texto(ws,linha,coluna,valor):
    c=ws.cell(linha,coluna,str(valor if valor is not None else ''));c.data_type='s';c.number_format='@'
    return c

def modelo_excel(caminho):
    wb=Workbook();ws=wb.active;ws.title='Consulta'
    ws.append(['Número do Processo','Documento'])
    for n in range(2,502):
        for c in (1,2):ws.cell(n,c).number_format='@'
    ws.column_dimensions['A'].width=32;ws.column_dimensions['B'].width=26;ws.freeze_panes='A2'
    wb.save(caminho);wb.close()

def exportar_excel(caminho,registros):
    caminho=Path(caminho);wb=Workbook();ws=wb.active;ws.title='Resultado'
    ws.append(['Número do Processo','Documento','Resultado'])
    detalhe=wb.create_sheet('Detalhes');detalhe.append(['Linha de origem','Número do Processo','Documento','Resultado','Relacionamentos','Detalhe / PDF','Data e hora'])
    for n,r in enumerate(registros,2):
        valores=(r['processo'],r.get('documento_original',r['documento']),r['resultado'])
        for c,v in enumerate(valores,1):_texto(ws,n,c,v)
        valores=(r['linha'],r['processo'],r.get('documento_original',r['documento']),r['resultado'],r.get('quantidade',''),r.get('detalhe',''),r.get('data_hora',''))
        for c,v in enumerate(valores,1):_texto(detalhe,n,c,v)
    for folha in (ws,detalhe):
        folha.freeze_panes='A2';folha.auto_filter.ref=folha.dimensions
        for c in folha[1]:c.font=Font(bold=True,color='FFFFFF');c.fill=PatternFill('solid',fgColor='0B3B70')
    for c,w in [('A',31),('B',25),('C',30)]:ws.column_dimensions[c].width=w
    for c,w in [('A',17),('B',31),('C',25),('D',30),('E',20),('F',90),('G',23)]:detalhe.column_dimensions[c].width=w
    tmp=caminho.with_name(caminho.stem+'.tmp.xlsx')
    try:
        wb.save(tmp);wb.close();os.replace(tmp,caminho)
    finally:
        wb.close()
        if tmp.exists():tmp.unlink()

def aplicar_snapshot(registros,resultados):
    for r in registros:
        if r['processo'] in resultados:
            status,qtd,detalhe,data=resultados[r['processo']]
            r.update(resultado=status,quantidade=qtd,detalhe=detalhe,data_hora=data)
