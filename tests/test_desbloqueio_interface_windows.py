"""Seleção explícita de Desbloqueio e revisão humana da ordem na thread Tk."""
import copy,hashlib,importlib.machinery,importlib.util,json,tempfile,threading,time,tkinter as tk
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from openpyxl import Workbook
b=Path(__file__).resolve().parents[1]
loader=importlib.machinery.SourceFileLoader('desbloqueio_ui140',str(b/'robosisbajud_integrado_5func_v1.PY'))
spec=importlib.util.spec_from_loader(loader.name,loader);m=importlib.util.module_from_spec(spec);loader.exec_module(m)
r=tk.Tk();erros=[];r.report_callback_exception=lambda *e:erros.append(e);a=m.AplicativoVisual(r)
def ate(cond):
 fim=time.monotonic()+6
 while not cond() and time.monotonic()<fim:r.update();time.sleep(.02)
 r.update();assert cond()
try:
 r.geometry('1366x850');r.update();a.caixas_acoes_interface['desdobrar_desbloqueio'].invoke();r.update()
 assert a._des_modo and a.desdobrar_opcoes_vars['desbloqueio'].get() and not a.desdobrar_opcoes_vars['resultado'].get()
 assert 'Desbloqueio' in a.des_titulo.cget('text') and 'disabled' in a.caixas_acoes_interface['desdobrar_transferencia'].state()
 _,planilhas,_=a.des_backend()
 with tempfile.TemporaryDirectory() as tmp:
  a.des_config_dir=Path(tmp)/'prefs';arq=Path(tmp)/'entrada.xlsx';w=Workbook();w.active.append(['Processo']);w.active.append(['15000010020268260090']);w.save(arq);w.close()
  a.planilha.set(str(arq));a.pasta.set(tmp);a.conferir();a.des_data_inicial.set('01/09/2026');a.des_data_final.set('10/12/2026')
  a.des_abas=[dict(id='aba',titulo='Sisbajud',url='https://sisbajud.cnj.jus.br/ordem-judicial')];a.des_combo['values']=['Sisbajud'];a.des_combo.current(0)
  plano=dict(processo='1500001-00.2026.8.26.0090',protocolo='20260080000001',juiz='MARIA HELENA EXEMPLO',bloqueado='1.30',assinatura='assinatura-do-plano-ficticio',contas=[dict(id='b1',executado='EMPRESA EXEMPLO 00.000.000/0001-00',banco='BANCO DE TESTE')])
  escolhas=[];chamadas=[]
  def executar(endpoint,aba,dados,pasta,**kw):
   chamadas.append(kw);assert kw['desbloquear_irrisorios'] and not kw['exportar_resultado']
   resposta=kw['revisar'](copy.deepcopy(plano));escolhas.append(resposta)
   dados[0].update(estado='CONCLUIDO' if resposta==plano['assinatura'] else 'AGUARDANDO',observacao='IRRISÓRIO',resultado='Revisão concluída na fixture')
   kw['evento']('linhas',dados);return dict(motivo='CONCLUIDO')
  with patch.object(a,'des_backend',return_value=(None,planilhas,SimpleNamespace(executar_sessao=executar))):
   for botao,esperado in (('Pular esta ordem','pular'),('Aprovar e protocolar esta ordem',plano['assinatura']),('Parar lote','parar')):
    a.iniciar(True)
    janelas=lambda:[w for w in r.winfo_children() if isinstance(w,tk.Toplevel) and w.title()=='Revisar desbloqueio desta ordem']
    ate(lambda:bool(janelas()));janela=janelas()[0]
    assert a.executando and not escolhas or a.executando
    textos=[str(w.cget('text')) for w in m.visitar_widgets(janela) if isinstance(w,m.principal.ttk.Label)]
    assert any(plano['protocolo'] in t and plano['juiz'] in t and plano['bloqueado'] in t for t in textos)
    arvore=next(w for w in m.visitar_widgets(janela) if isinstance(w,m.principal.ttk.Treeview));assert arvore.item(arvore.get_children()[0],'values')[1]=='BANCO DE TESTE'
    next(w for w in m.visitar_widgets(janela) if isinstance(w,m.principal.ttk.Button) and w.cget('text')==botao).invoke()
    ate(lambda:not a.executando);assert escolhas[-1]==esperado
 assert not erros,erros
 print('PASSOU: Desbloqueio explícito sem PDF de resultado, revisão por ordem exibida, pular/aprovar/parar sem aprovação global e Transferência bloqueada.')
finally:
 for tarefa in r.tk.call('after','info'):r.after_cancel(tarefa)
 r.destroy()
