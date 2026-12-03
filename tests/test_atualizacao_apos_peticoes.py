"""Só continuar para decisão após ativar o processo, F5 único e árvore estável."""
import importlib.machinery
import importlib.util
import sys
import threading
from collections import namedtuple
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock,patch
from PIL import Image,ImageDraw
base=Path(__file__).resolve().parents[1]
loader=importlib.machinery.SourceFileLoader('integrado_f5_teste',str(base/'robosisbajud_integrado_5func_v1.PY'))
spec=importlib.util.spec_from_loader(loader.name,loader);m=importlib.util.module_from_spec(spec);loader.exec_module(m)
m.MotorIntegrado.aguardar_autos_prontos=Mock() # Espera nativa validada em teste próprio; aqui preserva o escopo da simulação.

m.MotorIntegrado.ha_pecas_sigilosas=Mock(return_value=True) # Pré-condição presente; filtro exercitado em teste próprio.

Box=namedtuple('Box','left top width height')
registro={'processo':'0000001-00.0000.8.26.0000'}

def motor(busy=0,foreign=False):
    x=object.__new__(m.MotorIntegrado);clock=[0.];f5=[None];passos=[]
    x.verificar=x.log=x.etapa=Mock()
    x.ativar_autos=Mock(side_effect=lambda:passos.append('ativar_autos'))
    x.aguardar=lambda t:clock.__setitem__(0,clock[0]+t)
    def tecla(t,pausa=0):
        passos.append(t)
        if t=='f5':f5[0]=clock[0]
        clock[0]+=pausa
    x.tecla=tecla
    titulo=Box(100,90,200,20);cab=Box(0,180,200,20)
    x.localizar_unico=Mock(side_effect=lambda chave,**kw:titulo if chave=='obs_titulo_digital' else cab)
    x.saj_disponivel=Mock(side_effect=lambda c:f5[0] is None or clock[0]-f5[0]>=busy)
    r=NS(left=0,top=200,right=250,bottom=700)
    ctl=NS(handle=3,class_name=lambda:'TVirtualStringTree',rectangle=lambda:r,is_visible=lambda:True,is_enabled=lambda:True,set_keyboard_focus=Mock(side_effect=lambda:passos.append('foco_arvore')))
    pronta=Image.new('RGB',(250,500),'white');ImageDraw.Draw(pronta).rectangle((40,10,200,25),fill='black')
    x.pg=NS(size=lambda:(1366,768),click=Mock(side_effect=lambda *p:passos.append(('clique',p))),screenshot=Mock(side_effect=[Image.new('RGB',(250,500),'white'),pronta,pronta]))
    def ler(r):
        assert f5[0] is not None and clock[0]-f5[0]>=3
        passos.append('reconferir_grupo')
        return ['Decisão']
    x.ler_grupo_sigiloso_nativo=Mock(side_effect=ler)
    mods={'pywinauto':NS(Desktop=lambda **kw:NS(from_point=lambda *p:ctl)),
          'win32gui':NS(GetForegroundWindow=lambda:1,GetAncestor=lambda h,f:1),
          'win32process':NS(GetWindowThreadProcessId=lambda h:(1,999 if foreign and h==3 else 42)),
          'pyscreeze':NS(Box=Box)}
    return x,clock,f5,passos,mods

for busy in (0,4.2):
    x,clock,f5,passos,mods=motor(busy)
    with patch.dict(sys.modules,mods),patch.object(m.time,'monotonic',side_effect=lambda:clock[0]),patch.object(m.observacao,'janela_saj_no_ponto'):
        x.atualizar_processo_apos_peticoes(registro)
    assert passos[:4]==['ativar_autos',('clique',(110,212)),'home',('clique',(110,212))]
    assert passos.count('f5')==1
    x.ler_grupo_sigiloso_nativo.assert_not_called()
    assert clock[0]-f5[0]>=max(3,busy)
    assert 'reconferir_grupo' not in passos

x,clock,f5,passos,mods=motor(busy=100)
with patch.dict(sys.modules,mods),patch.object(m.time,'monotonic',side_effect=lambda:clock[0]),patch.object(m.observacao,'janela_saj_no_ponto'):
    try:x.atualizar_processo_apos_peticoes(registro)
    except RuntimeError as exc:assert 'não ficou disponível' in str(exc)
    else:raise AssertionError('Sem atualização, não pode seguir para decisão')
assert passos.count('f5')==1
x.ler_grupo_sigiloso_nativo.assert_not_called()
assert clock[0]-f5[0]<=15.01

x,clock,f5,passos,mods=motor(foreign=True)
with patch.dict(sys.modules,mods),patch.object(m.observacao,'janela_saj_no_ponto'):
    try:x.atualizar_processo_apos_peticoes(registro)
    except RuntimeError as exc:assert 'não pertence' in str(exc)
    else:raise AssertionError('Árvore de outro programa deve bloquear F5')
assert 'f5' not in passos

# Interceptar o F5 do motor aprovado evita F5 antes da ativação e evita duplicação.
i=NS(pg=NS(),parar=threading.Event(),evento=Mock(),atualizar_processo_apos_peticoes=Mock())
p=m.PeticoesIntegradas(i,registro)
p.tecla('f5')
i.atualizar_processo_apos_peticoes.assert_called_once_with(registro)

# A decisão é conferida no grupo posterior ao F5; ausência não é erro.
for grupo in ([],['Carta'],['Decbão'],['Decisão']):
    x=object.__new__(m.MotorIntegrado)
    x.fase='teste'
    x.autos_iniciados=True;x.tela_atual='autos';x.ativar_autos=Mock()
    x.verificar=x.etapa=x.log=x.preparar_tela=x.carregar_processo=x.limpar_para_proximo=Mock()
    x.tratar_sigilo=Mock(return_value=True)
    def pet(r):
        x.grupo_apos_peticoes=grupo
        return 'Petições conferidas; processo atualizado'
    x.retirar_sigilo_peticoes=pet
    with patch.object(m.principal,'gravar_historico'):
        resultado=x.processo_integrado(registro,('peticoes','sigilo'))
    x.tratar_sigilo.assert_called_once()
    assert 'Sigilo da Decisão removido' in resultado
print('PASSOU: clique no processo antes do F5 único, espera de árvore estável/janela ocupada, timeout e foco alheio bloqueiam, sem veto por OCR/cache; decisão conferida visualmente.')
