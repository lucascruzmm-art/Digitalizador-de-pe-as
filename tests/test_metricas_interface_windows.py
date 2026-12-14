"""Rodapé real do Tk no Windows: início, worker, pausa, reinício e larguras."""
import importlib.machinery, importlib.util, tkinter as tk, threading
from pathlib import Path
from unittest.mock import patch
b = Path(__file__).resolve().parents[1]
loader = importlib.machinery.SourceFileLoader('metricas_interface',str(b/'robosisbajud_integrado_5func_v1.PY'))
spec = importlib.util.spec_from_loader(loader.name,loader)
m = importlib.util.module_from_spec(spec); loader.exec_module(m)
r = tk.Tk(); a = m.AplicativoVersao11(r)
try:
    r.state('normal'); r.geometry('1366x768+0+0'); r.update()
    assert '00:00:00' in a.tempos_execucao.get()
    with patch.object(m.time,'monotonic',return_value=100): a.definir_executando(True)
    for iid in ('1','2','3'):
        a.tabela.insert('', 'end', iid=iid, values=(iid,'','',''))
        a.registros[iid] = {'processo':iid}
    a.atual.set('3/611 • 1500120-82.2026.8.26.0090')
    def worker():
        with patch.object(m.time,'monotonic',return_value=160):
            a.evento('linha',('1','Concluído: OK'))
            a.evento('linha',('2','Erro na etapa liberar'))
            a.evento('linha',('3','Interrompido pelo usuário'))
            a.evento('fim',None)
    t=threading.Thread(target=worker);t.start();t.join(timeout=5);assert not t.is_alive()
    with patch.object(m.time,'monotonic',return_value=200):
        a.definir_executando(False)
        a.exibir_metricas()
    assert a.metricas.valores(999)==(60,1,1,30), (a.metricas.inicio, a.metricas.fim, a.metricas.valores(999), a.metricas.resultados)
    assert 'Concluídos com sucesso: 1' in a.resumo_execucao.get()
    assert 'Erros: 1' in a.resumo_execucao.get()
    assert 'Média líquida por processo: 00:00:30' in a.tempos_execucao.get()
    for largura in (1366,1024):
        r.geometry(f'{largura}x768+0+0');r.update()
        left=a.rotulo_resumo;right=a.rotulo_tempos
        assert left.winfo_rootx()+left.winfo_width()<=right.winfo_rootx(),(largura,'sobreposição')
        assert right.winfo_rootx()+right.winfo_width()<=r.winfo_rootx()+r.winfo_width(),(largura,'fora da tela')
        assert right.winfo_rooty()+right.winfo_height()<=a.progresso.winfo_rooty()
    r.geometry('1366x768+0+0');r.update()
    from PIL import ImageGrab
    ImageGrab.grab().save(str(b.parent/'interface_1_3_21.png'))
    with patch.object(m.time,'monotonic',return_value=300):a.definir_executando(True)
    assert a.metricas.valores(301)==(1,0,0,None)
    assert 'Erros: 0' in a.resumo_execucao.get()
    a.definir_executando(False)
    print('PASSOU: UI real, callback em thread, contagem 1 sucesso/1 erro, interrupção excluída, tempo congelado e reinício; rodapé sem sobreposição em 1366 e 1024.',flush=True)
finally:r.destroy()
