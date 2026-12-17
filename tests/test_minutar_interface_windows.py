"""Interface integrada real e serviço em thread: troca de modo, pausa e retomada."""
import tkinter as tk,importlib.machinery,importlib.util,tempfile,time,threading,copy,sys
from pathlib import Path
from unittest.mock import patch,Mock
from types import SimpleNamespace as NS
from openpyxl import Workbook
b=Path(__file__).resolve().parents[1];sys.path.insert(0,str(b/'tests'))
from test_minutar_lote import row,V
from minutar_sisbajud import servico
l=importlib.machinery.SourceFileLoader('minutar_ui_test',str(b/'robosisbajud_integrado_5func_v1.PY'));sp=importlib.util.spec_from_loader(l.name,l);m=importlib.util.module_from_spec(sp);l.exec_module(m)
r=tk.Tk();erros=[];r.report_callback_exception=lambda *e:erros.append(e);a=m.AplicativoVisual(r)
def falha(*args,**kw):raise AssertionError(str(args))
m.principal.messagebox.showerror=falha
def ate(f):
 fim=time.monotonic()+6
 while not f() and time.monotonic()<fim:r.update();time.sleep(.01)
 assert f(),'Prazo da interface'
try:
 r.geometry('1366x850');r.update();dados_saj=a.registros
 a.sisbajud_vars['minutar'].set(True);a.atualizar_opcoes();r.update();assert a.modo_execucao()=='minutar' and a.min_tabela.winfo_ismapped()
 with tempfile.TemporaryDirectory() as tmp:
  p=Path(tmp)/'entrada.xlsx';w=Workbook();w.active.append(servico.HEADERS);w.active.append(row()['values']);w.active.append(row(1)['values']);w.save(p);w.close()
  a.min_config_dir=Path(tmp)/'cfg';a.planilha.set(str(p));a.pasta.set(tmp);a.conferir();r.update();assert len(a.min_dados)==2
  a.min_abas=[dict(id='fake',titulo='Sisbajud',url='https://sisbajud.cnj.jus.br/minuta')];a.min_combo['values']=['Teste'];a.min_combo.current(0)
  a.min_senha.set('credencial-ficticia');start=threading.Event();rounds=[];consultas=[]
  def sessao(endpoint,aba,dados,pasta,**kw):
   n=len(rounds);rounds.append(n)
   class Motor:
    def __init__(self,page,values,log,cancelar):self.v=values;self.cancelar=cancelar;self.status=NS(get=lambda:'Falha')
    def test_all(self,finalize,report,password):
     consultas.append(self.v[1]);start.set()
     if n==0:
      while not self.cancelar():time.sleep(.01)
      raise servico.Interrompido()
     report.registrar(self.v[1],'nome_divergente');return True
   with patch.object(servico,'Preenchimento',Motor),patch('minutar_sisbajud.recuperacao.preparar_lista'):return servico.executar_com_pagina(NS(url='https://sisbajud.cnj.jus.br/minuta'),dados,pasta,**kw)
  backend=NS(ler_planilha=servico.ler_planilha,exportar=servico.exportar,executar_sessao=sessao)
  with patch.object(a,'min_backend',return_value=backend):
   a.iniciar(True);ate(start.is_set);a.btn_retomar.invoke();ate(lambda:not a.executando);r.update()
   assert a.parar.estado=='PAUSADO' and a.min_dados[0]['resultado']=='PAUSADO'
   assert a.min_senha.get()=='credencial-ficticia';assert a.btn_lote.instate(['disabled'])
   a.btn_retomar.invoke();ate(lambda:not a.executando);r.update();assert all(x['resultado']=='NOME DIVERGENTE' for x in a.min_dados)
   assert len(consultas)==3 and not a.min_senha.get();a.fechar_aviso_controle()
  for dim in ('1366x850','1100x720','1000x680'):
   r.geometry(dim);r.update();a._exibicao.aplicar();r.update();assert a.min_tabela.winfo_ismapped() and a.min_tabela.winfo_height()>60
  assert 'credencial-ficticia' not in '\n'.join(x.read_text(errors='ignore') for x in Path(tmp).rglob('*.json'))
 a.sisbajud_vars['minutar'].set(False);a.atualizar_opcoes();r.update();assert a.registros is dados_saj and a.modo_execucao()=='saj'
 a.sisbajud_vars['relacionamento'].set(True);a.atualizar_opcoes();r.update();assert a.modo_execucao()=='relacionamento'
 a.sisbajud_vars['minutar'].set(True);a.atualizar_opcoes();r.update();assert a.modo_execucao()=='minutar'
 a.sisbajud_vars['desdobrar'].set(True);a.atualizar_opcoes();r.update();assert a.modo_execucao()=='desdobramento'
 assert not erros,erros
 print('PASSOU: Minutar na interface, seis colunas, worker separado, pausa/continuação no processo atual, senha em memória, três tamanhos e alternância com SAJ/relacionamento/desdobramento.')
finally:
 a._controle_sair.set();a.fechar_aviso_controle()
 for t in r.tk.call('after','info'):r.after_cancel(t)
 r.destroy()
