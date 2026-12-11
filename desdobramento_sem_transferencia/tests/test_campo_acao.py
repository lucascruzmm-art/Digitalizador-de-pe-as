"""Ação: Material listbox sem nome acessível, escopo e ambiguidade."""
import sys,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]));sys.path.insert(0,str(Path(__file__).resolve().parent))
import desbloqueio as d
import test_desbloqueio as f
import test_ocr_juiz as q

class CampoAcao(unittest.TestCase):
 setUpClass=f.Desbloqueio.__dict__['setUpClass'];tearDownClass=f.Desbloqueio.__dict__['tearDownClass']
 setUp=f.Desbloqueio.setUp;tearDown=f.Desbloqueio.tearDown
 site=f.Desbloqueio.site;executar=f.Desbloqueio.executar;contador=f.Desbloqueio.contador
 def painel(self,html):
  self.page.set_content('<mat-expansion-panel id="banco">'+html+'</mat-expansion-panel>');return self.page.locator('#banco')
 def test_material_legado_listbox_sem_rotulo_associado(self):
  p=self.painel('<span>Ação</span><mat-select role="listbox" id="acao" style="display:block;width:220px;height:30px"></mat-select>')
  self.assertEqual(d.campo_acao(p).get_attribute('id'),'acao')
 def test_matselect_sem_role_com_aria_label(self):
  p=self.painel('<mat-select aria-label="Ação" id="acao" style="display:block;width:220px;height:30px"></mat-select>')
  self.assertEqual(d.campo_acao(p).get_attribute('id'),'acao')
 def test_host_aninhado_nao_duplica_candidato(self):
  p=self.painel('<mat-select id="acao" style="display:block"><div role="listbox" style="height:30px;width:220px"></div></mat-select>')
  self.assertEqual(d.campo_acao(p).get_attribute('id'),'acao')
 def test_select_nativo_rotulado(self):
  p=self.painel('<label>Ação<select id="acao"><option>Ação</option></select></label>');self.assertEqual(d.campo_acao(p).get_attribute('id'),'acao')
 def test_controle_de_outra_finalidade_nao_serve(self):
  p=self.painel('<select aria-label="Tipo de conta"><option>TIPO</option></select>')
  with self.assertRaises(d.ConferenciaNecessaria):d.campo_acao(p)
 def test_multiplos_controles_sem_rotulo_nao_escolhe_primeiro(self):
  p=self.painel('<select><option>X</option></select><select><option>Y</option></select>')
  with self.assertRaisesRegex(d.ConferenciaNecessaria,'2 controles'):d.campo_acao(p)
 def test_nao_busca_em_outro_painel(self):
  p=self.painel('<mat-expansion-panel><label>Ação<select><option>Ação</option></select></label></mat-expansion-panel>')
  with self.assertRaises(d.ConferenciaNecessaria):d.campo_acao(p)
 def test_fluxo_ocr_e_menus_material_legado(self):
  js=f.JS.replace("combo.setAttribute('role','combobox');combo.setAttribute('aria-label','Ação');", "combo.setAttribute('role','listbox');combo.style.cssText='display:block;width:220px;height:30px';").replace("combo.innerText='Ação';", "combo.innerText='';")
  self.assertNotEqual(js,f.JS)
  with patch.object(f,'JS',js):q.CapturaOCR.test_fluxo_ocr_juiz_antes_acao_sem_leitura_dom(self)

if __name__=='__main__':unittest.main(verbosity=2)
