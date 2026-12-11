"""Cor exibida, transparência e proibição de concluir sem localizar contas verdes."""
import sys,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent));sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import test_desbloqueio as f
import desbloqueio as d

class CoresRespostas(unittest.TestCase):
 setUpClass=f.Desbloqueio.__dict__['setUpClass'];tearDownClass=f.Desbloqueio.__dict__['tearDownClass']
 setUp=f.Desbloqueio.setUp;tearDown=f.Desbloqueio.tearDown
 site=f.Desbloqueio.site;executar=f.Desbloqueio.executar;contador=f.Desbloqueio.contador
 def pagina(self,cor='rgba(0,255,0,.1)',onde='tr',cinza=False):
  self.page.set_content('''<mat-expansion-panel id="parte"><mat-expansion-panel-header aria-expanded="true">EXECUTADO FICTÍCIO 00.000.000/0001-00</mat-expansion-panel-header><mat-expansion-panel id="banco"><mat-expansion-panel-header aria-controls="conteudo" aria-expanded="false" onclick="window.aberturas=(window.aberturas||0)+1;this.setAttribute('aria-expanded','true');this.nextElementSibling.style.display='block'">BANCO FICTÍCIO</mat-expansion-panel-header><div id="conteudo" style="display:none"><table><thead><tr><th>Resultado</th></tr></thead><tbody><tr><td>RESPOSTA FICTÍCIA</td></tr></tbody></table><select aria-label="Ação"><option>Ação</option></select></div></mat-expansion-panel></mat-expansion-panel>''')
  self.page.evaluate('window.aberturas=0')
  alvo={'tr':'tbody tr','td':'tbody td','tbody':'tbody','table':'table','wrapper':'#conteudo'}[onde]
  self.page.locator(alvo).evaluate('(e,cor)=>e.style.backgroundColor=cor',cor)
  if cinza:self.page.locator('tbody td').evaluate("e=>e.style.backgroundColor='#eeeeee'")
 def test_fundo_verde_transparente_nao_e_ignorado(self):
  for alpha in ('.05','.1','.2'):
   with self.subTest(alpha=alpha):
    self.pagina(cor='rgba(0,255,0,'+alpha+')');d.abrir_respostas(self.page,lambda:False)
    self.assertEqual(len(d.contas_da_ordem(self.page)),1);self.assertEqual(self.page.evaluate('aberturas'),1)
 def test_verde_nos_ancestrais_da_linha(self):
  for onde in ('tbody','table','wrapper','td'):
   with self.subTest(onde=onde):
    self.pagina(onde=onde);d.abrir_respostas(self.page,lambda:False);self.assertEqual(len(d.contas_da_ordem(self.page)),1)
 def test_cinza_opaco_sobre_verde_nao_e_aberto(self):
  self.pagina(onde='wrapper',cinza=True);d.abrir_respostas(self.page,lambda:False)
  self.assertFalse(self.page.evaluate('window.aberturas||0'));self.assertEqual(d.contas_da_ordem(self.page),[])
 def test_positivo_sem_contas_nao_chega_ao_ocr_nem_conclui(self):
  self.pagina(cor='#eeeeee');eventos=[]
  valores=dict(classificacao='IRRISÓRIO',bloqueado='1.30',divida='',detalhe='')
  with patch.object(d.consulta,'conferir_identidade'),patch.object(d,'valores_do_cabecalho',return_value=valores),patch.object(d,'juiz_da_ordem') as juiz:
   with self.assertRaisesRegex(d.ConferenciaNecessaria,'nenhuma conta verde'):d.criar_plano(self.page,'PROCESSO FICTÍCIO','PROTOCOLO FICTÍCIO',lambda:False,eventos.append)
  juiz.assert_not_called();self.assertTrue(any('Contas verdes identificadas: 0' in t for t in eventos));self.assertTrue(any('1.30' in t for t in eventos))
 def test_total_zero_ou_150_e_explicitado_sem_ocr(self):
  for total,categoria in (('0.00','NEGATIVO'),('150.00','')):
   eventos=[];valores=dict(classificacao=categoria,bloqueado=total,divida='',detalhe='')
   with patch.object(d.consulta,'conferir_identidade'),patch.object(d,'valores_do_cabecalho',return_value=valores),patch.object(d,'juiz_da_ordem') as juiz,patch.object(d.consulta,'aguardar_valores',return_value=dict(valores,classificacao='PARCIAL',divida='1000.00')):
    plano,_=d.criar_plano(self.page,'PROCESSO FICTÍCIO','PROTOCOLO FICTÍCIO',lambda:False,eventos.append)
   self.assertIsNone(plano);juiz.assert_not_called();self.assertTrue(any(total in t for t in eventos))

 def test_fluxo_sem_conta_detectada_para_na_ordem_e_grava_diagnostico(self):
  self.site([f.item(bancos=[dict(nome='BANCO NÃO RECONHECIDO COMO VERDE',verde=False)])])
  with patch.object(d,'juiz_da_ordem') as juiz:ret=self.executar()
  self.assertIn('nenhuma conta verde',str(self.eventos));juiz.assert_not_called()
  self.assertEqual(self.contador('salvar'),0);self.assertEqual(self.contador('confirmar'),0)
  self.assertTrue(self.page.url.endswith('/ordem-judicial'));self.assertTrue((ret['pasta']/'ocorrencias'/'20260084667784'/'_diagnostico_juiz'/'diagnostico.json').exists())
  self.assertTrue(any('Contas verdes identificadas: 0' in str(v) for t,v in self.eventos if t=='log'))

if __name__=='__main__':unittest.main(verbosity=2)
