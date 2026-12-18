"""Atualiza apenas IconLocation dos atalhos identificados do robô."""
from pathlib import Path
import os,sys,unicodedata

def atualizar(base,pastas=None):
    import pythoncom
    import win32com.client
    from win32com.shell import shell,shellcon
    base=Path(base).resolve();icone=base/'recursos'/'robo_sisbajud.ico';alterados=[]
    if not icone.is_file():return alterados
    if pastas is None:
        pastas=[]
        for codigo in (shellcon.CSIDL_DESKTOPDIRECTORY,shellcon.CSIDL_COMMON_DESKTOPDIRECTORY,shellcon.CSIDL_PROGRAMS,shellcon.CSIDL_COMMON_PROGRAMS):
            try:pastas.append(Path(shell.SHGetFolderPath(0,codigo,None,0)))
            except Exception:pass
        pastas.append(Path(os.environ.get('APPDATA',''))/'Microsoft/Internet Explorer/Quick Launch/User Pinned/TaskBar')
    alvos={os.path.normcase(str(base/'RoboSisbajud.exe')),os.path.normcase(str(base/'python'/'pythonw.exe'))}
    pythoncom.CoInitialize()
    try:
        wsh=win32com.client.Dispatch('WScript.Shell');vistos=set()
        for pasta in pastas:
            if not Path(pasta).is_dir():continue
            for p in Path(pasta).rglob('*.lnk'):
                if p in vistos:continue
                vistos.add(p)
                try:
                    link=wsh.CreateShortcut(str(p));alvo=link.TargetPath;args=link.Arguments
                    nome=''.join(c for c in unicodedata.normalize('NFD',p.stem).lower() if c.isalnum())
                    legado='robo' in nome and 'sisbajud' in nome and ('iniciar_instalado.py' in args.lower() or 'robosisbajud' in args.lower() or 'robosisbajud' in Path(alvo).stem.lower())
                    proprio=os.path.normcase(alvo) in alvos and (Path(alvo).name.lower()=='robosisbajud.exe' or 'iniciar_instalado.py' in args.lower())
                    if not (proprio or legado):continue
                    fixado='taskbar' in {parte.lower() for parte in p.parts}
                    recurso=base/'recursos'/'robo_sisbajud_barras_vetorial.ico' if fixado else icone
                    link.IconLocation=str(recurso)+',0';link.Save()
                    conferido=wsh.CreateShortcut(str(p))
                    if conferido.TargetPath!=alvo or conferido.Arguments!=args:raise RuntimeError('Destino alterado inesperadamente.')
                    alterados.append(str(p))
                except Exception as exc:print('Atalho não atualizado:',p.name,type(exc).__name__)
        if alterados:shell.SHChangeNotify(shellcon.SHCNE_ASSOCCHANGED,shellcon.SHCNF_IDLIST,None,None)
    finally:pythoncom.CoUninitialize()
    return alterados

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--base',required=True);args=p.parse_args()
    base=Path(args.base);sys.path.insert(0,str(base))
    from iniciar_portatil import configurar_runtime
    configurar_runtime();print('Atalhos atualizados:',len(atualizar(base)))
