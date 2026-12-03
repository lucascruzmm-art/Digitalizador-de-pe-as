"""Teste local de clique físico com Win32 real; não acessa o SAJ."""
import sys,threading,time,ctypes,importlib.machinery,importlib.util
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock
if sys.platform!='win32':
 print('IGNORADO: teste de clique nativo requer Windows.')
 raise SystemExit(0)
import win32gui,win32api,win32process,pyautogui as pg
from ctypes import wintypes as w
ctypes.windll.comctl32.InitCommonControls()
class ITEM(ctypes.Structure):
 _fields_=[('mask',w.UINT),('hItem',ctypes.c_void_p),('state',w.UINT),('stateMask',w.UINT),('pszText',w.LPWSTR),('cchTextMax',ctypes.c_int),('iImage',ctypes.c_int),('iSelectedImage',ctypes.c_int),('cChildren',ctypes.c_int),('lParam',ctypes.c_ssize_t)]
class INSERT(ctypes.Structure):_fields_=[('hParent',ctypes.c_void_p),('hAfter',ctypes.c_void_p),('item',ITEM)]
api=ctypes.windll.user32.SendMessageW;api.argtypes=[w.HWND,w.UINT,ctypes.c_size_t,ctypes.c_ssize_t];api.restype=ctypes.c_ssize_t
loader=importlib.machinery.SourceFileLoader('teste_clique_real',str(Path(__file__).resolve().parents[1]/'robosisbajud_integrado_5func_v1.PY'))
spec=importlib.util.spec_from_loader(loader.name,loader);m=importlib.util.module_from_spec(spec);loader.exec_module(m)
for quantidade in (2,40):
 pronto=threading.Event();parar=threading.Event();h={}
 def interface():
  root=win32gui.CreateWindowEx(0,'STATIC','Sistema de Automacao da Justica - teste local',0x10CF0000,10,10,1000,760,0,0,0,None)
  page=win32gui.CreateWindowEx(0,'STATIC','Visualizacao de Autos',0x50000000,0,0,980,700,root,0,0,None)
  combo=win32gui.CreateWindowEx(0,'COMBOBOX','',0x50010003,10,165,217,180,page,0,0,None)
  cbtexto=ctypes.create_unicode_buffer('Exibir em ordem cronologica')
  api(combo,0x143,0,ctypes.addressof(cbtexto))
  api(combo,0x14E,0,0)
  tree=win32gui.CreateWindowEx(0,'SysTreeView32','',0x50010007,5,190,228,213,page,0,0,None)
  for i in range(quantidade):
   texto='0000001-00.0000.8.26.0000' if i==0 else 'Documento '+str(i)
   buf=ctypes.create_unicode_buffer(texto);item=ITEM();item.mask=1;item.pszText=ctypes.cast(buf,w.LPWSTR);item.cchTextMax=len(buf)
   ins=INSERT();ins.hParent=ctypes.c_void_p(-65536);ins.hAfter=ctypes.c_void_p(-65534);ins.item=item
   assert api(tree,0x1132,0,ctypes.addressof(ins))
  h.update(root=root,page=page,combo=combo,tree=tree)
  win32gui.SetForegroundWindow(root);win32gui.SetFocus(combo);pronto.set()
  while not parar.is_set():win32gui.PumpWaitingMessages();time.sleep(.005)
  win32gui.DestroyWindow(root)
 t=threading.Thread(target=interface);t.start();assert pronto.wait(10)
 try:
  time.sleep(.3)
  x=object.__new__(m.MotorIntegrado);x.autos_hwnd=h['page'];x.pg=pg
  x.verificar=x.etapa=Mock();x.log=lambda s:print(s,flush=True);x.aguardar=time.sleep
  print('DADOS NATIVOS '+str(m.principal.ler_barra_vertical(h['tree'])),flush=True)
  achado=x.preparar_foco_arvore();assert achado[0]==h['tree']
  assert win32gui.GetWindowText(h['combo'])=='Exibir em ordem cronologica'
  if quantidade==2:
   painel=x.arrastar_documentos_ate_fim()
  else:
   cab=x.localizar_unico('sigilo_lista',tempo=0);assert type(cab.left) is int
   assert x.identificar_arvore_superior()[0]==h['tree']
  print('PASSOU NATIVO: '+('barra' if quantidade==40 else 'primeira linha')+' com ComboBox inicialmente focado, clique fisico, ordenacao intacta e arvore identificada sem depender da imagem.',flush=True)
 finally:parar.set();t.join(5)
