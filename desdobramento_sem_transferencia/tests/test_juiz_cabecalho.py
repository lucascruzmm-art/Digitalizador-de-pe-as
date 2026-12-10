"""Juiz do cabeçalho: texto solto, BR, campo vazio e coluna da tabela não são candidatos."""
import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from playwright.sync_api import sync_playwright
from desbloqueio import juiz_cabecalho,extrair_juiz,ConferenciaNecessaria

INICIO='<section><h3>Dados da Ordem Judicial de Bloqueio de Valores</h3><div>Número do Protocolo: 20260080000001</div><div>Número do Processo: 1500001-00.2026.8.26.0090</div>'
FIM='</section>'
LIXO='<div><label for="juiz">Juiz Solicitante</label><input id="juiz" value=""></div><table><thead><tr><th><div>Juiz Solicitante</div></th><th><div>Valor</div></th></tr></thead><tbody><tr><td>OUTRO NOME DA TABELA (protocolado por ASSESSOR)</td><td>R$ 100,00</td></tr></tbody></table>'
class JuizCabecalho(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.p=sync_playwright().start();cls.browser=cls.p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox','--disable-dev-shm-usage'])
 @classmethod
 def tearDownClass(cls):cls.browser.close();cls.p.stop()
 def setUp(self):self.page=self.browser.new_page()
 def tearDown(self):self.page.close()
 def test_campo_vazio_e_coluna_antes_do_cabecalho(self):
  self.page.set_content(LIXO+INICIO+'<div><b>Juiz Solicitante:</b><span>MARIA HELENA EXEMPLO (protocolado por ASSESSOR)</span></div>'+FIM)
  self.assertEqual(juiz_cabecalho(self.page),'MARIA HELENA EXEMPLO')
 def test_texto_solto_apos_br(self):
  self.page.set_content(INICIO+'<div><label>Juiz Solicitante:</label><br>MARIA HELENA EXEMPLO (protocolado por (OUTRO SERVIDOR))</div>'+FIM+LIXO)
  self.assertEqual(juiz_cabecalho(self.page),'MARIA HELENA EXEMPLO')
 def test_rotulo_e_valor_como_texto_do_mesmo_div(self):
  self.page.set_content(INICIO+'<div>Juiz Solicitante:<br>MARIA HELENA EXEMPLO (protocolado por ASSESSOR)</div>'+FIM+LIXO)
  self.assertEqual(juiz_cabecalho(self.page),'MARIA HELENA EXEMPLO')
 def test_rotulo_em_paragrafo_apos_outro_metadado(self):
  self.page.set_content(INICIO+'<div><p>Data/hora do protocolamento:</p><p>09 OUT 2026</p><p>Juiz Solicitante:</p><p>MARIA HELENA EXEMPLO (protocolado por ASSESSOR)</p><p>Ordem sigilosa?</p><p>Não</p></div>'+FIM+LIXO)
  self.assertEqual(juiz_cabecalho(self.page),'MARIA HELENA EXEMPLO')
 def test_nome_quebrado_em_spans_e_texto(self):
  self.page.set_content(INICIO+'<div><strong>Juiz Solicitante:</strong><br>JOÃO <span>D’ÁVILA</span> DA SILVA<br>(protocolado por <span>NOME DO ASSESSOR</span>)</div>'+FIM)
  self.assertEqual(juiz_cabecalho(self.page),'JOÃO D’ÁVILA DA SILVA')
 def test_proximo_rotulo_nao_entra_no_nome(self):
  self.page.set_content(INICIO+'<div><span>Juiz Solicitante:</span><br>MARIA HELENA EXEMPLO<br><b>Ordem sigilosa?</b><br>Não</div>'+FIM)
  self.assertEqual(juiz_cabecalho(self.page),'MARIA HELENA EXEMPLO')
 def test_dois_nomes_de_cabecalho_divergentes_bloqueiam(self):
  self.page.set_content(INICIO+'<div><b>Juiz Solicitante:</b><span>MARIA HELENA EXEMPLO</span></div><div><b>Juiz Solicitante:</b><span>JOÃO DA SILVA</span></div>'+FIM)
  with self.assertRaisesRegex(ConferenciaNecessaria,'divergentes'):juiz_cabecalho(self.page)
 def test_nome_igual_repetido_nao_e_ambiguidade(self):
  self.page.set_content(INICIO+('<div><b>Juiz Solicitante:</b><span>MARIA HELENA EXEMPLO (protocolado por ASSESSOR)</span></div>'*2)+FIM)
  self.assertEqual(juiz_cabecalho(self.page),'MARIA HELENA EXEMPLO')
 def test_tabela_e_campo_sozinhos_nao_fornecem_juiz(self):
  self.page.set_content(LIXO.replace('value=""','value="OUTRO NOME DO CAMPO" disabled'))
  with self.assertRaisesRegex(ConferenciaNecessaria,'nenhum desbloqueio'):juiz_cabecalho(self.page)
 def test_input_readonly_associado_ao_rotulo(self):
  self.page.set_content(INICIO+'<label for="cab">Juiz Solicitante:</label><input id="cab" readonly value="MARIA HELENA EXEMPLO">'+FIM+LIXO)
  self.assertEqual(juiz_cabecalho(self.page),'MARIA HELENA EXEMPLO')
 def test_metadado_aparece_depois_do_protocolo(self):
  self.page.set_content(INICIO+'<div id="bloco"></div>'+FIM)
  self.page.evaluate("setTimeout(()=>document.querySelector('#bloco').innerHTML='<b>Juiz Solicitante:</b><span>MARIA HELENA EXEMPLO (protocolado por ASSESSOR)</span>',200)")
  self.assertEqual(juiz_cabecalho(self.page),'MARIA HELENA EXEMPLO')
 def test_extracao_rejeita_campos_misturados(self):
  for valor in ('Valor','R$ 10,00','Ordem sigilosa? Não','MARIA HELENA EXEMPLO 123'):
   with self.subTest(valor=valor),self.assertRaises(ConferenciaNecessaria):extrair_juiz(valor)

 def test_metadados_em_tabela_com_tags_font(self):
  self.page.set_content('<section><h3>Dados da Ordem Judicial de Bloqueio de Valores</h3><table><tr><td>Número do Protocolo: 20260080000001</td><td>Número do Processo: 1500001-00.2026.8.26.0090</td></tr><tr><td><font>Juiz Solicitante:</font><br><font>MARIA HELENA EXEMPLO (protocolado por ASSESSOR)</font></td><td>Ordem sigilosa?<br>Não</td></tr></table></section>'+LIXO)
  self.assertEqual(juiz_cabecalho(self.page),'MARIA HELENA EXEMPLO')
 def test_nome_renderizado_em_linhas_sem_tags_previstas(self):
  self.page.set_content(INICIO+'<article>Juiz Solicitante:<br>MARIA HELENA<br>EXEMPLO (protocolado por ASSESSOR)<br>Ordem sigilosa?<br>Não</article>'+FIM+LIXO)
  self.assertEqual(juiz_cabecalho(self.page),'MARIA HELENA EXEMPLO')

if __name__=='__main__':unittest.main(verbosity=2)
