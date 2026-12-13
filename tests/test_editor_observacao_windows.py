"""Colagem intermitente e recuperação com Fechar em janelas nativas, monitor ativo."""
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
 refs={};estado=dict(texto='TEXTO ANTERIOR',salvo='',passos=[],colagens=0,diretas=0,edicoes=0,rodada=0,aberturas=0,alterado=False)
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
   estado['edicoes']+=1;estado['aberturas']+=1;estado['alterado']=False
   refs['campo']=w.CreateWindowEx(k.WS_EX_CLIENTEDGE,'EDIT',estado['texto'],k.WS_CHILD|k.WS_VISIBLE|k.WS_VSCROLL|k.ES_MULTILINE|k.ES_AUTOVSCROLL,200,100,380,180,h,0,inst,None)
   refs['antigo']=w.SetWindowLong(refs['campo'],k.GWL_WNDPROC,campo_proc)
  w.EnableWindow(refs['raiz'],False);w.SetForegroundWindow(h);w.InvalidateRect(h,None,False);w.UpdateWindow(h)
  if tipo=='editor':w.SetFocus(refs['campo'])
 def campo_proc(h,msg,wp,lp):
  if msg in (k.WM_PASTE,0x00C2):
   chave='colagens' if msg==k.WM_PASTE else 'diretas';estado[chave]+=1;registrar()
   if estado['rodada']==3:return 0
   if estado['rodada'] in (2,4) and estado['aberturas']==1 and msg==k.WM_PASTE:return 0
  return w.CallWindowProc(refs['antigo'],h,msg,wp,lp)
 def fechar(h):
  refs['tipos'].pop(h,None);w.DestroyWindow(h);w.EnableWindow(refs['raiz'],True);w.SetForegroundWindow(refs['raiz'])
 def proc(h,msg,wp,lp):
  tipo=refs.get('tipos',{}).get(h)
  if msg==k.WM_COMMAND and tipo=='editor' and lp==refs.get('campo') and (wp>>16)==k.EN_CHANGE:
   estado['alterado']=True;registrar()
  if msg==k.WM_PAINT and tipo:
   dc,ps=w.BeginPaint(h)
   try:
    im=quadro(tipo);ImageWin.Dib(im).draw(dc,(0,0,im.width,im.height))
   finally:w.EndPaint(h,ps)
   return 0
  if msg==k.WM_LBUTTONUP and tipo:
   x,y=lp&0xffff,(lp>>16)&0xffff
   if tipo=='principal':
    if atingiu(tipo,'obs_limpar',x,y):estado['rodada']+=1;estado['aberturas']=0;estado['passos'].append('limpar');registrar();abrir('confirmacao','Confirmação')
    elif atingiu(tipo,'obs_editar',x,y):estado['passos'].append('editar');registrar();abrir('editor','Observação')
   elif tipo=='confirmacao' and atingiu(tipo,'obs_confirmar',x,y):
    estado['passos'].append('confirmar');estado['texto']='';registrar();fechar(h)
   elif tipo=='editor':
    if atingiu(tipo,'obs_salvar',x,y):
     assert estado['alterado'],'Salvar não habilitado pelo EN_CHANGE'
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
      caminho=Path(os.environ['ROBO_TEST_OUTPUT'])/'integrado1374_confirmacao_sem_texto.png'
      if not caminho.exists():motor.supervisor.leitor.capturar(j,caminho)
    return j
   motor.supervisor.leitor.ler=ler_e_registrar
   # Seleção foi validada no ensaio de pixels/teclas da versão anterior.
   # Aqui a reprodução começa com a linha já selecionada e testa todo o restante.
   x.consultar_processo=Mock();x.selecionar_processo=Mock()
   novo='Observação atualizada com ação e conferência.\nSegunda linha preservada.'
   # O campo é deslocado: o antigo ponto calculado pelo título fica fora dele.
   x.nova_pesquisa=Mock()
   pg.moveTo(900,120)
   for rodada in range(1,6):
    antes=json.loads(Path(saida+'.estado').read_text())
    texto=novo+f' Rodada {rodada}.'
    if rodada==3:
     try:x.processar(dict(processo='1500001-00.2026.8.26.0090',status=texto))
     except RuntimeError as exc:assert '3 tentativas' in str(exc),str(exc)
     else:raise AssertionError('texto não conferido não pode ser salvo')
     estado=json.loads(Path(saida+'.estado').read_text())
     assert estado['salvo']==antes['salvo'],estado
     assert estado['passos'][-1]=='editar',estado
     # Recuperação real inicia com o editor aberto, como no log do usuário.
     motor.tela_atual='fluxo';motor.pg=x.pg
     motor.verificar=x.verificar;motor.descartar_autos_fechados=Mock();motor.garantir_fluxo=Mock()
     motor.preparar_proximo_apos_erro=lambda:m.MotorIntegrado.preparar_proximo_apos_erro(motor)
     motor.pausar_indisponibilidade=Mock(side_effect=AssertionError('Não deveria pausar o lote'))
     m.MotorIntegrado.recuperar_apos_erro(motor)
     assert motor._exigir_reconferencia
     assert not motor.supervisor.recuperando
     assert not x.leitor_editor.editor()
     continue
    x.processar(dict(processo='1500001-00.2026.8.26.0090',status=texto))
    estado=json.loads(Path(saida+'.estado').read_text())
    assert estado['salvo'].replace('\r\n','\n')==texto,estado
    esperado=['limpar','confirmar','editar','fechar','editar','salvar','fechar'] if rodada in (2,4) else ['limpar','confirmar','editar','salvar','fechar']
    assert estado['passos'][-len(esperado):]==esperado,estado
   assert x.nova_pesquisa.call_count==5
   assert any('preenchimento direto' in str(ev) for ev in eventos),eventos
   assert any('Editor fechado pelo botão Fechar' in str(ev) for ev in eventos),eventos
   assert not motor.supervisor.catalogados,eventos
   print('PASSOU: 5 edições, campo deslocado já focado, falha de colagem com Fechar→Editar no mesmo processo e escrita Unicode direta com EN_CHANGE, 3 tentativas limitadas sem Salvar na falha persistente, recuperação integrada sem Esc/pausa e próxima edição concluída.')
  finally:filho.terminate();filho.wait(timeout=10)

if __name__=='__main__':
 runtime()
 if '--helper' in sys.argv:helper(sys.argv[-1])
 else:main()
