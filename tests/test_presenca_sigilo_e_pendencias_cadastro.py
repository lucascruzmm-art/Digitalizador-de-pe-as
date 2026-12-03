"""Presença do grupo, não seus rótulos: atalho sem sigilo e Enter no Cadastro."""
import importlib.machinery,importlib.util,sys,threading
from pathlib import Path
from types import SimpleNamespace as NS
from collections import namedtuple
from unittest.mock import Mock,patch
b=Path(__file__).resolve().parents[1]
loader=importlib.machinery.SourceFileLoader('teste_presenca',str(b/'robosisbajud_integrado_5func_v1.PY'))
spec=importlib.util.spec_from_loader(loader.name,loader);m=importlib.util.module_from_spec(spec);loader.exec_module(m)
Box=namedtuple('Box','left top width height')
for presente in (False,True):
    for acoes in (('peticoes','sigilo','liberacao'),('peticoes',),('sigilo',)):
        x=object.__new__(m.MotorIntegrado);x.fase='teste';x.tela_atual='autos'
        x.log=x.etapa=x.verificar=x.preparar_tela=x.preparar_autos_do_processo=Mock()
        x.arrastar_documentos_ate_fim=Mock(return_value=(0,260,250,650))
        x.localizar_grupo_sigilo=Mock(return_value=Box(73,470,80,14) if presente else None)
        x.saj_disponivel=Mock(return_value=True)
        x.retirar_sigilo_peticoes=Mock(return_value='Cadastro conferido; F5')
        x.tratar_sigilo=Mock(return_value=True);x.liberar_pecas=Mock(return_value='Peças liberadas')
        x.limpar_para_proximo=Mock()
        with patch.object(m.principal,'gravar_historico'):
            resultado=x.processo_integrado({'processo':'0000001-00.0000.8.26.0000'},acoes)
        assert x.retirar_sigilo_peticoes.call_count==int(presente and 'peticoes' in acoes)
        assert x.tratar_sigilo.call_count==int(presente and 'sigilo' in acoes)
        assert x.liberar_pecas.call_count==int('liberacao' in acoes)
        x.arrastar_documentos_ate_fim.assert_called_once() # Grupo pode estar fora da área visível inicial.
        assert x.localizar_grupo_sigilo.call_args.args[0]==(0,260,250,390)
        assert 'Concluído' in resultado
# Falha ao chegar ao fim não pode virar ausência presumida.
x.arrastar_documentos_ate_fim.side_effect=RuntimeError('Lista não chegou ao fim')
try:x.ha_pecas_sigilosas()
except RuntimeError:pass
else:raise AssertionError('Não declarar ausência de grupo com falha de rolagem')

p=object.__new__(m.PeticoesIntegradas)
p.integrador=NS(autos_hwnd=3);p.pid=42;p.pg=NS(press=Mock(),failSafeCheck=Mock())
p.parar=threading.Event();p.log=Mock()
estado={'aberto':True,'pid':42,'enabled':True,'coberto':False,'nome':'Pendências e Prazos do Processo','label':False}
gui=NS(GetForegroundWindow=lambda:1,IsWindow=lambda h:True,
       GetWindowText=lambda h:estado['nome'] if h==(5 if estado['label'] else 4) else 'Sistema de Automação da Justiça' if h==1 else '',
       IsWindowVisible=lambda h:estado['aberto'] if h in (4,5) else True,
       IsWindowEnabled=lambda h:estado['enabled'],GetParent=lambda h:4 if h==5 else 1,
       GetWindowRect=lambda h:(250,190,564,358) if h==4 else (255,195,555,215),
       WindowFromPoint=lambda p:99 if estado['coberto'] else 4,
       IsChild=lambda a,c:a==4 and c==5,
       EnumChildWindows=lambda a,cb,e:[cb(h,e) for h in (4,5)])
pids=NS(GetWindowThreadProcessId=lambda h:(1,estado['pid'] if h==1 else 42))
with patch.dict(sys.modules,{'win32gui':gui,'win32process':pids}):
    assert p.fechar_pendencias_cadastro()
    p.pg.press.assert_called_once_with('enter')
    assert not p.fechar_pendencias_cadastro() # Não repetir Enter enquanto a mesma caixa fecha.
    estado['aberto']=False;assert not p.fechar_pendencias_cadastro()
    estado['aberto']=True;estado['label']=True
    assert p.fechar_pendencias_cadastro() # Título desenhado em rótulo filho da caixa.
    assert p.pg.press.call_count==2
    for mudanca in ({'pid':99},{'enabled':False},{'coberto':True},{'nome':'Confirmação de exclusão'}):
        anterior=dict(estado);estado.update(mudanca);p._pendencia_enter_enviado=None
        assert not p.fechar_pendencias_cadastro(),mudanca
        assert p.pg.press.call_count==2
        estado.clear();estado.update(anterior)
    # verificar() chama a detecção durante as esperas do motor aprovado.
    p._pendencia_enter_enviado=None;p._ultima_busca_pendencias=-1
    p.verificar();assert p.pg.press.call_count==3
assert all(c.args==('enter',) for c in p.pg.press.call_args_list)
print('PASSOU: sem grupo pula Cadastro/cadeado e segue demais ações; com grupo mantém ambos; falha de rolagem bloqueia; Pendências no Cadastro recebem só Enter, com controle de foco/PID/título/repetição.')
