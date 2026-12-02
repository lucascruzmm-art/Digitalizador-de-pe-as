"""Valida a interface e os grupos de ações. Não executa ações no SAJ."""
import importlib.machinery
import importlib.util
from pathlib import Path
from unittest.mock import patch
import tkinter as tk

base = Path(__file__).resolve().parents[1]
p = base / 'robosisbajud_integrado_5func_v1.PY'
loader = importlib.machinery.SourceFileLoader('integrado_interface_teste', str(p))
spec = importlib.util.spec_from_loader(loader.name, loader)
m = importlib.util.module_from_spec(spec)
loader.exec_module(m)
r = tk.Tk()
a = m.AplicativoVersao11(r)
r.state('normal')
r.geometry('1366x768+0+0')
r.update()
try:
    textos = [a.caixas_acoes_interface[chave].cget('text') if chave not in a.titulos_grupos
              else a.titulos_grupos[chave].cget('text')
              for chave in ('desdobrar', 'transicao', 'juntada', 'sigilo', 'liberacao', 'observacao')]
    assert textos == ['Desdobrar ordem de bloqueio', 'Encerrar pendência',
                      'Juntar PDF', 'Retirar sigilo', 'Liberar peças', 'Mudar observação']
    assert [a.numeros_etapas[chave].cget('text') for chave in ('desdobrar', 'transicao', 'juntada', 'sigilo', 'liberacao', 'observacao')] == ['1', '2', '3', '4', '5', '6']
    for grupo in ('transicao', 'sigilo'):
        assert isinstance(a.titulos_grupos[grupo], m.principal.ttk.Label)
        assert grupo not in a.caixas_acoes_interface
    assert a.subopcoes_vars['sigilo']['decisao'].get()
    assert not a.subopcoes_vars['sigilo']['peticao'].get()
    # Marcar/desmarcar um filho não altera o outro.
    for grupo, primeiro, segundo in [('sigilo', 'peticao', 'decisao'),
                                     ('transicao', 'transicao_fila', 'todas')]:
        for v in a.subopcoes_vars[grupo].values(): v.set(False)
        a.sincronizar_grupo(grupo)
        a.caixas_acoes_interface[primeiro].invoke()
        assert a.subopcoes_vars[grupo][primeiro].get()
        assert not a.subopcoes_vars[grupo][segundo].get()
        a.caixas_acoes_interface[segundo].invoke()
        assert all(v.get() for v in a.subopcoes_vars[grupo].values())
        a.caixas_acoes_interface[primeiro].invoke()
        assert not a.subopcoes_vars[grupo][primeiro].get()
        assert a.subopcoes_vars[grupo][segundo].get()
        a.caixas_acoes_interface[segundo].invoke()
        assert not any(v.get() for v in a.subopcoes_vars[grupo].values())
    # Apenas opções implementadas continuam disponíveis para execução.
    a.caixas_acoes_interface['decisao'].invoke()
    a.caixas_acoes_interface['transicao_fila'].invoke()
    a.validar_acoes_disponiveis()
    assert a.opcoes_execucao() == ('transicao', 'juntada', 'sigilo', 'liberacao')
    a.caixas_acoes_interface['peticao'].invoke()
    a.validar_acoes_disponiveis()
    assert a.opcoes_execucao() == ('transicao', 'juntada', 'peticoes', 'sigilo', 'liberacao')
    a.caixas_acoes_interface['decisao'].invoke()
    assert a.opcoes_execucao() == ('transicao', 'juntada', 'peticoes', 'liberacao')
    a.caixas_acoes_interface['decisao'].invoke()
    a.caixas_acoes_interface['peticao'].invoke()
    for chave in ('todas', 'desdobrar'):
        a.caixas_acoes_interface[chave].invoke()
        try:
            a.validar_acoes_disponiveis()
        except ValueError:
            pass
        else:
            raise AssertionError('Ação em preparação não pode executar outra rotina silenciosamente')
        with patch.object(m.principal.messagebox, 'showinfo') as aviso:
            a.iniciar(False)
            aviso.assert_called_once()
        a.caixas_acoes_interface[chave].invoke()
    a.validar_acoes_disponiveis()
    a.definir_executando(True)
    assert all('disabled' in w.state() for w in a.caixas_acoes_interface.values())
    a.definir_executando(False)
    r.update()
    barras = {str(w.cget('orient')): w for w in a.tabela.master.winfo_children()
              if isinstance(w, m.principal.ttk.Scrollbar)}
    r.update()
    assert not barras['vertical'].winfo_ismapped()
    assert not barras['horizontal'].winfo_ismapped()
    for i in range(100):
        a.tabela.insert('', 'end', values=('TESTE-' + str(i), 'PARCIAL', '939', 'Resultado de teste'))
    r.update()
    assert barras['vertical'].winfo_ismapped()
    a.tabela.column('resultado', width=1600, stretch=False)
    r.update()
    assert barras['horizontal'].winfo_ismapped()
    a.tabela.column('resultado', width=360, stretch=True)
    a.tabela.delete(*a.tabela.get_children())
    r.update()
    calibrar = next(w for w in a.controles if isinstance(w, m.principal.ttk.Button) and str(w.cget('text')) == 'Calibrar imagens')
    for largura, altura in ((1280, 700), (1366, 720), (1366, 768)):
        r.geometry(str(largura) + 'x' + str(altura) + '+0+0')
        r.update()
        canvas = calibrar.master.master
        assert calibrar.winfo_rooty() + calibrar.winfo_height() <= canvas.winfo_rooty() + canvas.winfo_height(), (largura, altura, calibrar.winfo_rooty(), canvas.winfo_rooty(), canvas.winfo_height())
    print('PASSOU: seis ações, títulos dos grupos sem checkbox, escolhas independentes nos filhos, opções futuras não executadas e controles bloqueados durante execução.')
finally:
    r.destroy()
