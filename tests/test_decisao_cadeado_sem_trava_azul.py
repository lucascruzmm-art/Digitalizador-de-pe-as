"""Regressão da 1.3.7: decisão clicada, cadeado ativo, detector de azul falha."""
import importlib.machinery,importlib.util,sys
from pathlib import Path
from types import SimpleNamespace as NS
from collections import namedtuple
from unittest.mock import Mock,patch
b=Path(__file__).resolve().parents[1]
loader=importlib.machinery.SourceFileLoader('teste_cadeado_ativo',str(b/'robosisbajud_integrado_5func_v1.PY'))
spec=importlib.util.spec_from_loader(loader.name,loader);m=importlib.util.module_from_spec(spec);loader.exec_module(m)
Box=namedtuple('Box','left top width height')
def motor(falha=None):
    x=object.__new__(m.MotorIntegrado)
    x.fase='teste';x.tela_atual='autos';x.autos_hwnd=3
    x.verificar=x.log=x.etapa=x.aguardar=x.tecla=Mock()
    x.pg=NS(size=lambda:(1366,768),click=Mock())
    grupo=Box(73,470,80,14);decisao=Box(90,488,45,14);lock=Box(232,510,18,18);remover=Box(255,510,100,20)
    x.arrastar_documentos_ate_fim=Mock(return_value=(0,260,250,650))
    x.localizar_grupo_sigilo=Mock(return_value=grupo)
    x.confirmar_grupo_sem_decisao=Mock(return_value=False)
    x.contexto_decisao_sigilo=Mock(return_value=('normal',decisao))
    x.conferir_azul_decisao=Mock(return_value=False)
    x.saj_disponivel=Mock(side_effect=lambda box:False if falha=='cadeado_desabilitado' and box==lock else True)
    x.validar_menu_remocao_decisao=Mock()
    if falha=='menu_alheio':x.validar_menu_remocao_decisao.side_effect=RuntimeError('Menu de outro programa')
    menus=[]
    def localizar(chave,**kw):
        if chave=='sigilo_cadeado':
            if falha=='cadeado_ausente':raise RuntimeError('Cadeado ativo não encontrado')
            return lock
        if chave=='sigilo_remover':
            menus.append(1)
            if falha=='menu_ausente':raise RuntimeError('Remover sigilo não encontrado')
            if falha=='menu_permaneceu' or len(menus)==1:return remover
            return None
        raise AssertionError(chave)
    x.localizar_unico=Mock(side_effect=localizar)
    return x,decisao,lock,remover
with patch.object(m.principal,'carregar_referencia',return_value=NS(width=18,height=18)),patch.object(m.principal,'regiao_cadeado_sigilo',return_value=(250,260,45,390)):
    x,dec,lock,rem=motor()
    assert x.tratar_sigilo()
    assert [c.args for c in x.pg.click.call_args_list]==[(113,477),(112,495),(241,519),(305,520)]
    x.conferir_azul_decisao.assert_not_called() # O estado de cor não governa o cadeado.
    assert not x.decisao_pendente
    for falha in ('cadeado_ausente','cadeado_desabilitado','menu_ausente','menu_alheio','menu_permaneceu'):
        x,dec,lock,rem=motor(falha)
        try:x.tratar_sigilo()
        except RuntimeError:pass
        else:raise AssertionError(falha)
        assert x.decisao_pendente
        x.limpar_para_proximo=Mock();x.garantir_fluxo=Mock()
        try:x.recuperar_apos_erro()
        except RuntimeError as exc:assert 'neste processo' in str(exc)
        else:raise AssertionError('Não deve seguir para outro processo')
        x.limpar_para_proximo.assert_not_called();x.garantir_fluxo.assert_not_called()
        if falha in ('cadeado_ausente','cadeado_desabilitado'):assert len(x.pg.click.call_args_list)==2
        if falha in ('menu_ausente','menu_alheio'):assert len(x.pg.click.call_args_list)==3
# O menu pode ser uma janela popup, mas precisa ser do processo SAJ confirmado.
x,dec,lock,rem=motor();del x.validar_menu_remocao_decisao
estado={'pid_menu':42,'pid_ativo':42,'enabled':True}
gui=NS(IsWindow=lambda h:True,GetForegroundWindow=lambda:1,WindowFromPoint=lambda p:8,
       IsWindowVisible=lambda h:True,IsWindowEnabled=lambda h:estado['enabled'])
pids=NS(GetWindowThreadProcessId=lambda h:(1,estado['pid_menu'] if h==8 else estado['pid_ativo'] if h==1 else 42))
with patch.dict(sys.modules,{'win32gui':gui,'win32process':pids}):
    x.validar_menu_remocao_decisao(rem)
    for alteracao in ({'pid_menu':99},{'pid_ativo':99},{'enabled':False}):
        anterior=dict(estado);estado.update(alteracao)
        try:x.validar_menu_remocao_decisao(rem)
        except RuntimeError:pass
        else:raise AssertionError(alteracao)
        estado.clear();estado.update(anterior)
print('PASSOU: sem confirmação de azul, alvo Decisão + cadeado ativo + menu validado executam Remover; falhas interrompem sem limpar/avançar, menu de outro processo é bloqueado.')
