"""Campo de protocolo visível cujo texto não está disponível pelo Windows."""
import sys,unittest
from pathlib import Path
from unittest.mock import Mock,patch
from PIL import Image,ImageDraw
sys.path.insert(0,str(Path(__file__).resolve().parent))
from test_cadastro_cortado_1425 import Cadastro,m,c
class Visual(Cadastro):
 def preparar(self):
  x=self.x;x.arvore_nativa=8;x.itens_nativos=['PET1']
  cs=[(5,'','TCXDBMASKEDIT',self.rect[5]),(6,'','EDIT',(880,110,960,132))]
  im=Image.new('RGB',(1200,1000),'white');ImageDraw.Draw(im).text((653,114),'WEFM.24.70200918-4',fill=(140,140,140))
  x.pg.screenshot.side_effect=lambda region=None:im.crop((region[0],region[1],region[0]+region[2],region[1]+region[3])) if region else im
  return x,cs,im
 def test_campo_sem_texto_reconhecido_nas_duas_origens(self):
  x,cs,im=self.preparar()
  with patch.object(c,'texto_controle',return_value=''):
   for origem in ('autos','digitalizacao'):
    x.integrador.tela_atual=origem
    valor=x.protocolo_visual_do_campo(2,cs,im)
    self.assertTrue(valor.startswith('visual-campo:'))
    self.assertEqual(valor,x.protocolo_visual_do_campo(2,cs))
 def test_campo_vazio_nao_autoriza_alteracao(self):
  x,cs,im=self.preparar();ImageDraw.Draw(im).rectangle((650,110,850,132),fill='white')
  with patch.object(c,'texto_controle',return_value=''):
   self.assertIsNone(x.protocolo_visual_do_campo(2,cs,im))
 def test_raiz_selecionada_nao_autoriza(self):
  x,cs,im=self.preparar();x.linha.return_value='RAIZ'
  with patch.object(c,'texto_controle',return_value=''):
   self.assertIsNone(x.protocolo_visual_do_campo(2,cs,im))
 def test_campos_ambiguos_nao_autorizam(self):
  x,cs,im=self.preparar();cs.append((9,'','EDIT',(650,135,850,157)))
  with patch.object(c,'texto_controle',return_value=''),patch.object(c,'acessivel',return_value=True):
   self.assertIsNone(x.protocolo_visual_do_campo(2,cs,im))
 def test_legenda_nativa_nao_e_confundida_com_texto_do_protocolo(self):
  x,cs,im=self.preparar();cs[0]=(5,'TEXTO NAO DISPONIVEL','TCXDBMASKEDIT',self.rect[5])
  with patch.object(c,'texto_controle',return_value='TEXTO NAO DISPONIVEL'):
   self.assertTrue(x.protocolo_visual_do_campo(2,cs,im).startswith('visual-campo:'))
 def test_edit_interno_e_container_nao_criam_falsa_ambiguidade(self):
  x,cs,im=self.preparar();cs.append((9,'','TCXDBTEXTEDIT',(648,108,852,134)))
  with patch.object(c,'texto_controle',return_value=''),patch.object(c,'acessivel',return_value=True):
   esperado=x.protocolo_visual_do_campo(2,cs[:2],im)
   self.assertEqual(esperado,x.protocolo_visual_do_campo(2,cs,im))
 def test_protocolo_diferente_produz_assinatura_diferente(self):
  x,cs,im=self.preparar()
  with patch.object(c,'texto_controle',return_value=''):
   antes=x.protocolo_visual_do_campo(2,cs,im)
   ImageDraw.Draw(im).rectangle((653,114,780,129),fill='white');ImageDraw.Draw(im).text((653,114),'WEFM.24.99999999-4',fill=(140,140,140))
   self.assertNotEqual(antes,x.protocolo_visual_do_campo(2,cs,im))
 def test_ocr_le_protocolo_sem_campo_nativo_e_rejeita_outro_rotulo(self):
  x,cs,im=self.preparar()
  palavras=[{'text':'Nº','left':88,'top':22},{'text':'do','left':103,'top':22},
            {'text':'protocolo','left':119,'top':22},{'text':'Volumes','left':320,'top':22}]
  valor={'text':'WEFM.24.70200918-4','left':88,'top':40}
  x.ler_protocolo_ocr=Mock(return_value=[{'words':palavras},valor])
  with patch.object(c,'controles',return_value=[]),patch.object(m.peticoes.Motor,'protocolo',return_value=None):
   self.assertEqual(x.protocolo(im),'ocr:WEFM.24.70200918-4')
   self.assertEqual(x.protocolo(im),'ocr:WEFM.24.70200918-4')
   x.ler_protocolo_ocr.assert_called_once()
   x._ocr_protocolo=None
   palavras[2]['text']='documento'
   self.assertIsNone(x.protocolo(im))
 def test_protocolo_com_pontuacao_errada_no_ocr_usa_imagem(self):
  x,cs,im=self.preparar()
  x.ler_protocolo_ocr=Mock(return_value=[
   {'text':'protocolo','left':103,'top':45,'width':60,'height':12},
   {'text':'WEFM24702009184','left':103,'top':59,'width':128,'height':14}])
  with patch.object(c,'controles',return_value=[]),patch.object(m.peticoes.Motor,'protocolo',return_value=None):
   valor=x.protocolo(im)
   self.assertTrue(valor.startswith('imagem-protocolo:'))
   self.assertEqual(valor,x.protocolo(im))
 def test_desabilitada_desmarcada_com_peticao_selecionada(self):
  x,cs,im=self.preparar();self.desabilitado.add(3)
  self.assertIs(x.estado_sigilo()[0],False)
  self.marcado=True
  self.assertIsNone(x.estado_sigilo()[0])
 def test_alternativa_integrada_na_leitura_do_protocolo(self):
  x,cs,im=self.preparar()
  with patch.object(c,'controles',return_value=cs),patch.object(c,'texto_controle',return_value=''),patch.object(m.peticoes.Motor,'protocolo',return_value=None):
   self.assertTrue(x.protocolo(im).startswith('visual-campo:'))
if __name__=='__main__':unittest.main()
