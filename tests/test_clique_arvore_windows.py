"""Clique real em ScrollBar irmã da árvore; somente interface local de teste."""
import sys,threading,time,ctypes,importlib.machinery,importlib.util
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock
if sys.platform!='win32':
 print('IGNORADO: teste nativo requer Windows.')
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
  root=win32gui.CreateWindowEx(0,'STATIC','Sistema de Automacao da Justica - teste local',0x10CF0000,10,10,1000,760,0,0,win32api.GetModuleHandle(None),None)
  page=win32gui.CreateWindowEx(0,'STATIC','Visualizacao de Autos',0x50000000,0,0,980,700,root,0,win32api.GetModuleHandle(None),None)
  combo=win32gui.CreateWindowEx(0,'COMBOBOX','',0x50010003,10,165,217,180,page,0,win32api.GetModuleHandle(None),None)
  cbtexto=ctypes.create_unicode_buffer('Exibir em ordem cronologica')
  api(combo,0x143,0,ctypes.addressof(cbtexto))
  api(combo,0x14E,0,0)
  tree=win32gui.CreateWindowEx(0,'SysTreeView32','',0x50010007,5,190,228,213,page,0,win32api.GetModuleHandle(None),None)
  for i in range(quantidade):
   texto='0000001-00.0000.8.26.0000' if i==0 else 'Documento '+str(i)
   buf=ctypes.create_unicode_buffer(texto);item=ITEM();item.mask=1;item.pszText=ctypes.cast(buf,w.LPWSTR);item.cchTextMax=len(buf)
   ins=INSERT();ins.hParent=ctypes.c_void_p(-65536);ins.hAfter=ctypes.c_void_p(-65534);ins.item=item
   assert api(tree,0x1132,0,ctypes.addressof(ins))
  if quantidade==40:
   rr=win32gui.GetWindowRect(tree);pr=win32gui.GetWindowRect(page)
   scroll=win32gui.CreateWindowEx(0,'SCROLLBAR','',0x50000001,rr[2]-17-pr[0],rr[1]-pr[1],17,rr[3]-rr[1],page,0,win32api.GetModuleHandle(None),None)
   api(scroll,0xE2,0,100)
   win32gui.SetWindowPos(scroll,0,0,0,0,0,0x43)
   h['scroll']=scroll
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
  if quantidade==40:
   dados=m.principal.ler_barra_vertical(h['tree']);pt=((dados['rect'][0]+dados['rect'][2])//2,dados['rect'][1]+(dados['thumb_top']+dados['thumb_bottom'])//2)
   hit=win32gui.WindowFromPoint(pt);print('CONTROLE SEPARADO '+win32gui.GetClassName(hit),flush=True)
   assert hit==h['scroll'] and not win32gui.IsChild(h['tree'],hit)
  x.acoes_integradas=('sigilo','liberacao');x.observador=NS(pid_saj=win32process.GetWindowThreadProcessId(h['root'])[1],janela_consulta=NS(handle=h['root']))
  x.autos_hwnd=None;pg.moveTo(900,100)
  assert x.focar_arvore_antes_de_confirmar_autos()
  assert x.autos_hwnd is None,'O foco inicial não deve marcar autos como confirmados'
  x.autos_hwnd=h['page']
  achado=x.preparar_foco_arvore();assert achado[0]==h['tree']
  assert win32gui.GetWindowText(h['combo'])=='Exibir em ordem cronologica'
  if quantidade==2:
   painel=x.arrastar_documentos_ate_fim()
  else:
   cab=x.localizar_unico('sigilo_lista',tempo=0);assert type(cab.left) is int
   assert x.identificar_arvore_superior()[0]==h['tree']
  print('PASSOU NATIVO: '+('barra' if quantidade==40 else 'primeira linha')+' com ComboBox inicialmente focado, clique fisico, ordenacao intacta e arvore identificada sem depender da imagem.',flush=True)
 finally:parar.set();t.join(5)
