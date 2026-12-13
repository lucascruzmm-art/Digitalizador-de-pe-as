import sys,tempfile,unittest,csv,copy
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]));sys.path.insert(0,str(Path(__file__).resolve().parent))
from openpyxl import Workbook,load_workbook
import planilhas as p
import servico
import sisbajud_core as core
import test_fluxo_playwright as f

class Entrada(unittest.TestCase):
 def test_importa_mistura_preserva_valores_e_excel(self):
  with tempfile.TemporaryDirectory() as tmp:
   arq=Path(tmp)/'entrada.xlsx';w=Workbook();w.active.append(['Número do Processo','Documento'])
   for i,d in enumerate(['123','ABC','',12345678901,1234567890,'012.345.678-90','001234567890123456789']):w.active.append([f'150000{i}-00.2026.8.26.0090',d])
   w.save(arq);original=arq.read_bytes();dados=p.ler_planilha(arq)
   self.assertEqual(len(dados),7);self.assertEqual([r['apto_consulta'] for r in dados],[False,False,False,True,True,True,False]);self.assertEqual(dados[4]['documento_original'],'01234567890');self.assertEqual(dados[-1]['documento_original'],'001234567890123456789');self.assertEqual(original,arq.read_bytes())
 def test_importa_csv_invalido_nao_perde_numero(self):
  with tempfile.TemporaryDirectory() as tmp:
   arq=Path(tmp)/'entrada.csv';arq.write_text('Processo;Documento\n'+f.P1+';0000123\nprocesso errado;12345678901\n',encoding='utf-8-sig');dados=p.ler_planilha(arq)
   self.assertEqual(len(dados),2);self.assertTrue(all(not r['apto_consulta'] for r in dados));self.assertEqual(dados[0]['documento_original'],'0000123')
 def test_edicao_corrige_e_recalcula_grupo_sem_historico_antigo(self):
  dados=[p.preparar_registro(f.P1,'123',2),p.preparar_registro(f.P2,f.D2,3)];dados[0]['pdf']='antigo.pdf'
  p.editar_registro(dados,2,'documento',f.D2);self.assertTrue(dados[0]['apto_consulta']);self.assertEqual(dados[0]['resultado'],'PENDENTE');self.assertNotIn('pdf',dados[0])
  dados[0]['resultado']='COM RELACIONAMENTO';p.editar_registro(dados,2,'documento',f.D2);self.assertEqual(dados[0]['resultado'],'COM RELACIONAMENTO')
  p.editar_registro(dados,2,'processo','errado');self.assertFalse(dados[0]['apto_consulta']);p.editar_registro(dados,2,'processo',f.P2);self.assertTrue(dados[0]['apto_consulta']);self.assertEqual(dados[1]['resultado'],'PENDENTE')
 def test_nao_completa_candidato_invalido_nem_consulta_sinal_ou_expoente(self):
  for d in ['1234567891','1E+10','-12345678901','+12345678901',None]:
   with self.subTest(d=d):self.assertFalse(p.preparar_registro(f.P1,d,2)['apto_consulta'])
 def test_processo_numerico_exige_confirmacao_manual(self):
  r=p.preparar_registro(15000010020268260090,f.D2,2);self.assertFalse(r['apto_consulta']);p.editar_registro([r],2,'documento',f.D2);self.assertFalse(r['apto_consulta']);p.editar_registro([r],2,'processo',f.P1);self.assertTrue(r['apto_consulta'])
 def test_todos_inaptos_nao_abrem_navegador_e_relatorio_preserva_linhas(self):
  dados=[p.preparar_registro(f.P1,'123',2),p.preparar_registro('errado',f.D2,3)]
  with tempfile.TemporaryDirectory() as tmp,patch.object(core,'_abrir_nova_minuta',side_effect=AssertionError('Não consultar')):
   ret=servico.executar_com_pagina(None,dados,tmp);self.assertEqual(ret['pesquisados'],0);self.assertEqual(ret['nao_aptos'],2)
   w=load_workbook(ret['resultado_excel']);self.assertEqual(w.active['C2'].value,'NÃO APTO');self.assertEqual(w.active['C3'].value,'NÃO APTO');w.close()
   ret2=servico.executar_com_pagina(None,dados,tmp,historicos=[ret['resultado_geral_csv']]);self.assertNotIn('INTERROMPIDO',ret2['motivo'])

class Lote(unittest.TestCase):
 setUpClass=f.Fluxo.__dict__['setUpClass'];tearDownClass=f.Fluxo.__dict__['tearDownClass'];setUp=f.Fluxo.setUp;tearDown=f.Fluxo.tearDown;site=f.Fluxo.site
 def test_inapto_entre_validos_nao_vai_ao_site_e_lote_continua(self):
  self.site();dados=[p.preparar_registro(f.P1,f.D1,2),p.preparar_registro(f.P2,'123',3),p.preparar_registro(f.P3,f.D2,4)]
  with tempfile.TemporaryDirectory() as tmp:
   eventos=[];ret=servico.executar_com_pagina(self.pag,dados,tmp,evento=lambda k,v:eventos.append((k,copy.deepcopy(v))));self.assertEqual(ret['pesquisados'],2);self.assertEqual(self.pag.evaluate('consultas'),['01234567',f.D2]);linhas=[v for k,v in eventos if k=='linhas'][-1];self.assertEqual(linhas[1]['resultado'],'NÃO APTO');self.assertEqual(linhas[2]['resultado'],'COM RELACIONAMENTO')
 def test_invalido_nao_contorna_regra_multiplos_executados(self):
  self.site();dados=[p.preparar_registro(f.P1,f.D1,2),p.preparar_registro(f.P1,'123',3),p.preparar_registro(f.P2,f.D2,4)]
  with tempfile.TemporaryDirectory() as tmp:
   eventos=[];ret=servico.executar_com_pagina(self.pag,dados,tmp,evento=lambda k,v:eventos.append((k,v)));self.assertEqual(self.pag.evaluate('consultas'),[f.D2]);linhas=[v for k,v in eventos if k=='linhas'][-1];self.assertEqual(linhas[0]['resultado'],'MULTIPLOS_EXECUTADOS');self.assertEqual(linhas[1]['resultado'],'NÃO APTO')

if __name__=='__main__':unittest.main()
