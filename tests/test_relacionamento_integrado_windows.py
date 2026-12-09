"""Modos reais Tk, isolamento SAJ, consulta simulada, retomadas e exportação."""
import copy
import importlib.machinery
import importlib.util
import tempfile
import threading
import time
import tkinter as tk
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

b=Path(__file__).resolve().parents[1]
loader=importlib.machinery.SourceFileLoader('rel_integrado_test',str(b/'robosisbajud_integrado_5func_v1.PY'))
spec=importlib.util.spec_from_loader(loader.name,loader);m=importlib.util.module_from_spec(spec);loader.exec_module(m)
r=tk.Tk();erros=[];r.report_callback_exception=lambda *e:erros.append(e)
a=m.AplicativoVisual(r)

def esperar():
    prazo=time.monotonic()+8
    while (a.executando or a.rel_operando) and time.monotonic()<prazo:
        r.update();time.sleep(.02)
    r.update();assert not a.executando and not a.rel_operando

try:
    r.geometry('1366x768');r.update()
    saj_metricas=a.metricas
    a.planilha.set('C:/entrada_saj.xlsx');a.pasta.set('C:/pdfs_saj')
    a.conferencia=('saj aprovado',)
    a.sisbajud_vars['relacionamento'].set(True);a.atualizar_opcoes();r.update()
    assert a._rel_modo and not any(v.get() for v in a.acoes_vars.values())
    assert a.rel_frame.winfo_ismapped() and not a.tabela.winfo_ismapped()
    assert str(a.entrada_pasta.cget('state'))=='normal'
    _,planilhas,_=a.rel_backend()
    with tempfile.TemporaryDirectory() as temp:
        a.rel_config_dir=Path(temp)/'config'
        entrada=Path(temp)/'entrada.xlsx'
        from openpyxl import Workbook
        book=Workbook();book.active.append(['Processo','Documento']);book.active.append(['15000010020268260090','12345678901']);book.active.append(['15000020020268260090','98765432100']);book.active.append(['15000030020268260090','12345678901']);book.save(entrada)
        a.planilha.set(str(entrada));a.pasta.set(temp);a.conferir()
        original=entrada.read_bytes()
        assert len(a.rel_dados)==3
        a.rel_abas=[{'id':'tab-validada','titulo':'Sisbajud','url':'https://sisbajud.cnj.jus.br/minuta'}]
        a.rel_combo['values']=['Sisbajud'];a.rel_combo.current(0)
        chamadas=[];principal_thread=threading.get_ident()
        def executar(endpoint,aba,dados,pasta,**kw):
            assert threading.get_ident()!=principal_thread
            chamadas.append(kw)
            rodada=len(chamadas)
            pasta=Path(pasta)/f'Execucao_{rodada:03}';pasta.mkdir()
            kw['evento']('pasta',str(pasta))
            for i,row in enumerate(dados):
                if row['processo'] not in kw['processos']:continue
                if rodada==1:
                    row['resultado']='COM RELACIONAMENTO' if i==0 else 'ERRO NA CONSULTA' if i==1 else 'PENDENTE'
                elif i<2:row['resultado']='SEM RELACIONAMENTO' if i==1 else 'COM RELACIONAMENTO'
                else:row['resultado']='COM RELACIONAMENTO'
                row.update(quantidade='0' if i==1 else '2',detalhe='simulado')
            kw['evento']('linhas',copy.deepcopy(dados))
            return dict(motivo='CONCLUIDO',resultado_excel=pasta/'RESULTADO.xlsx')
        servico=SimpleNamespace(executar_sessao=executar)
        with patch.object(a,'rel_backend',return_value=(None,planilhas,servico)):
            a.iniciar(True);esperar()
            assert a.metricas.valores(time.monotonic())[1:3]==(1,1)
            falha=a.rel_dados[1]['processo'];pendente=a.rel_dados[2]['processo']
            assert a.rel_falhas=={falha}
            assert str(a.btn_retomar_erros.cget('state'))=='normal'
            tempo=a.metricas.valores(time.monotonic())[0];time.sleep(.1)
            assert a.metricas.valores(time.monotonic())[0]==tempo
            a.retomar_erros();esperar()
            assert falha in chamadas[1]['processos'] and pendente not in chamadas[1]['processos']
            assert chamadas[1]['historicos'] and not a.rel_falhas
            a.retomar_lote();esperar()
            assert pendente in chamadas[2]['processos']
            assert a.metricas.valores(time.monotonic())[1:3]==(3,0)
            assert a.rel_pasta_atual.endswith('Execucao_003')
            saida=Path(temp)/'resultado.xlsx'
            with patch.object(m.principal.filedialog,'asksaveasfilename',return_value=str(saida)):a.exportar_relatorio()
            from openpyxl import load_workbook
            wb=load_workbook(saida);assert wb.active.max_column==3 and wb.active.cell(3,3).value=='SEM RELACIONAMENTO';wb.close()
            assert entrada.read_bytes()==original
        rel_metricas=a.metricas
        a.sisbajud_vars['relacionamento'].set(False);a.atualizar_opcoes();r.update()
        assert not a._rel_modo and a.tabela.winfo_ismapped()
        assert a.planilha.get()=='C:/entrada_saj.xlsx' and a.pasta.get()=='C:/pdfs_saj'
        assert a.conferencia==('saj aprovado',) and a.metricas is saj_metricas
        a.sisbajud_vars['relacionamento'].set(True);a.atualizar_opcoes();r.update()
        assert len(a.rel_dados)==3 and a.metricas is rel_metricas
        a.rel_tabela.selection_set(a.rel_tabela.get_children()[:2]);a.excluir_selecionados()
        assert len(a.rel_dados)==1
    assert not erros,erros
    print('PASSOU: troca SAJ/Sisbajud, dados isolados, worker, retomada só de erros, pendentes, timer congelado, exportação três colunas, entrada preservada e exclusão múltipla.')
finally:
    for tarefa in r.tk.call('after','info'):r.after_cancel(tarefa)
    r.destroy()
