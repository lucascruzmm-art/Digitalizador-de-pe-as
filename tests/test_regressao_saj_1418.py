"""Regressões: Digitalização sem Fluxo e linha sem modelo visual."""
import unittest,sys,importlib.machinery,importlib.util
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock,patch
from PIL import Image,ImageDraw
b=Path(__file__).resolve().parents[1];sys.path.insert(0,str(b))
loader=importlib.machinery.SourceFileLoader('integrado_1418',str(b/'robosisbajud_integrado_5func_v1.PY'));spec=importlib.util.spec_from_loader(loader.name,loader);m=importlib.util.module_from_spec(spec);loader.exec_module(m)
class Regressao(unittest.TestCase):
 def modulos(self,titulo='Sistema de Automação da Justiça - Primeiro Grau',habilitado=True,pid=42):
  return {'win32gui':NS(GetForegroundWindow=lambda:1,IsWindow=lambda h:True,GetAncestor=lambda h,f:1,GetWindowText=lambda h:titulo if h==1 else 'Digitalização de Peças Processuais',IsWindowVisible=lambda h:True,IsWindowEnabled=lambda h:habilitado,EnumChildWindows=lambda h,cb,e:cb(3,e),GetWindowRect=lambda h:(0,0,900,650),GetClassName=lambda h:'TForm',GetParent=lambda h:1),'win32process':NS(GetWindowThreadProcessId=lambda h:(1,pid))}
 def test_juntada_sem_abrir_consulta_encontra_digitalizacao(self):
  with patch.dict(sys.modules,self.modulos()):self.assertEqual(m.navegacao.localizar_pagina(NS(),'Digitalização de Peças Processuais'),3)
 def test_outro_programa_nao_e_adotado(self):
  with patch.dict(sys.modules,self.modulos(titulo='Outro programa')):self.assertIsNone(m.navegacao.localizar_pagina(NS(),'Digitalização de Peças Processuais'))
 def test_modal_bloqueando_nao_permite_atalho(self):
  with patch.dict(sys.modules,self.modulos(habilitado=False)):self.assertIsNone(m.navegacao.localizar_pagina(NS(),'Digitalização de Peças Processuais'))
 def test_pid_diferente_nao_e_adotado(self):
  with patch.dict(sys.modules,self.modulos()):self.assertIsNone(m.navegacao.localizar_pagina(NS(observador=NS(pid_saj=99)),'Digitalização de Peças Processuais'))
 def linha(self,numero='1500018-07.2019.8.26.0090'):
  return dict(text=numero,left=55,top=30,width=240,height=16)
 def imagem(self,duas=False):
  im=Image.new('RGB',(400,100),'white');d=ImageDraw.Draw(im);d.rectangle((32,30,47,45),outline='black',width=1)
  if duas:d.rectangle((10,30,25,45),outline='black',width=1)
  return im
 def test_numero_completo_e_caixa_independem_do_modelo(self):
  r=m.consulta_fluxo.caixa_por_numero(self.imagem(),[self.linha()],'1500018-07.2019.8.26.0090');self.assertIsNotNone(r);self.assertFalse(r[1])
 def test_numero_errado_ou_incompleto_nao_seleciona(self):
  for numero in ('1500019-07.2019.8.26.0090','1500018-07.2019'):
   self.assertIsNone(m.consulta_fluxo.caixa_por_numero(self.imagem(),[self.linha(numero)],'1500018-07.2019.8.26.0090'))
 def test_duas_linhas_ou_duas_caixas_nao_selecionam(self):
  self.assertIsNone(m.consulta_fluxo.caixa_por_numero(self.imagem(),[self.linha(),self.linha()],'1500018-07.2019.8.26.0090'))
  self.assertIsNone(m.consulta_fluxo.caixa_por_numero(self.imagem(True),[self.linha()],'1500018-07.2019.8.26.0090'))
if __name__=='__main__':unittest.main()
