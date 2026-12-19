"""spForm após assinatura: recuperar foco, Alt+L e próxima linha; selecionar sem pausas fixas."""
import sys
from pathlib import Path
from collections import namedtuple
from unittest.mock import Mock,patch,call
from types import SimpleNamespace as NS
sys.path.insert(0,str(Path(__file__).resolve().parent))
import test_saj_continuidade as a
m=a.m;c=m.continuidade;Box=namedtuple('Box','left top width height')
estado=dict(ativo=22,habilitado=True)
def mods():
 return dict(win32gui=NS(IsWindow=lambda h:h in (1,2,20,22),GetForegroundWindow=lambda:estado['ativo'],GetAncestor=lambda h,f:1 if h in (1,2) else h,
  GetWindowThreadProcessId=lambda h:(1,42),IsWindowVisible=lambda h:True,IsWindowEnabled=lambda h:estado['habilitado'] if h==1 else True,
  SetForegroundWindow=Mock(side_effect=lambda h:estado.update(ativo=h)),GetWindowText=lambda h:'Assinar e Liberar os Documentos nos Autos Digitais' if h==20 else 'spForm'),
  win32process=NS(GetWindowThreadProcessId=lambda h:(1,42)),pyscreeze=NS(Box=Box))
x=object.__new__(m.MotorIntegrado);x.autos_hwnd=2;x.tela_atual='autos';x.autos_iniciados=True;x._liberacao_concluida_aguarda_limpeza=True
x.verificar=x.etapa=x.log=x.aguardar=x.ativar_autos=Mock();x.supervisor=NS(leitor=NS(ler=Mock(return_value=None)),prazo=lambda *a:__import__('contextlib').nullcontext())
x.localizar_rotulo_processo=Mock(return_value=Box(10,100,40,10));x.saj_disponivel=Mock(return_value=True)
limpo=[False]
def tecla(*k):assert estado['ativo']==1;limpo[0]=True
x.pg=NS(hotkey=Mock(side_effect=tecla));x.verificar_campo_limpo_visual=lambda r:limpo[0]
with patch.dict(sys.modules,mods()),patch.object(m,'comando_rodape_nativo',return_value=None):
 x.limpar_para_proximo()
x.pg.hotkey.assert_called_once_with('alt','l');assert not x._liberacao_concluida_aguarda_limpeza
# Um modal que mantém a moldura desabilitada não recebe Alt+L.
estado.update(ativo=22,habilitado=False);clock=[0.]
x.aguardar=lambda t:clock.__setitem__(0,clock[0]+t)
with patch.dict(sys.modules,mods()),patch.object(m.navegacao.time,'monotonic',side_effect=lambda:clock[0]):
 try:m.navegacao.retornar_autos_apos_liberacao(x,tempo=.3)
 except RuntimeError:pass
 else:raise AssertionError('Não atravessar modal bloqueante')
assert x.pg.hotkey.call_count==1
estado.update(ativo=1,habilitado=True)
# Dois processos: Alt+A deixa spForm ativo, limpa o primeiro e consulta o segundo.
t=a.Acoes();t.setUp()
try:
 x=t.preparar_pipeline();x.verificar=Mock();x.aguardar=Mock();x.tela_atual='autos';x.autos_hwnd=2;x.autos_iniciados=True
 x.ha_pecas_sigilosas=Mock(return_value=False);x.preparar_foco_arvore=Mock();x.selecionar_todas=Mock(return_value=(0,0,200,100))
 x.clicar=Mock(side_effect=lambda *a,**kw:estado.update(ativo=20));x.ativar_autos=Mock()
 x.supervisor.leitor.ler=Mock(side_effect=lambda:c.Janela(20,42,'Assinar e Liberar os Documentos nos Autos Digitais') if estado['ativo']==20 else None)
 def hotkey(*keys):
  if keys==('alt','a'):assert estado['ativo']==20;estado['ativo']=22
  elif keys==('alt','l'):assert estado['ativo']==1
  else:raise AssertionError(keys)
 x.pg.hotkey=Mock(side_effect=hotkey)
 x.localizar_rotulo_processo=Mock(return_value=Box(10,100,40,10));x.saj_disponivel=Mock(return_value=True);x.verificar_campo_limpo_visual=Mock(side_effect=[False,True,False,True])
 x.autos_disponiveis_apos_liberacao=Mock(return_value=True)
 x.liberar_pecas=lambda:m.MotorIntegrado.liberar_pecas(x)
 x.limpar_para_proximo=lambda **kw:m.MotorIntegrado.limpar_para_proximo(x,**kw)
 with patch.dict(sys.modules,mods()),patch.object(m.principal,'gravar_historico'),patch.object(m,'comando_rodape_nativo',return_value=None):
  for processo in ('1500001-00.2026.8.26.0090','1500002-00.2026.8.26.0090'):
   assert x.processo(dict(processo=processo),('peticoes','sigilo','liberacao')).startswith('Concluído')
 assert x.pg.hotkey.call_args_list==[call('alt','a'),call('alt','l'),call('alt','a'),call('alt','l')]
 assert x.preparar_autos_do_processo.call_count==2 and not x.falhas_acoes
 x.preparar_proximo_apos_erro.assert_not_called()
finally:t.doCleanups()
# Reconhecimento imediato dos estados e espera por confirmação, sem aguardar(1).
x=object.__new__(m.MotorIntegrado);x.etapa=Mock();x.verificar=Mock();x.aguardar=Mock();x.subir_aguardando_ate_topo=Mock(return_value=(0,500,250,650))
x.pg=NS(size=lambda:(1280,720),center=lambda b:(b.left+b.width//2,b.top+b.height//2),click=Mock())
caixa=Box(12,520,14,14);calls=[]
def localizar(k,**kw):
 calls.append((k,kw))
 if k=='aguardando':return Box(0,480,190,18)
 if k=='caixa_desmarcada':return caixa
 if k=='caixa_marcada':return caixa if kw['tempo']==5 else None
x.localizar=localizar
with patch.object(m.principal,'carregar_referencia',return_value=NS(height=14)):
 assert x.selecionar_todas() is not None
assert [kw['tempo'] for k,kw in calls if k.startswith('caixa_')]==[0,0,5]
x.aguardar.assert_not_called();x.pg.click.assert_called_once()
assert c.esperada(c.Janela(22,42,'spForm'),'retornar aos autos após liberação')
assert not c.esperada(c.Janela(22,42,'spForm','Erro de assinatura'),'retornar aos autos após liberação')
print('PASSOU: foco spForm -> autos -> Alt+L -> próxima consulta; assinatura única em duas linhas; modal bloqueante rejeitado; seleção inferior sem pausas fixas.')
