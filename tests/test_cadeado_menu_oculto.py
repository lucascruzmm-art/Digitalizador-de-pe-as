"""Só abrir o menu de overflow se o cadeado ativo não aparecer na barra."""
import importlib.machinery,importlib.util,sys
import cv2
from PIL import Image
from pathlib import Path
from types import SimpleNamespace as NS
from collections import namedtuple
from unittest.mock import Mock,patch
b=Path(__file__).resolve().parents[1]
loader=importlib.machinery.SourceFileLoader('teste_cadeado_overflow',str(b/'robosisbajud_integrado_5func_v1.PY'))
spec=importlib.util.spec_from_loader(loader.name,loader);m=importlib.util.module_from_spec(spec);loader.exec_module(m)
Box=namedtuple('Box','left top width height')
painel=(0,260,228,490);barra=(226,260,45,230)
grupo=Box(73,350,80,14);decisao=Box(90,370,45,14)
normal=Box(230,400,18,30);seta=Box(229,480,20,10);popup=Box(282,465,35,20);remover=Box(320,465,100,20)
def motor(via_menu=False,falha=None):
    x=object.__new__(m.MotorIntegrado)
    x.tela_atual='autos';x.log=x.etapa=x.verificar=x.aguardar=x.tecla=Mock()
    x.pg=NS(size=lambda:(1366,768),click=Mock())
    x.arrastar_documentos_ate_fim=Mock(return_value=painel)
    x.localizar_grupo_sigilo=Mock(return_value=grupo)
    x.confirmar_grupo_sem_decisao=Mock(return_value=False)
    x.contexto_decisao_sigilo=Mock(return_value=('normal',decisao))
    x.saj_disponivel=Mock(side_effect=lambda c:not (falha=='seta_encoberta' and c==seta))
    x.validar_menu_remocao_decisao=Mock()
    if falha=='popup_alheio':x.validar_menu_remocao_decisao.side_effect=RuntimeError('Menu de outro processo')
    buscas=[];menus=[]
    def localizar(chave,**kw):
        buscas.append((chave,kw.get('regiao')))
        if chave=='sigilo_cadeado':return None if via_menu else normal
        if chave=='sigilo_menu_oculto':
            assert kw['regiao']==(208,445,100,69),'A setinha deve incluir o rodapé e a borda além da árvore'
            if falha=='seta_ausente':raise RuntimeError('Seta não localizada')
            return seta
        if chave=='sigilo_cadeado_menu':
            assert kw['regiao'][0]<=popup.left<kw['regiao'][0]+kw['regiao'][2]
            if falha=='cadeado_menu_ausente':raise RuntimeError('Cadeado ativo não localizado no menu')
            return popup
        if chave=='sigilo_remover':
            menus.append(1)
            return remover if len(menus)==1 else None
        raise AssertionError(chave)
    x.localizar_unico=Mock(side_effect=localizar)
    x.localizar_cadeado_no_menu=Mock(side_effect=lambda regiao,tempo=3:localizar('sigilo_cadeado_menu',regiao=regiao))
    return x,buscas
with patch.dict(sys.modules,{'pyscreeze':NS(Box=Box)}),patch.object(m.principal,'carregar_referencia',side_effect=lambda chave:Image.new('RGB',(20,10),'gray') if chave=='sigilo_menu_oculto' else NS(width=18,height=30)),patch.object(m.principal,'regiao_cadeado_sigilo',return_value=barra):
    # O caminho aprovado não requer nenhuma captura nova.
    with patch.object(m.principal,'referencia_valida',side_effect=AssertionError('Não consultar imagens opcionais no caminho normal')):
        x,buscas=motor()
        assert x.tratar_sigilo()
        assert [c.args for c in x.pg.click.call_args_list]==[(113,357),(112,377),(239,415),(370,475)]
        assert [b[0] for b in buscas]==['sigilo_cadeado','sigilo_remover','sigilo_remover']
    with patch.object(m.principal,'referencia_valida',return_value=True):
        x,buscas=motor(True)
        assert x.tratar_sigilo()
        assert [c.args for c in x.pg.click.call_args_list]==[(113,357),(112,377),(239,485),(310,475),(370,475)]
        assert [b[0] for b in buscas][:3]==['sigilo_cadeado','sigilo_menu_oculto','sigilo_cadeado_menu']
        assert x.cadeado_no_menu
        x.validar_menu_remocao_decisao.assert_any_call(popup)
        x.validar_menu_remocao_decisao.assert_any_call(remover)
        for falha in ('seta_encoberta','seta_ausente','cadeado_menu_ausente','popup_alheio'):
            x,buscas=motor(True,falha)
            try:x.tratar_sigilo()
            except RuntimeError:pass
            else:raise AssertionError(falha)
            assert x.decisao_pendente
            assert len(x.pg.click.call_args_list)==(2 if falha in ('seta_encoberta','seta_ausente') else 3)
    with patch.object(m.principal,'referencia_valida',return_value=False):
        x,buscas=motor(True)
        try:x.tratar_sigilo()
        except RuntimeError as exc:assert 'Calibre somente as imagens opcionais' in str(exc)
        else:raise AssertionError('Sem calibração, não clicar em posição presumida')
        assert len(x.pg.click.call_args_list)==2
necessarias=m.imagens_necessarias(('sigilo',))
assert not {'sigilo_menu_oculto','sigilo_cadeado_menu'} & necessarias
assert 'sigilo_menu_oculto' in m.principal.ALVOS and 'sigilo_cadeado_menu' in m.principal.ALVOS
print('PASSOU: cadeado direto preservado sem novas imagens; só na ausência abre seta superior, valida popup, clica seta horizontal e Remover; calibração ausente, alvo encoberto e menu alheio bloqueiam.')
