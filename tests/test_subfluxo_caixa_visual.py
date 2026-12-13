"""Usa pixels reais do detector: cabeçalho azul com +/- e checkbox da linha."""
import importlib.machinery,importlib.util,sys,time,unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock,patch
from collections import namedtuple
from PIL import Image,ImageDraw
import cv2
BASE=Path(__file__).resolve().parents[1]
loader=importlib.machinery.SourceFileLoader('visual1372',str(BASE/'robosisbajud_integrado_5func_v1.PY'))
spec=importlib.util.spec_from_loader(loader.name,loader);m=importlib.util.module_from_spec(spec);loader.exec_module(m)
c=m.consulta_fluxo;Box=namedtuple('Box','left top width height')


def tela(subfluxo=True,ativo=False,marcada=False,simbolo='-',escala=1.,extra=False):
 S=lambda n:int(round(n*escala))
 im=Image.new('RGB',(S(600),S(220)),'white');d=ImageDraw.Draw(im)
 if subfluxo:
  d.rectangle((S(0),S(50),S(599),S(69)),fill=(154,201,234) if ativo else (215,215,215))
  d.rectangle((S(7),S(55),S(17),S(65)),fill='white',outline=(100,100,100),width=max(1,S(1)))
  d.line((S(9),S(60),S(15),S(60)),fill='black',width=max(1,S(1)))
  if simbolo=='+':d.line((S(12),S(57),S(12),S(63)),fill='black',width=max(1,S(1)))
 if marcada and not subfluxo:
  d.rectangle((S(0),S(70),S(599),S(96)),fill=(154,201,234))
 d.rectangle((S(25),S(76),S(38),S(89)),fill='white',outline=(100,100,100),width=max(1,S(2)))
 if marcada:d.line([(S(28),S(82)),(S(31),S(86)),(S(36),S(79))],fill='black',width=max(1,S(2)))
 if extra:d.rectangle((S(25),S(130),S(38),S(143)),fill='white',outline=(100,100,100),width=max(1,S(2)))
 return im

class BasePixels(unittest.TestCase):
 def setUp(self):
  self.p=patch.dict(sys.modules,{'pyscreeze':NS(Box=Box)});self.p.start();self.addCleanup(self.p.stop)
 def detectar(self,im,escala=1.):return m.observacao.detectar_caixas_resultado(im,int(round(21*escala)))

class Pixels(BasePixels):
 def test_reproduz_erro_anterior_apos_primeiro_espaco(self):
  antes=tela(ativo=False);depois=tela(ativo=True)
  self.assertEqual(len(self.detectar(antes)),1)
  candidatos=self.detectar(depois);self.assertEqual(len(candidatos),2)
  filtrados=c.caixas_de_processo(depois,candidatos)
  self.assertEqual(filtrados,[(Box(25,76,14,14),False,'branco')])
 def test_subfluxo_azul_com_mais_ou_menos_nao_e_checkbox(self):
  for simbolo in ('+','-'):
   for escala in (1.,1.25,1.5,2.):
    im=tela(ativo=True,simbolo=simbolo,escala=escala)
    validos=c.caixas_de_processo(im,self.detectar(im,escala))
    self.assertEqual(len(validos),1,(simbolo,escala,validos));self.assertFalse(validos[0][1])
 def test_marcacao_de_verdade_e_reconhecida_com_cabecalho_azul(self):
  for escala in (1.,1.25,1.5,2.):
   im=tela(ativo=True,marcada=True,escala=escala)
   validos=c.caixas_de_processo(im,self.detectar(im,escala))
   self.assertEqual(len(validos),1);self.assertTrue(validos[0][1])
 def test_sem_cabecalho_mantem_unica_caixa(self):
  for marcada in (False,True):
   im=tela(subfluxo=False,marcada=marcada)
   validos=c.caixas_de_processo(im,self.detectar(im))
   self.assertEqual(len(validos),1);self.assertEqual(validos[0][1],marcada)
 def test_ancora_limita_a_conferencia_a_mesma_caixa(self):
  im=tela(ativo=True,extra=True);brutos=self.detectar(im)
  self.assertEqual(len(c.caixas_de_processo(im,brutos)),2)
  self.assertEqual(c.caixas_de_processo(im,brutos,Box(25,76,14,14)),[(Box(25,76,14,14),False,'branco')])
 def test_ancora_sumiu_nao_escolhe_outra_linha(self):
  im=tela(ativo=True,extra=True)
  self.assertEqual(c.caixas_de_processo(im,self.detectar(im),Box(25,180,14,14)),[])
 def test_marcado_e_desmarcado_das_referencias_aprovadas(self):
  for nome,marcada in (('obs_caixa_marcada.png',True),('obs_caixa_vazia.png',False)):
   im=Image.new('RGB',(600,220),'white');ref=Image.open(BASE/'imagens_saj'/nome).convert('RGB');im.paste(ref,(20,75))
   validos=c.caixas_de_processo(im,self.detectar(im))
   self.assertEqual(len(validos),1,(nome,validos));self.assertEqual(validos[0][1],marcada)

