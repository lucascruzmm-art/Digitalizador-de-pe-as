"""Leitura Win32 real de CNJ em três/quatro campos e campo único, sem SAJ real."""
import os,sys
from pathlib import Path

def runtime():
 sys.path.insert(0,os.environ['ROBO_TEST_RUNTIME'])
 from iniciar_portatil import configurar_runtime
 configurar_runtime()
 if os.environ.get('ROBO_TEST_DEPS'):sys.path.insert(0,os.environ['ROBO_TEST_DEPS'])
 sys.path.insert(0,str(Path(__file__).resolve().parents[1]))

def helper(saida,modo):
 import win32gui as w,win32con as k,win32api,json
 inst=win32api.GetModuleHandle(None);n='15000010020268260090'
 root=w.CreateWindow('STATIC','Sistema de Automação da Justiça - Primeiro Grau',k.WS_OVERLAPPEDWINDOW|k.WS_VISIBLE,30,30,1100,700,0,0,inst,None)
 page=w.CreateWindow('STATIC','Visualização de Autos',k.WS_CHILD|k.WS_VISIBLE,10,80,1000,550,root,0,inst,None)
 w.CreateWindow('STATIC','Visualização de Autos',k.WS_CHILD|k.WS_VISIBLE,5,5,220,24,page,0,inst,None)
 partes=[n] if modo=='1' else [n[:7],n[7:9],n[9:13],n[13:]] if modo=='4' else [n[:9],n[9:13],n[13:]]
 if modo=='errado':partes[-1]=partes[-1][:-1]+'1'
 for i,txt in enumerate(partes):w.CreateWindow('EDIT',txt,k.WS_CHILD|k.WS_VISIBLE|k.ES_READONLY,10+i*115,60,110 if modo!='1' else 250,24,page,i+1,inst,None)
 w.SetForegroundWindow(root);w.UpdateWindow(root)
 Path(saida).write_text(json.dumps(dict(pid=os.getpid(),page=page)))
 w.PumpMessages()

def main():
 import json,subprocess,tempfile,time,importlib.machinery,importlib.util
 from types import SimpleNamespace as NS
 from unittest.mock import Mock
 base=Path(__file__).resolve().parents[1];l=importlib.machinery.SourceFileLoader('autos1385',str(base/'robosisbajud_integrado_5func_v1.PY'));s=importlib.util.spec_from_loader(l.name,l);m=importlib.util.module_from_spec(s);l.exec_module(m)
 for modo in ('1','3','4','errado'):
  with tempfile.TemporaryDirectory() as tmp:
   saida=str(Path(tmp)/'win.json');filho=subprocess.Popen([sys.executable,str(Path(__file__).resolve()),'--helper',saida,modo])
   try:
    limite=time.monotonic()+10
    while not Path(saida).exists() and time.monotonic()<limite:time.sleep(.05)
    d=json.loads(Path(saida).read_text());x=object.__new__(m.MotorIntegrado);x.verificar=Mock();x.log=Mock();x.observador=NS(pid_saj=d['pid'])
    resultado=x.reconhecer_autos_pelo_cabecalho({'processo':'1500001-00.2026.8.26.0090'})
    if bool(resultado)!=(modo!='errado'):
     import win32gui as w,win32process as pr
     ativo=w.GetForegroundWindow();dados=[]
     def ver(h,e):
      rect=w.GetWindowRect(h);pt=((rect[0]+rect[2])//2,(rect[1]+rect[3])//2)
      dados.append((h,w.GetWindowText(h),rect,w.IsWindowVisible(h),w.IsWindowEnabled(h),w.WindowFromPoint(pt),w.GetParent(h)))
     w.EnumChildWindows(ativo,ver,None);print('DIAG',ativo,pr.GetWindowThreadProcessId(ativo),d,dados,flush=True)
    assert bool(resultado)==(modo!='errado'),(modo,resultado)
    if resultado:assert resultado[0]==d['page']
    print('PASSOU: campos nativos '+modo,flush=True)
   finally:filho.terminate();filho.wait(timeout=8)

if __name__=='__main__':
 runtime()
 if '--helper' in sys.argv:helper(sys.argv[-2],sys.argv[-1])
 else:main()
