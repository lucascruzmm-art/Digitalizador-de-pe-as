"""Janela Win32 real: barra interna, Enter ignorado e botão Fechar nativo."""
import importlib.machinery,importlib.util,threading,time,uuid
from pathlib import Path
import win32gui,win32con,win32api
b=Path(__file__).resolve().parents[1]
loader=importlib.machinery.SourceFileLoader('fechar1331_windows',str(b/'robosisbajud_integrado_5func_v1.PY'))
spec=importlib.util.spec_from_loader(loader.name,loader);m=importlib.util.module_from_spec(spec);loader.exec_module(m)
comandos=[];dialogs=[]
def proc(hwnd,msg,wp,lp):
 if msg==win32con.WM_COMMAND:
  comandos.append(wp&0xffff)
  if wp&0xffff==101:win32gui.DestroyWindow(hwnd);return 0
 if msg==win32con.WM_KEYDOWN and wp==win32con.VK_RETURN:return 0
 return win32gui.DefWindowProc(hwnd,msg,wp,lp)
wc=win32gui.WNDCLASS();wc.lpfnWndProc=proc;wc.hInstance=win32api.GetModuleHandle(None);wc.lpszClassName='PendenciasTeste'+uuid.uuid4().hex;wc.hbrBackground=win32con.COLOR_BTNFACE+1
classe=win32gui.RegisterClass(wc)
raiz=win32gui.CreateWindowEx(0,classe,'Sistema de Automação da Justiça - Primeiro Grau',win32con.WS_OVERLAPPEDWINDOW|win32con.WS_VISIBLE,0,0,1100,720,0,0,wc.hInstance,None)
try:
 for titulo in ('Pendências e Prazos do Processo','Pendências Prazos do Processo'):
  dialogo=win32gui.CreateWindowEx(win32con.WS_EX_DLGMODALFRAME,classe,'',win32con.WS_POPUP|win32con.WS_CAPTION|win32con.WS_VISIBLE,200,180,500,310,raiz,0,wc.hInstance,None);dialogs.append(dialogo)
  win32gui.CreateWindowEx(0,'STATIC',titulo,win32con.WS_CHILD|win32con.WS_VISIBLE,0,0,490,32,dialogo,110,wc.hInstance,None)
  win32gui.CreateWindowEx(0,'BUTTON','Confirmar',win32con.WS_CHILD|win32con.WS_VISIBLE|win32con.WS_DISABLED,30,230,100,30,dialogo,102,wc.hInstance,None)
  win32gui.CreateWindowEx(0,'BUTTON','Fechar',win32con.WS_CHILD|win32con.WS_VISIBLE,150,230,100,30,dialogo,101,wc.hInstance,None)
  win32gui.CreateWindowEx(0,'BUTTON','Analisar juntada automática',win32con.WS_CHILD|win32con.WS_VISIBLE|win32con.BS_AUTOCHECKBOX,30,70,350,24,dialogo,103,wc.hInstance,None)
  win32gui.SetForegroundWindow(dialogo);win32gui.SetFocus(dialogo);win32gui.PumpWaitingMessages()
  x=m.principal.Motor(threading.Event(),lambda *args:None);x._dispensar_pendencias=True
  x.aguardar=lambda t:(win32gui.PumpWaitingMessages(),time.sleep(min(t,.05)))
  x.verificar();win32gui.PumpWaitingMessages()
  assert not win32gui.IsWindow(dialogo),'Fechar não fechou o diálogo'
 assert comandos==[101,101],comandos
 print('PASSOU: duas janelas Win32 reais com título interno de 32 px, Enter ignorado, Fechar acionado e nenhum Confirmar/checkbox acionado.')
finally:
 for d in dialogs:
  if win32gui.IsWindow(d):win32gui.DestroyWindow(d)
 if win32gui.IsWindow(raiz):win32gui.DestroyWindow(raiz)
 win32gui.UnregisterClass(classe,wc.hInstance)
