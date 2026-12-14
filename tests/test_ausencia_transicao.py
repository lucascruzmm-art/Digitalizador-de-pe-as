import sys
from pathlib import Path
from unittest.mock import Mock,patch
from types import SimpleNamespace as NS
sys.path.insert(0,str(Path(__file__).resolve().parent))
import test_transicao_isolada as a
m=a.m
for modo in ('ausente','pagina_indisponivel','campo_ausente','encoberto','tardia','combinado'):
 x=object.__new__(m.MotorIntegrado);x.acoes_integradas=('transicao',) if modo!='combinado' else ('transicao','liberacao');x.concluidas=[];x.pendencias_vistas=0
 x.localizar_janela_autos=Mock(return_value=None if modo=='pagina_indisponivel' else 10)
 x.localizar_rotulo_processo=Mock(return_value=None if modo=='campo_ausente' else NS(left=20,top=30,width=100,height=20));x.saj_disponivel=Mock(return_value=True)
 def tardia(**kw):
  if modo=='tardia':x.concluidas.append('transicao');x.pendencias_vistas=1
 x.conferir_pendencia=tardia;x.log=Mock()
 def concluir(r,acoes,acao,func):
  assert func()=='sem pendência de transição de fila';x.concluidas.append(acao)
 x.executar_acao=Mock(side_effect=concluir)
 w=NS(WindowFromPoint=lambda p:99 if modo=='encoberto' else 10,IsChild=lambda a,b:False)
 with patch.dict(sys.modules,win32gui=w):ok=x.confirmar_ausencia_transicao_isolada({'processo':'1500001-00.2026.8.26.0090'})
 assert ok==(modo in ('ausente','tardia')),modo
 assert x.executar_acao.call_count==int(modo=='ausente'),modo
 if modo=='ausente':
  assert x.transicao_isolada_concluida();ausente=x
assert m.texto_resumo_acao('transicao',{'quantidade':0})=='Não havia pendência de transição de fila'
print('PASSOU: ausência normal em página acessível, página/campo indisponíveis e obstrução não viram ausência; pendência tardia tratada; modo combinado preservado; texto correto.')

x=ausente;x.concluidas=[];x._ausencia_transicao_confirmada=False
x.garantir_fluxo=Mock();x.etapa=Mock();x.verificar=Mock();x.tecla=Mock();x.aguardar=Mock();x.observador=NS(consultar_processo=Mock(),verificar_foco_consulta=Mock())
x.reconhecer_autos_pelo_cabecalho=Mock(side_effect=AssertionError('Não deve insistir na leitura do número dos autos'))
with patch.dict(sys.modules,win32gui=NS(WindowFromPoint=lambda p:10,IsChild=lambda a,b:False)),patch.object(m.time,'monotonic',side_effect=range(100)):
 x.consultar_fluxo_e_abrir_autos({'processo':'1500001-00.2026.8.26.0090'})
assert x.transicao_isolada_concluida();x.reconhecer_autos_pelo_cabecalho.assert_not_called()
print('PASSOU: caminho real de F12 sai pela constatação de ausência, sem timeout de 20 segundos nem validação desnecessária do CNJ.')
