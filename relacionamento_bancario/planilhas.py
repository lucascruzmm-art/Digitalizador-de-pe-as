"""Entrada Excel/CSV e saída de três colunas, sem alterar o arquivo de origem."""
import csv
import os
import re
from pathlib import Path
if not __package__:
    import sys
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill, Alignment
if __package__:
    from . import sisbajud_core as core
else:
    import sisbajud_core as core

SUCESSOS={'COM RELACIONAMENTO','SEM RELACIONAMENTO','NOME VALIDADO','NOME DIVERGENTE'}

def _colunas(cabecalhos):
    nomes=[core.normalizar_cabecalho(str(v or '')) for v in cabecalhos]
    processos={core.normalizar_cabecalho(v) for v in core.COL_PROCESSO}
    docs={core.normalizar_cabecalho(v) for v in core.COL_DOC}
    p=[i for i,n in enumerate(nomes) if n in processos];d=[i for i,n in enumerate(nomes) if n in docs]
    if len(p)!=1 or len(d)!=1:
        raise ValueError('Use uma coluna Processo (ou Número do Processo) e uma coluna Documento (CPF/CNPJ do executado).')
    return p[0],d[0]

NAO_APTO='NÃO APTO'

def texto_celula(valor):
    if valor is None:return ''
    if isinstance(valor,float) and valor.is_integer():return str(int(valor))
    return str(valor).strip()


def _digitos_verificadores_validos(documento):
    """Confere apenas o candidato à restauração, sem mudar a regra dos completos."""
    if len(set(documento)) == 1:
        return False
    if len(documento) == 11:
        pesos = (range(10, 1, -1), range(11, 1, -1))
    elif len(documento) == 14:
        pesos = ((5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2),
                 (6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2))
    else:
        return False
    base = documento[:-2]
    for etapa in pesos:
        resto = sum(int(d) * peso for d, peso in zip(base, etapa)) % 11
        base += str(0 if resto < 2 else 11 - resto)
    return base == documento


def _restaurar_zero(documento):
    if documento.startswith(('-', '+')):
        return None
    compacto = re.sub(r'[.\-/\s]', '', documento)
    if re.fullmatch(r'[0-9]{9,10}|[0-9]{12,13}', compacto):
        candidato = compacto.zfill(11 if len(compacto)<11 else 14)
        if _digitos_verificadores_validos(candidato):
            return candidato
    return None


def detalhe_registro(registro):
    detalhe = str(registro.get('detalhe', ''))
    if registro.get('documento_corrigido_automaticamente'):
        quantidade=len(registro['documento'])-len(re.sub(r'\D','',registro['documento_recebido']))
        nota = (('Dois zeros à esquerda restaurados: ' if quantidade==2 else 'Zero à esquerda restaurado: ')
                + registro['documento_recebido'] + ' → ' + registro['documento'])
        if nota not in detalhe:
            detalhe = detalhe + (' | ' if detalhe else '') + nota
    return detalhe


def _preservar_correcao(antes, novo):
    if (antes.get('documento_corrigido_automaticamente')
            and antes['documento'] == novo['documento']):
        novo['documento_corrigido_automaticamente'] = True
        novo['documento_recebido'] = antes['documento_recebido']


def preparar_registro(processo,documento,linha,*,processo_numerico=False):
    numerico=processo_numerico or isinstance(processo,(int,float))
    proc=texto_celula(processo);doc=texto_celula(documento);erros=[]
    recebido=doc;corrigido=_restaurar_zero(doc)
    if corrigido:doc=corrigido
    try:proc=core.formatar_cnj(proc)
    except ValueError:erros.append('Número do processo inválido')
    if numerico:erros.append('Processo numérico no Excel: confira os dígitos e confirme como texto na interface')
    completo=re.sub(r'[.\-/\s]','',doc)
    if doc.startswith(('-', '+')) or not re.fullmatch(r'[0-9]{11}|[0-9]{14}',completo):erros.append('Documento fora do formato CPF completo (11 dígitos) ou CNPJ completo (14 dígitos)')
    apto=not erros
    return dict(linha=linha,processo=proc,documento=completo,documento_original=doc,documento_recebido=recebido,documento_corrigido_automaticamente=bool(corrigido),processo_numerico_excel=numerico,apto_consulta=apto,resultado='PENDENTE' if apto else NAO_APTO,quantidade='',detalhe='' if apto else 'Não apto para consulta | '+'; '.join(erros)+' | Linha ignorada',data_hora='')


def revalidar(registro):
    novo=preparar_registro(registro['processo'],registro.get('documento_original',registro['documento']),registro['linha'],processo_numerico=registro.get('processo_numerico_excel',False))
    _preservar_correcao(registro,novo)
    if (not novo['apto_consulta'] or not registro.get('apto_consulta',True)
            or registro.get('resultado')==NAO_APTO or registro['documento']!=novo['documento']):
        registro.pop('pdf',None)
        registro.update(novo)
    else:
        for campo in ('apto_consulta','documento','documento_original','documento_recebido','documento_corrigido_automaticamente'):
            registro[campo]=novo[campo]
    return registro['apto_consulta']