class SelecaoPorImagem(BasePixels):
 def motor(self,subfluxo=True,extra_apos_espaco=False):
  x=object.__new__(m.ObservadorIntegrado);estado={'espacos':0};clock=[0.]
  x.verificar=x.verificar_foco_consulta=x.conferir_caixa_da_linha=x.log=Mock()
  x.area_linha_resultado=(278,168,600,220)
  x.aguardar=lambda n:clock.__setitem__(0,clock[0]+n)
  def captura(region):
   im=tela(subfluxo=subfluxo,ativo=estado['espacos']>=1,marcada=estado['espacos']>=(2 if subfluxo else 1),extra=extra_apos_espaco and estado['espacos']>=1)
   if tuple(region)==x.area_linha_resultado:return im
   return im.crop((region[0]-278,region[1]-168,region[0]-278+region[2],region[1]-168+region[3]))
  x.pg=NS(screenshot=captura,press=Mock(side_effect=lambda tecla:estado.__setitem__('espacos',estado['espacos']+1)),click=Mock())
  x.localizar=Mock(return_value=Box(600,680,100,14))
  return x,estado,clock
 def test_fluxo_visual_com_subfluxo_primeiro_so_seleciona_cabecalho(self):
  x,estado,clock=self.motor(True)
  with patch.object(c.time,'monotonic',side_effect=lambda:clock[0]):x.selecionar_processo({})
  self.assertEqual(estado['espacos'],2);x.pg.click.assert_not_called();self.assertIsNone(x._ancora_selecao)
  self.assertTrue(x.caixa_resultado_visivel()[1])
 def test_fluxo_visual_sem_subfluxo_primeiro_ja_marca(self):
  x,estado,clock=self.motor(False)
  with patch.object(c.time,'monotonic',side_effect=lambda:clock[0]):x.selecionar_processo({})
  self.assertEqual(estado['espacos'],1);x.pg.click.assert_not_called()
 def test_outra_caixa_apareceu_apos_espaco_nao_perde_alvo_original(self):
  x,estado,clock=self.motor(True,True)
  with patch.object(c.time,'monotonic',side_effect=lambda:clock[0]):x.selecionar_processo({})
  self.assertEqual(estado['espacos'],2);x.pg.click.assert_not_called()
 def test_duas_caixas_de_processo_antes_da_selecao_continuam_ambiguas(self):
  x,estado,clock=self.motor(True);x.pg.screenshot=lambda region:tela(ativo=True,extra=True)
  with self.assertRaisesRegex(RuntimeError,'Mais de uma caixa de processo'):x.selecionar_processo({})
  x.pg.press.assert_not_called();self.assertIsNone(x._ancora_selecao)

if __name__=='__main__':unittest.main(verbosity=2)
