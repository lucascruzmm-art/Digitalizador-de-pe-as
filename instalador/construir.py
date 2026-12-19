"""Executar em Windows x64 com Python 3.11 e dependências instaladas."""
from pathlib import Path
import shutil,sys,os,subprocess,hashlib
b=Path(__file__).resolve().parents[1];d=b/'dist'/'RoboSisbajud'
if sys.platform!='win32':raise SystemExit('A construção final requer Windows.')
if d.exists():shutil.rmtree(d)
d.mkdir(parents=True)
shutil.copytree(sys.base_prefix,d/'python',ignore=shutil.ignore_patterns('__pycache__','*.pyc','Scripts','Doc','libs','include'))
a=d/'aplicativo';a.mkdir()
for p in b.iterdir():
 if p.name in ('.git','.github','dist','instalador','__pycache__','tests'):continue
 if p.is_dir():shutil.copytree(p,a/p.name,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
 else:shutil.copy2(p,a/p.name)
shutil.copy2(b/'iniciar_instalado.py',d/'iniciar_instalado.py')
# O PNG original é preservado; o ICO é sempre gerado nas sete resoluções.
from gerar_icone import gerar
gerar(b);gerar(b,'robo_sisbajud_barras');shutil.copytree(b/'recursos',d/'recursos')
from compilar_launcher import compilar
compilar(b,d)
# Inicializador de runtime com caminhos locais (Tcl/Tk e pywin32).
(d/'iniciar_portatil.py').write_text('''from pathlib import Path
import sys,os
_handles=[]
def configurar_runtime():
 b=Path(__file__).resolve().parent;p=b/'python';s=p/'Lib'/'site-packages'
 for q in (b,s,s/'win32',s/'win32'/'lib',s/'pywin32_system32'):
  if q.is_dir():sys.path.insert(0,str(q))
 for q in (p,p/'DLLs',s/'pywin32_system32',s/'win32'):
  if q.is_dir():_handles.append(os.add_dll_directory(str(q)))
 os.environ['TCL_LIBRARY']=str(p/'tcl'/'tcl8.6');os.environ['TK_LIBRARY']=str(p/'tcl'/'tk8.6')
''',encoding='utf-8')
# Verificação usa o próprio Python distribuído, sem depender do PATH.
subprocess.run([str(d/'python'/'python.exe'),'-I','-c',"import tkinter,playwright.sync_api,pypdf,cv2,pyautogui,win32gui,pywinauto,openpyxl;print('Runtime completo')"],check=True)
iscc=Path(os.environ.get('ISCC','C:/Program Files (x86)/Inno Setup 6/ISCC.exe'))
subprocess.run([str(iscc),str(b/'instalador'/'RoboSisbajud.iss')],check=True)

saida=b/'dist'/'instalador'
exe=next(saida.glob('*.exe'))
# Metadados públicos gerados do instalador final, sem depender da API do GitHub.
import json
versao=exe.stem.removeprefix('Instalar_Robo_Sisbajud_')
manifesto={'tag_name':'v'+versao,'draft':False,'prerelease':False,'assets':[{'name':exe.name,'browser_download_url':'https://github.com/lucascruzmm-art/Robo-Sisbajud/releases/download/v'+versao+'/'+exe.name,'digest':'sha256:'+hashlib.sha256(exe.read_bytes()).hexdigest(),'size':exe.stat().st_size}]}
(saida/'atualizacao.json').write_text(json.dumps(manifesto,ensure_ascii=False),encoding='utf-8')
(saida/'SHA256SUMS.txt').write_text(hashlib.sha256(exe.read_bytes()).hexdigest()+'  '+exe.name+'\n',encoding='utf-8')
(saida/'LEIA-ME.txt').write_text('Robô Sisbajud — Instalador 1.4.31\n\n1. Execute Instalar_Robo_Sisbajud_1.4.31.exe.\n2. Mantenha a opção de criar atalho na Área de Trabalho.\n3. Abra pelo atalho Robô Sisbajud. Não é necessário instalar Python.\n\nRequer Windows x64, Chrome ou Edge e acesso normal ao SAJ/Sisbajud.\nAs configurações desta instalação sobrevivem às atualizações. Calibrações de uma cópia ZIP anterior não são importadas automaticamente.\n\nAo abrir, o robô consulta versões estáveis aprovadas; clique no número da versão para consultar manualmente. Versões estáveis publicadas são anunciadas automaticamente para instalações que possuem o verificador de atualizações.\n\nO instalador não possui assinatura digital e pode apresentar aviso de editor desconhecido no Windows.\n',encoding='utf-8')

# Relatório solicitado: somente XLSX, distribuído junto à versão no GitHub.
subprocess.run([sys.executable,str(b/'instalador'/'gerar_relatorio_esperas_saj.py'),str(saida/'RELATORIO_ESPERAS_SAJ_1.4.31.xlsx')],check=True)
