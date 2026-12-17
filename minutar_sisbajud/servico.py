"""Lote Minutar integrado: usa seletores recebidos e não bloqueia o Tk."""
import copy,re,time
from pathlib import Path
from types import SimpleNamespace as NS
from datetime import datetime
from urllib.parse import urlsplit
from .planilha import read_sheet,validate,digits,HEADERS,normalize_document
from .controle import Diario,Interrompido,executar_contexto,verificar,trava_execucao,marcar
from .preenchimento import Preenchimento,official
from . import rotinas
from .situacao import situacao,resultado_exibicao,BLOQUEADOS
SUCESSOS={'MINUTADO','SEM RELACIONAMENTO','NOME DIVERGENTE'}|BLOQUEADOS
def processo_chave(valor):
    d=digits(valor)
    return f'{d[:7]}-{d[7:9]}.{d[9:13]}.{d[13]}.{d[14:16]}.{d[16:]}' if len(d)==20 else str(valor or '')
def ler_planilha(path):
    return [dict(linha=n,values=list(v),processo=processo_chave(v[1]),erro='; '.join(e),resultado='Não apto: '+'; '.join(e) if e else 'PENDENTE',pdf='',protocolo='') for n,v,e in read_sheet(path)]
def exportar(path,dados):
    from openpyxl import Workbook
    from .planilha import parse_money
    import os
    p=Path(path).with_suffix('.xlsx');w=Workbook();s=w.active;s.title='Resultados';s.append([*HEADERS,'Resultado','PDF','Data e hora','Tentativas','Etapa','Motivo','Juiz no Sisbajud','Executado no Sisbajud'])
    for r in dados:
        for col,v in enumerate([*r['values'],resultado_exibicao(r),r.get('pdf',''),r.get('data_hora',''),r.get('tentativas',0),r.get('etapa',''),r.get('motivo',''),r.get('juiz_sisbajud',''),r.get('executado_sisbajud','')],1):
            c=s.cell(s.max_row+1 if col==1 else s.max_row,col,str(v if v is not None else ''));c.data_type='s';c.number_format='@'
    s.freeze_panes='A2';s.auto_filter.ref=s.dimensions
    for c in s[1]:
        from openpyxl.styles import Font,PatternFill
        c.font=Font(bold=True,color='FFFFFF');c.fill=PatternFill('solid',fgColor='0B3B70')
    for col in 'ABCDEFGHIJKLMN':s.column_dimensions[col].width=30
    tmp=p.with_name(p.stem+'.tmp.xlsx')
    try:w.save(tmp);w.close();os.replace(tmp,p)
    finally:w.close();tmp.unlink(missing_ok=True)
class RelatorioAdaptado:
    def __init__(self,c,atualizar):self.c=c;self.atualizar=atualizar
    def registrar(self,processo,outcome,data=None):
        if digits(processo)!=digits(self.c.registro['values'][1]):raise ValueError('Processo do relatório divergente.')
        status={'nome_divergente':'NOME DIVERGENTE','certidao':'SEM RELACIONAMENTO','confirmacao_enviada':'MINUTADO','falecido':'NÃO MINUTADO — FALECIDO','massa_falida':'NÃO MINUTADO — MASSA FALIDA'}[outcome]
        r=self.c.registro;r.update(resultado=status,data_hora=r.get('data_protocolo') or datetime.now().isoformat(timespec='seconds'))
        if outcome in ('certidao','confirmacao_enviada'):r['pdf']=str(rotinas.destino(r['values'],'Sem relacionamento' if outcome=='certidao' else 'Com relacionamento').resolve())
        self.c.diario.gravar(r,'CONCLUIDO',resultado=status,data_hora=r['data_hora'],pdf=r.get('pdf',''),avisos=r.get('avisos',''),tentativas=r.get('tentativas',0),juiz_sisbajud=r.get('juiz_sisbajud',''),executado_sisbajud=r.get('executado_sisbajud',''))
        self.atualizar(r);return status

def preencher_com_retentativas(page,r,diario,report,senha,log,cancelar):
    from .recuperacao import preparar_lista,recuperar_envio,continuar_existente
    ultimo=None
    for tentativa in range(1,4):
        verificar();motor=None;r['tentativas']=tentativa
        try:
            estado=diario.obter(r).get('estado')
            if estado=='CONCLUIDO':return
            if estado in ('SALVAMENTO_ENVIADO','PROTOCOLO_ENVIADO'):
                if not recuperar_envio(page,r,estado,log):
                    raise ValueError('Pendente de conferência: comando enviado sem confirmação; não repetir automaticamente. Conferir a minuta/ordem existente.')
                estado=diario.obter(r).get('estado')
            if estado in ('MINUTA_SALVA','PROTOCOLO_CONFIRMADO'):
                continuar_existente(page,r,diario,report,senha,log);return
            preparar_lista(page,log,forcar=tentativa>1)
            motor=Preenchimento(page,r['values'],log,cancelar)
            if motor.test_all(True,report,senha):return
            erro=getattr(motor,'erro_sisbajud',None) or getattr(motor,'erro_original',None)
            raise erro if erro is not None else ValueError(motor.status.get() or 'Preenchimento não confirmado.')
        except Interrompido:raise
        except Exception as exc:
            ultimo=exc
            r['etapa']=getattr(motor,'etapa','Recuperação/abertura') if motor is not None else 'Recuperação/abertura'
            r['motivo']=str(exc).replace(senha,'[senha protegida]') if senha else str(exc)
            log(f"Minutar: tentativa {tentativa}/3; etapa {r['etapa']}: {r['motivo']}")
            anterior=diario.obter(r);estado=anterior.get('estado')
            if estado=='CONCLUIDO':return
            if estado in ('SALVAMENTO_ENVIADO','PROTOCOLO_ENVIADO'):
                if recuperar_envio(page,r,estado,log):
                    log('Comando anterior confirmado pela tela; continuar sem repetir o envio.')
                    if tentativa==3:
                        continuar_existente(page,r,diario,report,senha,log);return
                    # A próxima tentativa retoma somente a etapa ainda pendente.
                else:
                    diario.gravar(r,estado,tentativas=tentativa,etapa=r['etapa'],motivo=r['motivo'])
                    raise ValueError(r['motivo']+' | Comando enviado sem confirmação; não repetir automaticamente.') from exc
            else:
                diario.gravar(r,estado or 'PREENCHIMENTO_PENDENTE',tentativas=tentativa,etapa=r['etapa'],motivo=r['motivo'])
            if tentativa<3:log('Repetir o mesmo processo antes de avançar para a próxima linha.')
    raise ValueError('Falha após 3 tentativas: '+str(ultimo))

def _executar_com_pagina(page,registros,pasta,*,processos=None,cancelar=lambda:False,evento=lambda *a:None,senha='',retomar=False):
    dados=copy.deepcopy(registros)
    for r in dados:
        try:r['values'][4]=normalize_document(r['values'][4])
        except ValueError:pass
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
            for campo in ('tentativas','etapa','motivo','juiz_sisbajud','executado_sisbajud','data_hora','data_protocolo'):
                if campo in anterior:r[campo]=anterior[campo]
            if anterior.get('estado')=='CONCLUIDO':
                status=anterior['resultado']
                r['data_hora']=anterior.get('data_hora') or anterior.get('data','')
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
                if not official(page.url):raise ValueError('A aba não está no Sisbajud.')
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
            r.setdefault('etapa','Validação/retomada');r['motivo']=str(exc).replace(senha,'[senha protegida]') if senha else str(exc)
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
