"""Setinha pode estar abaixo da árvore e mudar de fundo no hover."""
import importlib.machinery,importlib.util,sys
from pathlib import Path
from types import SimpleNamespace as NS
from collections import namedtuple
from unittest.mock import Mock,patch
import cv2
from PIL import Image,ImageDraw
b=Path(__file__).resolve().parents[1]
loader=importlib.machinery.SourceFileLoader('teste_rodape_seta',str(b/'robosisbajud_integrado_5func_v1.PY'))
spec=importlib.util.spec_from_loader(loader.name,loader);m=importlib.util.module_from_spec(spec);loader.exec_module(m)
Box=namedtuple('Box','left top width height')
painel=(0,260,228,478)
ref=Image.new('RGB',(22,11),(240,240,240));d=ImageDraw.Draw(ref)
d.line((16,3,18,5,20,3),fill='black',width=1);d.line((16,5,18,7,20,5),fill='black',width=1)
d.line((8,4,6,6,8,8),fill='black',width=1)
x=object.__new__(m.MotorIntegrado);x.verificar=x.log=Mock()
x.localizar_unico=Mock(return_value=None) # Cor exata antiga falha; testar a comparação real dos traços.
mods={'pyscreeze':NS(Box=Box)}
for cor in ((218,218,218),(173,216,230)):
    tela=Image.new('RGB',(1366,768),(250,250,250))
    botao=ref.copy();pixels=botao.load()
    for yy in range(botao.height):
        for xx in range(botao.width):
            if pixels[xx,yy]!=(0,0,0):pixels[xx,yy]=cor
    tela.paste(botao,(226,484)) # Botão completo abaixo do limite y478 da árvore.
    # Uma seta idêntica do painel INFERIOR não pode participar da busca.
    tela.paste(botao,(226,618))
    x.pg=NS(size=lambda:(1366,768),screenshot=lambda region:tela.crop((region[0],region[1],region[0]+region[2],region[1]+region[3])))
    with patch.dict(sys.modules,mods),patch.object(m.principal,'carregar_referencia',return_value=ref):
        caixa=x.localizar_seta_menu_sigilo(painel)
        x.localizar_unico.return_value=Box(206,484,10,11) # Seta horizontal à esquerda não autoriza clique.
        assert x.localizar_seta_menu_sigilo(painel)==caixa
        x.localizar_unico.return_value=None
    assert caixa==Box(226,484,22,11),caixa
    regiao=x.localizar_unico.call_args.kwargs['regiao']
    assert regiao[1]+regiao[3]>=495 and regiao[1]+regiao[3]<618
# Ausência e ambiguidade mantêm a etapa bloqueada, sem coordenada fixa.
for duplicada in (False,True):
    tela=Image.new('RGB',(1366,768),'white')
    if duplicada:
        tela.paste(ref,(226,446));tela.paste(ref,(226,484))
    x.pg.screenshot=lambda region:tela.crop((region[0],region[1],region[0]+region[2],region[1]+region[3]))
    with patch.dict(sys.modules,mods),patch.object(m.principal,'carregar_referencia',return_value=ref):
        try:x.localizar_seta_menu_sigilo(painel)
        except RuntimeError as exc:assert 'única' in str(exc)
        else:raise AssertionError('Sem correspondência única não clicar')
print('PASSOU: seta abaixo do limite antigo da árvore, fundo cinza/hover azul e correspondência real dos traços; seta inferior excluída; ausência e ambiguidade bloqueiam.')
