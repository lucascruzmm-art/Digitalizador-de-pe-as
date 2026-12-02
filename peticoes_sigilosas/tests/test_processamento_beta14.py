"""O SAJ pode manter uma janela transitória por vários segundos após Salvar."""
import importlib.util
import sys
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock, patch

p=Path(__file__).resolve().parents[1]/'robo_retira_sigilo_peticao_v1.py'
spec=importlib.util.spec_from_file_location('pet_beta14',p)
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)

def motor(duracao, bloqueado=False):
    x=object.__new__(m.Motor)
    x.pid=42;x.janela_saj=1
    clock=[0.]
    ativo=lambda: 90 if clock[0]<duracao else 2
    gui=NS(GetForegroundWindow=ativo,GetAncestor=lambda h,f:h)
    proc=NS(GetWindowThreadProcessId=lambda h:(1,42))
    x.verificar=x.log=Mock()
    x.aguardar=Mock(side_effect=lambda t:clock.__setitem__(0,clock[0]+t))
    def contexto():
        if bloqueado and clock[0]<duracao:
            raise m.ContextoIndisponivel('SAJ bloqueado enquanto processa')
        return ativo()
    x.contexto=Mock(side_effect=contexto)
    x.localizar_cadastro_nativo=Mock(return_value=2)
    for nome in ('clicar','clicar_ponto','tecla','ativar_cadastro_nativo','abrir_cadastro'):
        setattr(x,nome,Mock(side_effect=AssertionError('Nenhuma interação durante o processamento')))
    mods={'win32gui':gui,'win32process':proc}
    return x,clock,mods

for duracao,bloqueado in ((0,False),(3.2,False),(4.2,True)):
    x,clock,mods=motor(duracao,bloqueado)
    with patch.dict(sys.modules,mods),patch.object(m.time,'monotonic',side_effect=lambda:clock[0]):
        x.aguardar_saj_apos_salvar()
    assert clock[0]>=max(3,duracao)+.09
    assert clock[0]<max(3,duracao)+.31
    for nome in ('clicar','clicar_ponto','tecla','ativar_cadastro_nativo','abrir_cadastro'):
        getattr(x,nome).assert_not_called()

# Processamento que não termina: timeout sem clique nem reabertura.
x,clock,mods=motor(100)
with patch.dict(sys.modules,mods),patch.object(m.time,'monotonic',side_effect=lambda:clock[0]):
    try:x.aguardar_saj_apos_salvar(tempo=5)
    except RuntimeError as exc:assert 'não liberou' in str(exc)
    else:raise AssertionError('Deve parar ao exceder o prazo')
assert 5<=clock[0]<5.01
x.abrir_cadastro.assert_not_called()

# Troca de aplicativo: interromper imediatamente, sem recuperar foco.
x,clock,mods=motor(100)
mods['win32process'].GetWindowThreadProcessId=lambda h:(1,999)
with patch.dict(sys.modules,mods),patch.object(m.time,'monotonic',side_effect=lambda:clock[0]):
    try:x.aguardar_saj_apos_salvar()
    except m.ContextoIndisponivel:pass
    else:raise AssertionError('Aplicativo externo deve bloquear')
assert clock[0]==0

# Transição que reaparece na retomada: aguardar contexto antes de qualquer tentativa.
x,clock,mods=motor(3.2,True)
x.itens_nativos=['peticao:80000']
def preparar(**kw):
    assert clock[0]>=3.2
    return False
x.preparar_retomada_cadastro=Mock(side_effect=preparar)
x.descobrir_arvore_nativa=Mock(return_value=True)
x.inventario_nativo=Mock(return_value=list(x.itens_nativos))
x.focar_lista_nativa=Mock();x.selecionar_item_nativo=Mock()
with patch.dict(sys.modules,mods),patch.object(m.time,'monotonic',side_effect=lambda:clock[0]):
    x.atualizar_lista_apos_salvar('peticao:80000')
x.preparar_retomada_cadastro.assert_called_once()
x.selecionar_item_nativo.assert_called_once_with('peticao:80000',estabilizar=0)
x.abrir_cadastro.assert_not_called()
print('PASSOU: mínimo 3 s, processamento de 3,2/4,2 s sem interação, liberação estável, timeout, aplicativo externo e transição posterior antes de retomar.')
