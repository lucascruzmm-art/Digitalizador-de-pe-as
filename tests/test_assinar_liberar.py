"""Formulário alternativo de assinatura: ação única, contexto e confirmação."""
import sys
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock,patch,call
sys.path.insert(0,str(Path(__file__).resolve().parent))
import test_saj_continuidade as a
m=a.m;c=m.continuidade
clock=[0.]
clockpatch=patch.object(m.time,'monotonic',side_effect=lambda:clock[0]);clockpatch.start()
T='Assinar e Liberar os Documentos nos Autos Digitais';OLD='Liberar os Documentos nos Autos Digitais'
def motor(janelas):
 x=object.__new__(m.MotorIntegrado);x.supervisor=NS(leitor=NS(ler=Mock(side_effect=janelas),dispensar=Mock(return_value=True)))
 clock[0]=0.;it=iter(janelas);x.supervisor.leitor.ler.side_effect=lambda:next(it,janelas[-1] if janelas else None);x.autos_disponiveis_apos_liberacao=Mock(return_value=True)
 x.verificar=x.log=x.etapa=x.preparar_foco_arvore=x.clicar=Mock();x.aguardar=lambda t:clock.__setitem__(0,clock[0]+t);x.selecionar_todas=Mock(return_value=(0,0,100,100));x.pg=NS(hotkey=Mock())
 return x
w=NS(GetForegroundWindow=lambda:20,IsWindow=lambda h:True,IsWindowVisible=lambda h:True,IsWindowEnabled=lambda h:True,GetWindowText=lambda h:T)
mods=dict(win32gui=w,win32process=NS(GetWindowThreadProcessId=lambda h:(1,42)))
for fase in ('clicar no botão de liberação','liberar com Alt + L','assinar e liberar com Alt + A','aguardar 8 segundos para o SAJ salvar automaticamente'):
 assert c.esperada(c.Janela(20,42,T),fase)
assert not c.esperada(c.Janela(20,42,T),'juntar PDF')
for erro in ('Erro de assinatura','Sessão expirada','Conexão perdida'):
 assert not c.esperada(c.Janela(20,42,T,erro),'assinar e liberar com Alt + A')
with patch.dict(sys.modules,mods):
 # Janela alternativa imediata: somente Alt+A.
 x=motor([c.Janela(20,42,T),None]);assert 'Peças liberadas' in x.liberar_pecas();x.pg.hotkey.assert_called_once_with('alt','a');assert x._acao_gravacao_incerta is None
 # Botão nativo, se exposto e habilitado: clicar em vez de usar atalho.
 j=c.Janela(20,42,T,botoes=[c.Botao(21,'&Assinar e liberar')]);x=motor([j,None]);x.liberar_pecas();x.pg.hotkey.assert_not_called();x.supervisor.leitor.dispensar.assert_called_once_with(j,j.botoes[0])
 # Pode aparecer após a janela anterior; nunca repetir a assinatura.
 x=motor([c.Janela(20,42,OLD),c.Janela(20,42,T),None]);x.liberar_pecas();assert x.pg.hotkey.call_args_list==[call('alt','l'),call('alt','a')]
 x=motor([c.Janela(20,42,T),c.Janela(20,42,T)])
 try:x.liberar_pecas()
 except RuntimeError as e:assert 'não confirmada' in str(e)
 else:raise AssertionError('Janela persistente não é sucesso')
 x.pg.hotkey.assert_called_once_with('alt','a');assert x._acao_gravacao_incerta=='liberacao'
 # Botão desabilitado não autoriza contorná-lo pelo atalho.
 x=motor([])
 try:x.assinar_e_liberar(c.Janela(20,42,T,botoes=[c.Botao(21,'Assinar e liberar',False)]))
 except RuntimeError:pass
 else:raise AssertionError('Botão desabilitado')
 x.pg.hotkey.assert_not_called()
 # Outra janela em primeiro plano: nenhuma tecla enviada.
 with patch.object(w,'GetForegroundWindow',return_value=99):
  x=motor([])
  try:x.assinar_e_liberar(c.Janela(20,42,T))
  except RuntimeError:pass
  else:raise AssertionError('Outro programa ativo')
  x.pg.hotkey.assert_not_called()
print('PASSOU: formulário alternativo reconhecido, clique ou Alt+A único, variante encadeada, espera preservada, persistência não confirma, botão desabilitado e foco divergente bloqueados.')

clockpatch.stop()
