"""Executar em Windows x64 com Python 3.11 e dependências instaladas."""
from pathlib import Path
import shutil,sys,os,subprocess,json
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
