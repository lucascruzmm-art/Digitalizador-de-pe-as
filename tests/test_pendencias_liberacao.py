"""Pendências tardias também são dispensadas na liberação, antes de bloquear Limpar."""
import importlib.util,sys,tempfile
from pathlib import Path
from unittest.mock import Mock,patch
from types import SimpleNamespace as NS
p=Path(__file__).with_name('test_pendencias_tardias_juntada.py');s=importlib.util.spec_from_file_location('pend_tardia',p);a=importlib.util.module_from_spec(s);s.loader.exec_module(a);m=a.m
for acoes in [('liberacao',),('sigilo',),('juntada',),('liberacao','transicao')]:
 x,mods=a.caso();x.resumos_acoes={}
 def rotina(r,acoes):
  assert x._dispensar_pendencias==('transicao' not in acoes)
  x.verificar()
 x.processo_integrado=rotina
 with patch.dict(sys.modules,mods):x.processo({'processo':'1500001-00.2026.8.26.0090'},acoes)
 if 'transicao' in acoes:x.pg.press.assert_not_called()
 else:x.pg.press.assert_called_once_with('enter')
 assert not x._dispensar_pendencias
# O título completo agora permanece esperado durante a recuperação.
c=m.continuidade
for titulo in ('Pendências e Prazos','Pendências e Prazos do Processo'):
 motor=NS(fase='limpar para o próximo processo',log=Mock());leitor=NS(ler=Mock(return_value=c.Janela(20,42,titulo)),dispensar=Mock())
 with tempfile.TemporaryDirectory() as d:
  monitor=c.Supervisor(motor,d,leitor);monitor.recuperando=True;monitor.verificar()
 leitor.dispensar.assert_not_called()
# O dispensador é acionado antes de tocar a página bloqueada, também fora do processo.
x=object.__new__(m.MotorIntegrado);ordem=[];x._dispensar_pendencias=False
x.fechar_dialogo_pendencias_sem_encerrar=lambda:ordem.append(('pendencias',x._dispensar_pendencias))
x.fechar_liberacao_apos_erro=lambda:ordem.append(('liberacao',x._dispensar_pendencias))
x.observador=NS(fechar_editor_apos_erro=Mock(),recuperar=Mock())
x.descartar_autos_fechados=Mock();x.tela_atual='fluxo';x.autos_hwnd=None;x.garantir_fluxo=Mock();x.log=Mock()
with tempfile.TemporaryDirectory() as d:
 x.supervisor=c.Supervisor(x,d,NS(ler=Mock(return_value=None)));x.preparar_proximo_apos_erro()
assert ordem==[('pendencias',True),('liberacao',False)],ordem
assert not x._dispensar_pendencias
print('PASSOU: dispensa em liberação/sigilo/juntada; transição preservada; recuperação aceita título completo e fecha pendências antes de tocar nos autos; estado restaurado.')
