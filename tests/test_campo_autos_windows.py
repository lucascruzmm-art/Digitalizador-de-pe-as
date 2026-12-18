"""Primeira caixa nativa: foco, preenchimento e campo vazio em janela simulada."""
import sys,time,os,tkinter as tk,importlib.machinery,importlib.util
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock
import win32gui as w,win32con as c,win32api,pyautogui as pg
from pyscreeze import Box
b=Path(__file__).resolve().parents[1];sys.path.insert(0,str(b));loader=importlib.machinery.SourceFileLoader('integrado_campo_windows',str(b/'robosisbajud_integrado_5func_v1.PY'));spec=importlib.util.spec_from_loader(loader.name,loader);m=importlib.util.module_from_spec(spec);loader.exec_module(m)
win32api.SetCursorPos((800,600));root=tk.Tk();root.title('Visualização de Autos — SIMULAÇÃO');root.geometry('600x320+250+180');root.update();root.focus_force();root.update();h=w.GetAncestor(root.winfo_id(),2);cliente=root.winfo_id()
def esperar(t):
 limite=time.monotonic()+t
 while time.monotonic()<limite:root.update();time.sleep(.01)
try:
 estilo=c.WS_CHILD|c.WS_VISIBLE
 rotulo=w.CreateWindowEx(0,'STATIC','Processo',estilo,4,70,250,16,cliente,0,0,None)
 campo=w.CreateWindowEx(0,'EDIT','',estilo|c.WS_BORDER|c.WS_TABSTOP|c.ES_AUTOHSCROLL,4,92,96,24,cliente,0,0,None)
 foro=w.CreateWindowEx(0,'EDIT','8.26.0090',estilo|c.WS_BORDER|c.WS_TABSTOP|c.ES_AUTOHSCROLL,110,92,96,24,cliente,0,0,None)
 esperar(.2);l,t,r,b=w.GetWindowRect(rotulo);ancora=Box(l,t,40,b-t)
 x=object.__new__(m.MotorIntegrado);x.pg=pg;x.tela_atual='autos';x.autos_hwnd=h;x.verificar=x.log=x.etapa=Mock();x.aguardar=esperar;x.saj_disponivel=Mock(return_value=True);x.localizar_rotulo_processo=Mock(return_value=ancora)
 achado=x.localizar_campo_processo_autos(ancora);print('DIAGNOSTICO',{'campo':w.GetWindowRect(campo),'rotulo':tuple(ancora),'ativo':w.GetForegroundWindow(),'janela':h,'achado':achado});assert achado and tuple(achado)==tuple((lambda q:(q[0],q[1],q[2]-q[0],q[3]-q[1]))(w.GetWindowRect(campo)))
 x.clicar_campo_processo();pg.write('15000180720198260090',interval=.01);esperar(.15)
 assert w.GetWindowText(campo)=='15000180720198260090';assert w.GetWindowText(foro)=='8.26.0090'
 assert x.verificar_campo_limpo_visual(ancora) is False
 w.SetWindowText(campo,'');esperar(.2)
 assert x.verificar_campo_limpo_visual(ancora) is True
 print('PASSOU: caixa Processo nativa preenchida e limpeza conferida; foro preservado; nenhum SAJ real acessado.')
finally:root.destroy()
