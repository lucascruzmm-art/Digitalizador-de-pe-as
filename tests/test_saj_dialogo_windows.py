"""Mensagens reais Win32 em processo separado; nenhum SAJ real é aberto."""
import os
from pathlib import Path
import sys

def runtime():
    sys.path.insert(0,os.environ['ROBO_TEST_RUNTIME'])
    from iniciar_portatil import configurar_runtime
    configurar_runtime()
    if os.environ.get('ROBO_TEST_DEPS'):sys.path.insert(0,os.environ['ROBO_TEST_DEPS'])
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))

def helper(saida):
    import json,win32api,win32con,win32gui as w
    def proc(h,msg,wp,lp):
        if msg==win32con.WM_COMMAND and (wp & 0xffff)==100:
            Path(saida+'.clicado').write_text('OK')
            w.DestroyWindow(h)
            return 0
        if msg==win32con.WM_DESTROY:
            return 0
        return w.DefWindowProc(h,msg,wp,lp)
    inst=win32api.GetModuleHandle(None)
    c=w.WNDCLASS();c.hInstance=inst;c.lpszClassName='TMESSAGEDLG';c.lpfnWndProc=proc
    w.RegisterClass(c)
    main=w.CreateWindow('STATIC','SAJ - Sistema de Automação da Justiça',win32con.WS_OVERLAPPEDWINDOW|win32con.WS_VISIBLE,40,40,1000,650,0,0,inst,None)
    dialog=w.CreateWindow('TMESSAGEDLG','SAJ',win32con.WS_POPUP|win32con.WS_CAPTION|win32con.WS_VISIBLE,260,180,600,230,main,0,inst,None)
    w.CreateWindow('STATIC','Erro temporário ao consultar o processo.',win32con.WS_CHILD|win32con.WS_VISIBLE,20,40,550,40,dialog,0,inst,None)
    button=w.CreateWindow('BUTTON','OK',win32con.WS_CHILD|win32con.WS_VISIBLE|win32con.BS_DEFPUSHBUTTON,450,130,100,30,dialog,100,inst,None)
    w.EnableWindow(main,False);w.SetForegroundWindow(dialog)
    Path(saida).write_text(json.dumps({'pid':os.getpid(),'dialog':dialog,'button':button}))
    w.PumpMessages()

def main():
    import json,subprocess,tempfile,time,win32gui as w
    from types import SimpleNamespace as NS
    import saj_continuidade as c
    with tempfile.TemporaryDirectory() as tmp:
        arquivo=str(Path(tmp)/'janela.json')
        filho=subprocess.Popen([sys.executable,str(Path(__file__).resolve()),'--helper',arquivo])
        try:
            limite=time.monotonic()+12
            while not Path(arquivo).is_file() and time.monotonic()<limite:time.sleep(.05)
            dado=json.loads(Path(arquivo).read_text())
            motor=NS(observador=NS(pid_saj=dado['pid']),autos_hwnd=None)
            leitor=c.LeitorWindows(motor)
            janela=leitor.ler()
            assert janela and janela.hwnd==dado['dialog'],janela
            assert 'Erro temporário' in janela.texto,janela
            assert c.classificar(janela)=='tecnica'
            botao=c.botao_dispensa(janela,'tecnica')
            assert botao and botao.hwnd==dado['button']
            captura=Path(os.environ.get('ROBO_TEST_OUTPUT',tmp))/'integrado1369_dialogo.png'
            leitor.capturar(janela,captura)
            assert captura.is_file()
            assert leitor.dispensar(janela,botao)
            limite=time.monotonic()+5
            while w.IsWindow(dado['dialog']) and time.monotonic()<limite:time.sleep(.05)
            assert not w.IsWindow(dado['dialog'])
            assert Path(arquivo+'.clicado').read_text()=='OK'
            # Janela do robô (outro PID) nunca é considerada como modal do SAJ.
            import tkinter as tk
            root=tk.Tk();root.title('Outro programa');root.update();root.focus_force();root.update()
            assert leitor.ler() is None
            root.destroy()
            print('PASSOU: diálogo Win32 de outro processo SAJ: título, mensagem, botão OK, captura, BM_CLICK e fechamento confirmados; janela alheia ignorada.')
        finally:
            filho.terminate();filho.wait(timeout=10)

if __name__=='__main__':
    runtime()
    if '--helper' in sys.argv:helper(sys.argv[-1])
    else:main()
