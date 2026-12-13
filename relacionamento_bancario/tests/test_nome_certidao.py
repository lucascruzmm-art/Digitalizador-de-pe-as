"""Nome do arquivo independente do título/sugestão do navegador."""
import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from relacionamento_bancario import sisbajud_core as core
CNJ='1506296-66.2022.8.26.0090'
DIG='15062966620228260090'
class Nome(unittest.TestCase):
 def test_formato_final_e_apenas_cnj_pdf(self):
  for processo in (CNJ,DIG):
   self.assertEqual(core.caminho_certidao(Path('resultado'),processo).name,CNJ+'.pdf')
 def test_temporario_nao_recebe_prefixo(self):
  self.assertEqual(core.caminho_certidao('.',CNJ,parcial=True).name,CNJ+'.parcial.pdf')
 def test_historicos_anteriores_compativeis(self):
  for nome in (CNJ,DIG,'CERTIDAO_'+DIG,'CERTIDAO_'+CNJ,'CERTIDÃO_'+CNJ,'certidão_'+DIG):
   self.assertTrue(core.nome_historico_certidao_compativel(Path(nome+'.pdf'),CNJ),nome)
 def test_nome_de_outro_processo_ou_invalido_nao_e_aceito(self):
  for nome in ('CERTIDAO_1506296-66.2022.8.26.0091','CERTIDAO_NUMERO DO PROCESSO','certidao','../x'):
   self.assertFalse(core.nome_historico_certidao_compativel(Path(nome+'.pdf'),CNJ),nome)
if __name__=='__main__':unittest.main(verbosity=2)
