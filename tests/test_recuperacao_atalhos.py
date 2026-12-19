"""Atalhos não atravessam modais; retentativas preservam ações confirmadas."""
import sys
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock,patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import test_saj_continuidade as a
import test_ausencias_autos_e_salvar_peticao as f
m=a.m;n=m.navegacao
# Alt+L só nos autos conhecidos, jamais dentro do formulário Liberar.
for modo,ok in [('autos',True),('liberacao',False),('outro_programa',False),('digitalizacao',False),('nao_confirmados',False)]:
 w=f.Windows();x=object.__new__(m.MotorIntegrado);x.autos_hwnd=2;x.autos_iniciados=modo!='nao_confirmados';x.tela_atual='digitalizacao' if modo=='digitalizacao' else 'autos'
 x.supervisor=NS(leitor=NS(ler=Mock(return_value=a.c.Janela(20,42,'Liberar os Documentos nos Autos Digitais') if modo=='liberacao' else None)))
 x.ativar_autos=Mock();x.pg=NS(hotkey=Mock());x.log=Mock()
 if modo=='outro_programa':w.active=99
 with patch.dict(sys.modules,w.modules()):
  try:n.limpar_autos(x)
  except RuntimeError:assert not ok,modo
  else:assert ok,modo
 assert x.pg.hotkey.call_count==int(ok)
 if ok:x.pg.hotkey.assert_called_once_with('alt','l')
# O atalho de Fechar atua só na página auxiliar e precisa confirmar que ela saiu.
w=f.Windows();x=NS(log=Mock(),verificar=Mock(),aguardar=Mock());x.pg=NS(click=Mock(),hotkey=Mock(side_effect=lambda *args:w.visible.discard(2)))
with patch.dict(sys.modules,w.modules()):
 assert n.fechar_pagina(x,2)
 x.pg.hotkey.assert_called_once_with('alt','f')
 try:n.fechar_pagina(x,1)
 except RuntimeError:pass
 else:raise AssertionError('Não fechar o programa SAJ')
# Modal desconhecido sem botão: Alt+F autorizado, fechar e verificar o alvo certo.
w=f.Windows();w.rect[20]=(300,250,650,450);w.visible.add(20);w.enabled.add(20);w.active=20
jan=a.c.Janela(20,42,'Aviso auxiliar','Informação',[])
x=NS(autos_hwnd=2,observador=NS(janela_consulta=NS(handle=1)),verificar=Mock(),aguardar=Mock(),log=Mock())
x.supervisor=NS(leitor=NS(dispensar=Mock()),registrar=Mock());x.pg=NS(hotkey=Mock(side_effect=lambda *args:w.visible.discard(20)))
with patch.dict(sys.modules,w.modules()):assert n.dispensar_dialogo(x,jan)
x.pg.hotkey.assert_called_once_with('alt','f');x.supervisor.registrar.assert_called_once()
# Antes da gravação: até 3 consultas do MESMO processo, só na ação pendente.
for falhas in (1,2,3):
 t=a.Acoes();t.setUp()
 try:
  x=t.preparar_pipeline();x.recuperar_apos_erro=Mock();x.retirar_sigilo_peticoes.side_effect=[RuntimeError('controle temporário')]*falhas+['Petições: 1 retiradas salvas']
  reg={'processo':'1500001-00.2026.8.26.0090','erro':''}
  with patch.object(m.principal,'gravar_historico'):
   if falhas==3:
    try:x.processo(reg,('peticoes','sigilo','liberacao'))
    except RuntimeError:pass
    else:raise AssertionError('3 falhas devem ficar pendentes')
   else:assert x.processo(reg,('peticoes','sigilo','liberacao')).startswith('Concluído')
  assert x.retirar_sigilo_peticoes.call_count==min(3,falhas+1)
  assert all(c.args[0] is reg for c in x.preparar_autos_do_processo.call_args_list)
  if falhas<3:
   x.tratar_sigilo.assert_called_once();x.liberar_pecas.assert_called_once()
  else:
   x.tratar_sigilo.assert_called_once();x.liberar_pecas.assert_not_called()
 finally:t.doCleanups()
# Falha APENAS ao limpar não apaga conclusão nem repete documentos.
t=a.Acoes();t.setUp()
try:
 x=t.preparar_pipeline();x.limpar_para_proximo.side_effect=RuntimeError('Limpar não reconhecido');x.recuperar_apos_erro=Mock()
 with patch.object(m.principal,'gravar_historico'):r=x.processo({'processo':'1500001-00.2026.8.26.0090'},('peticoes','sigilo','liberacao'))
 assert r.startswith('Concluído') and 'Navegação recuperada' in r
 assert not x.falhas_acoes and set(x.concluidas)=={'peticoes','sigilo','liberacao'}
 x.retirar_sigilo_peticoes.assert_called_once();x.tratar_sigilo.assert_called_once();x.liberar_pecas.assert_called_once();x.recuperar_apos_erro.assert_called_once()
finally:t.doCleanups()
# Se o comando de gravação já foi enviado e a confirmação falhou, não repetir.
t=a.Acoes();t.setUp()
try:
 x=t.preparar_pipeline();x.recuperar_apos_erro=Mock()
 def incerto():x._acao_gravacao_incerta='sigilo';raise RuntimeError('resultado incerto')
 x.tratar_sigilo.side_effect=incerto
 with patch.object(m.principal,'gravar_historico'):
  try:x.processo({'processo':'1'},('sigilo','liberacao'))
  except RuntimeError:pass
  else:raise AssertionError('incerteza não é sucesso')
 x.tratar_sigilo.assert_called_once();x.liberar_pecas.assert_not_called()
finally:t.doCleanups()
# Falha de navegação na petição preserva quantidades salvas antes da nova consulta.
t=a.Acoes();t.setUp()
try:
 x=t.preparar_pipeline();x.recuperar_apos_erro=Mock();reg={'processo':'1'};vez=[0]
 def peticao(registro):
  vez[0]+=1;x.peticoes_correntes=NS(registro=reg,salvas=1,nao_identificadas=0)
  if vez[0]==1:raise RuntimeError('falha antes do próximo item')
  return 'Petições: 1 retiradas salvas'
 x.retirar_sigilo_peticoes.side_effect=peticao
 with patch.object(m.principal,'gravar_historico'):x.processo(reg,('peticoes',))
 assert x.resumos_acoes['peticoes']['quantidade']==2,x.resumos_acoes
finally:t.doCleanups()
# Cada função independente tem até três tentativas, com recuperação própria.
t=a.Acoes();t.setUp()
try:
 x=t.preparar_pipeline();x.recuperar_apos_erro=Mock()
 x.retirar_sigilo_peticoes.side_effect=[RuntimeError('petição temporária'),'Petições: 0 retiradas salvas']
 x.tratar_sigilo.side_effect=[RuntimeError('decisão temporária'),True]
 x.liberar_pecas.side_effect=RuntimeError('liberação temporária')
 with patch.object(m.principal,'gravar_historico'):
  try:x.processo({'processo':'1'},('peticoes','sigilo','liberacao'))
  except RuntimeError:pass
  else:raise AssertionError('liberação deve ficar pendente')
 assert x.recuperar_apos_erro.call_count==4
 assert x.preparar_autos_do_processo.call_count==5
 assert x.liberar_pecas.call_count==3
finally:t.doCleanups()
print('PASSOU: Alt+L restrito aos autos; Alt+F restrito à página/modal; 3 tentativas no mesmo processo; navegação não repete ações concluídas; gravação incerta não repetida; quantidades anteriores preservadas.')
