"""Edição em interface Windows, sem consultas judiciais reais."""

def main():
 import os,sys,time,tempfile,importlib.machinery,importlib.util
 from pathlib import Path
 from types import SimpleNamespace
 from unittest.mock import patch
 runtime=Path(os.environ['ROBO_TEST_RUNTIME']);sys.path.insert(0,str(runtime))
 from iniciar_portatil import configurar_runtime
 configurar_runtime()
 b=Path(__file__).resolve().parents[1];sys.path.insert(0,str(b))
 if os.environ.get('ROBO_TEST_DEPS'):sys.path.insert(0,os.environ['ROBO_TEST_DEPS'])
 import tkinter as tk
 from openpyxl import Workbook
 loader=importlib.machinery.SourceFileLoader('ui1361',str(b/'robosisbajud_integrado_5func_v1.PY'));spec=importlib.util.spec_from_loader(loader.name,loader);m=importlib.util.module_from_spec(spec);loader.exec_module(m)
 with tempfile.TemporaryDirectory() as tmp:
  os.environ['LOCALAPPDATA']=tmp;r=tk.Tk();erros=[];r.report_callback_exception=lambda *e:erros.append(e);a=m.AplicativoVisual(r)
  def pump():
   for _ in range(10):r.update();time.sleep(.03)
  try:
   a.sisbajud_vars['relacionamento'].set(True);a.atualizar_opcoes();r.geometry('1360x850');pump()
   arq=Path(tmp)/'entrada.xlsx';w=Workbook();w.active.append(['Processo','Documento']);w.active.append(['1500001-00.2026.8.26.0090','123']);w.active.append(['1500002-00.2026.8.26.0090','01234567890']);w.save(arq);w.close();original=arq.read_bytes()
   a.planilha.set(str(arq));a.pasta.set(tmp);a.conferir();pump();assert len(a.rel_dados)==2 and a.rel_dados[0]['resultado']=='NÃO APTO'
   tree=a.rel_tabela
   def editar(linha,coluna,valor,salvar=True):
    tree.see(str(linha));pump();x,y,w,h=tree.bbox(str(linha),coluna);a.rel_editor.abrir(SimpleNamespace(x=x+w//2,y=y+h//2,keysym=''))
    assert a.rel_editor.entrada is not None
    a.rel_editor.entrada.delete(0,'end');a.rel_editor.entrada.insert(0,valor)
    (a.rel_editor.salvar if salvar else a.rel_editor.cancelar)();pump()
   editar(2,'#2','012.345.678-90');assert a.rel_dados[0]['apto_consulta'] and a.rel_dados[0]['documento']=='01234567890'
   editar(2,'#1','errado');assert not a.rel_dados[0]['apto_consulta']
   tree.focus('2');a.rel_editor.abrir(SimpleNamespace(keysym='F2'));assert a.rel_editor.entrada is not None;a.rel_editor.entrada.delete(0,'end');a.rel_editor.entrada.insert(0,'1500001-00.2026.8.26.0090');a.rel_editor.salvar();pump();assert a.rel_dados[0]['apto_consulta']
   editar(2,'#2','999',False);assert a.rel_dados[0]['documento']=='01234567890'
   a.rel_historicos=['historico_antigo.csv'];a.rel_plano=[a.rel_dados[0]['processo']];editar(2,'#2','456');assert not a.rel_historicos and not a.rel_plano and a.rel_dados[0]['resultado']=='NÃO APTO'
   a.definir_executando(True);a.rel_editor.abrir(SimpleNamespace(keysym='F2'));assert a.rel_editor.entrada is None;a.definir_executando(False)
   assert original==arq.read_bytes();assert not erros,erros
   print('PASSOU: planilha mista, edicao Processo/Documento, F2, Esc, reavaliacao, historico invalidado e bloqueio durante execucao; Excel preservado.',flush=True)
  finally:
   for task in r.tk.call('after','info'):r.after_cancel(task)
   r.destroy()
 # Avulso usa o mesmo editor e a mesma validação.
 sys.path.insert(0,str(b/'relacionamento_bancario'))
 import robo_relacionamento as av
 with tempfile.TemporaryDirectory() as tmp:
  av.DIR_CONFIG=Path(tmp);r=av.Aplicativo()
  try:
   from planilhas import preparar_registro
   r.registros=[preparar_registro('1500001-00.2026.8.26.0090','123',2)];r.atualizar_tabela();r.update();r.tabela.focus('2');r.editor.abrir(SimpleNamespace(keysym='F2'));assert r.editor.entrada is not None;r.editor.cancelar()
   r.salvar_edicao('2','documento','01234567890');assert r.registros[0]['apto_consulta'];r.ocupado=True;r.editor.abrir(SimpleNamespace(keysym='F2'));assert r.editor.entrada is None
   print('PASSOU: avulso compartilha editor, validacao e bloqueio durante operacao.',flush=True)
  finally:
   for task in r.tk.call('after','info'):r.after_cancel(task)
   r.destroy()

if __name__=='__main__':main()
