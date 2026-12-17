"""Lote Minutar integrado: usa seletores recebidos e não bloqueia o Tk."""
import copy,re,time
from pathlib import Path
from types import SimpleNamespace as NS
from datetime import datetime
from urllib.parse import urlsplit
from .planilha import read_sheet,validate,digits,HEADERS
from .controle import Diario,Interrompido,executar_contexto,verificar,trava_execucao,marcar
from .preenchimento import Preenchimento,official
from . import rotinas
from .situacao import situacao,resultado_exibicao,BLOQUEADOS
SUCESSOS={'MINUTADO','SEM RELACIONAMENTO','NOME DIVERGENTE'}|BLOQUEADOS
def processo_chave(valor):
    from processos import corrigir_processo
    valor=corrigir_processo(valor)
    d=digits(valor)
    return f'{d[:7]}-{d[7:9]}.{d[9:13]}.{d[13]}.{d[14:16]}.{d[16:]}' if len(d)==20 else str(valor or '')
def ler_planilha(path):
    return [dict(linha=n,values=list(v),processo=processo_chave(v[1]),erro='; '.join(e),resultado='Não apto: '+'; '.join(e) if e else 'PENDENTE',pdf='',protocolo='') for n,v,e in read_sheet(path)]
def exportar(path,dados):
    from openpyxl import Workbook
    from .planilha import parse_money
    import os
    p=Path(path).with_suffix('.xlsx');w=Workbook();s=w.active;s.title='Resultados';s.append([*HEADERS,'Resultado','PDF','Data e hora'])
    for r in dados:
        for col,v in enumerate([*r['values'],resultado_exibicao(r),r.get('pdf',''),r.get('data_hora','')],1):
            c=s.cell(s.max_row+1 if col==1 else s.max_row,col,str(v if v is not None else ''));c.data_type='s';c.number_format='@'
    s.freeze_panes='A2';s.auto_filter.ref=s.dimensions
    for c in s[1]:
        from openpyxl.styles import Font,PatternFill
        c.font=Font(bold=True,color='FFFFFF');c.fill=PatternFill('solid',fgColor='0B3B70')
    for col in 'ABCDEFGHI':s.column_dimensions[col].width=30
    tmp=p.with_name(p.stem+'.tmp.xlsx')
    try:w.save(tmp);w.close();os.replace(tmp,p)
    finally:w.close();tmp.unlink(missing_ok=True)
class RelatorioAdaptado:
    def __init__(self,c,atualizar):self.c=c;self.atualizar=atualizar
    def registrar(self,processo,outcome,data=None):
        if digits(processo)!=digits(self.c.registro['values'][1]):raise ValueError('Processo do relatório divergente.')
        status={'nome_divergente':'NOME DIVERGENTE','certidao':'SEM RELACIONAMENTO','confirmacao_enviada':'MINUTADO','falecido':'NÃO MINUTADO — FALECIDO','massa_falida':'NÃO MINUTADO — MASSA FALIDA'}[outcome]
        r=self.c.registro;r.update(resultado=status,data_hora=datetime.now().isoformat(timespec='seconds'))
        if outcome in ('certidao','confirmacao_enviada'):r['pdf']=str(rotinas.destino(r['values'],'Sem relacionamento' if outcome=='certidao' else 'Com relacionamento').resolve())
        self.c.diario.gravar(r,'CONCLUIDO',resultado=status,pdf=r.get('pdf',''),avisos=r.get('avisos',''))
        self.atualizar(r);return status

def preencher_com_retentativas(page,r,diario,report,senha,log,cancelar):
    from .avisos import ErroSisbajud
    ultimo=None
    for tentativa in range(1,4):
        verificar()
        motor=Preenchimento(page,r['values'],log,cancelar)
        try:
            if motor.test_all(True,report,senha):return
            if getattr(motor,'erro_sisbajud',None) is None:raise ValueError(motor.status.get() or 'Preenchimento não confirmado.')
            raise motor.erro_sisbajud
        except ErroSisbajud as exc:
            ultimo=exc
            if diario.obter(r).get('estado') in ('SALVAMENTO_ENVIADO','MINUTA_SALVA','PROTOCOLO_ENVIADO','PROTOCOLO_CONFIRMADO','CONCLUIDO'):
                raise ValueError('Comando enviado; não repetir automaticamente. '+str(exc)) from exc
            log(f'Erro Sisbajud — tentativa {tentativa}/3: {exc}')
            if not official(page.url):raise ValueError('A aba saiu do Sisbajud; confira o acesso.')
            verificar();page.goto('https://sisbajud.cnj.jus.br/minuta',wait_until='domcontentloaded',timeout=15000);verificar()
    raise ValueError('Erro Sisbajud após 3 tentativas: '+str(ultimo))

