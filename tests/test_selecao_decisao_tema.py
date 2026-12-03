"""A cor do tema não pode bloquear seleção real, nem liberar cadeado sem decisão azul."""
import importlib.machinery,importlib.util,sys
from pathlib import Path
from types import SimpleNamespace as NS
from collections import namedtuple
from unittest.mock import Mock,patch
import numpy as np
import cv2
from PIL import Image
b=Path(__file__).resolve().parents[1]
loader=importlib.machinery.SourceFileLoader('teste_azul_tema',str(b/'robosisbajud_integrado_5func_v1.PY'))
spec=importlib.util.spec_from_loader(loader.name,loader);m=importlib.util.module_from_spec(spec);loader.exec_module(m)
Box=namedtuple('Box','left top width height')
base=m.MotorIntegrado.__mro__[1]
normal=Image.open(b/'imagens_saj/sigilo_decisao_texto.png').convert('RGB')
azul=Image.open(b/'imagens_saj/sigilo_decisao_azul.png').convert('RGB')
refs={'sigilo_decisao_texto':normal,'sigilo_decisao_azul':azul,'sigilo_cadeado':Image.new('RGB',(18,18))}
x=object.__new__(m.MotorIntegrado)
x.verificar=x.log=x.etapa=x.aguardar=x.tecla=x.validar_menu_remocao_decisao=Mock();x.saj_disponivel=Mock(return_value=True)
grupo=Box(70,200,80,15);regiao=(78,214,160,normal.height+8)
painel=(0,180,250,650);cadeado=Box(252,320,18,18);remover=Box(280,320,100,20)
x.arrastar_documentos_ate_fim=Mock(return_value=painel)
x.localizar_grupo_sigilo=Mock(return_value=grupo)
x.confirmar_grupo_sem_decisao=Mock(return_value=False)
x.faixa_primeira_decisao=Mock(return_value=regiao)
mods={'pyscreeze':NS(Box=Box)}

def tela_com(cor,rotulo=True):
    tela=Image.new('RGB',(600,700),'white')
    arr=np.asarray(normal).copy()
    if rotulo:
        # Preserva a palavra calibrada e muda apenas o fundo da seleção.
        branco=arr.min(axis=2)>180
        arr[branco]=cor
        tela.paste(Image.fromarray(arr),(95,216))
    else:
        tela.paste(cor,(95,216,95+normal.width,216+normal.height))
    return tela

for cor in ((153,204,234),(173,216,230),(51,153,255)):
    tela=tela_com(cor)
    x.pg=NS(size=lambda:(600,700),screenshot=lambda region:tela.crop((region[0],region[1],region[0]+region[2],region[1]+region[3])),click=Mock())
    removidos=[]
    def antigo(self,chave,**kw):
        if chave=='sigilo_decisao_azul':return None # A correspondência por cor exata falha.
        if chave=='sigilo_cadeado':return cadeado
        if chave=='sigilo_remover':
            removidos.append(1)
            return remover if len(removidos)==1 else None
        raise AssertionError(chave)
    with patch.dict(sys.modules,mods),patch.object(base,'localizar_unico',antigo),patch.object(m.principal,'carregar_referencia',side_effect=lambda k:refs[k]),patch.object(m.principal,'regiao_cadeado_sigilo',return_value=(250,180,40,470)):
        caixa=x.localizar_unico('sigilo_decisao_azul',regiao=regiao,tempo=0,opcional=True)
        assert caixa is not None,cor
        assert x.tratar_sigilo() is True,cor
    assert (261,329) in [c.args for c in x.pg.click.call_args_list]
    assert (330,330) in [c.args for c in x.pg.click.call_args_list]

# Texto não selecionado ou retângulo azul sem a palavra: cadeado permanece bloqueado.
for tela in (tela_com((255,255,255)),tela_com((190,190,190)),tela_com((153,204,234),False)):
    x.pg.screenshot=lambda region:tela.crop((region[0],region[1],region[0]+region[2],region[1]+region[3]))
    with patch.dict(sys.modules,mods),patch.object(base,'localizar_unico',return_value=None),patch.object(m.principal,'carregar_referencia',side_effect=lambda k:refs[k]):
        assert x.localizar_unico('sigilo_decisao_azul',regiao=regiao,tempo=0,opcional=True) is None
# Um azul de antialiasing mínimo não é seleção.
tela=Image.new('RGB',(600,700),'white');tela.putpixel((100,220),(0,120,215))
assert not x.conferir_azul_decisao(Box(95,216,normal.width,normal.height))
x.saj_disponivel.return_value=False
assert not x.conferir_azul_decisao(Box(95,216,normal.width,normal.height))
print('PASSOU: decisão reconhecida pela forma + seleção em três tons; rotina real clica cadeado/Remover; branco, cinza, azul sem palavra, pixel isolado e janela alheia não autorizam.')
