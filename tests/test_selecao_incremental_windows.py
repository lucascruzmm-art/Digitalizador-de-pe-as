"""Espaços reais em fluxo Win32 filho/MDI, com confirmação do checkbox."""
import os,sys
from pathlib import Path

def runtime():
 sys.path.insert(0,os.environ['ROBO_TEST_RUNTIME'])
 from iniciar_portatil import configurar_runtime
 configurar_runtime()
 if os.environ.get('ROBO_TEST_DEPS'):sys.path.insert(0,os.environ['ROBO_TEST_DEPS'])
 sys.path.insert(0,str(Path(__file__).resolve().parents[1]))

def helper(saida):
 import json,win32gui as w,win32con as k,win32api,ctypes
 estado=dict(modo=1,espacos=0,marcada=False);refs={}
 def registrar():Path(saida+'.estado').write_text(json.dumps(estado))
 def proc(h,msg,wp,lp):
  if msg==k.WM_KEYDOWN and wp==k.VK_SPACE:
   estado['espacos']+=1
   if estado['modo']==5:w.ShowWindow(refs['check'],k.SW_HIDE)
   elif estado['modo']!=2 or estado['espacos']>=2:
    estado['marcada']=True;w.SendMessage(refs['check'],k.BM_SETCHECK,k.BST_CHECKED,0)
   registrar();return 0
  if msg==k.WM_APP+1:
   estado.update(modo=int(wp),espacos=0,marcada=int(wp)==4)
   w.ShowWindow(refs['check'],k.SW_SHOW)
   w.SendMessage(refs['check'],k.BM_SETCHECK,k.BST_CHECKED if estado['marcada'] else k.BST_UNCHECKED,0)
   w.SetForegroundWindow(refs['raiz']);w.SetFocus(refs['grid']);registrar();return 0
  if msg==k.WM_APP+2:
   w.SetForegroundWindow(refs['raiz']);w.SetFocus(refs['grid']);return 0
  if msg==k.WM_APP+3:
   progresso=w.CreateWindow('SAJ1371_FRAME','Aguarde',k.WS_POPUP|k.WS_CAPTION|k.WS_VISIBLE,350,230,340,120,refs['raiz'],0,inst,None)
   refs['progresso']=progresso;w.EnableWindow(refs['raiz'],False);w.SetForegroundWindow(progresso)
   ctypes.windll.user32.SetTimer.argtypes=[ctypes.c_void_p,ctypes.c_size_t,ctypes.c_uint,ctypes.c_void_p]
   ctypes.windll.user32.SetTimer(refs['raiz'],1,600,None);return 0
  if msg==k.WM_TIMER:
   ctypes.windll.user32.KillTimer.argtypes=[ctypes.c_void_p,ctypes.c_size_t]
   ctypes.windll.user32.KillTimer(refs['raiz'],1)
   if refs.get('progresso'):w.DestroyWindow(refs.pop('progresso'))
   w.EnableWindow(refs['raiz'],True)
   w.SetForegroundWindow(refs['raiz']);w.SetFocus(refs['grid']);return 0
  return w.DefWindowProc(h,msg,wp,lp)
 inst=win32api.GetModuleHandle(None)
 for nome in ('SAJ1371_FRAME','SAJ1371_FLUXO','SAJ1371_GRID'):
  c=w.WNDCLASS();c.hInstance=inst;c.lpszClassName=nome;c.lpfnWndProc=proc;w.RegisterClass(c)
 raiz=w.CreateWindow('SAJ1371_FRAME','Sistema de Automação da Justiça - Primeiro Grau',k.WS_OVERLAPPEDWINDOW|k.WS_VISIBLE,20,20,1100,720,0,0,inst,None)
 mdi=w.CreateWindow('MDICLIENT','',k.WS_CHILD|k.WS_VISIBLE,0,30,1080,650,raiz,0,inst,None)
 fluxo=w.CreateWindow('SAJ1371_FLUXO','Fluxo de Trabalho',k.WS_CHILD|k.WS_VISIBLE,0,0,1080,650,mdi,0,inst,None)
 grid=w.CreateWindow('SAJ1371_GRID','Resultado do processo consultado',k.WS_CHILD|k.WS_VISIBLE|k.WS_TABSTOP,300,100,730,400,fluxo,0,inst,None)
 check=w.CreateWindow('BUTTON','',k.WS_CHILD|k.WS_VISIBLE|k.BS_CHECKBOX,25,70,20,20,grid,100,inst,None)
 w.CreateWindow('STATIC','1500001-00.2026.8.26.0090',k.WS_CHILD|k.WS_VISIBLE,70,70,280,25,grid,0,inst,None)
 rodape=w.CreateWindow('STATIC','Mostrando 1 de 1',k.WS_CHILD|k.WS_VISIBLE,330,570,200,25,fluxo,0,inst,None)
 refs.update(raiz=raiz,grid=grid,check=check);registrar()
 w.SetForegroundWindow(raiz);w.SetFocus(grid)
 Path(saida).write_text(json.dumps(dict(pid=os.getpid(),raiz=raiz,fluxo=fluxo,mdi=mdi,grid=grid,check=check,rodape=rodape)))
 w.PumpMessages()