def editar_registro(registros,linha,coluna,valor):
    if coluna not in ('processo','documento'):raise ValueError('Coluna não editável.')
    registro=next(r for r in registros if str(r['linha'])==str(linha));antes=registro['processo']
    proc=valor if coluna=='processo' else registro['processo']
    doc=valor if coluna=='documento' else registro.get('documento_original',registro['documento'])
    novo=preparar_registro(proc,doc,registro['linha'],processo_numerico=coluna!='processo' and registro.get('processo_numerico_excel',False))
    _preservar_correcao(registro,novo)
    if all(registro.get(k)==novo.get(k) for k in ('processo','documento_original','processo_numerico_excel')):return registro
    novo.update({k:registro[k] for k in ('nome_esperado','consulta_nome','consulta_relacionamento') if k in registro})
    afetados={antes,novo['processo']};registro.clear();registro.update(novo)
    for r in registros:
        if r is not registro and r['processo'] in afetados:
            outro=preparar_registro(r['processo'],r.get('documento_original',r['documento']),r['linha'],processo_numerico=r.get('processo_numerico_excel',False));_preservar_correcao(r,outro);outro.update({k:r[k] for k in ('nome_esperado','consulta_nome','consulta_relacionamento') if k in r});r.clear();r.update(outro)
    return registro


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
    nomes=[core.normalizar_cabecalho(str(v or '')) for v in linhas[0]]
    candidatos=[i for i,n in enumerate(nomes) if n in {core.normalizar_cabecalho(x) for x in ('Nome','Nome do executado','Executado','Nome do réu/executado')}]
    if len(candidatos)>1:raise ValueError('Use apenas uma coluna Nome do executado.')
    nc=candidatos[0] if candidatos else None
    for numero,linha in enumerate(linhas[1:],2):
        if not any(v is not None and str(v).strip() for v in linha):continue
        processo=linha[pc] if pc<len(linha) else None;doc=linha[dc] if dc<len(linha) else None
        r=preparar_registro(processo,doc,numero)
        r['nome_esperado']=texto_celula(linha[nc]) if nc is not None and nc<len(linha) else ''
        registros.append(r)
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
    caminho=Path(caminho).with_suffix('.xlsx')
    wb=Workbook();ws=wb.active;ws.title='Consulta'
    ws.append(['Número do Processo','Documento'])
    for n in range(2,502):
        for c in (1,2):ws.cell(n,c).number_format='@'
    ws.column_dimensions['A'].width=32;ws.column_dimensions['B'].width=26;ws.freeze_panes='A2'
    wb.save(caminho);wb.close()

def exportar_excel(caminho,registros):
    caminho=Path(caminho).with_suffix('.xlsx');wb=Workbook();ws=wb.active;ws.title='Resultado'
    ws.append(['Número do Processo','Documento','Resultado'])
    detalhe=wb.create_sheet('Detalhes');detalhe.append(['Linha de origem','Número do Processo','Documento','Resultado','Relacionamentos','Detalhe / PDF','Data e hora'])
    for n,r in enumerate(registros,2):
        valores=(r['processo'],r.get('documento_original',r['documento']),r['resultado'])
        for c,v in enumerate(valores,1):_texto(ws,n,c,v)
        valores=(r['linha'],r['processo'],r.get('documento_original',r['documento']),r['resultado'],r.get('quantidade',''),detalhe_registro(r),r.get('data_hora',''))
        for c,v in enumerate(valores,1):_texto(detalhe,n,c,v)
    for folha in (ws,detalhe):
        folha.freeze_panes='A2';folha.auto_filter.ref=folha.dimensions
        for c in folha[1]:c.font=Font(bold=True,color='FFFFFF');c.fill=PatternFill('solid',fgColor='0B3B70')
    for c,w in [('A',31),('B',25),('C',30)]:ws.column_dimensions[c].width=w
    for c,w in [('A',17),('B',31),('C',25),('D',30),('E',20),('F',90),('G',23)]:detalhe.column_dimensions[c].width=w
    if any(r.get('consulta_nome') for r in registros):
        for folha in (ws,detalhe):
            inicio=folha.max_column+1
            for j,titulo in enumerate(('Nome da planilha','Nome no Sisbajud','Conferência do nome','Detalhe do nome'),inicio):
                _texto(folha,1,j,titulo);folha.column_dimensions[folha.cell(1,j).column_letter].width=38
            for n,r in enumerate(registros,2):
                for j,campo in enumerate(('nome_esperado','nome_encontrado','resultado_nome','erro_nome'),inicio):_texto(folha,n,j,r.get(campo,''))
            folha.auto_filter.ref=folha.dimensions
    tmp=caminho.with_name(caminho.stem+'.tmp.xlsx')
    try:
        wb.save(tmp);wb.close();os.replace(tmp,caminho)
    finally:
        wb.close()
        if tmp.exists():tmp.unlink()

def aplicar_snapshot(registros,resultados):
    for r in registros:
        if r.get('apto_consulta',True) and r['processo'] in resultados:
            status,qtd,detalhe,data=resultados[r['processo']]
            r.update(resultado=status,quantidade=qtd,detalhe=detalhe,data_hora=data)


def concluido(registro):
    return registro['resultado'] in SUCESSOS and (not registro.get('consulta_nome') or registro.get('resultado_nome') in ('NOME VALIDADO','NOME DIVERGENTE'))
