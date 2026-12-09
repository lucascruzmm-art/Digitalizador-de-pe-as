"""SAJ simulado: painel interno só aceita Enter depois do clique no título."""
import importlib.machinery,importlib.util,threading,time,uuid
from pathlib import Path
import win32gui,win32con,win32api
b=Path(__file__).resolve().parents[1]
loader=importlib.machinery.SourceFileLoader('ativacao1332_windows',str(b/'robosisbajud_integrado_5func_v1.PY'))
spec=importlib.util.spec_from_loader(loader.name,loader);m=importlib.util.module_from_spec(spec);loader.exec_module(m)
eventos=[];estado={'clicado':False};painel=[None]
def proc(hwnd,msg,wp,lp):
 if msg==win32con.WM_COMMAND:
  ident=wp&0xffff
  if ident==110:
   eventos.append('titulo');estado['clicado']=True;win32gui.SetFocus(hwnd);return 0
  eventos.append(ident)
 if msg==win32con.WM_KEYDOWN and wp==win32con.VK_RETURN:
  if hwnd==painel[0] and estado['clicado']:
   eventos.append('enter');win32gui.DestroyWindow(hwnd);return 0
 return win32gui.DefWindowProc(hwnd,msg,wp,lp)
wc=win32gui.WNDCLASS();wc.lpfnWndProc=proc;wc.hInstance=win32api.GetModuleHandle(None);wc.lpszClassName='AtivarTitulo'+uuid.uuid4().hex;wc.hbrBackground=win32con.COLOR_BTNFACE+1
classe=win32gui.RegisterClass(wc)
raiz=win32gui.CreateWindowEx(0,classe,'SAJ/PG5 - Digitalização de Peças',win32con.WS_OVERLAPPEDWINDOW|win32con.WS_VISIBLE,0,0,1100,720,0,0,wc.hInstance,None)
try:
 painel[0]=win32gui.CreateWindowEx(0,classe,'',win32con.WS_CHILD|win32con.WS_VISIBLE,200,180,500,310,raiz,0,wc.hInstance,None)
 titulo=win32gui.CreateWindowEx(0,'STATIC','Pendências e Prazos do Processo',win32con.WS_CHILD|win32con.WS_VISIBLE|win32con.SS_NOTIFY,0,0,490,32,painel[0],110,wc.hInstance,None)
 win32gui.CreateWindowEx(0,'BUTTON','Confirmar',win32con.WS_CHILD|win32con.WS_VISIBLE|win32con.WS_DISABLED,30,230,100,30,painel[0],102,wc.hInstance,None)
 win32gui.CreateWindowEx(0,'BUTTON','Analisar juntada automática',win32con.WS_CHILD|win32con.WS_VISIBLE|win32con.BS_AUTOCHECKBOX,30,70,350,24,painel[0],103,wc.hInstance,None)
 win32gui.SetForegroundWindow(raiz);win32gui.SetFocus(raiz);win32gui.PumpWaitingMessages()
 x=m.principal.Motor(threading.Event(),lambda *args:None);x._dispensar_pendencias=True
 x.aguardar=lambda t:(win32gui.PumpWaitingMessages(),time.sleep(min(t,.05)))
 # A localização foi testada com a imagem distribuída em teste separado.
 # Aqui as coordenadas são do controle real, para isolar a ativação do Windows.
 def posicao():
  if not win32gui.IsWindow(painel[0]):return None
  e,t,d,b=win32gui.GetWindowRect(titulo);return ((e+d)//2,(t+b)//2)
 x.localizar_titulo_pendencias_para_ativar=posicao
 x.verificar();win32gui.PumpWaitingMessages()
 assert eventos==['titulo','enter'],eventos
 assert not win32gui.IsWindow(painel[0])
 print('PASSOU: painel Win32 com foco inicial fora; clique real no título precedeu Enter e fechamento. Nenhum Confirmar ou checkbox acionado.')
finally:
 if painel[0] and win32gui.IsWindow(painel[0]):win32gui.DestroyWindow(painel[0])
 if win32gui.IsWindow(raiz):win32gui.DestroyWindow(raiz)
 win32gui.UnregisterClass(classe,wc.hInstance)
