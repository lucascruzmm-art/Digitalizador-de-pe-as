"""Grade desenhada em outro processo Win32: captura real, detector real e Espaços reais."""
import os,sys
from pathlib import Path

def runtime():
 sys.path.insert(0,os.environ['ROBO_TEST_RUNTIME'])
 from iniciar_portatil import configurar_runtime
 configurar_runtime()
 if os.environ.get('ROBO_TEST_DEPS'):sys.path.insert(0,os.environ['ROBO_TEST_DEPS'])
 sys.path.insert(0,str(Path(__file__).resolve().parents[1]))

def helper(saida):
 import json,win32gui as w,win32con as k,win32api
 from PIL import Image,ImageDraw,ImageWin
 e=dict(modo=1,espacos=0,cliques=0,marcada=False,ativo=False,subfluxo=False,oculta=False);refs={}
 def registrar():Path(saida+'.estado').write_text(json.dumps(e))
 def quadro():
  im=Image.new('RGB',(730,400),'white');d=ImageDraw.Draw(im)
  if e['subfluxo']:
   d.rectangle((0,50,729,69),fill=(154,201,234) if e['ativo'] else (215,215,215))
   d.rectangle((7,55,17,65),fill='white',outline=(100,100,100));d.line((9,60,15,60),fill='black')
   d.text((50,55),'SubFluxo: processos de teste',fill='black')
  if not e['oculta']:
   if e['marcada'] and not e['subfluxo']:d.rectangle((0,70,729,96),fill=(154,201,234))
   d.rectangle((25,76,38,89),fill='white',outline=(100,100,100),width=2)
   if e['marcada']:d.line([(28,82),(31,86),(36,79)],fill='black',width=2)
   d.text((70,78),'1500001-00.2026.8.26.0090',fill='black')
  return im
 def atualizar():
  registrar();w.InvalidateRect(refs['grid'],None,False);w.UpdateWindow(refs['grid'])
 def proc(h,msg,wp,lp):
  if msg==k.WM_PAINT and h==refs.get('grid'):
   hdc,ps=w.BeginPaint(h)
   try:ImageWin.Dib(quadro()).draw(hdc,(0,0,730,400))
   finally:w.EndPaint(h,ps)
   return 0
  if msg==k.WM_KEYDOWN and wp==k.VK_SPACE:
   e['espacos']+=1;e['ativo']=e['subfluxo']
   if e['modo']==5:e['oculta']=True
   elif e['modo']!=6 and (e['modo']!=2 or e['espacos']>=2):e['marcada']=True
   atualizar();return 0
  if msg==k.WM_LBUTTONUP and h==refs.get('grid'):
   x,y=lp & 0xffff,(lp>>16)&0xffff
   if 25<=x<=38 and 76<=y<=89 and not e['oculta']:
    e['marcada']=True;e['cliques']+=1;atualizar()
   return 0
  if msg==k.WM_APP+1:
   modo=int(wp);e.update(modo=modo,espacos=0,cliques=0,marcada=modo==4,ativo=modo in (3,4),subfluxo=modo in (2,3,4,5),oculta=False)
   w.SetForegroundWindow(refs['raiz']);w.SetFocus(refs['grid']);atualizar();return 0
  return w.DefWindowProc(h,msg,wp,lp)
 inst=win32api.GetModuleHandle(None)
 for nome in ('SAJ1372_FRAME','SAJ1372_FLUXO','SAJ1372_GRID'):
  c=w.WNDCLASS();c.hInstance=inst;c.lpszClassName=nome;c.lpfnWndProc=proc;c.hbrBackground=k.COLOR_WINDOW+1;w.RegisterClass(c)
 raiz=w.CreateWindow('SAJ1372_FRAME','Sistema de Automação da Justiça - Primeiro Grau',k.WS_OVERLAPPEDWINDOW|k.WS_VISIBLE,20,20,1100,720,0,0,inst,None)
 mdi=w.CreateWindow('MDICLIENT','',k.WS_CHILD|k.WS_VISIBLE,0,30,1080,650,raiz,0,inst,None)
 fluxo=w.CreateWindow('SAJ1372_FLUXO','Fluxo de Trabalho',k.WS_CHILD|k.WS_VISIBLE,0,0,1080,650,mdi,0,inst,None)
 grid=w.CreateWindow('SAJ1372_GRID','Grade de resultado',k.WS_CHILD|k.WS_VISIBLE|k.WS_TABSTOP,300,100,730,400,fluxo,0,inst,None)
 w.CreateWindow('STATIC','Mostrando 1 de 1',k.WS_CHILD|k.WS_VISIBLE,330,570,200,25,fluxo,0,inst,None)
 refs.update(raiz=raiz,grid=grid);atualizar();w.SetForegroundWindow(raiz);w.SetFocus(grid)
 Path(saida).write_text(json.dumps(dict(pid=os.getpid(),raiz=raiz,fluxo=fluxo,grid=grid)))
 w.PumpMessages()

