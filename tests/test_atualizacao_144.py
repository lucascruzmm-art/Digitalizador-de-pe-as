import tempfile,unittest
from pathlib import Path
from unittest.mock import Mock,patch
from historico_controle import limpar_arquivos,solicitar
from indicadores_consulta import CORES
class Atualizacao144(unittest.TestCase):
 def test_apagar_somente_historico_preserva_pdfs_e_relatorios(self):
  for modo,nome in [('minutar','HISTORICO_MINUTAR.jsonl'),('desdobramento','HISTORICO_DESDOBRAMENTO.json'),('relacionamento','REGISTRO_RELACIONAMENTO.jsonl')]:
   with tempfile.TemporaryDirectory() as t:
    base=Path(t);pasta=base/'Execucao_1' if modo=='relacionamento' else base;pasta.mkdir(exist_ok=True)
    (pasta/nome).write_text('historico');(pasta/'processo.pdf').write_bytes(b'pdf');(pasta/'RESULTADO.xlsx').write_bytes(b'xlsx');(pasta/'nao_apagar.json').write_text('config')
    limpar_arquivos(modo,base)
    self.assertFalse((pasta/nome).exists());self.assertTrue((pasta/'processo.pdf').exists());self.assertTrue((pasta/'RESULTADO.xlsx').exists());self.assertTrue((pasta/'nao_apagar.json').exists())
 def test_saj_limpa_ambos_csv(self):
  with tempfile.TemporaryDirectory() as t:
   for n in ('historico_saj.csv','historico_saj_beta.csv'):Path(t,n).write_text('historico')
   self.assertEqual(limpar_arquivos('saj',raiz_saj=t),2)
 def test_confirmacao_unica_nao_apaga_antes_do_sim(self):
  app=Mock(executando=False,rel_operando=False,min_operando=False,des_operando=False);app.modo_execucao.return_value='minutar'
  with patch('historico_controle.efetivar') as limpar:
   solicitar(app);limpar.assert_not_called();botoes=app.mostrar_aviso.call_args.args[2]
   botoes[1][1]();limpar.assert_not_called();botoes[0][1]();limpar.assert_called_once_with(app,'minutar')
 def test_indicadores_nome_mesma_paleta_azul(self):
  self.assertEqual(CORES['NOME VALIDADO'],CORES['COM RELACIONAMENTO']);self.assertEqual(CORES['NOME DIVERGENTE'],('#a65008','#ffedd5'))
if __name__=='__main__':unittest.main()
