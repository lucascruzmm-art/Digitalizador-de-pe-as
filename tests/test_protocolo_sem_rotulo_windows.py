"""Cadastro nativo sem HWND de rótulo: ler protocolo, desmarcar e salvar uma vez."""
import sys,os,time,ctypes,tkinter as tk,importlib.machinery,importlib.util
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock
import win32gui as w,win32api,win32con as k,pyautogui as pg
b=Path(__file__).resolve().parents[1];sys.path.insert(0,str(b));loader=importlib.machinery.SourceFileLoader('protocolo_sem_rotulo_windows',str(b/'robosisbajud_integrado_5func_v1.PY'));spec=importlib.util.spec_from_loader(loader.name,loader);m=importlib.util.module_from_spec(spec);loader.exec_module(m)
ctypes.windll.comctl32.InitCommonControls();win32api.SetCursorPos((950,700));root=tk.Tk();root.title('Sistema de Automação da Justiça — SIMULAÇÃO');root.geometry('1050x760+0+0');root.update()
def esperar(t):
 limite=time.monotonic()+t
 while time.monotonic()<limite:root.update();time.sleep(.005)
h={};contagem={'sigilo':0,'salvar':0}
def wnd(hwnd,msg,wp,lp):
 if msg==0x111 and lp==h.get('salvar'):
  contagem['salvar']+=1;w.EnableWindow(h['salvar'],False)
 if msg==0x111 and lp==h.get('sigilo'):contagem['sigilo']+=1
 return w.DefWindowProc(hwnd,msg,wp,lp)
try:
 inst=win32api.GetModuleHandle(None);cls=w.WNDCLASS();cls.hInstance=inst;cls.lpszClassName='CadastroSemRotulo1431';cls.lpfnWndProc=wnd;w.RegisterClass(cls)
 estilo=k.WS_CHILD|k.WS_VISIBLE
 pagina=w.CreateWindowEx(0,cls.lpszClassName,'Cadastro de Petições Intermediárias e Incidentes Processuais',estilo,20,20,960,650,root.winfo_id(),0,inst,None)
 arvore=w.CreateWindowEx(0,'SysTreeView32','',estilo|k.WS_BORDER,10,120,300,430,pagina,0,0,None)
 # Deliberately no STATIC/LABEL with the caption Nº do protocolo.
 protocolo=w.CreateWindowEx(0,'EDIT','WEFM.24.70201517-6',estilo|k.WS_BORDER,360,130,240,24,pagina,0,0,None)
 if '--texto-inacessivel' in sys.argv:
  def sem_texto(hwnd,msg,wp,lp):
   if msg in (0x000D,0x000E):return 0
   return w.CallWindowProc(procedimento_original,hwnd,msg,wp,lp)
  procedimento_original=w.SetWindowLong(protocolo,k.GWL_WNDPROC,sem_texto)
  assert w.GetWindowText(protocolo)==''
 h['sigilo']=w.CreateWindowEx(0,'BUTTON','Sigilo externo',estilo|k.BS_AUTOCHECKBOX,360,430,115,24,pagina,0,0,None)
 h['salvar']=w.CreateWindowEx(0,'BUTTON','&Salvar',estilo|k.BS_PUSHBUTTON,15,610,80,24,pagina,0,0,None)
 w.SendMessage(h['sigilo'],k.BM_SETCHECK,k.BST_CHECKED,0);root.update();root.focus_force();esperar(.2)
 x=object.__new__(m.PeticoesIntegradas);x.pid=os.getpid();x.pg=pg;x.contexto=Mock(return_value=w.GetAncestor(root.winfo_id(),2));x.verificar=root.update;x.aguardar=esperar;x.log=Mock();x.layout={};x.ancora=None;x.arvore_nativa=arvore;x.processo_confirmado=True;x.linha=Mock(return_value='PET1');x.integrador=NS(etapa=Mock());x.registro={}
 x.itens_nativos=['PET1'];x.conferidas=x.salvas=x.nao_identificadas=0;x.registrar=Mock();x.atualizar_lista_apos_salvar=Mock();x.aguardar_saj_apos_salvar=Mock()
 assert (x.protocolo().startswith('visual-campo:') if '--texto-inacessivel' in sys.argv else x.protocolo()=='nativo:WEFM.24.70201517-6')
 x.processar_item(1,'PET1')
 assert w.SendMessage(h['sigilo'],k.BM_GETCHECK,0,0)==k.BST_UNCHECKED
 assert x.salvas==1 and x.conferidas==1 and x.nao_identificadas==0
 assert contagem=={'sigilo':1,'salvar':1},contagem
 assert not w.IsWindowEnabled(h['salvar'])
 if '--duas-peticoes' in sys.argv:
  x.itens_nativos.append('PET2');x.linha.return_value='PET2'
  w.SetWindowText(protocolo,'WEFM.24.70200918-4')
  w.EnableWindow(h['salvar'],True);w.SendMessage(h['sigilo'],k.BM_SETCHECK,k.BST_CHECKED,0);esperar(.1)
  x.processar_item(2,'PET2')
  assert w.SendMessage(h['sigilo'],k.BM_GETCHECK,0,0)==k.BST_UNCHECKED
  assert (x.salvas,x.conferidas,x.nao_identificadas)==(2,2,0)
  assert contagem=={'sigilo':2,'salvar':2},contagem
  print('PASSOU: segunda petição também desmarcada, salva uma única vez e reconferida após o primeiro salvamento.')
 print('PASSOU: protocolo real de Edit sem HWND do rótulo, caixa desmarcada por clique real, Salvar acionado uma vez e reconferência preservada. Nenhum SAJ real acessado.')
finally:root.destroy()
