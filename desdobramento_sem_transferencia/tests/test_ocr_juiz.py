"""OCR: correspondência restrita, captura local e fluxo com reconhecimento simulado."""
import sys,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]));sys.path.insert(0,str(Path(__file__).resolve().parents[2]));sys.path.insert(0,str(Path(__file__).resolve().parent))
import ocr_juiz as o
from nomes_teste import NOMES_TESTE
import test_desbloqueio as f

class NomesOCR(unittest.TestCase):
 def test_seis_nomes_cadastrados(self):
  self.assertEqual(len(NOMES_TESTE),6)
  for nome in NOMES_TESTE:
   with self.subTest(nome=nome):self.assertEqual(o.identificar_juiz([dict(text=nome)],NOMES_TESTE),nome)
 def test_acentos_quebras_e_apostrofo(self):
  self.assertEqual(o.identificar_juiz([dict(text='TAIANA JOSVIAK'),dict(text="D’ÁVILA (protocolado por ASSESSOR)")],NOMES_TESTE),NOMES_TESTE[5])
 def test_nao_corrige_letras_por_adivinhacao(self):
  with self.assertRaises(RuntimeError):o.identificar_juiz([dict(text='FERNANDA CHUEIRI WE1NGRILL')],NOMES_TESTE)
 def test_dois_juizes_impedem_escolha(self):
  with self.assertRaises(RuntimeError):o.identificar_juiz([dict(text=NOMES_TESTE[0]+' '+NOMES_TESTE[1])],NOMES_TESTE)
 def test_nome_fora_lista_nao_serve(self):
  with self.assertRaises(RuntimeError):o.identificar_juiz([dict(text='OUTRO MAGISTRADO EXEMPLO')],NOMES_TESTE)
 def test_lista_vazia_ou_duplicada_nao_serve(self):
  for lista in ([],[NOMES_TESTE[0],NOMES_TESTE[0]]):
   with self.subTest(lista=lista),self.assertRaises(ValueError):o.identificar_juiz([],lista)

class CapturaOCR(unittest.TestCase):
 setUpClass=f.Desbloqueio.__dict__['setUpClass'];tearDownClass=f.Desbloqueio.__dict__['tearDownClass']
 setUp=f.Desbloqueio.setUp;tearDown=f.Desbloqueio.tearDown
 site=f.Desbloqueio.site;executar=f.Desbloqueio.executar;contador=f.Desbloqueio.contador
 def test_recortes_pequenos_e_restaura_rolagem(self):
  self.page.set_viewport_size(dict(width=1600,height=900));self.page.set_content('<div style="height:3000px">TESTE</div>');self.page.evaluate('scrollTo(0,500)');vistos=[]
  def leitor(imagem,verificar):verificar();vistos.append(imagem.size);return [dict(text='Juiz Solicitante: '+NOMES_TESTE[0])]
  self.assertEqual(o.ler_juiz_ocr(self.page,leitor=leitor),NOMES_TESTE[0]);self.assertEqual(self.page.evaluate('scrollY'),500)
  self.assertTrue(all(w<=900 and h<=600 for w,h in vistos));self.assertGreater(len(vistos),1)
 def test_senha_visivel_impede_captura(self):
  self.page.set_content('<input type="password" value="segredo-ficticio">')
  with self.assertRaisesRegex(RuntimeError,'senha'):o.ler_juiz_ocr(self.page,leitor=lambda *_:self.fail('Não deve reconhecer senha'))
 def test_campo_editavel_e_mascarado_na_imagem(self):
  self.page.set_content('<body style="background:black;margin:0"><input style="width:300px;height:70px;background:red" value="NOME FICTICIO"></body>');cores=[]
  def leitor(img,verificar):cores.append(img.getpixel((20,20)));return [dict(text='Juiz Solicitante: '+NOMES_TESTE[0])]
  o.ler_juiz_ocr(self.page,leitor=leitor);self.assertEqual(cores[0],(255,255,255))
 def test_fluxo_ocr_juiz_antes_acao_sem_leitura_dom(self):
  o._CACHE.clear()
  js=f.JS.replace('MARIA HELENA EXEMPLO',NOMES_TESTE[0])
  with patch.object(f,'JS',js):self.site([f.item(sem_juiz_cabecalho=True,material=True,autocomplete=True,exigir_juiz_antes=True)])
  with patch('desdobrar_ordens.ocr_windows.ler_arvore_com_ocr_windows',return_value=[dict(text='Juiz Solicitante: '+NOMES_TESTE[0])]) as leitor,patch.object(f.d,'juiz_cabecalho',side_effect=AssertionError('Não ler DOM do nome')):
   ret=self.executar()
  self.assertEqual(ret['motivo'],'CONCLUIDO');self.assertEqual(self.planos[0]['juiz'],NOMES_TESTE[0]);self.assertTrue(leitor.called)
  self.assertEqual(self.contador('juiz_opcao'),1);self.assertEqual(self.contador('menu_material'),2);self.assertEqual(self.contador('confirmar'),1)
  self.assertTrue((ret['pasta']/(f.P1+'.pdf')).exists());self.assertTrue(any('Juiz da própria ordem, sem cadastro prévio' in str(v) for t,v in self.eventos if t=='log'))
 def test_ocr_ambiguo_nao_seleciona_nem_protocola(self):
  o._CACHE.clear();self.site([f.item()])
  with patch('desdobrar_ordens.ocr_windows.ler_arvore_com_ocr_windows',return_value=[dict(text='Juiz Solicitante: '+NOMES_TESTE[0]+'\nOrdem sigilosa? Não\nJuiz Solicitante: '+NOMES_TESTE[1])]):ret=self.executar()
  self.assertIn('OCR',str(self.eventos));self.assertEqual(self.contador('acao_selecionada'),0);self.assertEqual(self.contador('confirmar'),0)
  linha=[v for t,v in self.eventos if t=='linhas'][-1][0];self.assertEqual(linha['ordens'][0]['bloqueado'],'1.30');self.assertEqual(linha['observacao'],'IRRISÓRIO')
  diagnostico=ret['pasta']/'ocorrencias'/'20260084667784'/'_diagnostico_juiz'/'diagnostico.json';self.assertTrue(diagnostico.exists())

if __name__=='__main__':unittest.main(verbosity=2)
