"""Transição encerrada não aguarda confirmação de autos quando é a única ação."""
import sys
from pathlib import Path
from unittest.mock import Mock,patch
from types import SimpleNamespace as NS
sys.path.insert(0,str(Path(__file__).resolve().parent))
import test_saj_continuidade as a
m=a.m
x=object.__new__(m.MotorIntegrado);x.acoes_integradas=('transicao',);x.concluidas=['transicao'];x.pendencias_vistas=1
assert x.transicao_isolada_concluida()
for acoes,concluidas,vistas in [(('transicao','liberacao'),['transicao'],1),(('transicao',),[],0),(('transicao',),['transicao'],0)]:
 x.acoes_integradas=acoes;x.concluidas=concluidas;x.pendencias_vistas=vistas;assert not x.transicao_isolada_concluida()
# Executa o caminho real de F12, encerramento detectado já na primeira verificação.
x.acoes_integradas=('transicao',);x.concluidas=[];x.pendencias_vistas=0
x.garantir_fluxo=Mock();x.etapa=Mock();x.tecla=Mock();x.log=Mock();x.aguardar=Mock()
x.observador=NS(consultar_processo=Mock(),verificar_foco_consulta=Mock(),selecionar_processo=Mock())
x.reconhecer_autos_pelo_cabecalho=Mock(side_effect=AssertionError('Não deve exigir autos após conclusão isolada'))
def verificar():x.concluidas=['transicao'];x.pendencias_vistas=1
x.verificar=verificar;x.consultar_fluxo_e_abrir_autos({'processo':'1500001-00.2026.8.26.0090'})
x.tecla.assert_called_once_with('f12',pausa=0);x.aguardar.assert_not_called();x.reconhecer_autos_pelo_cabecalho.assert_not_called()
# Pipeline integrado: preserva a ação confirmada e prepara Nova pesquisa, sem Limpar.
t=a.Acoes();t.setUp()
try:
 x=t.preparar_pipeline();x.acoes_integradas=('transicao',);x.pendencias_vistas=0
 x.garantir_fluxo=Mock();x.observador=NS(nova_pesquisa=Mock())
 r={'processo':'1500001-00.2026.8.26.0090','erro':''}
 def preparar(registro):
  x.executar_acao(registro,('transicao',),'transicao',lambda:'Transição de fila de trabalho encerrada — 1 pendência(s)');x.pendencias_vistas=1
 x.preparar_autos_do_processo=preparar
 with patch.object(m.principal,'gravar_historico'):x.processo_integrado(r,('transicao',))
 assert not x.falhas_acoes
 x.garantir_fluxo.assert_called_once();x.observador.nova_pesquisa.assert_called_once();x.limpar_para_proximo.assert_not_called()
 assert not x.autos_iniciados
finally:t.doCleanups()
print('PASSOU: conclusão isolada após F12 dispensa espera/validação de autos; pipeline confirma transição e prepara Nova pesquisa sem Limpar; funções combinadas e ausência de confirmação não recebem atalho.')
# Moldura principal conhecida não é modal; um diálogo próprio permanece monitorado.
c=m.continuidade;estado={'ativo':10}
w=NS(GetForegroundWindow=lambda:estado['ativo'],IsWindowVisible=lambda h:True,IsWindow=lambda h:True,GetAncestor=lambda h,n:10,
 GetWindow=lambda h,n:10 if h==30 else 0,GetClassName=lambda h:'#32770',IsWindowEnabled=lambda h:h!=10,
 GetWindowText=lambda h:'Erro de teste' if h==30 else 'Sistema de Automação da Justiça - Primeiro Grau',EnumChildWindows=lambda h,f,e:None,GetWindowRect=lambda h:(0,0,400,200))
motor=NS(observador=NS(pid_saj=42,janela_consulta=NS(handle=20)),autos_hwnd=None)
with patch.object(c.os,'name','nt'),patch.dict(sys.modules,win32gui=w,win32process=NS(GetWindowThreadProcessId=lambda h:(1,42))):
 leitor=c.LeitorWindows(motor);assert leitor.ler() is None
 estado['ativo']=30;assert leitor.ler().hwnd==30
print('PASSOU: moldura principal não confundida com diálogo; janela própria de erro continua monitorada.')
