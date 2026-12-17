"""Conferência da interface aprovada com seleção e rolagem reais do Tk."""
import importlib.machinery,importlib.util,tkinter as tk
from pathlib import Path
from types import SimpleNamespace
b=Path(__file__).resolve().parents[1]
loader=importlib.machinery.SourceFileLoader('visual_relacionamento35',str(b/'robosisbajud_integrado_5func_v1.PY'))
spec=importlib.util.spec_from_loader(loader.name,loader);m=importlib.util.module_from_spec(spec);loader.exec_module(m)
r=tk.Tk();erros=[];r.report_callback_exception=lambda *e:erros.append(e)
a=m.AplicativoVisual(r)
try:
    r.geometry('1366x850');r.update()
    assert list(a.cabecalhos_rotinas)==['sisbajud','saj']
    for cab in a.cabecalhos_rotinas.values():
        assert not cab.find_withtag('quantidade')
        assert not any(cab.itemcget(i,'text') in ('5 funções','3 robôs') for i in cab.find_all() if cab.type(i)=='text')
    a.sisbajud_vars['relacionamento'].set(True);a.atualizar_opcoes();r.update()
    assert not hasattr(a,'rel_modelo_botao')
    assert not any(str(w.cget('text')).lower() in ('modelo','modelo excel') for w in m.visitar_widgets(a.rel_frame) if isinstance(w,tk.ttk.Button))
    a.rel_dados=[dict(linha=i+1,processo=f'15000{i:02}-00.2026.8.26.0090',documento='00000000000',resultado='COM RELACIONAMENTO' if i%2 else 'SEM RELACIONAMENTO',quantidade='2',detalhe='') for i in range(1,41)]
    a.rel_renderizar();r.update();a.rel_atualizar_visual()
    assert [w.cget('text') for w in a.rel_cards]==['40 processos','40 válidos','20 com relacionamento','20 sem relacionamento']
    assert all(w.cget('image') for w in (a.rel_abrir,a.rel_verificar,a.rel_excluir,a.rel_resultados_botao))
    assert a.rel_combo.cget('style')=='Relacionamento.TCombobox'
    for largura,altura in ((1366,850),(1280,800),(1000,680)):
        r.geometry(f'{largura}x{altura}');r.update();a._exibicao.aplicar();r.update();a.rel_atualizar_visual()
        assert a.rel_summary.winfo_rootx()+a.rel_summary.winfo_width()<=r.winfo_rootx()+r.winfo_width()
        cards=[w.master for w in a.rel_cards]
        assert all(cards[i].winfo_rootx()+cards[i].winfo_width()<=cards[i+1].winfo_rootx() for i in range(3))
        assert a.rel_tabela.winfo_height()>90
        assert a.rel_tabela.winfo_ismapped()
        assert all(w.winfo_ismapped() for w in a.rel_cards) or not a.rel_summary.winfo_ismapped()
    r.geometry('1366x850');r.update();a.rel_tabela.yview_moveto(0);r.update();a.rel_atualizar_visual()
    tree=a.rel_tabela;ids=tree.get_children();first=ids[0]
    assert first in a.rel_badges
    a.rel_selecionar_badge(SimpleNamespace(state=0),first)
    assert tree.selection()==(first,) and tree.item(first,'image')
    a.rel_selecionar_badge(SimpleNamespace(state=4),ids[1]);assert len(tree.selection())==2
    a.rel_marcar_todos();assert len(tree.selection())==40
    a.rel_marcar_todos();assert not tree.selection()
    a.rel_dados[0]['resultado']='ERRO NA CONSULTA';a.rel_renderizar();r.update();a.rel_atualizar_visual()
    assert first not in a.rel_badges
    assert a.rel_cards[2].cget('text')=='19 com relacionamento'
    tree.yview_moveto(1);r.update();a.rel_atualizar_visual()
    assert ids[-1] in a.rel_badges and first not in a.rel_badges
    a.sisbajud_vars['relacionamento'].set(False);a.atualizar_opcoes();r.update()
    assert not a.rel_frame.winfo_ismapped() and a.tabela.winfo_ismapped()
    assert not erros,erros
    print('PASSOU: ordem das rotinas, títulos sem contagens, quatro cartões/ícones, layout em três tamanhos, badges, seleção múltipla, limpeza após erro, rolagem e volta ao SAJ.')
finally:
    for tarefa in r.tk.call('after','info'):r.after_cancel(tarefa)
    r.destroy()
