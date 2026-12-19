"""Janela normal mantém a leitura aprovada; a camada de janela cortada não a bloqueia."""
import sys,unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock,patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
from test_cadastro_cortado_1425 import Cadastro,m,c
class Normal(Cadastro):
 def preparar_normal(self):
  self.rect[2]=(200,20,1050,700);self.rect[6]=(230,650,290,670);self.rect[7]=(340,650,400,670)
  x=self.x;x.ancora=NS(left=200,top=20);x.layout={'_base_titulo':[200,20,300,24],'sigilo_marcado':[450,400,20,20],'sigilo_desmarcado':[450,400,20,20],'protocolo':[450,90,200,22]}
  return x
 def test_visual_original_precede_rejeicao_nativa_na_janela_normal(self):
  x=self.preparar_normal();box=NS(left=650,top=420,width=20,height=20)
  with patch.object(m.peticoes.Motor,'estado_sigilo',return_value=(True,box)) as original,patch.object(c,'acessivel',return_value=False),patch.object(c,'mensagem',side_effect=AssertionError('Não substituir a leitura original confirmada')):
   self.assertEqual(x.estado_sigilo(),(True,box))
  original.assert_called_once()
 def test_titulo_da_janela_normal_aguarda_imagem_original_antes_de_mudar_ancora(self):
  x=self.preparar_normal();box=NS(left=230,top=30,width=300,height=20)
  with patch.object(m.peticoes.Motor,'localizar',side_effect=[None,box]) as buscar:
   self.assertIs(x.localizar('titulo',tempo=2),box)
  self.assertEqual(buscar.call_args_list[1].kwargs['tempo'],2)
 def test_protocolo_original_nao_e_substituido_por_assinatura_nativa(self):
  x=self.preparar_normal()
  with patch.object(m.peticoes.Motor,'protocolo',return_value='assinatura-original') as original,patch.object(c,'texto_controle',side_effect=AssertionError('Não substituir protocolo confirmado')):
   self.assertEqual(x.protocolo(),'assinatura-original')
  original.assert_called_once()
 def test_uma_peticao_desmarca_salva_e_reconfere_pelo_procedimento_existente(self):
  x=self.preparar_normal();marcado=[True];box=NS(left=650,top=420,width=20,height=20)
  x.integrador.etapa=Mock();x.conferidas=x.salvas=x.nao_identificadas=0;x.arvore_nativa=8;x.atualizar_lista_apos_salvar=Mock();x.aguardar_saj_apos_salvar=Mock();x.registrar=Mock()
  def clique(px,py):
   if px==660 and py==430:marcado[0]=False
   elif 230<=px<=290 and 650<=py<=670:self.desabilitado.add(6)
   else:raise AssertionError(('Clique inesperado',px,py))
  x.pg.click.side_effect=clique
  acessivel=c.acessivel
  with patch.object(m.peticoes.Motor,'estado_sigilo',side_effect=lambda *a:(marcado[0],box)),patch.object(m.peticoes.Motor,'protocolo',return_value='assinatura-original'),patch.object(c,'acessivel',side_effect=lambda pagina,h,r:False if h==3 else acessivel(pagina,h,r)):
   x.processar_item(1,'PET1')
  self.assertFalse(marcado[0]);self.assertEqual(x.salvas,1);self.assertEqual(x.conferidas,1);self.assertEqual(x.nao_identificadas,0)
  self.assertEqual(x.pg.click.call_count,2);x.pg.hotkey.assert_not_called();x.atualizar_lista_apos_salvar.assert_called_once_with('PET1')
 def test_sem_visual_confirmado_mantem_alternativa_nativa(self):
  x=self.preparar_normal();self.marcado=True
  with patch.object(m.peticoes.Motor,'estado_sigilo',return_value=(None,None)),patch.object(m.peticoes.Motor,'protocolo',return_value=None):
   self.assertIs(x.estado_sigilo()[0],True);self.assertEqual(x.protocolo(),'nativo:12345')
 def test_diagnostico_distingue_caixa_de_protocolo(self):
  x=self.preparar_normal()
  with patch.object(x,'estado_sigilo',return_value=(True,None)),patch.object(x,'protocolo',return_value=None):x.diagnosticar_dados()
  self.assertIn('protocolo',x._motivo_leitura);self.assertNotIn('caixa Sigilo externo não identificada',x._motivo_leitura)
if __name__=='__main__':unittest.main()
