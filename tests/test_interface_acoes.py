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
    textos = [a.caixas_acoes_interface[chave].cget('text') for chave in
              ('desdobrar', 'transicao', 'juntada', 'sigilo', 'liberacao', 'observacao')]
    assert textos == ['1. Desdobrar ordem de bloqueio', '2. Encerrar pendência',
                      '3. Juntar PDF', '4. Retirar sigilo', '5. Liberar peças', '6. Mudar observação']
    assert a.grupos_vars['sigilo'].get() == 2
    assert a.subopcoes_vars['sigilo']['decisao'].get()
    assert not a.subopcoes_vars['sigilo']['peticao'].get()
    # Um clique no pai parcial marca ambos; outro desmarca ambos.
    a.caixas_acoes_interface['sigilo'].invoke()
    assert all(v.get() for v in a.subopcoes_vars['sigilo'].values())
    assert a.grupos_vars['sigilo'].get() == 1
    a.caixas_acoes_interface['sigilo'].invoke()
    assert not any(v.get() for v in a.subopcoes_vars['sigilo'].values())
    assert a.grupos_vars['sigilo'].get() == 0
    # Filhos independentes e estado parcial nos dois grupos.
    for grupo, primeiro, segundo in [('sigilo', 'peticao', 'decisao'),
                                     ('transicao', 'transicao_fila', 'todas')]:
        for v in a.subopcoes_vars[grupo].values(): v.set(False)
        a.sincronizar_grupo(grupo)
        a.caixas_acoes_interface[primeiro].invoke()
        assert a.grupos_vars[grupo].get() == 2
        r.update()
        assert 'alternate' in a.grupos_caixas[grupo].state()
        a.caixas_acoes_interface[grupo].invoke()
        assert all(v.get() for v in a.subopcoes_vars[grupo].values())
        a.caixas_acoes_interface[primeiro].invoke()
        assert not a.subopcoes_vars[grupo][primeiro].get()
        assert a.subopcoes_vars[grupo][segundo].get()
        assert a.grupos_vars[grupo].get() == 2
        a.caixas_acoes_interface[segundo].invoke()
        assert a.grupos_vars[grupo].get() == 0
    # Apenas opções implementadas continuam disponíveis para execução.
    a.caixas_acoes_interface['decisao'].invoke()
    a.caixas_acoes_interface['transicao_fila'].invoke()
    a.validar_acoes_disponiveis()
    assert a.opcoes_execucao() == ('transicao', 'juntada', 'sigilo', 'liberacao')
    for chave in ('peticao', 'todas', 'desdobrar'):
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
    calibrar = next(w for w in a.controles if isinstance(w, m.principal.ttk.Button) and str(w.cget('text')) == 'Calibrar imagens')
    assert calibrar.winfo_rooty() + calibrar.winfo_height() < r.winfo_rooty() + r.winfo_height() - 100
    print('PASSOU: seis ações, pais selecionam/desmarcam os dois filhos, escolhas individuais, estado parcial, opções futuras não executadas e controles bloqueados durante execução.')
finally:
    r.destroy()
