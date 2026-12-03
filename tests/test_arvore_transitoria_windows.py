"""Página já confirmada: só aguarda modal/árvore nativos; não relê cabeçalho nem pixels."""
import sys,time,threading,ctypes,importlib.machinery,importlib.util
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock
if sys.platform!='win32':
 print('IGNORADO: requer Windows.');raise SystemExit(0)
import win32gui,win32process,pyautogui as pg
from ctypes import wintypes as w
ctypes.windll.comctl32.InitCommonControls()
class ITEM(ctypes.Structure):
 _fields_=[('mask',w.UINT),('hItem',ctypes.c_void_p),('state',w.UINT),('stateMask',w.UINT),('pszText',w.LPWSTR),('cchTextMax',ctypes.c_int),('iImage',w.INT),('iSelectedImage',w.INT),('cChildren',w.INT),('lParam',ctypes.c_ssize_t)]
class INSERT(ctypes.Structure):_fields_=[('hParent',ctypes.c_void_p),('hAfter',ctypes.c_void_p),('item',ITEM)]
api=ctypes.windll.user32.SendMessageW;api.argtypes=[w.HWND,w.UINT,ctypes.c_size_t,ctypes.c_ssize_t];api.restype=ctypes.c_ssize_t
loader=importlib.machinery.SourceFileLoader('espera_real',str(Path(__file__).resolve().parents[1]/'robosisbajud_integrado_5func_v1.PY'))
spec=importlib.util.spec_from_loader(loader.name,loader);m=importlib.util.module_from_spec(spec);loader.exec_module(m)
pronto=threading.Event();parar=threading.Event();h={}
def interface():
 root=win32gui.CreateWindowEx(0,'STATIC','Sistema de Automacao da Justica - teste local',0x12CF0000,10,10,1000,760,0,0,0,None)
 page=win32gui.CreateWindowEx(0,'STATIC','Visualizacao de Autos',0x52000000,0,0,980,700,root,0,0,None)
 campo=win32gui.CreateWindowEx(0,'EDIT','1560221-03.2017',0x50800000,5,60,93,22,page,0,0,None)
 foro=win32gui.CreateWindowEx(0,'EDIT','8.26.0090',0x50800000,100,60,55,22,page,0,0,None)
 tree=win32gui.CreateWindowEx(0,'SysTreeView32','',0x50010007,5,190,228,213,page,0,0,None)
 buf=ctypes.create_unicode_buffer('Processo em carregamento');item=ITEM();item.mask=1;item.pszText=ctypes.cast(buf,w.LPWSTR);item.cchTextMax=len(buf)
 ins=INSERT();ins.hParent=ctypes.c_void_p(-65536);ins.hAfter=ctypes.c_void_p(-65534);ins.item=item;api(tree,0x1132,0,ctypes.addressof(ins))
 win32gui.EnableWindow(tree,False)
 modal=win32gui.CreateWindowEx(0,'STATIC','Pendencias e Prazos do Processo - teste',0x10CF0000,250,240,360,200,root,0,0,None)
 win32gui.EnableWindow(root,False);win32gui.SetForegroundWindow(modal)
 h.update(root=root,page=page,tree=tree,inicio=time.monotonic());pronto.set()
 fechou=mudou=habilitou=False
 while not parar.is_set():
  decorrido=time.monotonic()-h['inicio']
  if decorrido>=1 and not fechou:
   win32gui.DestroyWindow(modal);win32gui.EnableWindow(root,True);win32gui.SetForegroundWindow(root);fechou=True
  if decorrido>=1.7 and not mudou:
   win32gui.SetWindowText(campo,'1560221-03.2017');mudou=True
  if decorrido>=2.5 and not habilitou:
   win32gui.EnableWindow(tree,True);win32gui.RedrawWindow(tree,None,None,0x181);habilitou=True
  win32gui.PumpWaitingMessages();time.sleep(.005)
 win32gui.DestroyWindow(root)
t=threading.Thread(target=interface);t.start();assert pronto.wait(10)
try:
 x=object.__new__(m.MotorIntegrado);x.autos_hwnd=h['page'];x.autos_pid_saj=win32process.GetWindowThreadProcessId(h['page'])[1];x.autos_raiz_saj=h['root'];x.observador=NS(pid_saj=x.autos_pid_saj)
 x.verificar=x.etapa=Mock();x.log=lambda s:print(s,flush=True);x.aguardar=time.sleep
 x.pg=NS(screenshot=Mock(side_effect=AssertionError('Não exigir pixels/OCR')),click=Mock(),press=Mock(),hotkey=Mock())
 # O cabeçalho nativo é real; não precisa executar OCR no número antigo.
 x.reconhecer_autos_na_tela=Mock(return_value=None)
 x.reconhecer_autos_pelo_cabecalho=Mock(side_effect=AssertionError('Cabeçalho já confirmado não deve ser exigido novamente'))
 achado=x.identificar_arvore_superior()
 assert achado[0]==h['tree'] and time.monotonic()-h['inicio']>=2.5
 assert not x._arvore_pendente
 x.reconhecer_autos_pelo_cabecalho.assert_not_called()
 x.reconhecer_autos_na_tela.assert_not_called()
 x.aguardar=Mock(side_effect=AssertionError('Árvore já disponível não deve impor espera'))
 assert x.identificar_arvore_superior()==achado
 x.pg.click.assert_not_called();x.pg.press.assert_not_called();x.pg.hotkey.assert_not_called()
 print('PASSOU: modal Win32 e árvore desabilitada aguardados, árvore pronta sem espera; sem releitura de cabeçalho/pixels, cliques ou teclas.',flush=True)
finally:parar.set();t.join(5)
