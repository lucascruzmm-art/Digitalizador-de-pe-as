"""Repetição isolada da liberação no mesmo processo, antes do erro definitivo."""
import sys
from pathlib import Path
from unittest.mock import Mock,patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import test_saj_continuidade as a
m=a.m;c=a.c
for falhas in (0,1,2,3):
 t=a.Acoes();t.setUp()
 try:
  x=t.preparar_pipeline();x.liberar_pecas.side_effect=[RuntimeError('transitório')]*falhas+['Peças liberadas']
  with patch.object(m.principal,'gravar_historico'):
   x.processo_integrado({'processo':'1500001-00.2026.8.26.0090','erro':''},('liberacao',))
  assert x.liberar_pecas.call_count==min(3,falhas+1)
  assert bool(x.falhas_acoes)==(falhas==3)
  assert x.preparar_autos_do_processo.call_count==min(3,falhas+1)
  if falhas<3:assert not any('acao_pendente' in str(e) for e in t.eventos)
 finally:t.doCleanups()
t=a.Acoes();t.setUp()
try:
 x=t.preparar_pipeline();x.liberar_pecas.side_effect=m.principal.ParadaSolicitada('mouse')
 with patch.object(m.principal,'gravar_historico'):
  try:x.processo_integrado({'processo':'1','erro':''},('liberacao',))
  except m.principal.ParadaSolicitada:pass
  else:raise AssertionError('Parada manual precisa prevalecer')
 assert x.liberar_pecas.call_count==1
finally:t.doCleanups()
for fase,permitido in [('clicar no botão de liberação',True),('liberar com Alt + L',False),('juntar PDF',False)]:
 assert c.esperada(c.Janela(20,42,'spForm'),fase)==permitido
assert not c.esperada(c.Janela(20,42,'spForm','Erro'),'clicar no botão de liberação')
assert c.classificar(c.Janela(20,42,'Aplicação não conectada'))=='conexao'
print('PASSOU: 0/1/2 falhas recuperadas; 3 tentativas esgotadas geram pendência; reconfirma o mesmo processo; parada prevalece; spForm restrito e conexão reconhecida.')
