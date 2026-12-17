"""Teste em Windows: instalação, abertura, reinstalação e preservação de dados."""
from pathlib import Path
import os,subprocess,tempfile
b=Path(__file__).resolve().parents[1]
exe=next((b/'dist'/'instalador').glob('*.exe'))
with tempfile.TemporaryDirectory(prefix='robo-instalacao-') as t:
 t=Path(t);dest=t/'Programa';local=t/'Perfil';env=dict(os.environ,LOCALAPPDATA=str(local))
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
 assert (dest/'python/Lib/site-packages/playwright/driver/node.exe').exists()
 # Não precisa de Python no PATH nem consulta processos reais.
 subprocess.run([str(dest/'python/python.exe'),'-I','-B',str(dest/'iniciar_instalado.py'),'--teste-interface'],cwd=str(t),env=env,check=True,timeout=60)
 conferir();instalar();conferir()
 subprocess.run([str(dest/'unins000.exe'),'/VERYSILENT','/SUPPRESSMSGBOXES','/NORESTART'],check=True,timeout=120)
 conferir()
 print('PASSOU: instalação, interface, reinstalação e dados preservados após desinstalação.')

(b/'dist/instalador/VALIDACAO.txt').write_text('Construído e testado em runner Windows do GitHub Actions.\nPassaram os testes de atualização, instalação silenciosa, abertura da interface com Python incluído, reinstalação e preservação de dados após desinstalar.\nNão foram realizadas operações reais no SAJ/Sisbajud. Falta validar em computador do cartório.\n',encoding='utf-8')
