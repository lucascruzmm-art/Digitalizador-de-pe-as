"""Ordenação azul/branca não pode impedir rolagem nem liberação selecionada."""
import importlib.machinery,importlib.util,sys
from pathlib import Path
from collections import namedtuple
from types import SimpleNamespace as NS
from unittest.mock import Mock,patch
import cv2,numpy as np
from PIL import Image
b=Path(__file__).resolve().parents[1]
loader=importlib.machinery.SourceFileLoader('teste_cronologica',str(b/'robosisbajud_integrado_5func_v1.PY'))
spec=importlib.util.spec_from_loader(loader.name,loader);m=importlib.util.module_from_spec(spec);loader.exec_module(m)
Box=namedtuple('Box','left top width height');base=m.MotorIntegrado.__mro__[1]
ref=Image.open(b/'imagens_saj/sigilo_lista.png').convert('RGB')
for azul in (False,True):
    x=object.__new__(m.MotorIntegrado);x.fase='teste';x.tela_atual='autos';x.monitorar_pendencias=False
    x.verificar=x.log=x.etapa=x.aguardar=x.preparar_tela=x.preparar_autos_do_processo=Mock()
    x.localizar_barra_cronologica_nativa=Mock(return_value=None) # Exercita a comparação real dos pixels.
    x.saj_disponivel=Mock(return_value=True)
    foco=[10];alteracoes=[]
    def focar():foco[0]=20;alteracoes.append('foco_arvore')
    ctl=NS(handle=20,class_name=lambda:'TVirtualStringTree',rectangle=lambda:NS(left=0,top=281,right=228,bottom=494),
           is_visible=lambda:True,is_enabled=lambda:True,has_style=lambda s:False,set_keyboard_focus=Mock(side_effect=focar))
    draw=ref.copy()
    if azul:
        mascara=np.asarray(ref).max(axis=2)<190
        pixels=np.zeros((*mascara.shape,3),dtype=np.uint8);pixels[:]=(0,120,215);pixels[mascara]=(255,255,255)
        draw=Image.fromarray(pixels)
    tela=Image.new('RGB',(1366,768),'white');tela.paste(draw,(13,260))
    x.pg=NS(size=lambda:(1366,768),screenshot=lambda region:tela.crop((region[0],region[1],region[0]+region[2],region[1]+region[3])),click=Mock(),hotkey=Mock())
    x.localizar_grupo_sigilo=Mock(return_value=None)
    x.retirar_sigilo_peticoes=Mock(side_effect=AssertionError('Sem sigilo, não abrir Cadastro'))
    x.tratar_sigilo=Mock(side_effect=AssertionError('Sem sigilo, não buscar cadeado'))
    x.selecionar_todas=Mock(return_value=(0,510,250,100));x.clicar=Mock();x.limpar_para_proximo=Mock()
    gui=NS(GetGUIThreadInfo=lambda tid:dict(hwndFocus=foco[0]),IsChild=lambda p,c:False)
    mods={'win32gui':gui,'pyscreeze':NS(Box=Box),'pywinauto':NS(Desktop=lambda **kw:NS(from_point=lambda *p:ctl))}
    with patch.dict(sys.modules,mods),patch.object(base,'localizar_unico',return_value=None),patch.object(m.principal,'carregar_referencia',return_value=ref),patch.object(m.principal,'gravar_historico'):
        caixa=x.localizar_unico('sigilo_lista',regiao=(0,90,500,678),tempo=0)
        assert caixa==Box(13,260,ref.width,ref.height),caixa
        assert x.localizar('sigilo_lista',regiao=(0,90,500,678),tempo=0)==caixa
        resultado=x.processo_integrado({'processo':'0000001-00.0000.8.26.0000'},('peticoes','sigilo','liberacao'))
    assert 'Peças liberadas' in resultado
    x.pg.hotkey.assert_called_once_with('alt','l');x.clicar.assert_called_once_with('liberar',pausa=2,regiao=(0,510,250,100))
    x.retirar_sigilo_peticoes.assert_not_called();x.tratar_sigilo.assert_not_called()
    if azul:assert alteracoes,'Menu azul deve permitir a transferência de foco à árvore'
    else:assert not alteracoes,'Fundo normal não exige mudar o foco'
    x.pg.click.assert_not_called() # Nenhuma alteração na ordenação ou linha escolhida.
print('PASSOU: frase real calibrada com fundo branco/letras azuis e fundo azul/letras brancas, localizar/localizar_unico, rolagem real sem barra, ausência de sigilo e liberação real Alt+L nos dois estados.')
