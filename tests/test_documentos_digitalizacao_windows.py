"""Página Digitalização nativa: adaptação da árvore e Alt+F real, sem SAJ real."""
import sys,time,ctypes,tkinter as tk,importlib.machinery,importlib.util
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock,patch
import win32gui as w,win32api,win32con as k,pyautogui as pg
from pyscreeze import Box
b=Path(__file__).resolve().parents[1];sys.path.insert(0,str(b));loader=importlib.machinery.SourceFileLoader('integrado_documentos_windows',str(b/'robosisbajud_integrado_5func_v1.PY'));spec=importlib.util.spec_from_loader(loader.name,loader);m=importlib.util.module_from_spec(spec);loader.exec_module(m)
win32api.SetCursorPos((950,500));root=tk.Tk();root.title('Sistema de Automação da Justiça — SIMULAÇÃO');root.geometry('1100x740+0+0');root.update()
def aguardar(t):
 limite=time.monotonic()+t
 while time.monotonic()<limite:root.update();time.sleep(.005)
try:
 ctypes.windll.comctl32.InitCommonControls()
 estilo=k.WS_CHILD|k.WS_VISIBLE
 inst=win32api.GetModuleHandle(None);classe=w.WNDCLASS();classe.hInstance=inst;classe.lpszClassName='PaginaDigitalizacaoSimulada1428';classe.lpfnWndProc=w.DefWindowProc;w.RegisterClass(classe)
 pagina=w.CreateWindowEx(0,classe.lpszClassName,'Digitalização de Peças Processuais',estilo,5,35,1000,650,root.winfo_id(),0,inst,None)
 cliente=pagina;root.update();root.focus_force();aguardar(.2)
 label=w.CreateWindowEx(0,'STATIC','Processo',estilo,5,35,70,16,cliente,0,0,None)
 edit=w.CreateWindowEx(0,'EDIT','1500018-07.2019',estilo|k.WS_BORDER,5,55,140,22,cliente,0,0,None)
 tree=w.CreateWindowEx(0,'SysTreeView32','',estilo|k.WS_BORDER,5,145,240,420,cliente,0,0,None)
 contador=[0]
 def fechar(e):contador[0]+=1;w.DestroyWindow(pagina);return 'break'
 root.bind('<Alt-f>',fechar);root.update();root.focus_force();aguardar(.2)
 x=object.__new__(m.MotorIntegrado);x.pg=pg;x.tela_atual='digitalizacao';x.verificar=root.update;x.log=x.etapa=Mock();x.aguardar=aguardar;x.autos_hwnd=None;x.autos_iniciados=False;x._acao_gravacao_incerta=None
 x.localizar_rotulo_processo=Mock(return_value=Box(*((lambda r:(r[0],r[1],r[2]-r[0],r[3]-r[1]))(w.GetWindowRect(label)))))
 # Only image location is replaced; page discovery, HWND, PID and tree detection are real.
 x.saj_disponivel=lambda c:(lambda h:h==pagina or w.IsChild(pagina,h))(w.WindowFromPoint((int(c.left+c.width//2),int(c.top+c.height//2))))
 x.atualizar_processo_apos_peticoes=Mock();x.observador=NS(janela_consulta=None,pid_saj=None)
 x.preparar_documentos_na_digitalizacao({'processo':'1500018-07.2019.8.26.0090'})
 assert x._origem_documentos=='digitalizacao' and x.autos_hwnd==pagina and x.autos_iniciados
 assert x.identificar_arvore_superior_agora()[0]==tree
 x.atualizar_processo_apos_peticoes.assert_called_once()
 x.fechar_digitalizacao()
 assert contador==[1] and not w.IsWindow(pagina) and root.winfo_exists()
 assert x.autos_hwnd is None and x._origem_documentos is None and x.tela_atual=='principal'
 print('PASSOU: Digitalização reconhecida pelo título nativo, árvore real reaproveitada, origem preservada, Alt+F fecha somente a página antes de Observação. Nenhum SAJ real acessado.')
finally:
 try:root.destroy()
 except tk.TclError:pass