def _executar_com_pagina(page,registros,pasta,*,processos=None,cancelar=lambda:False,evento=lambda *a:None,senha='',retomar=False):
    dados=copy.deepcopy(registros)
    from processos import corrigir_processo
    for r in dados:
        r['values'][1]=corrigir_processo(r['values'][1]);r['processo']=processo_chave(r['values'][1])
    pasta=Path(pasta).resolve();pasta.mkdir(parents=True,exist_ok=True);diario=Diario(pasta)
    selecionados=set(processos) if processos is not None else {r['processo'] for r in dados};motivo='CONCLUIDO'
    def log(t):evento('log',str(t).replace(senha,'[senha protegida]') if senha else str(t));evento('fase',str(t).replace(senha,'[senha protegida]') if senha else str(t))
    checkpoint=dict(ultima=0.,alteracoes=0,erro='')
    def salvar(r=None):
        if r is not None:
            checkpoint['alteracoes']+=1;evento('linha',copy.deepcopy(r))
        agora=time.monotonic()
        if r is not None and checkpoint['alteracoes']<20 and agora-checkpoint['ultima']<60:return
        try:
            exportar(pasta/'RESULTADO_MINUTAR.xlsx',dados)
            checkpoint.update(ultima=agora,alteracoes=0,erro='')
        except Exception as exc:
            if not checkpoint['erro']:log('Relatório Excel indisponível; resultados confirmados preservados no histórico. '+type(exc).__name__)
            checkpoint['erro']=type(exc).__name__
    salvar()
    evento('pasta',str(pasta));vistos=set()
    for r in dados:
        if r['processo'] not in selecionados:continue
        gancho=getattr(getattr(cancelar,'__self__',None),'antes_processo',None)
        if gancho:gancho(r['processo'])
        if cancelar():motivo='PAUSADO' if getattr(getattr(cancelar,'__self__',None),'motivo','')=='PAUSA' else 'INTERROMPIDO';break
        contexto=NS(pasta=pasta,diario=diario,registro=r,cancelar=cancelar)
        try:
            e=validate(r['values'])
            if e:raise ValueError('Linha não apta: '+'; '.join(e))
            k=digits(r['values'][1])
            if k in vistos:raise ValueError('Processo duplicado na seleção; nenhuma nova minuta criada.')
            vistos.add(k);anterior=diario.obter(r)
            if anterior.get('estado')=='CONCLUIDO':
                status=anterior['resultado']
                r['avisos']=anterior.get('avisos','')
                if status=='NOME DIVERGENTE' or status in BLOQUEADOS:r.update(resultado=status,pdf='');salvar(r);continue
                folder='Com relacionamento' if status=='MINUTADO' else 'Sem relacionamento'
                d=digits(r['values'][1]);nome=f'{d[:7]}-{d[7:9]}.{d[9:13]}.{d[13]}.{d[14:16]}.{d[16:]}.pdf';arq=pasta/folder/nome
                if arq.exists():
                    if not rotinas.check_pdf(arq.read_bytes(),r['values'],status=='MINUTADO'):raise ValueError('PDF do histórico não confere; não repetir nem sobrescrever.')
                    r.update(resultado=status,pdf=str(arq));salvar(r);continue
                # Recibo removido não autoriza uma nova ordem; retoma só a geração do PDF.
                diario.gravar(r,'PROTOCOLO_CONFIRMADO' if status=='MINUTADO' else 'CERTIDAO_SOLICITADA',pdf='')
                anterior=diario.obter(r)
            with executar_contexto(contexto):
                report=RelatorioAdaptado(contexto,salvar)
                # Um PDF validado já salvo pode concluir um caso interrompido antes do relatório.
                achado=False
                for folder,recibo,outcome in [('Com relacionamento',True,'confirmacao_enviada'),('Sem relacionamento',False,'certidao')]:
                    arq=rotinas.destino(r['values'],folder)
                    if arq.exists():
                        if not anterior:raise ValueError('PDF pré-existente sem histórico integrado. Confira antes de repetir o processo.')
                        if not rotinas.check_pdf(arq.read_bytes(),r['values'],recibo):raise ValueError('PDF local existente não validado; não sobrescrever nem repetir a ordem.')
                        report.registrar(r['values'][1],outcome);achado=True;break
                if achado:continue
                estado=anterior.get('estado')
                if estado in ('SALVAMENTO_ENVIADO','PROTOCOLO_ENVIADO'):
                    try:
                        titulo='Dados da Minuta de Bloqueio de Valores' if estado=='SALVAMENTO_ENVIADO' else 'Dados da Ordem Judicial de Bloqueio de Valores'
                        heading=page.get_by_text(titulo,exact=True)
                        padrao=r'(?<![0-9])'+r'[.\-/\s]*'.join(map(re.escape,digits(r['values'][1])))+r'(?![0-9])'
                        botao='Protocolar' if estado=='SALVAMENTO_ENVIADO' else 'Gerar Recibo'
                        if official(page.url) and sum(x.is_visible() for x in heading.all())==1 and re.search(padrao,page.locator('body').inner_text()) and rotinas.unique_button(page,botao) is not None:
                            marcar('MINUTA_SALVA' if estado=='SALVAMENTO_ENVIADO' else 'PROTOCOLO_CONFIRMADO',page)
                            anterior=diario.obter(r);estado=anterior['estado']
                    except Interrompido:raise
                    except Exception:pass
                if estado in ('SALVAMENTO_ENVIADO','PROTOCOLO_ENVIADO'):raise ValueError('Pendente de conferência: comando enviado sem confirmação. Confira o histórico e a ordem antes de repetir.')
                if estado in ('MINUTA_SALVA','PROTOCOLO_CONFIRMADO'):
                    url=anterior.get('url','');u=urlsplit(url)
                    if not official(url) or not re.fullmatch(r'/(?:minuta|ordem-judicial)/[^/?]+(?:/[^/?]+)?/?',u.path):raise ValueError('Endereço de retomada da ordem não confirmado.')
                    page.goto(url,wait_until='domcontentloaded',timeout=15000);verificar()
                    if estado=='MINUTA_SALVA':rotinas.protocol_and_receipt(page,r['values'],official,log,report,senha)
                    else:
                        heading=page.get_by_text('Dados da Ordem Judicial de Bloqueio de Valores',exact=True)
                        if sum(x.is_visible() for x in heading.all())!=1 or digits(r['values'][1]) not in digits(page.locator('body').inner_text()):raise ValueError('Ordem de retomada divergente; nenhum protocolo reenviado.')
                        receipt=rotinas.unique_button(page,'Gerar Recibo')
                        if receipt is None:raise ValueError('Recibo ainda indisponível; não repetir protocolo.')
                        pdf_page,before=rotinas.capture_pdf(page,r['values'],official,log,receipt,rotinas.destino(r['values'],'Com relacionamento'),True)
                        report.registrar(r['values'][1],'confirmacao_enviada');rotinas.close_pdf_tab(page,pdf_page,before,official,log)
                    rotinas.return_to_list(page,official,log,'COM RELACIONAMENTO');continue
                if not official(page.url):raise ValueError('A aba não está no Sisbajud.')
                if urlsplit(page.url).path.rstrip('/')!='/minuta':page.goto('https://sisbajud.cnj.jus.br/minuta',wait_until='domcontentloaded',timeout=15000)
                r['resultado']='EM EXECUÇÃO';evento('linha',copy.deepcopy(r))
                impedimento,aviso=situacao(r['values'][3])
                if impedimento:
                    report.registrar(r['values'][1],'falecido' if 'FALECIDO' in impedimento else 'massa_falida');continue
                r['avisos']=aviso
                preencher_com_retentativas(page,r,diario,report,senha,log,cancelar)
        except Interrompido:
            if r['resultado'] not in SUCESSOS:r['resultado']='PAUSADO' if getattr(getattr(cancelar,'__self__',None),'motivo','')=='PAUSA' else 'INTERROMPIDO'
            motivo=r['resultado'] if r['resultado'] not in SUCESSOS else 'PAUSADO';salvar(r);break
        except Exception as exc:
            if r['resultado'] in SUCESSOS:
                log('Resultado confirmado preservado; retorno à lista pendente de recuperação.');salvar(r);continue
            r['resultado']='Pendente | '+(str(exc).replace(senha,'[senha protegida]') if senha else str(exc));log(r['resultado']);salvar(r)
    if motivo=='CONCLUIDO' and any(r['processo'] in selecionados and r['resultado'] not in SUCESSOS for r in dados):motivo='FINALIZADO COM PENDENCIAS'
    salvar();evento('linhas',dados)
    return dict(motivo=motivo,pasta=pasta,resultado_excel=pasta/'RESULTADO_MINUTAR.xlsx',relatorio_pendente=bool(checkpoint['erro']))

def executar_com_pagina(page,registros,pasta,**kwargs):
    pasta=Path(pasta).resolve();pasta.mkdir(parents=True,exist_ok=True)
    with trava_execucao(pasta):return _executar_com_pagina(page,registros,pasta,**kwargs)


def executar_sessao(endereco,identificador,registros,pasta,**kwargs):
    from playwright.sync_api import sync_playwright
    from .navegador import verificar_conexao,escolher_pagina
    endereco=verificar_conexao(endereco)
    with sync_playwright() as p:
        browser=p.chromium.connect_over_cdp(endereco,timeout=15000);page=escolher_pagina(browser,identificador)
        return executar_com_pagina(page,registros,pasta,**kwargs)
