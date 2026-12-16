"""Interface real: proporção, pausa imediata e retomada pelo serviço simulado."""
import sys,importlib.machinery,importlib.util,tempfile,time,threading,tkinter as tk
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch,Mock
from openpyxl import Workbook
b=Path(__file__).resolve().parents[1]
loader=importlib.machinery.SourceFileLoader('rel1399_ui',str(b/'robosisbajud_integrado_5func_v1.PY'));spec=importlib.util.spec_from_loader(loader.name,loader);m=importlib.util.module_from_spec(spec);loader.exec_module(m)
sys.path.insert(0,str(b/'relacionamento_bancario/tests'))
from test_persistencia import executar
root=tk.Tk();erros=[];root.report_callback_exception=lambda *e:erros.append(e);a=m.AplicativoVisual(root)
def ate(predicado,tempo=6):
 fim=time.monotonic()+tempo
 while not predicado() and time.monotonic()<fim:root.update();time.sleep(.01)
 assert predicado(),'Prazo da interface'
try:
 root.geometry('1366x850');root.update();a.sisbajud_vars['relacionamento'].set(True);a.atualizar_opcoes();root.update()
 _,plan,svc=a.rel_backend()
 with tempfile.TemporaryDirectory() as tmp:
  a.rel_config_dir=Path(tmp)/'cfg';p=Path(tmp)/'entrada.xlsx';wb=Workbook();ws=wb.active;ws.append(['Processo','Documento'])
  for i in range(4):ws.append([f'{1500001+i}-00.2026.8.26.0090','01234567890'])
  wb.save(p);wb.close();a.planilha.set(str(p));a.pasta.set(tmp);a.conferir();root.update()
  assert len(a.rel_cards)==4
  assert a.rel_proporcao.cget('text')=='Proporção: 0,00%'
  a.rel_dados[0].update(resultado='SEM RELACIONAMENTO');a.rel_renderizar();root.update()
  assert a.rel_proporcao.cget('text')=='Proporção: 25,00%'
  a.rel_dados[3]['apto_consulta']=False;a.rel_renderizar()
  assert a.rel_proporcao.cget('text')=='Proporção: 25,00%'
  a.rel_dados[3]['apto_consulta']=True
  a.rel_dados[0].update(resultado='PENDENTE');a.rel_renderizar()
  a.rel_abas=[dict(id='fake',titulo='Sisbajud',url='https://sisbajud.cnj.jus.br/minuta')];a.rel_combo['values']=['Teste'];a.rel_combo.current(0)
  iniciou=threading.Event();rodadas=[];chamadas=[]
  def sessao(endpoint,aba,dados,pasta,**kw):
   numero=len(rodadas);rodadas.append(kw.get('retomar_pasta'))
   def consulta(*args):
    chamadas.append(1)
    if numero in (0,2):
     iniciou.set()
     while not kw['cancelar']():time.sleep(.01)
    return 3,Mock()
   return executar(dados,pasta,consultar=consulta,**kw)
  with patch.object(a,'rel_backend',return_value=(None,plan,NS(executar_sessao=sessao))):
   a.iniciar(True);ate(iniciou.is_set);assert a.parar.pausa_imediata
   a.btn_retomar.invoke();ate(lambda:not a.executando);root.update()
   assert a.parar.estado=='PAUSADO' and a.rel_dados[0]['resultado']=='PAUSADO'
   assert a._controle_texto.get()=='Continuar';assert str(a.btn_lote.cget('state'))=='disabled'
   pasta=a.rel_pasta_atual
   a.btn_retomar.invoke();ate(lambda:not a.executando);root.update()
   assert rodadas==[None,pasta],rodadas
   assert all(r['resultado']=='COM RELACIONAMENTO' for r in a.rel_dados)
   assert len(chamadas)==5 and len(list(Path(tmp).glob('Execucao_*')))==1
   a.fechar_aviso_controle()
   # O monitor do mouse usa a mesma pausa imediata no relacionamento.
   iniciou.clear()
   with patch.object(m.controle_execucao,'posicao_mouse',return_value=(0,0)):
    a.iniciar(True);ate(lambda:not a.executando);root.update()
   assert a.parar.estado=='PAUSADO' and a.parar.motivo=='PAUSA'
   assert len(list(Path(tmp).glob('Execucao_*')))==2
   a.btn_parar.invoke();root.update()
   assert a.parar.estado=='INTERROMPIDO'
   a.iniciar(True);ate(lambda:not a.executando);root.update()
   assert len(list(Path(tmp).glob('Execucao_*')))==3
   a.fechar_aviso_controle()
  a.rel_dados[0].update(resultado='SEM RELACIONAMENTO');a.rel_renderizar();root.update()
  root.geometry('1100x720');root.update()
  for card in a.rel_cards:assert card.winfo_ismapped()
  root.update();root.after(1,lambda:None)
  from PIL import ImageGrab
  ImageGrab.grab().save('/workspace/output/relacionamento_1_3_99_interface.png')
  a.rel_tabela.selection_set(str(a.rel_dados[-1]['linha']));a.excluir_selecionados();root.update()
  assert a.rel_proporcao.cget('text')=='Proporção: 33,33%'
  a.rel_tabela.selection_set(a.rel_tabela.get_children());a.excluir_selecionados();root.update()
  assert a.rel_proporcao.cget('text')=='Proporção: 0,00%'
 assert not erros,erros
 print('PASSOU UI: quatro indicadores e proporção 0/25%; botão pausa consulta atual, Continuar retoma na mesma pasta, não repete concluídos e indicadores e proporção visíveis em 1100x720.')
finally:
 a._controle_sair.set();a.fechar_aviso_controle()
 for t in root.tk.call('after','info'):root.after_cancel(t)
 root.destroy()
