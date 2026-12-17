"""Entrada com uma coluna e saídas atômicas, sem modificar o Excel de origem."""
import csv
import json
import os
from pathlib import Path
from openpyxl import Workbook,load_workbook
from openpyxl.styles import Font,PatternFill
if __package__:
    from .regras import normalizar,processo_cnj
else:
    from regras import normalizar,processo_cnj

SUCESSOS={'CONCLUIDO','SEM ORDENS'}


def ler_planilha(caminho):
    caminho=Path(caminho)
    if caminho.suffix.lower()=='.xlsx':
        wb=load_workbook(caminho,read_only=True,data_only=False)
        try:linhas=list(wb.active.values)
        finally:wb.close()
    elif caminho.suffix.lower()=='.csv':
        with caminho.open(encoding='utf-8-sig',newline='') as f:
            sample=f.read(4096);f.seek(0)
            try:delimiter=csv.Sniffer().sniff(sample,delimiters=',;\t').delimiter
            except csv.Error:delimiter=';'
            linhas=list(csv.reader(f,delimiter=delimiter))
    else:raise ValueError('Selecione uma planilha .xlsx ou .csv.')
    if not linhas:raise ValueError('Planilha vazia.')
    colunas=[i for i,v in enumerate(linhas[0]) if normalizar(v) in ('PROCESSO','NUMERODOPROCESSO','NUMEROPROCESSO','NUMPROC')]
    if len(colunas)!=1:raise ValueError('Use uma coluna Processo ou Número do Processo.')
    indice=colunas[0];registros=[]
    for numero,linha in enumerate(linhas[1:],2):
        if not any(v is not None and str(v).strip() for v in linha):continue
        try:processo=processo_cnj(linha[indice] if indice<len(linha) else None)
        except ValueError as exc:raise ValueError(f'Linha {numero}: {exc}') from exc
        registros.append(dict(linha=numero,processo=processo,observacao='',resultado='Pronto para consultar',estado='PENDENTE',ordens=[],pdf='',data_hora=''))
    if not registros:raise ValueError('Nenhum processo encontrado.')
    return registros


def _texto(ws,n,c,v):
    cell=ws.cell(n,c,str(v if v is not None else ''));cell.data_type='s';cell.number_format='@'


def modelo_excel(caminho):
    caminho=Path(caminho).with_suffix('.xlsx')
    wb=Workbook();ws=wb.active;ws.title='Processos';ws.append(['Número do Processo'])
    for i in range(2,502):ws.cell(i,1).number_format='@'
    ws.column_dimensions['A'].width=34;ws.freeze_panes='A2';wb.save(caminho);wb.close()


def exportar_excel(caminho,registros):
    caminho=Path(caminho).with_suffix('.xlsx');wb=Workbook();ws=wb.active;ws.title='Resultado'
    ws.append(['Número do Processo','Observação','Resultado'])
    detalhe=wb.create_sheet('Ordens');detalhe.append(['Processo','Sequência','Protocolo','Situação','Bloqueado','Dívida','Classificação','Estado','Detalhes','PDF da ordem','Data protocolamento','Data inicial consulta','Data final consulta'])
    try:from .apresentacao import cor_classificacao,categoria
    except ImportError:from apresentacao import cor_classificacao,categoria
    linha=2
    for n,r in enumerate(registros,2):
        for c,v in enumerate((r['processo'],r.get('observacao',''),r['resultado']),1):_texto(ws,n,c,v)
        cores=cor_classificacao(r.get('observacao',''))
        if cores:
            ws.cell(n,2).fill=PatternFill('solid',fgColor=cores[1][1:]);ws.cell(n,2).font=Font(color=cores[0][1:],bold=True)
        for seq,o in enumerate(r.get('ordens',[]),1):
            valores=(r['processo'],seq,o['protocolo'],o['situacao'],o.get('bloqueado',''),o.get('divida',''),categoria(o),o.get('estado',''),o.get('detalhe',''),o.get('pdf',''),o.get('data_protocolo',''),r.get('data_inicial',''),r.get('data_final',''))
            for c,v in enumerate(valores,1):_texto(detalhe,linha,c,v)
            cores=cor_classificacao(categoria(o))
            if cores:detalhe.cell(linha,7).fill=PatternFill('solid',fgColor=cores[1][1:]);detalhe.cell(linha,7).font=Font(color=cores[0][1:],bold=True)
            linha+=1
    for folha in (ws,detalhe):
        folha.freeze_panes='A2';folha.auto_filter.ref=folha.dimensions
        for cell in folha[1]:cell.font=Font(bold=True,color='FFFFFF');cell.fill=PatternFill('solid',fgColor='0B3B70')
        for col in folha.columns:folha.column_dimensions[col[0].column_letter].width=30
    ws.column_dimensions['B'].width=42;ws.column_dimensions['C'].width=110;detalhe.column_dimensions['I'].width=90;detalhe.column_dimensions['J'].width=70
    tmp=caminho.with_name(caminho.stem+'.tmp.xlsx')
    try:wb.save(tmp);wb.close();os.replace(tmp,caminho)
    finally:
        wb.close()
        tmp.unlink(missing_ok=True)


def salvar_estado(caminho,registros):
    caminho=Path(caminho);tmp=caminho.with_suffix('.tmp.json')
    try:
        with tmp.open('w',encoding='utf-8') as f:
            json.dump(registros,f,ensure_ascii=False,indent=2);f.flush();os.fsync(f.fileno())
        os.replace(tmp,caminho)
    finally:tmp.unlink(missing_ok=True)
