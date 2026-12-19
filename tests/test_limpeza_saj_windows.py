"""Clique e Alt+L reais em janela de teste; não acessa o SAJ."""
import sys,time,tkinter as tk,importlib.machinery,importlib.util
from pathlib import Path
from types import SimpleNamespace as NS
from contextlib import nullcontext
from unittest.mock import Mock,patch
import win32gui as w,win32api,pyautogui as pg
b=Path(__file__).resolve().parents[1];sys.path.insert(0,str(b))
loader=importlib.machinery.SourceFileLoader('integrado_limpeza_windows',str(b/'robosisbajud_integrado_5func_v1.PY'));spec=importlib.util.spec_from_loader(loader.name,loader);m=importlib.util.module_from_spec(spec);loader.exec_module(m)
from pyscreeze import Box
root=tk.Tk();root.title('Sistema de Automação da Justiça — SIMULAÇÃO');root.geometry('900x600+0+0');root.update()
win32api.SetCursorPos((800,400));pg.PAUSE=.02

def esperar(t):
    limite=time.monotonic()+t
    while time.monotonic()<limite:root.update();time.sleep(.005)
def caixa(widget):return Box(widget.winfo_rootx(),widget.winfo_rooty(),widget.winfo_width(),widget.winfo_height())
try:
    for tela in ('autos','digitalizacao'):
        for modo in ('clique','sem_efeito','fora_da_tela','ja_vazio'):
            aux=tk.Toplevel(root);aux.title('Visualização de Autos' if tela=='autos' else 'Digitalização de Peças Processuais');aux.geometry('700x400+30+30');aux.transient(root)
            rotulo=tk.Label(aux,text='Processo');rotulo.pack();campo=tk.Entry(aux);campo.pack();campo.insert(0,'1500018-07.2019')
            qtd={'clique':0,'atalho':0}
            def limpar_clique():
                qtd['clique']+=1
                if modo=='clique':campo.delete(0,'end')
            def limpar_alt(e):qtd['atalho']+=1;campo.delete(0,'end');return 'break'
            botao=tk.Button(aux,text='Limpar',command=limpar_clique);botao.pack()
            aux.bind('<Alt-l>',limpar_alt);aux.update();aux.focus_force();esperar(.15)
            h=w.GetAncestor(aux.winfo_id(),2)
            x=object.__new__(m.MotorIntegrado);x.tela_atual=tela;x.autos_hwnd=h;x.autos_iniciados=True;x.pg=pg;x.supervisor=NS(prazo=lambda *a:nullcontext(),leitor=NS(ler=lambda:None));x.verificar=root.update;x.log=x.etapa=Mock();x.aguardar=esperar;x.ativar_autos=lambda:aux.focus_force();x.saj_disponivel=lambda c:True
            x.localizar_rotulo_processo=lambda **kw:caixa(rotulo);x.verificar_campo_limpo_visual=lambda r:campo.get()==''
            if modo=='ja_vazio':campo.delete(0,'end')
            nativo=None if modo=='fora_da_tela' else (botao.winfo_id(),caixa(botao),True)
            with patch.object(m,'comando_rodape_nativo',return_value=nativo),patch.object(m.navegacao,'localizar_pagina',return_value=h),patch.object(m.principal.Motor,'localizar',return_value=None):
                x.limpar_para_proximo()
            assert campo.get()==''
            assert qtd=={'clique':int(modo in ('clique','sem_efeito')),'atalho':int(modo in ('sem_efeito','fora_da_tela'))},(tela,modo,qtd)
            aux.destroy();root.update()
    print('PASSOU: 8 cenários Windows com clique/Alt+L reais nas duas telas simuladas; vazio confirmado, clique sem efeito e botão ausente; nenhuma ação em SAJ real.')
finally:root.destroy()
