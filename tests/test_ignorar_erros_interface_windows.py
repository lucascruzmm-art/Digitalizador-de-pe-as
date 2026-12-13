"""UI real: opção capturada, Retomar erros filtra falhas, tempo e controles."""
import importlib.machinery,importlib.util,tkinter as tk
from pathlib import Path
from unittest.mock import Mock,patch
b=Path(__file__).resolve().parents[1]
loader=importlib.machinery.SourceFileLoader('ignorar_ui',str(b/'robosisbajud_integrado_5func_v1.PY'))
spec=importlib.util.spec_from_loader(loader.name,loader);m=importlib.util.module_from_spec(spec);loader.exec_module(m)
r=tk.Tk();a=m.AplicativoVersao11(r);clock=[100.];chamadas=[]
try:
 r.state('normal');r.geometry('1366x768+0+0');r.update()
 assert a.ignorar_erros_var.get()
 assert a.caixa_ignorar_erros.cget('text')=='Ocorrências: anotar e continuar'
 assert str(a.btn_retomar_erros.cget('state'))=='disabled'
 for v in a.acoes_vars.values():v.set(False)
 a.subopcoes_vars['sigilo']['decisao'].set(False);a.subopcoes_vars['transicao']['transicao_fila'].set(False);a.acoes_vars['liberacao'].set(True)
 a.conferencia=('sessao',);a.assinatura_conferencia=Mock(return_value=('sessao',))
 for n in range(1,5):
  iid=str(n);reg=dict(linha=n+1,processo=f'150000{n}-00.2026.8.26.0090',status='',codigo='',pdf='',erro='',resultado='')
  a.registros[iid]=reg;a.tabela.insert('','end',iid=iid,values=(reg['processo'],'','','Pronto'))
 assert a.ignorar_erros_var.get()
 class ThreadImediata:
  def __init__(self,target,daemon):self.target=target
  def start(self):self.target()
 class MotorTeste:
  def __init__(self,parar,evento):self.evento=evento
  def executar(self,tarefas,acoes,inicio):
   assert self.ignorar_erros is True
   assert 'disabled' in a.caixa_ignorar_erros.state()
   assert str(a.btn_retomar_erros.cget('state'))=='disabled'
   chamadas.append(tarefas)
   for n,(iid,reg) in enumerate(tarefas,1):
    if len(chamadas)==1 and iid=='4':return # Não executado, não pertence à fila de erros.
    self.evento('linha',(iid,'Em execução'));clock[0]+=10
    if len(chamadas)==1 and iid=='2':
     self.evento('checkpoint_acao',(iid,'liberacao',True));self.evento('linha',(iid,'Erro ao limpar depois de liberar'))
    else:self.evento('linha',(iid,'Concluído: OK'))
 with patch.object(m,'MotorIntegrado',MotorTeste),patch.object(m.threading,'Thread',ThreadImediata),patch.object(m.principal,'validar_referencias',return_value=[]),patch.object(m.time,'monotonic',side_effect=lambda:clock[0]):
  a.iniciar(True);a.poll()
  assert a.metricas.valores(999)==(30,2,1,15)
  assert str(a.btn_retomar_erros.cget('state'))=='normal'
  assert a.lote_retomavel.somente_erros(a.registros)==['2']
  a.tabela.set('3','resultado','Erro manual: não é erro de execução')
  clock[0]=300;a.retomar_erros();a.poll()
  assert [iid for iid,_ in chamadas[1]]==['2']
  assert chamadas[1][0][1]['_retomada_concluidas']==('liberacao',)
  assert a.metricas.valores(999)==(40,3,0,40/3)
  assert str(a.btn_retomar_erros.cget('state'))=='disabled'
  assert str(a.btn_retomar.cget('state'))=='normal' # Ainda há o processo 4 não executado.
  assert a.lote_retomavel.pendentes(a.registros)==['4']
 r.deiconify()
 for largura in (1366,1024,850):
  r.geometry(f'{largura}x768+0+0');r.update()
  assert a.btn_retomar.winfo_rootx()+a.btn_retomar.winfo_width()<=a.btn_retomar_erros.winfo_rootx()
  assert a.btn_retomar_erros.winfo_rootx()+a.btn_retomar_erros.winfo_width()<=a.btn_parar.winfo_rootx()
  assert a.btn_parar.winfo_rootx()+a.btn_parar.winfo_width()<=a.btn_exportar.winfo_rootx()
 r.geometry('1366x768+0+0');r.update()
 from PIL import ImageGrab
 ImageGrab.grab().save(str(b.parent/'interface_1_3_25.png'))
 print('PASSOU: Continuidade automática ativa, controles bloqueados durante execução; Retomar erros apenas da linha falha, sem sucessos/anotações/não iniciados; checkpoints, relógio e layout 1366/1024/850.',flush=True)
finally:
 for task in r.tk.call('after','info'):r.after_cancel(task)
 r.destroy()
