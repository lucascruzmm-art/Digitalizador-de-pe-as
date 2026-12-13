import sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from openpyxl import Workbook,load_workbook
import sisbajud_core as core
from planilhas import ler_planilha,exportar_excel,modelo_excel,escrever_csv_core
from navegador import endereco_local,pagina_sisbajud
P='1500001-00.2026.8.26.0090'
class Regras(unittest.TestCase):
 def test_cpf_cnpj_raiz(self):
  self.assertEqual(core.documento_consulta('012.345.678-90'),'01234567890')
  self.assertEqual(core.documento_consulta('01.234.567/0001-89'),'01234567')
  self.assertEqual(core.documento_consulta('01.234.567'),'01234567')
  with self.assertRaises(ValueError):core.documento_consulta(1234567890)
 def test_certidao_doc_e_titulo(self):
  self.assertTrue(core.certidao_corresponde('CERTIDAO DE IMPOSSIBILIDADE DE PROTOCOLO CNPJ RAIZ 01.234.567','01234567000189'))
  self.assertFalse(core.certidao_corresponde('CERTIDAO DE IMPOSSIBILIDADE DE PROTOCOLO CPF 999.999.999-99','01234567890'))
  self.assertFalse(core.certidao_corresponde('Outro documento CPF 012.345.678-90','01234567890'))
 def test_excel_aliases_texto_e_saida(self):
  with tempfile.TemporaryDirectory() as tmp:
   p=Path(tmp);f=p/'entrada.xlsx'
   for nome in ('Documento','CPF/CNPJ do executado'):
    wb=Workbook();ws=wb.active;ws.append(['Número do Processo',nome]);ws.append([P,'012.345.678-90']);wb.save(f)
    antes=f.read_bytes();r=ler_planilha(f);self.assertEqual(r[0]['documento'],'01234567890')
    self.assertEqual(f.read_bytes(),antes)
    r[0]['resultado']='COM RELACIONAMENTO';saida=p/'saida.xlsx';exportar_excel(saida,r)
    out=load_workbook(saida);self.assertEqual([c.value for c in out.active[1]],['Número do Processo','Documento','Resultado'])
    self.assertEqual(out.active['B2'].value,'012.345.678-90');self.assertEqual(out.active['C2'].value,'COM RELACIONAMENTO');out.close()
    csv=p/'entrada.csv';escrever_csv_core(csv,r);self.assertEqual(core.ler_csv(csv)[0],[(P,'01234567890')])
 def test_numero_curto_excel_restaurado_quando_cpf_confere(self):
  with tempfile.TemporaryDirectory() as tmp:
   f=Path(tmp)/'x.xlsx';w=Workbook();w.active.append(['Processo','Documento']);w.active.append([P,1234567890]);w.save(f)
   dados=ler_planilha(f);self.assertEqual(dados[0]['documento_recebido'],'1234567890');self.assertEqual(dados[0]['documento_original'],'01234567890');self.assertTrue(dados[0]['apto_consulta']);self.assertEqual(dados[0]['resultado'],'PENDENTE')
 def test_multiplos_e_repetidos(self):
  with tempfile.TemporaryDirectory() as tmp:
   f=Path(tmp)/'x.csv';f.write_text('Número do Processo;CPF/CNPJ do executado\n'+P+';01234567890\n'+P+';01234567890\n',encoding='utf-8-sig')
   self.assertEqual(core.ler_csv(f)[0],[(P,'01234567890')])
   with f.open('a') as o:o.write(P+';99999999999\n')
   e,m,n=core.ler_csv(f);self.assertEqual(e,[]);self.assertEqual(m,[(P,2)]);self.assertEqual(n,3)
 def test_selecao_nao_contorna_multiplos(self):
  from servico import executar_com_pagina
  with tempfile.TemporaryDirectory() as tmp:
   dados=[dict(linha=2,processo=P,documento='01234567890',documento_original='01234567890',resultado='PENDENTE'),dict(linha=3,processo=P,documento='99999999999',documento_original='99999999999',resultado='PENDENTE')]
   r=executar_com_pagina(None,dados,tmp,processos={P})
   self.assertEqual(r['pesquisados'],0)
   w=load_workbook(r['resultado_excel']);self.assertEqual(w.active['C2'].value,'MULTIPLOS_EXECUTADOS');self.assertEqual(w.active['C3'].value,'MULTIPLOS_EXECUTADOS');w.close()
 def test_modelo(self):
  with tempfile.TemporaryDirectory() as tmp:
   p=Path(tmp)/'modelo.xlsx';modelo_excel(p);w=load_workbook(p);self.assertEqual(w.active['A2'].number_format,'@');self.assertEqual(w.active['B2'].number_format,'@');w.close()
 def test_conexao_local_e_paginas(self):
  self.assertEqual(endereco_local('http://127.0.0.1:9223/'),'http://127.0.0.1:9223')
  for u in ('https://example.com:9223','http://192.168.0.10:9223','http://127.0.0.1:9223/segredo','http://user:pass@localhost:9223'):
   with self.assertRaises(ValueError):endereco_local(u)
  self.assertTrue(pagina_sisbajud('https://sisbajud.cnj.jus.br/minuta'))
  self.assertFalse(pagina_sisbajud('https://sisbajud.cnj.jus.br.evil/minuta'))
  self.assertFalse(pagina_sisbajud('https://sisbajud.cnj.jus.br/ordem-judicial'))
if __name__=='__main__':unittest.main(verbosity=2)
