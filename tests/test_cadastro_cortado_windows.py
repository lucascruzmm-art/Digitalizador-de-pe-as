"""Cadastro simulado com controles nativos e rodapé abaixo da área útil."""
import sys,os,time,tkinter as tk,importlib.machinery,importlib.util
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock,patch
import win32gui as w,win32api,win32con as k,pyautogui as pg
b=Path(__file__).resolve().parents[1];sys.path.insert(0,str(b));loader=importlib.machinery.SourceFileLoader('integrado_cortado_windows',str(b/'robosisbajud_integrado_5func_v1.PY'));spec=importlib.util.spec_from_loader(loader.name,loader);m=importlib.util.module_from_spec(spec);loader.exec_module(m)
import peticoes_sigilosas.cadastro_adaptativo as c
win32api.SetCursorPos((800,400));root=tk.Tk();root.title('Sistema de Automação da Justiça — SIMULAÇÃO');root.geometry('1000x700+0+0');root.update()
def esperar(t):
 limite=time.monotonic()+t
 while time.monotonic()<limite:root.update();time.sleep(.01)
work=win32api.GetMonitorInfo(win32api.MonitorFromWindow(w.GetAncestor(root.winfo_id(),2),2))['Work']
aux=tk.Toplevel(root);aux.title('Cadastro de Petições Intermediárias e Incidentes Processuais');aux.geometry(f'800x650+100+{max(0,work[3]-430)}');aux.transient(root);aux.update();aux.focus_force();esperar(.2)
h=w.GetAncestor(aux.winfo_id(),2);cliente=aux.winfo_id();contagem={'salvar':0,'fechar':0}
try:
 estilo=k.WS_CHILD|k.WS_VISIBLE
 rotulo=w.CreateWindowEx(0,'STATIC','Nº do protocolo',estilo,360,35,220,16,cliente,0,0,None)
 protocolo=w.CreateWindowEx(0,'EDIT','12345/2026',estilo|k.WS_BORDER|k.ES_AUTOHSCROLL,360,55,220,24,cliente,0,0,None)
 sigilo=w.CreateWindowEx(0,'BUTTON','Sigilo externo',estilo|k.BS_AUTOCHECKBOX,360,180,180,24,cliente,0,0,None)
 salvar=w.CreateWindowEx(0,'BUTTON','&Salvar',estilo|k.BS_PUSHBUTTON,20,590,85,24,cliente,0,0,None)
 fechar=w.CreateWindowEx(0,'BUTTON','&Fechar',estilo|k.BS_PUSHBUTTON,120,590,85,24,cliente,0,0,None)
 def salvar_evento(e):contagem['salvar']+=1;w.EnableWindow(salvar,False);return 'break'
 def fechar_evento(e):contagem['fechar']+=1;aux.destroy();return 'break'
 aux.bind('<Alt-s>',salvar_evento);aux.bind('<Alt-f>',fechar_evento);aux.update();aux.focus_force();esperar(.2)
 x=object.__new__(m.PeticoesIntegradas);x.pid=os.getpid();x.pg=pg;x.verificar=x.log=Mock();x.contexto=Mock(return_value=h);x.aguardar=esperar;x.integrador=NS();x.processo_confirmado=True;x.linha=Mock(return_value='PET1')
 assert x.localizar_cadastro_nativo()==h;assert x.cadastro_cortado(h)
 with patch.object(m.peticoes.Motor,'localizar',return_value=None):
  assert x.localizar('titulo',tempo=0) is not None
 assert x.protocolo()=='nativo:12345/2026'
 w.SendMessage(sigilo,k.BM_SETCHECK,k.BST_CHECKED,0);esperar(.1);assert x.estado_sigilo()[0] is True
 caixa=x.estado_sigilo()[1];pg.click(int(caixa.left+12),int(caixa.top+caixa.height//2));esperar(.15);assert x.estado_sigilo()[0] is False
 aux.focus_force();esperar(.1);x._alvo_salvar_peticao=(x.protocolo(),'PET1')
 assert not c.botao(x,h,'Salvar')[3] and c.botao(x,h,'Salvar')[2]
 assert x.clicar('salvar',pausa=.1)=='atalho';assert contagem['salvar']==1 and not w.IsWindowEnabled(salvar)
 assert x.clicar('fechar',pausa=.1)=='atalho';assert contagem['fechar']==1 and not w.IsWindow(h);assert root.winfo_exists()
 print('PASSOU: protocolo e Sigilo externo nativos; rodapé cortado usa Alt+S/Alt+F reais; fechamento conferido e janela principal preservada. Nenhum SAJ real acessado.')
finally:
 try:root.destroy()
 except tk.TclError:pass
