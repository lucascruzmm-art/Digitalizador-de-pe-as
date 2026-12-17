"""Monitor real do integrado em todas as funções; nenhum sistema judicial é acessado."""
import importlib.machinery,importlib.util,tkinter as tk,time,itertools
from pathlib import Path
from unittest.mock import patch
b=Path(__file__).resolve().parents[1]
l=importlib.machinery.SourceFileLoader('pausa_global',str(b/'robosisbajud_integrado_5func_v1.PY'));sp=importlib.util.spec_from_loader(l.name,l);m=importlib.util.module_from_spec(sp);l.exec_module(m)
r=tk.Tk();erros=[];r.report_callback_exception=lambda *e:erros.append(e);a=m.AplicativoVisual(r)
alvos=(('2','1500001-00.2026.8.26.0090'),('3','1500002-00.2026.8.26.0090'),('4','1500003-00.2026.8.26.0090'))
casos=[('saj',(acao,)) for acao in ('transicao','juntada','peticoes','sigilo','liberacao','observacao')]
casos += [('desdobramento',tuple(k for k,v in zip(('resultado','transferencia','desbloqueio'),flags) if v)) for flags in itertools.product((False,True),repeat=3) if any(flags)]
casos += [('relacionamento',()),('minutar',())]
def ate(f):
 fim=time.monotonic()+4
 while not f() and time.monotonic()<fim:r.update();time.sleep(.01)
 assert f(),'Monitor não sinalizou a pausa'
try:
 r.geometry('1366x850');r.update()
 with patch.object(m.controle_execucao,'posicao_mouse',return_value=(300,300)) as posicao:
  for modo,acoes in casos:
   a._min_modo=modo=='minutar';a._rel_modo=modo=='relacionamento';a._des_modo=modo=='desdobramento'
   for k,v in a.acoes_vars.items():v.set(k in acoes if modo=='saj' else False)
   for k,v in a.desdobrar_opcoes_vars.items():v.set(k in acoes)
   a.preparar_controle(alvos);a.definir_executando(True);a.parar.antes_processo(alvos[1][1])
   posicao.return_value=(0,0);ate(a.parar.is_set);posicao.return_value=(300,300)
   assert a.parar.motivo=='PAUSA' and a.parar.estado=='PAUSANDO',(modo,acoes)
   a.definir_executando(False);r.update()
   assert a.parar.estado=='PAUSADO' and a.parar.pendentes()==alvos[1:]
   assert a._controle_texto.get()=='Continuar' and a.btn_lote.instate(['disabled'])
   escolhas=[]
   def iniciar(*args,**kw):escolhas.append((a._controle_pedido,kw));a.executando=True
   with patch.object(a,'iniciar',side_effect=iniciar):a.btn_retomar.invoke()
   assert escolhas[0][0]==alvos[1:] and escolhas[0][1]['retomar'] is True
   assert not a._repetir_explicitos
   a.executando=False;a._controle_pedido=None
 assert not erros,erros
 print('PASSOU: canto do mouse pausa e permite Continuar no processo atual em 6 funções SAJ, 7 combinações do desdobramento e relacionamento/Minutar; nenhum próximo processo iniciado, sem repetição explícita de concluídos.')
finally:
 a._controle_sair.set();a.fechar_aviso_controle()
 for t in r.tk.call('after','info'):r.after_cancel(t)
 r.destroy()
