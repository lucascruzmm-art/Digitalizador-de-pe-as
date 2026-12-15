"""A caixa muda de branco para seleção azul: confirmar tique sem outro Espaço."""
import sys
from pathlib import Path
from collections import namedtuple
from unittest.mock import Mock,patch
from types import SimpleNamespace as NS
from PIL import Image,ImageDraw
sys.path.insert(0,str(Path(__file__).resolve().parent))
import test_saj_continuidade as a
m=a.m;c=m.consulta_fluxo;Box=namedtuple('Box','left top width height')
def quadro(tema,marca=True,escala=1):
 s=lambda v:int(round(v*escala));cor=(0,120,215) if tema=='azul' else (52,92,120) if tema=='escuro' else (236,236,236)
 im=Image.new('RGB',(s(400),s(140)),cor);d=ImageDraw.Draw(im)
 d.rectangle((s(25),s(76),s(38),s(89)),fill=cor if tema!='claro' else 'white',outline=(220,220,220) if tema!='claro' else (90,90,90),width=max(1,s(1)))
 if marca:d.line([(s(28),s(82)),(s(31),s(86)),(s(36),s(79))],fill='white' if tema!='claro' else 'black',width=max(1,s(2)))
 return im,Box(s(25),s(76),s(14),s(14))
with patch.dict(sys.modules,pyscreeze=NS(Box=Box)):
 for tema in ('azul','escuro','claro'):
  for escala in (1,1.25,1.5,2):
   im,box=quadro(tema,True,escala);r=c.checkbox_ancorado(im,box)
   assert r is not None and r[1] is True,(tema,escala,r)
 im,box=quadro('claro',False);assert c.checkbox_ancorado(im,box)[1] is False
 # A linha azul inteira sem caixa, ou caixa colorida sem tique, não confirma seleção.
 assert c.checkbox_ancorado(Image.new('RGB',(400,140),(0,120,215)),box) is None
 im,box=quadro('azul',False);assert c.checkbox_ancorado(im,box) is None
 # Símbolo de expansão branco em azul não é um tique.
 im,box=quadro('azul',False);d=ImageDraw.Draw(im);d.line((28,82,35,82),fill='white');d.line((31,79,31,86),fill='white')
 assert c.checkbox_ancorado(im,box) is None
 # Não usa uma caixa em outra posição, mesmo que marcada.
 assert c.checkbox_ancorado(im,Box(25,110,14,14)) is None
 # Exercita pixels reais no caminho seleção -> confirmação -> F12 liberado.
 x=object.__new__(m.ObservadorIntegrado);estado={'espacos':0};clock=[0.]
 x.verificar=x.verificar_foco_consulta=x.conferir_caixa_da_linha=x.log=Mock();x.area_linha_resultado=(300,100,400,140)
 x.localizar=Mock(return_value=Box(600,680,100,14));x.aguardar=lambda t:clock.__setitem__(0,clock[0]+t)
 inicial=Image.new('RGB',(400,140),'white');d=ImageDraw.Draw(inicial);d.rectangle((25,76,38,89),outline=(80,80,80),width=2)
 def captura(region):return quadro('azul',True)[0] if estado['espacos'] else inicial
 x.pg=NS(screenshot=captura,press=Mock(side_effect=lambda k:estado.__setitem__('espacos',estado['espacos']+1)),click=Mock())
 with patch.object(m.observacao,'carregar_referencia',return_value=NS(width=21)),patch.object(c.time,'monotonic',side_effect=lambda:clock[0]):x.selecionar_processo({})
 assert estado['espacos']==1;x.pg.click.assert_not_called()
# Nova pesquisa pode levar 5 s no computador do cartório: não cortar em 3 s.
t=a.Base();t.setUp()
try:
 x=t.motor;x.tela_atual='fluxo';x.preparar_proximo_apos_erro=Mock(side_effect=lambda:(t.clock.avancar(5),x.verificar()))
 x.recuperar_apos_erro();x.preparar_proximo_apos_erro.assert_called_once()
 assert x._exigir_reconferencia and t.clock.t==5
finally:t.doCleanups()
print('PASSOU: branco/azul/escuro em quatro escalas, tique branco, caixa ancorada, seleção real com um Espaço e recuperação do Fluxo sem corte prematuro.')
