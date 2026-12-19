"""Protocolo visível sem rótulo HWND, como nos TLabel do Delphi."""
import sys,unittest,json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace as NS
from unittest.mock import patch,Mock
sys.path.insert(0,str(Path(__file__).resolve().parent))
from test_cadastro_cortado_1425 import Cadastro,m,c
class Protocolo(Cadastro):
 def cs(self):
  return [(5,'','TCXDBMASKEDIT',(650,110,850,132)),(6,'','EDIT',(880,110,960,132)),(8,'','SysTreeView32',(240,100,550,600))]
 def test_protocolo_sem_rotulo_nativo_nos_dois_caminhos(self):
  for origem in ('autos','digitalizacao'):
   self.x.integrador.tela_atual=origem;self.x.arvore_nativa=8
   with patch.object(c,'controles',return_value=self.cs()),patch.object(c,'texto_controle',side_effect=lambda h:'WEFM.24.70201517-6' if h==5 else ''),patch.object(m.peticoes.Motor,'protocolo',return_value=None):
    self.assertEqual(self.x.protocolo(),'nativo:WEFM.24.70201517-6')
  self.x.pg.click.assert_not_called()
 def test_painel_e_delimitado_pela_arvore_real_sem_proporcao_fixa(self):
  self.rect[2]=(0,0,960,650);self.rect[8]=(10,120,310,550);self.x.arvore_nativa=8
  cs=[(5,'','EDIT',(360,130,600,154))]
  with patch.object(c,'texto_controle',return_value='WEFM.24.70201517-6'):
   self.assertEqual(self.x.protocolo_pelo_valor_nativo(2,cs),'nativo:WEFM.24.70201517-6')
 def test_camadas_do_mesmo_campo_nao_criam_falsa_ambiguidade(self):
  cs=self.cs()+[(9,'','EDIT',(650,110,850,132))]
  with patch.object(c,'texto_controle',side_effect=lambda h:'WEFM.24.70201517-6' if h in (5,9) else ''):
   self.assertEqual(self.x.protocolo_pelo_valor_nativo(2,cs),'nativo:WEFM.24.70201517-6')
 def test_dois_valores_distintos_nao_autorizam_escolha(self):
  cs=self.cs()+[(9,'','EDIT',(650,135,850,155))]
  with patch.object(c,'texto_controle',side_effect=lambda h:{5:'WEFM.24.70201517-6',9:'WEFM.24.70201518-4'}.get(h,'')):
   with self.assertRaisesRegex(RuntimeError,'Mais de um protocolo distinto'):self.x.protocolo_pelo_valor_nativo(2,cs)
  self.x.pg.click.assert_not_called()
 def test_outro_numero_ou_campo_fora_do_painel_nao_e_protocolo(self):
  cs=[(5,'','EDIT',(230,110,400,132)),(6,'','EDIT',(650,510,850,532)),(9,'','EDIT',(650,110,850,132))]
  with patch.object(c,'texto_controle',side_effect=lambda h:'WEFM.24.70201517-6' if h in (5,6) else '1580506-17.2017.8.26.0090'):
   self.assertIsNone(self.x.protocolo_pelo_valor_nativo(2,cs))
 def test_sem_confirmacao_do_processo_nao_usa_a_alternativa(self):
  self.x.processo_confirmado=False
  with patch.object(c,'texto_controle') as ler:self.assertIsNone(self.x.protocolo_pelo_valor_nativo(2,self.cs()))
  ler.assert_not_called()

class Versao(unittest.TestCase):
 def test_json_e_origem_unica_dos_rotulos(self):
  from versao_aplicativo import ler_versao
  with TemporaryDirectory() as pasta:
   p=Path(pasta)/'VERSAO.json';p.write_text(json.dumps({'titulo':'Robô Sisbajud TJSP - Integrado - Versão 1.4.31'}))
   self.assertEqual(ler_versao(p),('Robô Sisbajud TJSP - Integrado - Versão 1.4.31','1.4.31'))
   p.write_text('{}');self.assertEqual(ler_versao(p)[1],'não identificada')
if __name__=='__main__':unittest.main()
