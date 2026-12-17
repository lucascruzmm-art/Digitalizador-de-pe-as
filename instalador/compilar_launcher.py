from pathlib import Path
import subprocess

def compilar(raiz,pacote):
    raiz=Path(raiz);pacote=Path(pacote);work=raiz/'dist'/'launcher';work.mkdir(parents=True,exist_ok=True)
    vswhere=Path('C:/Program Files (x86)/Microsoft Visual Studio/Installer/vswhere.exe')
    vs=subprocess.check_output([str(vswhere),'-latest','-products','*','-requires','Microsoft.VisualStudio.Component.VC.Tools.x86.x64','-property','installationPath'],text=True).strip()
    if not vs:raise RuntimeError('Compilador Visual C++ não localizado.')
    icone=str(pacote/'recursos'/'robo_sisbajud.ico').replace('\\','\\\\')
    rc=work/'icone.rc';rc.write_text('1 ICON "'+icone+'"\n',encoding='utf-8')
    cmd=work/'compilar.cmd'
    cmd.write_text('\n'.join(['@echo off',f'call "{vs}\\VC\\Auxiliary\\Build\\vcvars64.bat" >nul','if errorlevel 1 exit /b 1',f'rc /nologo /fo "{work / "icone.res"}" "{rc}"','if errorlevel 1 exit /b 1',f'cl /nologo /utf-8 /MT /O2 /EHsc /DUNICODE /D_UNICODE /Fo"{work / "launcher.obj"}" /Fe"{pacote / "RoboSisbajud.exe"}" "{raiz / "instalador" / "launcher.cpp"}" "{work / "icone.res"}" /link /SUBSYSTEM:WINDOWS user32.lib','exit /b %errorlevel%'])+'\n',encoding='utf-8')
    subprocess.run(['cmd.exe','/d','/c',str(cmd)],check=True)
