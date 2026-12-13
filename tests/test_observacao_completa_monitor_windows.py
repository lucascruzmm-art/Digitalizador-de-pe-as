"""Monitor real e cliques/cópia reais: confirmação desenhada sem texto nativo."""
import os,sys
from pathlib import Path

def runtime():
 sys.path.insert(0,os.environ['ROBO_TEST_RUNTIME'])
 from iniciar_portatil import configurar_runtime
 configurar_runtime()
 if os.environ.get('ROBO_TEST_DEPS'):sys.path.insert(0,os.environ['ROBO_TEST_DEPS'])
 sys.path.insert(0,str(Path(__file__).resolve().parents[1]))

def helper(saida):
 import json,win32gui as w,win32con as k,win32api
 from PIL import Image,ImageWin,ImageDraw
 imagens=Path(__file__).resolve().parents[1]/'imagens_saj'
 refs={};estado=dict(texto='TEXTO ANTERIOR',salvo='',passos=[])
 sprites={n:Image.open(imagens/(n+'.png')).convert('RGB') for n in ('obs_limpar','obs_editar','obs_confirmacao','obs_confirmar','obs_titulo','obs_salvar','obs_fechar')}
 locais={'principal':{'obs_limpar':(50,70),'obs_editar':(120,70)},'confirmacao':{'obs_confirmacao':(20,20),'obs_confirmar':(260,110)},'editor':{'obs_titulo':(20,15),'obs_salvar':(420,310),'obs_fechar':(510,310)}}
 def registrar():Path(saida+'.estado').write_text(json.dumps(estado))
 def quadro(tipo):
  im=Image.new('RGB',(640,380) if tipo!='principal' else (950,580),'white')
  for nome,xy in locais[tipo].items():im.paste(sprites[nome],xy)
  if tipo=='confirmacao':
   ImageDraw.Draw(im).text((20,70),'Confirma a limpeza da observacao?',fill='black')
  return im
 def atingiu(tipo,nome,x,y):
  a,b=locais[tipo][nome];im=sprites[nome];return a<=x<a+im.width and b<=y<b+im.height
 def abrir(tipo,titulo):
  h=w.CreateWindow('SAJ1373_POPUP',titulo,k.WS_POPUP|k.WS_CAPTION|k.WS_SYSMENU|k.WS_VISIBLE,270,170,660,430,refs['raiz'],0,inst,None)
  refs[tipo]=h;refs['tipos'][h]=tipo
  if tipo=='editor':
   refs['campo']=w.CreateWindowEx(k.WS_EX_CLIENTEDGE,'EDIT',estado['texto'],k.WS_CHILD|k.WS_VISIBLE|k.WS_VSCROLL|k.ES_MULTILINE|k.ES_AUTOVSCROLL,20,60,560,220,h,0,inst,None)
  w.EnableWindow(refs['raiz'],False);w.SetForegroundWindow(h);w.InvalidateRect(h,None,False);w.UpdateWindow(h)
 def fechar(h):
  refs['tipos'].pop(h,None);w.DestroyWindow(h);w.EnableWindow(refs['raiz'],True);w.SetForegroundWindow(refs['raiz'])
 def proc(h,msg,wp,lp):
  tipo=refs.get('tipos',{}).get(h)
  if msg==k.WM_PAINT and tipo:
   dc,ps=w.BeginPaint(h)
   try:
    im=quadro(tipo);ImageWin.Dib(im).draw(dc,(0,0,im.width,im.height))
   finally:w.EndPaint(h,ps)
   return 0
  if msg==k.WM_LBUTTONUP and tipo:
   x,y=lp&0xffff,(lp>>16)&0xffff
   if tipo=='principal':
    if atingiu(tipo,'obs_limpar',x,y):estado['passos'].append('limpar');registrar();abrir('confirmacao','Confirmação')
    elif atingiu(tipo,'obs_editar',x,y):estado['passos'].append('editar');registrar();abrir('editor','Observação')
   elif tipo=='confirmacao' and atingiu(tipo,'obs_confirmar',x,y):
    estado['passos'].append('confirmar');estado['texto']='';registrar();fechar(h)
   elif tipo=='editor':
    if atingiu(tipo,'obs_salvar',x,y):
     estado['texto']=w.GetWindowText(refs['campo']);estado['salvo']=estado['texto'];estado['passos'].append('salvar');registrar()
    elif atingiu(tipo,'obs_fechar',x,y):estado['passos'].append('fechar');registrar();fechar(h)
   return 0
  return w.DefWindowProc(h,msg,wp,lp)
 inst=win32api.GetModuleHandle(None)
 for nome in ('SAJ1373_FRAME','SAJ1373_POPUP'):
  c=w.WNDCLASS();c.hInstance=inst;c.lpszClassName=nome;c.lpfnWndProc=proc;c.hbrBackground=k.COLOR_WINDOW+1;w.RegisterClass(c)
 h=w.CreateWindow('SAJ1373_FRAME','Sistema de Automação da Justiça - Primeiro Grau',k.WS_OVERLAPPEDWINDOW|k.WS_VISIBLE,20,20,1000,680,0,0,inst,None)
 refs.update(raiz=h,tipos={h:'principal'});registrar();w.SetForegroundWindow(h);w.InvalidateRect(h,None,False);w.UpdateWindow(h)
 Path(saida).write_text(json.dumps(dict(hwnd=h,pid=os.getpid())))
 w.PumpMessages()

