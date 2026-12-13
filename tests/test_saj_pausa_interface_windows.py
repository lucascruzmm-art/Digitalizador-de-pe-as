"""Aviso técnico sobreposto, processos restantes e Continuação no integrado."""
def main():
    import importlib.machinery,importlib.util,os,sys,time
    from pathlib import Path
    sys.path.insert(0,os.environ['ROBO_TEST_RUNTIME'])
    from iniciar_portatil import configurar_runtime
    configurar_runtime()
    if os.environ.get('ROBO_TEST_DEPS'):sys.path.insert(0,os.environ['ROBO_TEST_DEPS'])
    b=Path(__file__).resolve().parents[1]
    loader=importlib.machinery.SourceFileLoader('ui_saj1369',str(b/'robosisbajud_integrado_5func_v1.PY'))
    spec=importlib.util.spec_from_loader(loader.name,loader);m=importlib.util.module_from_spec(spec);loader.exec_module(m)
    m.controle_execucao.posicao_mouse=lambda:(300,300)
    import tkinter as tk
    root=tk.Tk();a=m.AplicativoVisual(root)
    try:
        root.geometry('1280x720');root.update()
        a._controle_preparacao=(('1','PROCESSO FICTICIO 1'),('2','PROCESSO FICTICIO 2'))
        a.definir_executando(True);a.parar.antes_processo('PROCESSO FICTICIO 1')
        a.evento('pausa_saj','Não foi possível recuperar a conexão em 3 minutos.')
        a.parar.interromper('SAJ');a.definir_executando(False)
        for _ in range(10):root.update();time.sleep(.01)
        dlg=a._controle_dialogo
        assert dlg and dlg.title()=='SAJ indisponível'
        assert str(dlg.attributes('-topmost'))=='1'
        assert a.parar.estado=='INTERROMPIDO'
        assert a.parar.pendentes('repetir')==a.parar.alvos
        assert a.parar.pendentes('proximo')==a.parar.alvos[1:]
        assert 'Pausado' in a.estado.get()
        if os.environ.get('ROBO_TEST_OUTPUT'):
            from PIL import ImageGrab
            ImageGrab.grab().save(str(Path(os.environ['ROBO_TEST_OUTPUT'])/'integrado1369_aviso.png'))
        a.fechar_aviso_controle()
        print('PASSOU: pausa técnica sem falso concluído, aviso topmost e continuação repetir/próximo com restante preservado.')
    finally:
        a.fechar_aviso_controle()
        for task in root.tk.call('after','info'):root.after_cancel(task)
        root.destroy()
if __name__=='__main__':main()
