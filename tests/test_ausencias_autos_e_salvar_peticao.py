"""Ausências normais passam ao próximo processo; Salvar nativo e Alt+S conferidos."""
import sys
from pathlib import Path
from types import SimpleNamespace as NS
from collections import namedtuple
from unittest.mock import Mock,patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import test_saj_continuidade as a
m=a.m;Box=namedtuple('Box','left top width height')
class Windows:
 def __init__(self):
  self.rect={1:(0,0,1100,760),2:(0,90,1100,740),3:(10,280,235,620),4:(50,713,95,735),5:(10,650,200,670)}
  self.names={1:'SAJ',2:'Visualização de Autos',3:'',4:'&Limpar',5:'Mostrar peças sem efeito'}
  self.visible=set(self.rect);self.enabled=set(self.rect);self.active=1;self.hit=None
 def parent(self,h):return 1 if h==2 else 2 if h in self.rect and h!=1 else 0
 def child(self,p,h):return p==2 and h in self.rect and h not in (1,2) or p==1 and h!=1
 def enum(self,p,fn,e):
  for h in list(self.rect):
   if self.child(p,h):fn(h,e)
 def point(self,pt):
  if self.hit is not None:return self.hit
  for h in reversed(list(self.rect)):
   l,t,r,b=self.rect[h]
   if h in self.visible and l<=pt[0]<r and t<=pt[1]<b:return h
  return 0
 def modules(self):
  return {'win32api':NS(MonitorFromWindow=lambda *a:1,GetMonitorInfo=lambda h:{'Work':(0,0,1920,1080)}),'win32gui':NS(IsWindow=lambda h:h in self.rect,GetForegroundWindow=lambda:self.active,
   GetAncestor=lambda h,f:1 if h in self.rect else 99,GetWindowRect=lambda h:self.rect[h],
   GetWindowText=lambda h:self.names.get(h,''),GetClassName=lambda h:'SysTreeView32' if h in (3,6) else 'BUTTON' if h==4 else 'STATIC',
   GetParent=self.parent,IsChild=self.child,IsWindowVisible=lambda h:h in self.visible,
   IsWindowEnabled=lambda h:h in self.enabled,EnumChildWindows=self.enum,WindowFromPoint=self.point),
   'win32process':NS(GetWindowThreadProcessId=lambda h:(1,42 if h in self.rect else 43)),
   'pywinauto':NS(Desktop=Mock(side_effect=AssertionError('ausência não precisa de Desktop'))),'pyscreeze':NS(Box=Box)}
# O layout ampliado é confirmado mesmo sem as imagens de Limpar da Digitalização.
for modo,ausente in [('ampliado',True),('inferior',False),('curta',False),('encoberto',False)]:
 w=Windows()
 if modo=='inferior':w.rect[6]=(10,625,235,690);w.visible.add(6);w.enabled.add(6)
 if modo=='curta':w.rect[3]=(10,280,235,430)
 if modo=='encoberto':w.active=99
 x=object.__new__(m.MotorIntegrado);x.autos_hwnd=2;x.tela_atual='autos'
 x.verificar=x.log=Mock();x.identificar_arvore_superior=Mock(return_value=(3,w.rect[3]))
 with patch.dict(sys.modules,w.modules()):
  assert x.lista_liberadas_ocupa_painel()==ausente,modo
  if modo=='ampliado':assert m.comando_rodape_nativo(2,'Limpar')[0]==4
# Ações reais da combinação: procura sigilo uma vez, reconhece ausência de liberação,
# usa Limpar dos autos e confirma campo vazio, sem recuperação nem espera de 6 s.
for acoes in [('peticoes',),('sigilo',),('peticoes','sigilo'),('peticoes','sigilo','liberacao'),('liberacao',)]:
 t=a.Acoes();t.setUp()
 try:
  x=t.preparar_pipeline();w=Windows();x.tela_atual='autos';x.autos_hwnd=2;x.autos_iniciados=True
  x.preparar_foco_arvore=Mock();x.arrastar_documentos_ate_fim=Mock(return_value=w.rect[3])
  x.localizar_grupo_sigilo=Mock(return_value=None)
  x.localizar=Mock(return_value=None);x.localizar_rotulo_processo=Mock(return_value=Box(10,130,40,10))
  x.verificar_campo_limpo_visual=Mock(side_effect=[False,True,False,True]);x.saj_disponivel=Mock(return_value=True)
  x.identificar_arvore_superior=Mock(return_value=(3,w.rect[3]));x.pg.click=Mock()
  x.ha_pecas_sigilosas=lambda:m.MotorIntegrado.ha_pecas_sigilosas(x)
  x.liberar_pecas=lambda:m.MotorIntegrado.liberar_pecas(x)
  x.limpar_para_proximo=lambda **kw:m.MotorIntegrado.limpar_para_proximo(x,**kw)
  esperas=[];x.aguardar=lambda s:esperas.append(s)
  with patch.dict(sys.modules,w.modules()),patch.object(m.principal,'gravar_historico'):
   for cnj in ['1500001-00.2026.8.26.0090','1500002-00.2026.8.26.0090']:
    resultado=x.processo({'processo':cnj,'erro':''},acoes)
    assert 'Erro' not in resultado and not x.falhas_acoes
  assert x.pg.click.call_count==2 and max(esperas,default=0)<.3
  x.recuperar_apos_erro=Mock();x.retirar_sigilo_peticoes.assert_not_called();x.tratar_sigilo.assert_not_called();x.juntar_pdf.assert_not_called()
 finally:t.doCleanups()