def main():
 import importlib.machinery,importlib.util,json,subprocess,tempfile,time
 from unittest.mock import Mock
 import win32gui as w,win32con as k,pyautogui as pg
 from pywinauto import Desktop
 from pyscreeze import Box
 from types import SimpleNamespace as NS
 base=Path(__file__).resolve().parents[1]
 loader=importlib.machinery.SourceFileLoader('selw1371',str(base/'robosisbajud_integrado_5func_v1.PY'));spec=importlib.util.spec_from_loader(loader.name,loader);m=importlib.util.module_from_spec(spec);loader.exec_module(m)
 with tempfile.TemporaryDirectory() as tmp:
  saida=str(Path(tmp)/'janela.json');p=subprocess.Popen([sys.executable,str(Path(__file__).resolve()),'--helper',saida])
  try:
   fim=time.monotonic()+12
   while not Path(saida).is_file() and time.monotonic()<fim:time.sleep(.05)
   d=json.loads(Path(saida).read_text());assert w.GetClassName(d['mdi']).upper()=='MDICLIENT'
   assert w.GetAncestor(d['fluxo'],2)==d['raiz'] and d['fluxo']!=d['raiz']
   x=object.__new__(m.ObservadorIntegrado);x.pid_saj=d['pid'];x.verificar=Mock();x.log=print;x.aguardar=time.sleep
   x.pg=NS(press=pg.press,click=Mock(wraps=pg.click),size=pg.size,screenshot=pg.screenshot)
   x.ler_ocr_consulta=Mock(side_effect=AssertionError('Rodapé nativo disponível'))
   x.alvos_imagem_consulta=Mock(side_effect=AssertionError('Rodapé nativo disponível'))
   def caixa():
    if not w.IsWindowVisible(d['check']):return None,None,None
    l,t,r,b=w.GetWindowRect(d['check']);estado=json.loads(Path(saida+'.estado').read_text())
    return Box(l,t,r-l,b-t),bool(w.SendMessage(d['check'],k.BM_GETCHECK,0,0)),('azul' if estado['modo']==3 else 'branco')
   x.caixa_resultado_visivel=caixa
   pg.moveTo(700,100)
   for modo,esperado in ((1,1),(2,2),(3,1),(4,0),(5,1)):
    w.PostMessage(d['raiz'],k.WM_APP+1,modo,0);time.sleep(.15)
    # Reprodução do erro: o contexto guarda o Fluxo filho e o foreground é o frame.
    x.janela_consulta=Desktop(backend='win32').window(handle=d['fluxo']).wrapper_object()
    try:x.selecionar_processo({'processo':'1500001-00.2026.8.26.0090'})
    except RuntimeError:
     assert modo==5;assert not json.loads(Path(saida+'.estado').read_text())['marcada']
    else:
     assert modo!=5;assert bool(w.SendMessage(d['check'],k.BM_GETCHECK,0,0))
    estado=json.loads(Path(saida+'.estado').read_text());assert estado['espacos']==esperado,(modo,estado)
    x.pg.click.assert_not_called();assert int(x.janela_consulta.handle)==d['raiz']
   w.PostMessage(d['raiz'],k.WM_APP+1,1,0);time.sleep(.1)
   w.PostMessage(d['raiz'],k.WM_APP+3,0,0);time.sleep(.15)
   assert w.GetForegroundWindow()!=d['raiz']
   espera=m.continuidade.LeitorWindows(NS(observador=x,autos_hwnd=None)).ler()
   assert espera and espera.modal and m.continuidade.esperada(espera,'aguardar a linha do resultado e o rodapé da consulta')
   inicio=time.monotonic();x.verificar_foco_consulta()
   assert w.GetForegroundWindow()==d['raiz'] and time.monotonic()-inicio<5
   assert json.loads(Path(saida+'.estado').read_text())['espacos']==0
   print('PASSOU: janela Aguarde transitória recupera o foco sem teclas nem troca de processo.')
   print('PASSOU: MDIClient e Fluxo filho reais, frame em primeiro plano; primeiro Espaço suficiente, segundo condicional, azul/branco, caixa já marcada e desaparecimento sem segunda tecla. Nenhum clique de recuperação necessário.')
  finally:p.terminate();p.wait(timeout=10)

if __name__=='__main__':
 runtime()
 if '--helper' in sys.argv:helper(sys.argv[-1])
 else:main()