def main():
 import importlib.machinery,importlib.util,json,subprocess,tempfile,time,threading
 from types import SimpleNamespace as NS
 from unittest.mock import Mock
 import pyautogui as pg
 from pywinauto import Desktop
 base=Path(__file__).resolve().parents[1]
 loader=importlib.machinery.SourceFileLoader('fluxocompleto1373',str(base/'robosisbajud_integrado_5func_v1.PY'));spec=importlib.util.spec_from_loader(loader.name,loader);m=importlib.util.module_from_spec(spec);loader.exec_module(m)
 with tempfile.TemporaryDirectory() as tmp:
  saida=str(Path(tmp)/'janela.json');filho=subprocess.Popen([sys.executable,str(Path(__file__).resolve()),'--helper',saida])
  try:
   fim=time.monotonic()+12
   while not Path(saida).is_file() and time.monotonic()<fim:time.sleep(.05)
   d=json.loads(Path(saida).read_text());eventos=[];leituras=[]
   motor=NS(fase='início',registro_corrente={'processo':'1500001-00.2026.8.26.0090'},acao_atual='observacao',autos_hwnd=None,
            _limite_recuperacao=None,conferir_pendencia=Mock(),log=lambda t:eventos.append(('log',t)))
   def evento(tipo,dados):
    eventos.append((tipo,dados))
    if tipo=='fase':
     motor.fase=dados
     if hasattr(motor,'supervisor'):motor.supervisor.ultima_leitura=-1
   x=m.ObservadorIntegrado(threading.Event(),evento);x.integrador=motor;x.pg=m.TecladoProtegido(x.pg)
   x.janela_consulta=Desktop(backend='win32').window(handle=d['hwnd']).wrapper_object();x.pid_saj=d['pid']
   motor.observador=x;motor.supervisor=m.continuidade.Supervisor(motor,Path(tmp)/'ocorrencias')
   motor.conferir_continuidade=motor.supervisor.verificar
   ler=motor.supervisor.leitor.ler
   def ler_e_registrar():
    j=ler()
    if j:
     leituras.append((j.titulo,j.texto,motor.fase))
     if j.titulo=='Confirmação' and os.environ.get('ROBO_TEST_OUTPUT'):
      caminho=Path(os.environ['ROBO_TEST_OUTPUT'])/'integrado1373_confirmacao_sem_texto.png'
      if not caminho.exists():motor.supervisor.leitor.capturar(j,caminho)
    return j
   motor.supervisor.leitor.ler=ler_e_registrar
   # Seleção foi validada no ensaio de pixels/teclas da versão anterior.
   # Aqui a reprodução começa com a linha já selecionada e testa todo o restante.
   x.consultar_processo=Mock();x.selecionar_processo=Mock()
   novo='Observação atualizada com ação e conferência.\nSegunda linha preservada.'
   def proxima():
    estado=json.loads(Path(saida+'.estado').read_text())
    assert estado['salvo'].replace('\r\n','\n')==novo,estado
    assert estado['passos']==['limpar','confirmar','editar','salvar','fechar'],estado
    eventos.append(('proxima','somente após salvar e fechar'))
   x.nova_pesquisa=Mock(side_effect=proxima)
   pg.moveTo(900,120)
   x.processar(dict(processo='1500001-00.2026.8.26.0090',status=novo))
   x.nova_pesquisa.assert_called_once()
   assert any(t=='Confirmação' and texto=='' and fase=='confirmar limpeza' for t,texto,fase in leituras),leituras
   assert not motor.supervisor.catalogados,eventos
   if os.environ.get('ROBO_TEST_OUTPUT'):
    Path(os.environ['ROBO_TEST_OUTPUT'],'integrado1373_fluxo_completo.json').write_text(json.dumps(dict(passos=json.loads(Path(saida+'.estado').read_text())['passos'],confirmacao_sem_texto=True,monitor_ativo=True,texto_completo_conferido=True,proxima_so_apos_salvar=True),indent=2))
   print('PASSOU: monitor ativo com Confirmação sem texto nativo; clique Limpar→Sim→Editar, colagem Unicode/multilinha, leitura real do campo, Salvar→Fechar e próxima pesquisa somente após gravação conferida.')
  finally:filho.terminate();filho.wait(timeout=10)

if __name__=='__main__':
 runtime()
 if '--helper' in sys.argv:helper(sys.argv[-1])
 else:main()
