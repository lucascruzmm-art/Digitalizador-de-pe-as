"""Importação e edição na interface Windows emulada, sem consultas reais."""

def main():
    import importlib.machinery
    import importlib.util
    import os
    import sys
    import tempfile
    import time
    from pathlib import Path
    from unittest.mock import patch

    runtime = Path(os.environ['ROBO_TEST_RUNTIME'])
    sys.path.insert(0, str(runtime))
    from iniciar_portatil import configurar_runtime
    configurar_runtime()
    base = Path(__file__).resolve().parents[1]
    sys.path.insert(0, str(base))
    if os.environ.get('ROBO_TEST_DEPS'):
        sys.path.insert(0, os.environ['ROBO_TEST_DEPS'])
    import tkinter as tk
    from openpyxl import Workbook
    from relacionamento_bancario.planilhas import detalhe_registro

    loader = importlib.machinery.SourceFileLoader('ui_zeros', str(base/'robosisbajud_integrado_5func_v1.PY'))
    spec = importlib.util.spec_from_loader(loader.name, loader)
    modulo = importlib.util.module_from_spec(spec); loader.exec_module(modulo)
    cpf, cnpj = '01234567890', '01234567000195'
    with tempfile.TemporaryDirectory() as tmp:
        os.environ['LOCALAPPDATA'] = tmp
        entrada = Path(tmp)/'entrada.xlsx'
        w = Workbook(); w.active.append(['Processo', 'Documento'])
        for i, doc in enumerate([int(cpf), int(cnpj), '1234567891'], 1):
            w.active.append([f'150000{i}-00.2026.8.26.0090', doc])
        w.save(entrada); w.close(); original = entrada.read_bytes()
        r = tk.Tk(); erros = []; r.report_callback_exception = lambda *e: erros.append(e)
        a = modulo.AplicativoVisual(r)
        def pump():
            for _ in range(8):
                r.update(); time.sleep(.03)
        try:
            a.sisbajud_vars['relacionamento'].set(True); a.atualizar_opcoes()
            r.geometry('1180x700'); pump()
            a.planilha.set(str(entrada)); a.pasta.set(tmp); a.conferir(); pump()
            self_docs = [str(a.rel_tabela.item(str(n), 'values')[1]) for n in (2, 3, 4)]
            assert self_docs == [cpf, cnpj, '1234567891'], self_docs
            assert [r['resultado'] for r in a.rel_dados] == ['PENDENTE', 'PENDENTE', 'NÃO APTO']
            assert 'Zero à esquerda restaurado' in a.rel_tabela.item('2', 'values')[3]
            a.rel_salvar_edicao('4', 'documento', cpf[1:]); pump()
            assert a.rel_dados[2]['apto_consulta']
            assert str(a.rel_tabela.item('4', 'values')[1]) == cpf
            a.rel_salvar_edicao('2', 'processo', '1500004-00.2026.8.26.0090'); pump()
            assert cpf[1:]+' → '+cpf in detalhe_registro(a.rel_dados[0])
            assert entrada.read_bytes() == original
            assert not erros, erros
            print('PASSOU: integrado mostra CPF/CNPJ corrigidos, mantém inválido NÃO APTO, edição reavalia e Excel permanece intacto.', flush=True)
        finally:
            for task in r.tk.call('after', 'info'): r.after_cancel(task)
            r.destroy()

        sys.path.insert(0, str(base/'relacionamento_bancario'))
        import robo_relacionamento as avulso
        avulso.DIR_CONFIG = Path(tmp); r = avulso.Aplicativo()
        try:
            with patch.object(avulso.filedialog, 'askopenfilename', return_value=str(entrada)):
                r.carregar()
            r.update()
            assert str(r.tabela.item('2', 'values')[1]) == cpf
            assert str(r.tabela.item('3', 'values')[1]) == cnpj
            r.tabela.selection_set('2'); r.mostrar_detalhe(); r.update()
            assert 'Zero à esquerda restaurado' in r.detalhe.cget('text')
            assert entrada.read_bytes() == original
            print('PASSOU: avulso mostra os mesmos números corrigidos e o valor recebido nos detalhes.', flush=True)
        finally:
            for task in r.tk.call('after', 'info'): r.after_cancel(task)
            r.destroy()


if __name__ == '__main__':
    main()
