"""Controles comuns nos três modos e aviso sobre janela de outro processo."""
def main():
    import copy,ctypes,importlib.machinery,importlib.util,json,os,subprocess,sys,tempfile,threading,time
    from ctypes import wintypes
    from pathlib import Path
    from types import SimpleNamespace
    from unittest.mock import patch
    runtime=Path(os.environ['ROBO_TEST_RUNTIME']);sys.path.insert(0,str(runtime))
    from iniciar_portatil import configurar_runtime
    configurar_runtime()
    base=Path(__file__).resolve().parents[1];sys.path.insert(0,str(base))
    if os.environ.get('ROBO_TEST_DEPS'):sys.path.insert(0,os.environ['ROBO_TEST_DEPS'])
    import tkinter as tk
    from tkinter import ttk
    from openpyxl import Workbook
    loader=importlib.machinery.SourceFileLoader('ui1368',str(base/'robosisbajud_integrado_5func_v1.PY'))
    spec=importlib.util.spec_from_loader(loader.name,loader);m=importlib.util.module_from_spec(spec);loader.exec_module(m)
    leitor_real=m.controle_execucao.posicao_mouse
    ponto={'valor':(300,300)};m.controle_execucao.posicao_mouse=lambda:ponto['valor']
    resultados=[]
    def botao(janela,texto):
        for w in m.visitar_widgets(janela):
            if isinstance(w,(ttk.Button,tk.Button)) and str(w.cget('text'))==texto:return w
        raise AssertionError('Botão não encontrado: '+texto)
    def esperar(root,cond,tempo=8):
        fim=time.monotonic()+tempo
        while not cond() and time.monotonic()<fim:root.update();time.sleep(.01)
        root.update();assert cond(),'Tempo esgotado'
    with tempfile.TemporaryDirectory() as tmp:
      os.environ['LOCALAPPDATA']=tmp
      for modo in ['relacionamento','desdobramento','saj']:
        pasta=Path(tmp)/modo;pasta.mkdir();arq=pasta/'entrada.xlsx'
        w=Workbook();w.active.append(['Processo','Documento'] if modo=='relacionamento' else ['Processo','Observação'])
        for i in range(3):w.active.append([f'{1500000+i}-00.2026.8.26.0090','01234567890' if modo=='relacionamento' else 'TEXTO FICTICIO'])
        w.save(arq);w.close();root=tk.Tk();erros=[];root.report_callback_exception=lambda *e:erros.append(str(e));a=m.AplicativoVisual(root)
        patches=[]
        try:
            root.geometry('1280x720');root.update()
            if modo!='saj':
                a.sisbajud_vars['desdobrar' if modo=='desdobramento' else modo].set(True);a.atualizar_opcoes()
                if modo=='desdobramento':
                    a.des_sem_periodo.set(True)
                    for chave,variavel in a.desdobrar_opcoes_vars.items():variavel.set(chave=='resultado')
            else:
                for variavel in a.acoes_vars.values():variavel.set(False)
                a.acoes_vars['observacao'].set(True);a.atualizar_opcoes()
            a.planilha.set(str(arq));a.pasta.set(str(pasta));a.conferir();root.update()
            if modo=='relacionamento':
                a.rel_abas=[dict(id='aba',titulo='Teste',url='https://sisbajud.cnj.jus.br/minuta')];a.rel_combo['values']=['Teste'];a.rel_combo.current(0)
            elif modo=='desdobramento':
                a.des_sem_periodo.set(True);a.des_abas=[dict(id='aba',titulo='Teste',url='https://sisbajud.cnj.jus.br/ordem-judicial')];a.des_combo['values']=['Teste'];a.des_combo.current(0)
            consultas=[];aguardar=threading.Event();iniciou=threading.Event()
            def executar_web(endpoint,aba,registros,destino,**kw):
                registros=copy.deepcopy(registros);sinal=kw['cancelar'].__self__;interrompido=False
                kw['evento']('pasta',str(destino))
                if modo=='relacionamento':kw['evento']('registro',str(Path(destino)/'REGISTRO_FICTICIO.jsonl'))
                for row in registros:
                    reutilizar=modo=='relacionamento' and kw.get('historicos') and row['resultado']=='COM RELACIONAMENTO' and row['processo'] not in kw.get('ignorar_historico_processos',())
                    if row['processo'] in kw['processos'] and not reutilizar:
                        row['resultado']='PENDENTE'
                        if modo=='desdobramento':row['estado']='PENDENTE'
                kw['evento']('linhas',copy.deepcopy(registros))
                for row in registros:
                    if row['processo'] not in kw['processos']:continue
                    if modo=='relacionamento' and kw.get('historicos') and row['resultado']=='COM RELACIONAMENTO' and row['processo'] not in kw.get('ignorar_historico_processos',()):continue
                    sinal.antes_processo(row['processo'])
                    if kw['cancelar']():interrompido=True;break
                    consultas.append(row['processo']);iniciou.set()
                    while not aguardar.wait(.01):
                        if kw['cancelar']():break
                    if kw['cancelar']():interrompido=True;break
                    if modo=='relacionamento':row.update(resultado='COM RELACIONAMENTO',quantidade=3)
                    else:row.update(estado='CONCLUIDO',resultado='Resultado Salvo')
                    kw['evento']('linhas',copy.deepcopy(registros))
                return dict(motivo='INTERROMPIDO' if interrompido else 'CONCLUIDO',resultado_excel=Path(destino)/'RESULTADO.xlsx')
            class MotorFake:
                def __init__(self,parar,evento):self.parar=parar;self.evento=evento
                def executar(self,tarefas,acoes,inicio):
                    for indice,(iid,row) in enumerate(tarefas,1):
                        self.parar.antes_processo(row['processo'])
                        if self.parar.is_set():return
                        consultas.append(row['processo']);self.evento('linha',(iid,'Em execução'))
                        self.evento('atual',f'{indice}/{len(tarefas)} • '+row['processo']);iniciou.set()
                        while not aguardar.wait(.01):
                            if self.parar.is_set():return
                        if self.parar.is_set():return
                        self.evento('linha',(iid,'Concluído'))
                        self.evento('progresso',indice/len(tarefas)*100)
                    self.evento('fase','Execução encerrada: 3 concluídos; 0 com erro')
            if modo=='saj':
                patches=[patch.object(m,'MotorIntegrado',MotorFake),patch.object(m.principal,'validar_referencias',return_value=[])]
            else:
                nome='rel_backend' if modo=='relacionamento' else 'des_backend';backend=getattr(a,nome)()
                patches=[patch.object(a,nome,return_value=(backend[0],backend[1],SimpleNamespace(executar_sessao=executar_web)))]
            for item in patches:item.start()
            a.iniciar(True);esperar(root,iniciou.is_set);a.btn_retomar.invoke()
            assert a.parar.estado=='PAUSANDO' and not a.parar.is_set()
            aguardar.set();esperar(root,lambda:not a.executando)
            assert a.parar.estado=='PAUSADO' and len(consultas)==1,(modo,a.parar.estado,consultas)
            assert a.btn_lote.instate(['disabled']) and str(a.btn_retomar.cget('text'))=='Continuar'
            if modo=='relacionamento':
                original=a.rel_dados[1]['documento_original'];a.rel_dados[1]['documento_original']='98765432100'
                a.btn_retomar.invoke();root.update();assert not a.executando and a.parar.estado=='PAUSADO'
                a.rel_dados[1]['documento_original']=original
            a.btn_retomar.invoke();esperar(root,lambda:not a.executando)
            assert len(consultas)==3,(modo,consultas)
            assert a._controle_dialogo and a._controle_dialogo.title()=='Lote concluído'
            assert a._controle_dialogo.attributes('-topmost')
            a.fechar_aviso_controle()
            # Emergência monitorada durante processo, seguida de repetição explícita.
            consultas.clear();aguardar.clear();iniciou.clear();a.iniciar(True);esperar(root,iniciou.is_set)
            if modo=='relacionamento':
                m.controle_execucao.posicao_mouse=leitor_real
                ctypes.windll.user32.SetCursorPos(0,0)
            else:ponto['valor']=(0,0)
            esperar(root,lambda:not a.executando)
            assert a.parar.motivo=='EMERGENCIA' and a._controle_dialogo.title()=='Parada de emergência'
            if modo=='relacionamento':ctypes.windll.user32.SetCursorPos(300,300)
            m.controle_execucao.posicao_mouse=lambda:ponto['valor']
            ponto['valor']=(300,300);botao(a._controle_dialogo,'Continuar...').invoke()
            assert a._controle_dialogo.title()=='Continuar execução'
            aguardar.set();botao(a._controle_dialogo,'Repetir último processo').invoke();esperar(root,lambda:not a.executando)
            assert len(consultas)==4,(modo,consultas)
            a.fechar_aviso_controle()
            # A outra escolha começa no segundo processo, sem repetir o primeiro.
            consultas.clear();aguardar.clear();iniciou.clear();a.iniciar(True);esperar(root,iniciou.is_set)
            ponto['valor']=(0,0);esperar(root,lambda:not a.executando);ponto['valor']=(300,300)
            botao(a._controle_dialogo,'Continuar...').invoke();aguardar.set()
            botao(a._controle_dialogo,'Seguir para o próximo').invoke();esperar(root,lambda:not a.executando)
            assert len(consultas)==3 and len(set(consultas))==3,(modo,consultas)
            assert a._controle_dialogo.title()=='Lote concluído'
            assert a.btn_retomar.instate(['disabled'])
            a.fechar_aviso_controle()
            consultas.clear();aguardar.clear();iniciou.clear();a.iniciar(True);esperar(root,iniciou.is_set)
            ponto['valor']=(0,0);esperar(root,lambda:not a.executando);ponto['valor']=(300,300)
            aguardar.set();botao(a._controle_dialogo,'Iniciar lote do começo').invoke();esperar(root,lambda:not a.executando)
            assert len(consultas)==4,(modo,consultas)
            if modo=='saj':
                # Uma janela de outro processo é aberta sobre a mesma região.
                dlg=a._controle_dialogo;dlg.update_idletasks()
                geo=f'{dlg.winfo_width()}x{dlg.winfo_height()}+{dlg.winfo_rootx()}+{dlg.winfo_rooty()}'
                codigo="import os,sys;sys.path.insert(0,os.environ['ROBO_TEST_RUNTIME']);from iniciar_portatil import configurar_runtime;configurar_runtime();import tkinter as tk;r=tk.Tk();r.title('Janela externa de teste');r.geometry("+repr(geo)+");r.after(50,r.lift);r.mainloop()"
                externo=subprocess.Popen([sys.executable,'-c',codigo],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
                try:
                    user=ctypes.windll.user32;user.FindWindowW.restype=wintypes.HWND
                    esperar(root,lambda:bool(user.FindWindowW(None,'Janela externa de teste')))
                    for _ in range(20):root.update();time.sleep(.01)
                    a._apos_encerramento('CONCLUIDO');root.update();dlg=a._controle_dialogo
                    for _ in range(10):root.update();time.sleep(.01)
                    user.WindowFromPoint.argtypes=[wintypes.POINT];user.WindowFromPoint.restype=wintypes.HWND
                    user.GetAncestor.argtypes=[wintypes.HWND,wintypes.UINT];user.GetAncestor.restype=wintypes.HWND
                    ponto_teste=wintypes.POINT(dlg.winfo_rootx()+dlg.winfo_width()//2,dlg.winfo_rooty()+dlg.winfo_height()//2)
                    visivel=user.GetAncestor(user.WindowFromPoint(ponto_teste),2)
                    alvo=user.GetAncestor(dlg.winfo_id(),2)
                    assert visivel==alvo,(visivel,alvo)
                    if os.environ.get('ROBO_TEST_SCREENSHOT'):
                        from PIL import ImageGrab
                        ImageGrab.grab().save(os.environ['ROBO_TEST_SCREENSHOT'])
                finally:
                    externo.terminate();externo.wait(timeout=5)
            a.fechar_aviso_controle();a.conferir();root.update()
            assert a.parar.estado=='INATIVO'
            assert not erros,erros
            resultados.append(modo);print('PASSOU: '+modo+' — pausa/continuar, emergência pelo mouse, repetir, próximo e conclusão sobreposta.',flush=True)
        finally:
            ponto['valor']=(300,300);aguardar.set()
            for item in reversed(patches):item.stop()
            for task in root.tk.call('after','info'):root.after_cancel(task)
            root.destroy()
    if os.environ.get('ROBO_TEST_RELATORIO'):
        Path(os.environ['ROBO_TEST_RELATORIO']).write_text(json.dumps(dict(modos=resultados,aviso_sobre_outro_processo=True),indent=2),encoding='utf-8')

if __name__=='__main__':main()
