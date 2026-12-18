"""Código atualizável e dados/calibrações fora do diretório desinstalado."""
from pathlib import Path
import os,sys,shutil,importlib.machinery,importlib.util
RAIZ=Path(__file__).resolve().parent
sys.path.insert(0,str(RAIZ))
from iniciar_portatil import configurar_runtime
configurar_runtime()
dados=Path(os.environ['LOCALAPPDATA'])/'RoboSisbajud'/'Dados'/'Aplicativo'
dados.mkdir(parents=True,exist_ok=True)
for p in (RAIZ/'aplicativo').rglob('*'):
    if not p.is_file() or '__pycache__' in p.parts:continue
    q=dados/p.relative_to(RAIZ/'aplicativo');q.parent.mkdir(parents=True,exist_ok=True)
    substituir=p.suffix.lower() in ('.py','.bat','.md','.txt') or p.name in ('VERSAO.json','ORIGEM.json') or p.relative_to(RAIZ/'aplicativo').parts[0]=='recursos' and p.name in ('robo_sisbajud.png','robo_sisbajud.ico','robo_sisbajud_barras.png','robo_sisbajud_barras.ico','robo_sisbajud_barras_vetorial.png','robo_sisbajud_barras_vetorial.ico')
    if not q.exists() or substituir and q.read_bytes()!=p.read_bytes():
        tmp=q.with_name(q.name+'.atualizando');shutil.copy2(p,tmp);os.replace(tmp,q)
sys.path.insert(0,str(dados));os.chdir(dados)
l=importlib.machinery.SourceFileLoader('robo_instalado',str(dados/'robosisbajud_integrado_5func_v1.PY'));sp=importlib.util.spec_from_loader(l.name,l);m=importlib.util.module_from_spec(sp);l.exec_module(m)
r=m.tk.Tk();app=m.AplicativoVisual(r)
if '--teste-interface' in sys.argv:
    r.update_idletasks()
    if os.environ.get('ROBO_TESTE_PRONTO'):Path(os.environ['ROBO_TESTE_PRONTO']).write_text('pronto',encoding='utf-8')
    r.after(1600,r.destroy)
r.mainloop()
