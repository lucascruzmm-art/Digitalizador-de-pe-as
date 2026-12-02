"""Cria apenas uma árvore local de teste; não acessa o SAJ real."""
import sys,ctypes,importlib.util
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock
if sys.platform != 'win32':
 print('IGNORADO: teste de controle nativo requer Windows.')
 raise SystemExit(0)
import win32gui
from ctypes import wintypes as w
class ICC(ctypes.Structure): _fields_=[('size',w.DWORD),('flags',w.DWORD)]
icc=ICC(ctypes.sizeof(ICC),2);ctypes.windll.comctl32.InitCommonControlsEx(ctypes.byref(icc))
class ITEM(ctypes.Structure):
 _fields_=[('mask',w.UINT),('hItem',ctypes.c_void_p),('state',w.UINT),('stateMask',w.UINT),('pszText',w.LPWSTR),('cchTextMax',ctypes.c_int),('iImage',ctypes.c_int),('iSelectedImage',ctypes.c_int),('cChildren',ctypes.c_int),('lParam',ctypes.c_ssize_t)]
class INSERT(ctypes.Structure):_fields_=[('hParent',ctypes.c_void_p),('hAfter',ctypes.c_void_p),('item',ITEM)]
api=ctypes.windll.user32.SendMessageW;api.argtypes=[w.HWND,w.UINT,ctypes.c_size_t,ctypes.c_ssize_t];api.restype=ctypes.c_ssize_t
class WCLASS(ctypes.Structure):
 _fields_=[('cbSize',w.UINT),('style',w.UINT),('lpfnWndProc',ctypes.c_void_p),('cbClsExtra',ctypes.c_int),('cbWndExtra',ctypes.c_int),('hInstance',w.HANDLE),('hIcon',w.HANDLE),('hCursor',w.HANDLE),('hbrBackground',w.HANDLE),('lpszMenuName',w.LPCWSTR),('lpszClassName',w.LPCWSTR),('hIconSm',w.HANDLE)]
wc=WCLASS();wc.cbSize=ctypes.sizeof(wc)
getclass=ctypes.windll.user32.GetClassInfoExW;getclass.argtypes=[w.HANDLE,w.LPCWSTR,ctypes.POINTER(WCLASS)];getclass.restype=w.BOOL
assert getclass(None,'SysTreeView32',ctypes.byref(wc))
getmodule=ctypes.windll.kernel32.GetModuleHandleW;getmodule.argtypes=[w.LPCWSTR];getmodule.restype=w.HANDLE
wc.hInstance=getmodule(None);wc.style &= ~0x4000;wc.lpszClassName='TSAJTreeTeste'
register=ctypes.windll.user32.RegisterClassExW;register.argtypes=[ctypes.POINTER(WCLASS)];register.restype=w.WORD
assert register(ctypes.byref(wc))
root=win32gui.CreateWindowEx(0,'STATIC','Cadastro de Petições Intermediárias e Incidentes Processuais',0x10CF0000,10,10,600,500,0,0,0,None)
def criar(ordem):
 tree=win32gui.CreateWindowEx(0,'TSAJTreeTeste','',0x50010007,10,10,300,400,root,0,wc.hInstance,None)
 def inserir(pai,texto):
  buf=ctypes.create_unicode_buffer(texto);item=ITEM();item.mask=1;item.pszText=ctypes.cast(buf,w.LPWSTR);item.cchTextMax=len(buf)
  ins=INSERT();ins.hParent=pai;ins.hAfter=ctypes.c_void_p(-65534);ins.item=item
  result=int(api(tree,0x1132,0,ctypes.addressof(ins)));assert result
  return result
 raiz=inserir(ctypes.c_void_p(-65536),'0000001-00.0000.8.26.0000')
 grupo=inserir(raiz,'Peças sigilosas')
 for nome in ordem:
  doc=inserir(grupo,nome)
  inserir(doc,'Página: 1')
 win32gui.UpdateWindow(root)
 return tree

import importlib.machinery
base=Path(__file__).resolve().parents[1]
loader=importlib.machinery.SourceFileLoader('integracao_nativa_teste',str(base/'robosisbajud_integrado_5func_v1.PY'))
spec=importlib.util.spec_from_loader(loader.name,loader);m=importlib.util.module_from_spec(spec);loader.exec_module(m)
x=object.__new__(m.MotorIntegrado)
x.verificar=x.etapa=x.log=Mock();x.pg=NS(size=lambda:(1366,768));x.saj_disponivel=Mock(return_value=True)
x.aguardar=lambda t:None
registro={'processo':'0000001-00.0000.8.26.0000'}
try:
 for nomes in (['Decisão'],['Decisão','Pedido de Penhora On-Line','Pedido de Penhora On-Line']):
  tree=criar(nomes)
  win32gui.SetForegroundWindow(root)
  r=win32gui.GetWindowRect(tree)
  x.localizar_unico=Mock(return_value=NS(left=r[0],top=r[1]-20,width=100,height=20))
  from pywinauto import Desktop
  bruto=Desktop(backend='win32').from_point(int(r[0]+50),int(r[1]+22))
  assert bruto.class_name()=='TSAJTreeTeste'
  assert not callable(getattr(bruto,'roots',None)), 'Teste deve reproduzir o controle genérico do SAJ'
  assert x.ler_grupo_sigiloso_nativo(registro)==nomes
  from pywinauto.controls.common_controls import TreeViewWrapper
  grupo=TreeViewWrapper(tree).roots()[0].children()[0]
  assert grupo.is_expanded(), 'Grupo deve estar aberto após a conferência'
  win32gui.DestroyWindow(tree)
 print('PASSOU: Controle personalizado descoberto como HwndWrapper genérico, grupo expandido e itens lidos de SysTreeView32 real em Windows/Wine, decisão isolada e duas petições repetidas com páginas descendentes.')
finally:win32gui.DestroyWindow(root)
