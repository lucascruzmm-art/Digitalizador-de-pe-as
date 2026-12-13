"""Rodapé e Nova pesquisa Win32, com fonte distinta, em outro processo."""
import os,sys
from pathlib import Path

def runtime():
 sys.path.insert(0,os.environ['ROBO_TEST_RUNTIME'])
 from iniciar_portatil import configurar_runtime
 configurar_runtime()
 if os.environ.get('ROBO_TEST_DEPS'):sys.path.insert(0,os.environ['ROBO_TEST_DEPS'])
 sys.path.insert(0,str(Path(__file__).resolve().parents[1]))

def helper(saida):
 import json,win32gui as w,win32con as k,win32api,win32ui
 contador=[0];alvos={}
 def proc(h,msg,wp,lp):
  if msg==k.WM_COMMAND and (wp & 0xffff)==100:
   contador[0]+=1;Path(saida+'.cliques').write_text(str(contador[0]));w.SetWindowText(alvos['rodape'],'Mostrando 0 de 0');return 0
  if msg==k.WM_APP+1:w.SetWindowText(alvos['rodape'],'Mostrando 1 de 10');return 0
  if msg==k.WM_APP+2:w.SetWindowText(alvos['rodape'],'Mostrando 1 de 1');return 0
  return w.DefWindowProc(h,msg,wp,lp)
 inst=win32api.GetModuleHandle(None);wc=w.WNDCLASS();wc.hInstance=inst;wc.lpszClassName='SAJ_TEST_FLUXO';wc.lpfnWndProc=proc;w.RegisterClass(wc)
 h=w.CreateWindow('SAJ_TEST_FLUXO','SAJ - Fluxo de Trabalho - TESTE',k.WS_OVERLAPPEDWINDOW|k.WS_VISIBLE,20,20,1050,680,0,0,inst,None)
 # Um segundo Nova Pesquisa em outra janela do mesmo processo não é alvo da pesquisa ativa.
 outro=w.CreateWindow('STATIC','Outro painel',k.WS_OVERLAPPEDWINDOW|k.WS_VISIBLE,1100,100,400,300,0,0,inst,None)
 w.CreateWindow('BUTTON','Nova Pesquisa',k.WS_CHILD|k.WS_VISIBLE,30,50,160,30,outro,100,inst,None)
 rodape=w.CreateWindow('STATIC','Mostrando 1 de 1',k.WS_CHILD|k.WS_VISIBLE,330,300,240,40,h,0,inst,None)
 fonte=win32ui.CreateFont({'name':'Segoe UI','height':-22});w.SendMessage(rodape,k.WM_SETFONT,fonte.GetSafeHandle(),1)
 nova=w.CreateWindow('BUTTON','&Nova Pesquisa',k.WS_CHILD|k.WS_VISIBLE,30,540,180,35,h,100,inst,None)
 # A mesma expressão num campo editável não comprova contagem.
 w.CreateWindow('EDIT','Mostrando 1 de 1',k.WS_CHILD|k.WS_VISIBLE,30,60,200,30,h,0,inst,None)
 alvos['rodape']=rodape;w.SetForegroundWindow(h)
 Path(saida).write_text(json.dumps(dict(hwnd=h,pid=os.getpid(),rodape=rodape,nova=nova)))
 w.PumpMessages()

def main():
 import importlib.machinery,importlib.util,json,subprocess,tempfile,time
 from unittest.mock import Mock
 import win32gui as w,win32con as k,pyautogui as pg
 from pywinauto import Desktop
 from pyscreeze import Box
 base=Path(__file__).resolve().parents[1]
 loader=importlib.machinery.SourceFileLoader('fluxow1370',str(base/'robosisbajud_integrado_5func_v1.PY'));spec=importlib.util.spec_from_loader(loader.name,loader);m=importlib.util.module_from_spec(spec);loader.exec_module(m)
 with tempfile.TemporaryDirectory() as tmp:
  saida=str(Path(tmp)/'janela.json');filho=subprocess.Popen([sys.executable,str(Path(__file__).resolve()),'--helper',saida])
  try:
   limite=time.monotonic()+12
   while not Path(saida).is_file() and time.monotonic()<limite:time.sleep(.05)
   dado=json.loads(Path(saida).read_text());x=object.__new__(m.ObservadorIntegrado)
   x.janela_consulta=Desktop(backend='win32').window(handle=dado['hwnd']).wrapper_object();x.pid_saj=dado['pid']
   x.verificar=Mock();x.verificar_foco_consulta=lambda:x.leitor_consulta().conferir(x.janela_consulta)
   x.log=print;x.aguardar=lambda n:time.sleep(min(n,.1));x.pg=pg
   x.ler_ocr_consulta=Mock(side_effect=AssertionError('Texto nativo dispensa OCR'))
   x.alvos_imagem_consulta=Mock(side_effect=AssertionError('Não depender da imagem antiga'))
   x._ultima_caixa_resultado=Box(360,220,14,14)
   rodape=x.localizar('obs_rodape',tempo=0);assert rodape.top<700*.65
   assert x.localizar('obs_nova',tempo=0).left<300
   w.PostMessage(dado['hwnd'],k.WM_APP+1,0,0);time.sleep(.1)
   assert x.localizar('obs_rodape',tempo=0,opcional=True) is None
   w.PostMessage(dado['hwnd'],k.WM_APP+2,0,0);time.sleep(.1)
   assert x.localizar('obs_rodape',tempo=0) is not None
   pg.moveTo(300,100)
   x.clicar('obs_nova',pausa=.1)
   limite=time.monotonic()+4
   while not Path(saida+'.cliques').is_file() and time.monotonic()<limite:time.sleep(.05)
   assert Path(saida+'.cliques').read_text()=='1'
   assert x.localizar('obs_rodape',tempo=0,opcional=True) is None
   print('PASSOU: Windows nativo com fonte 22, rodapé acima de 65%, campo editável rejeitado, 1 de 10/0 de 0 bloqueados e clique Nova Pesquisa na janela ativa com duplicata em outra janela.')
  finally:filho.terminate();filho.wait(timeout=10)
 # Verifica os cliques reais da interface do robô, sem acionar SAJ/Sisbajud.
 import tkinter as tk
 m.controle_execucao.posicao_mouse=lambda:(300,300)
 root=tk.Tk();a=m.AplicativoVisual(root)
 try:
  root.geometry('1280x720');root.update()
  for v in a.acoes_vars.values():v.set(False)
  for grupo in a.subopcoes_vars:
   for v in a.subopcoes_vars[grupo].values():v.set(False)
   a.sincronizar_grupo(grupo)
  a.titulos_grupos['observacao'].event_generate('<Button-1>');root.update()
  assert a.opcoes_execucao()==('observacao',),a.opcoes_execucao()
  assert not a.acoes_vars['liberacao'].get()
  a.caixas_acoes_interface['observacao'].invoke();a.caixas_acoes_interface['liberacao'].invoke();root.update()
  assert a.opcoes_execucao()==('liberacao',)
  a.caixas_acoes_interface['observacao'].invoke();root.update()
  assert a.opcoes_execucao()==('liberacao','observacao')
  print('PASSOU: Alterar observação, Liberar peças e combinação mantêm as caixas e funções correspondentes.')
 finally:
  for task in root.tk.call('after','info'):root.after_cancel(task)
  root.destroy()

if __name__=='__main__':
 runtime()
 if '--helper' in sys.argv:helper(sys.argv[-1])
 else:main()
