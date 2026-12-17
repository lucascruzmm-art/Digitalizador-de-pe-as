"""Teste em Windows: instalação, abertura, reinstalação e preservação de dados."""
from pathlib import Path
import os,subprocess,tempfile
b=Path(__file__).resolve().parents[1]
exe=next((b/'dist'/'instalador').glob('*.exe'))
with tempfile.TemporaryDirectory(prefix='robo-instalacao-') as t:
 t=Path(t);dest=t/'Programa';local=t/'Perfil';env=dict(os.environ,LOCALAPPDATA=str(local),ROBO_TESTE_PRONTO=str(t/'pronto.txt'))
 dados=local/'RoboSisbajud'/'Dados'/'Aplicativo';dados.mkdir(parents=True)
 sentinelas={'calibracao_usuario.json':b'{"preservar":true}','historico_usuario.csv':b'nao apagar','imagens_saj/teste_usuario.png':b'calibracao personalizada'}
 for nome,conteudo in sentinelas.items():
  p=dados/nome;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(conteudo)
 def instalar():
  subprocess.run([str(exe),'/VERYSILENT','/SUPPRESSMSGBOXES','/NORESTART','/TASKS=desktopicon','/DIR='+str(dest),'/LOG='+str(t/'instalacao.log')],check=True,timeout=180)
 def conferir():
  for nome,conteudo in sentinelas.items():assert (dados/nome).read_bytes()==conteudo,nome
 instalar()
 assert (dest/'python/python.exe').exists()
 assert (dest/'RoboSisbajud.exe').exists()
 assert (dest/'recursos/robo_sisbajud.ico').exists()
 assert (dest/'python/Lib/site-packages/playwright/driver/node.exe').exists()
 # Não precisa de Python no PATH nem consulta processos reais.
 import time,win32gui
 from PIL import ImageGrab
 processo=subprocess.Popen([str(dest/'RoboSisbajud.exe'),'--teste-interface'],cwd=str(t),env=env)
 limite=time.monotonic()+45;capturado=False
 while processo.poll() is None and time.monotonic()<limite:
  janelas=[]
  win32gui.EnumWindows(lambda h,_:janelas.append(h) if win32gui.IsWindowVisible(h) and win32gui.GetWindowText(h).startswith('Robô Sisbajud TJSP') else None,None)
  if janelas and not capturado and (t/'pronto.txt').exists():
   time.sleep(.25)
   saida=b/'dist/validacao';saida.mkdir(parents=True,exist_ok=True)
   ImageGrab.grab(bbox=win32gui.GetWindowRect(janelas[0])).save(saida/'icone_aplicativo_instalado.png');capturado=True
  time.sleep(.05)
 assert processo.wait(timeout=15)==0
 assert capturado,'Janela do aplicativo compilado não foi capturada.'

 conferir()
 # Reinstalação preserva o destino e os argumentos de um atalho acessível.
 import win32com.client
 from win32com.shell import shell,shellcon
 desktop=Path(shell.SHGetFolderPath(0,shellcon.CSIDL_DESKTOPDIRECTORY,None,0))
 lnk=desktop/'Robô Sisbajud.lnk';wsh=win32com.client.Dispatch('WScript.Shell');link=wsh.CreateShortcut(str(lnk))
 link.TargetPath=str(dest/'python/pythonw.exe');link.Arguments='-I -B "'+str(dest/'iniciar_instalado.py')+'"';link.IconLocation='shell32.dll,0';link.Save()
 antes=(link.TargetPath,link.Arguments)
 instalar();conferir();link=wsh.CreateShortcut(str(lnk))
 assert (link.TargetPath,link.Arguments)==antes
 assert 'robo_sisbajud.ico' in link.IconLocation
 # O executável compilado contém as sete imagens do ícone.
 import win32api,win32con,struct
 h=win32api.LoadLibraryEx(str(dest/'RoboSisbajud.exe'),0,win32con.LOAD_LIBRARY_AS_DATAFILE)
 try:
  grupos=win32api.EnumResourceNames(h,14);dados_icone=win32api.LoadResource(h,14,grupos[0]);n=struct.unpack_from('<H',dados_icone,4)[0]
  tamanhos={dados_icone[6+14*i] or 256 for i in range(n)};assert tamanhos=={16,24,32,48,64,128,256},tamanhos
 finally:win32api.FreeLibrary(h)

 subprocess.run([str(dest/'unins000.exe'),'/VERYSILENT','/SUPPRESSMSGBOXES','/NORESTART'],check=True,timeout=120)
 conferir()
 print('PASSOU: instalação, interface, reinstalação e dados preservados após desinstalação.')

(b/'dist/instalador/VALIDACAO.txt').write_text('Construído e testado em runner Windows do GitHub Actions.\nPassaram os testes de atualização, instalação silenciosa, abertura da interface com Python incluído, reinstalação e preservação de dados após desinstalar.\nNão foram realizadas operações reais no SAJ/Sisbajud. Falta validar em computador do cartório.\n',encoding='utf-8')
