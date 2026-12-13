"""5 mil atualizações incrementais nas duas interfaces; sem consulta real."""
def main():
    import copy,importlib.machinery,importlib.util,json,os,sys,tempfile,time
    from pathlib import Path
    from unittest.mock import patch
    runtime=Path(os.environ['ROBO_TEST_RUNTIME']);sys.path.insert(0,str(runtime))
    from iniciar_portatil import configurar_runtime
    configurar_runtime()
    base=Path(__file__).resolve().parents[1];sys.path.insert(0,str(base))
    if os.environ.get('ROBO_TEST_DEPS'):sys.path.insert(0,os.environ['ROBO_TEST_DEPS'])
    import tkinter as tk
    from openpyxl import Workbook
    loader=importlib.machinery.SourceFileLoader('ui1367',str(base/'robosisbajud_integrado_5func_v1.PY'))
    spec=importlib.util.spec_from_loader(loader.name,loader);m=importlib.util.module_from_spec(spec);loader.exec_module(m);m.controle_execucao.posicao_mouse=lambda:(300,300)
    medidas={}
    with tempfile.TemporaryDirectory() as tmp:
        os.environ['LOCALAPPDATA']=tmp
        arq=Path(tmp)/'entrada.xlsx';w=Workbook();w.active.append(['Processo','Documento'])
        for i in range(5000):w.active.append([f'{1500000+i}-00.2026.8.26.0090','01234567890'])
        w.save(arq);w.close();antes=arq.read_bytes()
        root=tk.Tk();erros=[];root.report_callback_exception=lambda *e:erros.append(str(e));a=m.AplicativoVisual(root)
        try:
            a.sisbajud_vars['relacionamento'].set(True);a.atualizar_opcoes();root.geometry('1180x700');root.update()
            a.planilha.set(str(arq));a.pasta.set(tmp);a.conferir();root.update()
            assert len(a.rel_dados)==5000
            a.rel_plano=[r['processo'] for r in a.rel_dados]
            a.rel_tabela.selection_set(a.rel_tabela.get_children());root.update()
            a.definir_executando(True)
            original=a.rel_tabela.item;escritas=[]
            def contar(iid,*args,**kwargs):
                if 'values' in kwargs:escritas.append(iid)
                return original(iid,*args,**kwargs)
            inicio=time.perf_counter()
            with patch.object(a.rel_tabela,'item',side_effect=contar):
                for i,row in enumerate(list(a.rel_dados)):
                    novo=copy.deepcopy(row);novo.update(resultado='CPF/CNPJ INVÁLIDO' if i%10==9 else 'COM RELACIONAMENTO',quantidade='' if i%10==9 else 3)
                    a.rel_fila.put(('linhas_alteradas',[novo]))
                    if i%100==99:a.rel_poll();root.update()
            a.rel_poll();root.update();medidas['integrado_segundos']=time.perf_counter()-inicio
            assert len(escritas)==5000,len(escritas)
            assert len(a.rel_tabela.selection())==5000
            assert a.rel_indice.contagens['COM RELACIONAMENTO']==4500
            assert len(a.rel_falhas)==500 and a._rel_prontos==4500
            assert a.metricas.valores(time.monotonic())[1:3]==(4500,500)
            a.definir_executando(False)
            assert str(a.btn_retomar_erros.cget('state'))=='normal'
            a.rel_tabela.see('5001');root.update();assert a.rel_tabela.bbox('5001')
            from relacionamento_bancario.persistencia import Armazenamento
            from relacionamento_bancario.planilhas import ler_planilha
            registros=ler_planilha(arq);anterior=Path(tmp)/'Execucao_001';anterior.mkdir()
            store=Armazenamento(registros,registros,{},lambda *a:None,lambda *a:None)
            store.iniciar(anterior,{r['processo']:['PENDENTE','','',''] for r in registros},{r['processo']:r['documento'] for r in registros})
            for row in registros[:5]:store.registrar(row['processo'],['COM RELACIONAMENTO',3,'','agora'])
            store.registrar(registros[5]['processo'],['CPF/CNPJ INVÁLIDO','','simulado','agora'])
            store.finalizar('INTERROMPIDO')
            a.conferir();root.update()
            assert a.rel_indice.contagens['COM RELACIONAMENTO']==5 and len(a.rel_falhas)==1
            assert a.rel_historicos[0].endswith('.jsonl') and str(a.btn_retomar.cget('state'))=='normal'
            a.rel_abas=[dict(id='simulada',titulo='Sisbajud',url='https://sisbajud.cnj.jus.br/minuta')]
            a.rel_combo['values']=['Simulada'];a.rel_combo.current(0)
            chamadas=[]
            def executar(*args,**kwargs):
                chamadas.append(kwargs)
                return dict(motivo='INTERROMPIDO',resultado_excel=anterior/'RESULTADO.xlsx')
            from types import SimpleNamespace
            backend=a.rel_backend()
            with patch.object(a,'rel_backend',return_value=(backend[0],backend[1],SimpleNamespace(executar_sessao=executar))):
                for retomar in ['erros',False]:
                    a.iniciar(True,retomar=retomar)
                    prazo=time.monotonic()+3
                    while a.executando and time.monotonic()<prazo:root.update();time.sleep(.01)
                    assert not a.executando
            assert chamadas[0]['historicos'] and len(chamadas[0]['processos'])==6
            assert not chamadas[1]['historicos'] and len(chamadas[1]['processos'])==5000
            assert not erros,erros
            print('PASSOU: integrado, 5000 deltas/5000 escritas, seleção de 5000, contadores, métricas, recuperação ao conferir, Retomar erros, nova consulta e última linha.',flush=True)
        finally:
            for task in root.tk.call('after','info'):root.after_cancel(task)
            root.destroy()
        sys.path.insert(0,str(base/'relacionamento_bancario'))
        import robo_relacionamento as av
        av.DIR_CONFIG=Path(tmp);r=av.Aplicativo()
        try:
            r.pasta.set(tmp)
            with patch.object(av.filedialog,'askopenfilename',return_value=str(arq)):r.carregar()
            assert r.historicos and r.historicos[0].endswith('.jsonl')
            assert sum(x['resultado']=='COM RELACIONAMENTO' for x in r.registros)==5
            r.update();r.processos_rodada={x['processo'] for x in r.registros}
            r.tabela.selection_set(r.tabela.get_children());r.update()
            inicio=time.perf_counter()
            for i,row in enumerate(list(r.registros)):
                novo=copy.deepcopy(row);novo.update(resultado='COM RELACIONAMENTO',quantidade=3)
                r.fila.put(('linhas_alteradas',[novo]))
                if i%100==99:r.eventos();r.update()
            r.eventos();r.update();medidas['avulso_segundos']=time.perf_counter()-inicio
            assert r.indice.contagens['COM RELACIONAMENTO']==5000 and r._prontos==5000
            assert len(r.tabela.selection())==5000
            assert antes==arq.read_bytes()
            print('PASSOU: avulso, 5000 deltas, seleção e contadores preservados; Excel original intacto.',flush=True)
        finally:
            for task in r.tk.call('after','info'):r.after_cancel(task)
            r.destroy()
    if os.environ.get('ROBO_TEST_RELATORIO'):
        Path(os.environ['ROBO_TEST_RELATORIO']).write_text(json.dumps(medidas,indent=2),encoding='utf-8')

if __name__=='__main__':main()
