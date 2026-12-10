"""Interface informa a espera sem marcar resultado e o botão Parar encerra o serviço."""
import copy,importlib.machinery,importlib.util,tempfile,time,tkinter as tk
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from openpyxl import Workbook
b=Path(__file__).resolve().parents[1]
loader=importlib.machinery.SourceFileLoader('rel_espera_test',str(b/'robosisbajud_integrado_5func_v1.PY'))
spec=importlib.util.spec_from_loader(loader.name,loader);m=importlib.util.module_from_spec(spec);loader.exec_module(m)
r=tk.Tk();erros=[];r.report_callback_exception=lambda *e:erros.append(e);a=m.AplicativoVisual(r)
try:
 r.geometry('1366x850');r.update();a.sisbajud_vars['relacionamento'].set(True);a.atualizar_opcoes();r.update()
 _,planilhas,_=a.rel_backend()
 with tempfile.TemporaryDirectory() as tmp:
  a.rel_config_dir=Path(tmp)/'config';entrada=Path(tmp)/'entrada.xlsx';w=Workbook();w.active.append(['Processo','Documento']);w.active.append(['15000010020268260090','12345678901']);w.save(entrada);w.close()
  a.planilha.set(str(entrada));a.pasta.set(tmp);a.conferir();a.rel_abas=[dict(id='teste',titulo='Sisbajud',url='https://sisbajud.cnj.jus.br/minuta')];a.rel_combo['values']=['Teste'];a.rel_combo.current(0)
  mensagem='1500001-00.2026.8.26.0090 | Aguardando 30 segundos antes de repetir o mesmo processo.'
  def executar(endpoint,aba,dados,pasta,**kw):
   kw['evento']('fase',mensagem);kw['evento']('log',mensagem)
   while not kw['cancelar']():time.sleep(.01)
   dados[0].update(resultado='INTERROMPIDO',detalhe='Operador solicitou parada');kw['evento']('linhas',copy.deepcopy(dados));return dict(motivo='INTERROMPIDO')
  with patch.object(a,'rel_backend',return_value=(None,planilhas,SimpleNamespace(executar_sessao=executar))):
   a.iniciar(True);fim=time.monotonic()+5
   while a.estado.get()!=mensagem and time.monotonic()<fim:r.update();time.sleep(.02)
   assert a.estado.get()==mensagem and a.rel_dados[0]['resultado']=='PENDENTE'
   assert str(a.btn_parar.cget('state'))=='normal'
   assert a.metricas.valores(time.monotonic())[1:3]==(0,0)
   a.btn_parar.invoke();fim=time.monotonic()+5
   while a.executando and time.monotonic()<fim:r.update();time.sleep(.02)
   assert not a.executando and a.rel_dados[0]['resultado']=='INTERROMPIDO'
   assert str(a.btn_retomar.cget('state'))=='normal'
 assert not erros,erros
 print('PASSOU: espera no rodapé, processo pendente sem falso negativo, botão Parar disponível e retomada habilitada.')
finally:
 for tarefa in r.tk.call('after','info'):r.after_cancel(tarefa)
 r.destroy()
