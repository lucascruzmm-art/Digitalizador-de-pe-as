"""Carregamento variável: só liberar as ações após CNJ, página e árvore estáveis."""
import importlib.machinery,importlib.util,sys
from collections import namedtuple
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock,patch
from PIL import Image, ImageDraw
b=Path(__file__).resolve().parents[1]
loader=importlib.machinery.SourceFileLoader('espera_autos',str(b/'robosisbajud_integrado_5func_v1.PY'))
spec=importlib.util.spec_from_loader(loader.name,loader);m=importlib.util.module_from_spec(spec);loader.exec_module(m)
Box=namedtuple('Box','left top width height');registro={'processo':'1560221-03.2017.8.26.0090'}
for caso in ('pronto','modal_fechando','arvore_tardia','cnj_tardio','pagina_desabilitada','raiz_desabilitada','itens_mudando','pagina_recriada','handle_transitorio','itens_tardios','arvore_vazia','sem_cabecalho','sem_arvore','outro_programa','parada'):
 clock=[0.];x=object.__new__(m.MotorIntegrado)
 x.autos_hwnd=3;x.autos_pid_saj=42;x.autos_raiz_saj=1;x.observador=NS(pid_saj=42)
 x.etapa=x.log=Mock();x.aguardar=lambda t:clock.__setitem__(0,clock[0]+t)
 def verificar():
  if caso=='parada' and clock[0]>=.5:raise m.principal.ParadaSolicitada('parada manual')
 x.verificar=Mock(side_effect=verificar)
 def pagina():return 7 if caso=='pagina_recriada' and clock[0]>=.5 else 3
 def ativo():return 99 if caso=='outro_programa' else 9 if caso=='modal_fechando' and clock[0]<4 else 1
 def enabled(h):
  return not ((caso=='pagina_desabilitada' and h in (3,7) and clock[0]<4) or (caso=='raiz_desabilitada' and h==1 and clock[0]<4))
 gui=NS(GetForegroundWindow=ativo,GetAncestor=lambda h,f:h if h in (9,99) else 1,
        IsWindow=lambda h:True,IsWindowVisible=lambda h:True,IsWindowEnabled=enabled,
        GetWindowRect=lambda h:(0,90,1366,720))
 pids=NS(GetWindowThreadProcessId=lambda h:(1,999 if h==99 else 42))
 def header(*args,**kwargs):
  assert args[0] is registro
  if caso=='handle_transitorio' and clock[0]<1:raise OSError('HWND reconstruído')
  if caso=='sem_cabecalho' or (caso=='cnj_tardio' and clock[0]<6):return None
  return pagina(),Box(5,130,40,10)
 x.reconhecer_autos_pelo_cabecalho=Mock(side_effect=header)
 x.reconhecer_autos_na_tela=Mock(return_value=None)
 def arvore():
  if caso=='sem_arvore' or (caso=='arvore_tardia' and clock[0]<5):return None
  return (20 if pagina()==3 else 21),(0,280,228,494)
 x.identificar_arvore_superior=Mock(side_effect=arvore)
 x.ponto_foco_arvore_disponivel=Mock(return_value=True)
 def captura(**kwargs):
  assert all(type(n) is int for n in kwargs['region'])
  conteudo=str(int(clock[0]*4)) if caso=='itens_mudando' and clock[0]<3 else 'itens estáveis'
  im=Image.new('RGB',(228,214),'white')
  if caso!='arvore_vazia' and not (caso=='itens_tardios' and clock[0]<4):
   ImageDraw.Draw(im).text((25,8),conteudo,fill='black')
  return im
 x.pg=NS(screenshot=Mock(side_effect=captura),click=Mock(),press=Mock(),hotkey=Mock())
 with patch.dict(sys.modules,{'win32gui':gui,'win32process':pids}),patch.object(m.time,'monotonic',side_effect=lambda:clock[0]):
  try:x.aguardar_autos_prontos(registro,tempo=8)
  except m.principal.ParadaSolicitada:
   assert caso=='parada' and clock[0]==.5
  except RuntimeError as exc:
   assert caso in ('sem_cabecalho','sem_arvore','arvore_vazia','outro_programa'),(caso,str(exc))
   if caso=='outro_programa':assert clock[0]==0 and 'Outro programa' in str(exc)
   else:assert clock[0]>=8 and 'Lote mantido neste processo' in str(exc)
   assert x._arvore_pendente
  else:
   assert caso not in ('sem_cabecalho','sem_arvore','arvore_vazia','outro_programa','parada')
   minimo={'modal_fechando':4.75,'arvore_tardia':5.75,'cnj_tardio':6.75,'pagina_desabilitada':4.75,'raiz_desabilitada':4.75,'itens_mudando':3.75,'handle_transitorio':1.75,'itens_tardios':4.75}.get(caso,.75)
   assert clock[0]>=minimo,(caso,clock[0])
   assert not x._arvore_pendente
   if caso=='pagina_recriada':assert x.autos_hwnd==7 and clock[0]>=1.25
  x.pg.click.assert_not_called();x.pg.press.assert_not_called();x.pg.hotkey.assert_not_called()
# A mesma barreira existe depois da primeira abertura e de Tab nas seguintes.
for primeira in (True,False):
 x=object.__new__(m.MotorIntegrado);x.autos_iniciados=not primeira;x.tela_atual='autos';ordem=[]
 x.consultar_fluxo_e_abrir_autos=Mock(side_effect=lambda r:ordem.append('f12'))
 x.carregar_processo=Mock(side_effect=lambda r:ordem.append('tab'))
 x.aguardar_autos_prontos=Mock(side_effect=lambda r:ordem.append('pronto'))
 x.preparar_autos_do_processo(registro)
 assert ordem==(['f12','pronto'] if primeira else ['tab','pronto'])
print('PASSOU: prontidão após F12/Tab/pendências, atrasos de página/CNJ/árvore, pixels mudando, página recriada, timeout sem ações e parada/foreign PID respeitados.')
