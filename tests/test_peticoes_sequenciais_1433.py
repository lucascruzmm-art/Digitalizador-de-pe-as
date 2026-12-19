"""Duas petições marcadas: conferência real, cliques e Save separados."""
import sys,unittest
from pathlib import Path
from unittest.mock import Mock,patch
from PIL import Image,ImageDraw
sys.path.insert(0,str(Path(__file__).resolve().parent))
from test_cadastro_cortado_1425 import Cadastro,m,c
class Sequencia(Cadastro):
 def test_duas_peticoes_marcadas_sao_desmarcadas_e_salvas_separadamente(self):
  x=self.x;self.rect[2]=(200,20,1050,700);self.rect[6]=(230,650,290,670);self.rect[7]=(340,650,400,670)
  x.arvore_nativa=8;x.itens_nativos=['PET1','PET2'];x.integrador.etapa=Mock();x.conferidas=x.salvas=x.nao_identificadas=0;x.registrar=Mock();x.ancora=None
  x.atualizar_lista_apos_salvar=Mock();x.aguardar_saj_apos_salvar=Mock()
  atual=[0];marcadas=[True,True];salvas=[]
  x.linha.side_effect=lambda:x.itens_nativos[atual[0]]
  def captura(region=None):
   im=Image.new('RGB',(1200,800),'white');ImageDraw.Draw(im).text((653,114),['WEFM.24.70201517-6','WEFM.24.70200918-4'][atual[0]],fill=(140,140,140))
   return im.crop((region[0],region[1],region[0]+region[2],region[1]+region[3])) if region else im
  x.pg.screenshot.side_effect=captura
  def clique(px,py):
   if 650<=px<=800 and 420<=py<=440:
    self.assertTrue(marcadas[atual[0]]);marcadas[atual[0]]=False
   elif 230<=px<=290 and 650<=py<=670:
    self.assertFalse(marcadas[atual[0]]);salvas.append(atual[0]);self.desabilitado.add(6)
   else:raise AssertionError(('Clique inesperado',px,py))
  x.pg.click.side_effect=clique
  original=c.controles
  def cs(pagina,pid):
   return [(h,'LEGENDA INTERNA' if h==5 else n,cl,r) for h,n,cl,r in original(pagina,pid) if h!=4]
  with patch.object(c,'controles',side_effect=cs),patch.object(c,'texto_controle',return_value=''),patch.object(c,'mensagem',side_effect=lambda *a:int(marcadas[atual[0]])),patch.object(m.peticoes.Motor,'protocolo',return_value=None):
   for i in range(2):
    atual[0]=i;self.desabilitado.discard(6);x.processar_item(i+1,x.itens_nativos[i])
  self.assertEqual(marcadas,[False,False]);self.assertEqual(salvas,[0,1]);self.assertEqual((x.conferidas,x.salvas,x.nao_identificadas),(2,2,0))
  self.assertEqual(x.pg.click.call_count,4);x.pg.hotkey.assert_not_called()
if __name__=='__main__':unittest.main()