# Salvar existe nativamente, mas a imagem habilitada não corresponde ao tema.
w=Windows();w.names[2]='Cadastro de Petições Intermediárias e Incidentes Processuais';w.names[4]='Salvar'
p=object.__new__(m.PeticoesIntegradas);p.integrador=NS();p.pid=42;p.contexto=Mock(return_value=1);p.verificar=Mock()
p.localizar_cadastro_nativo=Mock(return_value=2);p.log=Mock();p.aguardar=Mock();p.pg=NS(click=Mock(side_effect=lambda *args:w.enabled.remove(4)),hotkey=Mock())
p._alvo_salvar_peticao=('protocolo-a','peticao:1');p.processo_confirmado=True;p.linha=Mock(return_value='peticao:1');p.protocolo=Mock(return_value='protocolo-a');p.estado_sigilo=Mock(return_value=(False,None))
with patch.dict(sys.modules,w.modules()),patch.object(m.peticoes.Motor,'localizar',side_effect=AssertionError('não depender da imagem')):
 p.clicar('salvar',pausa=.25);p.pg.click.assert_called_once()
 w.hit=2
 assert p.localizar_em_captura('salvar',None) is None,'Salvar inativo deve confirmar estado mesmo com hit-test no pai'
 w.hit=None
 w.enabled.add(4);assert p.localizar_em_captura('salvar',None) is not None
 w.active=99;assert m.comando_rodape_nativo(2,'Salvar',42) is None
# Alt+S: mesma petição/protocolo, caixa desmarcada, cadastro confirmado; uma emissão.
for modo,permitido in [('normal',True),('outra_peticao',False),('outro_protocolo',False),('marcado',False),('sem_cadastro',False),('desabilitado',False)]:
 p=object.__new__(m.PeticoesIntegradas);p.integrador=NS();p.localizar=Mock(return_value=None);p.pid=42;p.pg=NS(click=Mock(),hotkey=Mock());p.verificar=Mock()
 p.localizar_cadastro_nativo=Mock(return_value=None if modo=='sem_cadastro' else 2)
 p.salvar_nativo=Mock(return_value=(4,Box(50,713,45,22),False) if modo=='desabilitado' else None)
 p._alvo_salvar_peticao=('protocolo-a','peticao:1');p.processo_confirmado=True
 p.linha=Mock(return_value='peticao:2' if modo=='outra_peticao' else 'peticao:1')
 p.protocolo=Mock(return_value='b' if modo=='outro_protocolo' else 'protocolo-a')
 p.estado_sigilo=Mock(return_value=(modo=='marcado',None));p.log=p.aguardar=Mock();p.atalho=Mock();p.contexto=Mock(return_value=1)
 try:
  with patch.dict(sys.modules,Windows().modules()):p.clicar('salvar')
 except RuntimeError:assert not permitido,modo
 else:assert permitido,modo
 assert p.pg.hotkey.call_count==int(permitido)
 if permitido:p.pg.hotkey.assert_called_once_with('alt','s')
# Alt+S só conta como salvo se a mesma petição recarregada continuar desmarcada.
for estado,ok in [(False,True),(True,False),(None,False)]:
 p=object.__new__(m.PeticoesIntegradas);p.integrador=NS();p.linha=Mock(return_value='peticao:1');p.arvore_nativa=True;p.mensagem_arvore=Mock(return_value=10);p.aguardar=Mock()
 p.inicio_lista=Mock();p.atualizar_lista_apos_salvar=Mock();p.log=Mock()
 p.esperar_dados=Mock(return_value=(estado,None,'protocolo-a'))
 def salvar_base(self,protocolo):self._salvou_por_alt_s=True
 with patch.object(m.peticoes.Motor,'salvar',salvar_base):
  try:p.salvar('protocolo-a')
  except RuntimeError:assert not ok
  else:assert ok
 p.inicio_lista.assert_not_called();p.atualizar_lista_apos_salvar.assert_called_once_with('peticao:1')
 assert p._alvo_salvar_peticao is None
print('PASSOU: ausência de sigilo/liberação segue duas linhas sem recuperação nem espera de 6 s; Limpar pertence aos autos; botão Salvar nativo independe da imagem; Alt+S único com contexto e persistência conferidos; divergências rejeitadas.')
