"""Reprodução do log: autos não reconhecidos não impedem constatar ausência."""
import sys
from pathlib import Path
from unittest.mock import Mock,patch
from types import SimpleNamespace as NS
sys.path.insert(0,str(Path(__file__).resolve().parent))
import test_transicao_isolada as a
m=a.m
for modo in ('ausente','outro_programa','bloqueado','modal','tardia','combinado','autos_workspace'):
 x=object.__new__(m.MotorIntegrado);x.acoes_integradas=('transicao',) if modo!='combinado' else ('transicao','liberacao');x.concluidas=[];x.pendencias_vistas=0
 x.observador=NS(pid_saj=42,janela_consulta=NS(handle=10),consultar_processo=Mock(),verificar_foco_consulta=Mock(),selecionar_processo=Mock())
 j=m.continuidade.Janela(20,42,'Erro') if modo=='modal' else m.continuidade.Janela(20,42,'Visualização de Autos') if modo=='autos_workspace' else None
 x.supervisor=NS(leitor=NS(ler=Mock(return_value=j)))
 x.localizar_janela_autos=Mock(side_effect=AssertionError('Não exigir autos para ausência'))
 x.localizar_rotulo_processo=Mock(side_effect=AssertionError('Não exigir campo Processo para ausência'))
 def tardia(**kw):
  if modo=='tardia':x.concluidas.append('transicao');x.pendencias_vistas=1
 x.conferir_pendencia=tardia;x.log=Mock()
 def concluir(r,acoes,acao,func):
  assert func()=='sem pendência de transição de fila';x.concluidas.append(acao)
 x.executar_acao=Mock(side_effect=concluir)
 w=NS(GetForegroundWindow=lambda:10,IsWindow=lambda h:True,IsWindowVisible=lambda h:True,IsWindowEnabled=lambda h:modo!='bloqueado',GetAncestor=lambda h,n:10)
 p=NS(GetWindowThreadProcessId=lambda h:(1,99 if modo=='outro_programa' else 42))
 with patch.dict(sys.modules,win32gui=w,win32process=p):ok=x.confirmar_ausencia_transicao_isolada({'processo':'1500001-00.2026.8.26.0090'})
 assert ok==(modo in ('ausente','tardia','autos_workspace')),modo
 assert x.executar_acao.call_count==int(modo in ('ausente','autos_workspace')),modo
 if modo=='ausente':
  assert x.transicao_isolada_concluida();ausente=x;modulos=dict(win32gui=w,win32process=p)
x=ausente;x.concluidas=[];x._ausencia_transicao_confirmada=False
x.garantir_fluxo=Mock();x.etapa=Mock();x.verificar=Mock();x.tecla=Mock();x.aguardar=Mock()
x.reconhecer_autos_pelo_cabecalho=Mock(side_effect=AssertionError('Não insistir no CNJ dos autos'))
with patch.dict(sys.modules,modulos),patch.object(m.time,'monotonic',side_effect=range(100)):
 x.consultar_fluxo_e_abrir_autos({'processo':'1500001-00.2026.8.26.0090'})
assert x.transicao_isolada_concluida();x.reconhecer_autos_pelo_cabecalho.assert_not_called()
print('PASSOU: caminho real após F12 constata ausência sem janela/campo/número dos autos; outro programa, bloqueio e modal não viram ausência; pendência tardia e ações combinadas preservadas.')
