"""Cliques físicos em comandos nativos locais; não acessa SAJ real."""
import sys
if sys.platform!='win32':
 print('IGNORADO: requer Windows.');raise SystemExit(0)
import ctypes,threading,time,importlib.machinery,importlib.util
from pathlib import Path
from contextlib import nullcontext
from types import SimpleNamespace as NS
from unittest.mock import Mock
import win32gui as w,win32api,win32process,pyautogui as pg
from pyscreeze import Box
loader=importlib.machinery.SourceFileLoader('teste_rodape_real',str(Path(__file__).resolve().parents[1]/'robosisbajud_integrado_5func_v1.PY'))
spec=importlib.util.spec_from_loader(loader.name,loader);m=importlib.util.module_from_spec(spec);loader.exec_module(m)
ctypes.windll.comctl32.InitCommonControls();h={};pronto=threading.Event();parar=threading.Event();cliques=[]
def interface():
 def wnd(hwnd,msg,wp,lp):
  if msg==0x201:
   w.SetFocus(hwnd)
  if msg==0x104 and wp in (ord('L'),ord('F')):
   cliques.append('Alt+'+chr(wp))
   if wp==ord('L'):w.SetWindowText(h['campo'],'')
   else:w.ShowWindow(h['page'],0)
   return 0
  if msg==0x111 and lp in (h.get('salvar'),h.get('limpar')):
   cliques.append(lp)
   if lp==h.get('salvar'):w.EnableWindow(lp,False)
   else:w.SetWindowText(h['campo'],'')
   return 0
  return w.DefWindowProc(hwnd,msg,wp,lp)
 inst=win32api.GetModuleHandle(None);cls=w.WNDCLASS();cls.hInstance=inst;cls.lpszClassName='RodapeLocal1390';cls.lpfnWndProc=wnd;w.RegisterClass(cls)
 root=w.CreateWindowEx(0,cls.lpszClassName,'SAJ - teste local',0x10CF0000,20,20,1050,740,0,0,inst,None)
 page=w.CreateWindowEx(0,cls.lpszClassName,'Visualizacao de Autos',0x50000000,0,0,1000,650,root,0,inst,None)
 tree=w.CreateWindowEx(0,'SysTreeView32','',0x50010007,5,180,225,360,page,0,inst,None)
 campo=w.CreateWindowEx(0,'EDIT','1500001-002026',0x50810000,10,65,170,22,page,0,inst,None)
 limpar=w.CreateWindowEx(0,'BUTTON','Limpar',0x50010000,60,615,65,25,page,0,inst,None)
 salvar=w.CreateWindowEx(0,'BUTTON','Salvar',0x50010000,140,615,65,25,page,0,inst,None)
 h.update(root=root,page=page,tree=tree,campo=campo,limpar=limpar,salvar=salvar)
 w.SetForegroundWindow(root);pronto.set()
 while not parar.is_set():w.PumpWaitingMessages();time.sleep(.005)
 w.DestroyWindow(root)
t=threading.Thread(target=interface);t.start();assert pronto.wait(10)
try:
 time.sleep(.4);pg.moveTo(900,500)
 x=object.__new__(m.MotorIntegrado);x.autos_hwnd=h['page'];x.tela_atual='autos';x.pg=pg
 x.verificar=x.etapa=Mock();x.log=print;x.aguardar=time.sleep
 x.supervisor=NS(prazo=lambda *args:nullcontext(),leitor=NS(ler=Mock(return_value=None)))
 x.autos_iniciados=True
 assert x.lista_liberadas_ocupa_painel(),'Árvore ampliada confirma ausência sem imagem de Digitalização'
 x.localizar_rotulo_processo=lambda **kw:Box(10,90,40,10)
 x.verificar_campo_limpo_visual=lambda rotulo:w.GetWindowText(h['campo'])==''
 x.limpar_para_proximo();assert w.GetWindowText(h['campo'])=='' and cliques==[h['limpar']]
 p=object.__new__(m.PeticoesIntegradas);p.integrador=NS();p.pid=win32process.GetWindowThreadProcessId(h['root'])[1]
 p.contexto=lambda *args:h['root'];p.verificar=Mock();p.localizar_cadastro_nativo=lambda:h['page']
 p.pg=pg;p.log=print;p.aguardar=time.sleep;p.linha=lambda:'peticao:1';p.protocolo=lambda *args:'protocolo-a';p.estado_sigilo=lambda *args:(False,None)
 p.aguardar_saj_apos_salvar=lambda:time.sleep(.25)
 p.salvar('protocolo-a')
 assert cliques==[h['limpar'],h['salvar']] and not w.IsWindowEnabled(h['salvar'])
 w.SetWindowText(h['campo'],'1500002-002026')
 m.navegacao.limpar_autos(x);time.sleep(.2)
 assert w.GetWindowText(h['campo'])=='' and cliques[-1]=='Alt+L'
 m.navegacao.fechar_pagina(x,h['page'])
 assert not w.IsWindowVisible(h['page']) and w.IsWindowVisible(h['root']) and cliques[-1]=='Alt+F'
 print('PASSOU NATIVO: Alt+L limpa e Alt+F fecha só a página auxiliar; árvore ampliada sem liberação, Limpar físico esvazia o campo, Salvar físico sem imagem desabilita o botão e confirma a gravação simulada.',flush=True)
finally:parar.set();t.join(5)