def main():
 import importlib.machinery,importlib.util,json,subprocess,tempfile,time
 from unittest.mock import Mock
 import win32gui as w,win32con as k,pyautogui as pg
 from pywinauto import Desktop
 from types import SimpleNamespace as NS
 base=Path(__file__).resolve().parents[1]
 loader=importlib.machinery.SourceFileLoader('visualw1372',str(base/'robosisbajud_integrado_5func_v1.PY'));spec=importlib.util.spec_from_loader(loader.name,loader);m=importlib.util.module_from_spec(spec);loader.exec_module(m)
 with tempfile.TemporaryDirectory() as tmp:
  saida=str(Path(tmp)/'janela.json');p=subprocess.Popen([sys.executable,str(Path(__file__).resolve()),'--helper',saida])
  try:
   fim=time.monotonic()+12
   while not Path(saida).is_file() and time.monotonic()<fim:time.sleep(.05)
   d=json.loads(Path(saida).read_text());x=object.__new__(m.ObservadorIntegrado)
   x.pid_saj=d['pid'];x.verificar=Mock();x.log=print;x.aguardar=time.sleep
   x.pg=NS(press=pg.press,click=Mock(wraps=pg.click),size=pg.size,screenshot=pg.screenshot)
   l,t,r,b=w.GetWindowRect(d['grid']);x.area_linha_resultado=(l,t,r-l,b-t)
   x.ler_ocr_consulta=Mock(side_effect=AssertionError('Rodapé nativo disponível'))
   x.alvos_imagem_consulta=Mock(side_effect=AssertionError('Rodapé nativo disponível'))
   def preparar(modo):
    w.PostMessage(d['raiz'],k.WM_APP+1,modo,0);time.sleep(.15)
    x.janela_consulta=Desktop(backend='win32').window(handle=d['fluxo']).wrapper_object()
   pg.moveTo(700,100)
   preparar(2);pg.press('space');time.sleep(.15)
   im=pg.screenshot(region=x.area_linha_resultado)
   brutos=m.observacao.detectar_caixas_resultado(im,21)
   assert len(brutos)==2,brutos
   assert x.caixa_resultado_visivel()[1] is False
   if os.environ.get('ROBO_TEST_OUTPUT'):im.save(str(Path(os.environ['ROBO_TEST_OUTPUT'])/'integrado1372_subfluxo_repro.png'))
   resultados=[]
   for modo,espacos,cliques in ((1,1,0),(2,2,0),(3,1,0),(4,0,0),(5,1,0),(6,2,1)):
    preparar(modo);x.pg.click.reset_mock()
    try:x.selecionar_processo({'processo':'1500001-00.2026.8.26.0090'})
    except RuntimeError:
     assert modo==5
    else:
     assert modo!=5 and x.caixa_resultado_visivel()[1] is True
    estado=json.loads(Path(saida+'.estado').read_text());assert estado['espacos']==espacos and estado['cliques']==cliques,(modo,estado)
    assert x.pg.click.call_count==cliques
    assert x._ancora_selecao is None
    resultados.append(estado)
   if os.environ.get('ROBO_TEST_OUTPUT'):
    Path(os.environ['ROBO_TEST_OUTPUT'],'integrado1372_matriz_visual.json').write_text(json.dumps(resultados,indent=2))
   print('PASSOU: captura real de grade desenhada em outro processo MDI; detector antigo reproduz duas caixas após SubFluxo azul; detector corrigido lê a caixa certa. Com SubFluxo: dois Espaços; sem: um; marcado: zero; desaparecimento sem segunda tecla; recurso mouse após duas tentativas.')
  finally:p.terminate();p.wait(timeout=10)

if __name__=='__main__':
 runtime()
 if '--helper' in sys.argv:helper(sys.argv[-1])
 else:main()
