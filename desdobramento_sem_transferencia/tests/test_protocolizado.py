"""Reprodução sintética do formato protocolizado por observado nos diagnósticos."""
import copy,sys,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]));sys.path.insert(0,str(Path(__file__).resolve().parents[2]));sys.path.insert(0,str(Path(__file__).resolve().parent))
import ocr_juiz as o
import desbloqueio as d
import test_integrado_1353 as f
import test_desbloqueio as base
import test_aprovacao_pendente as q
from nomes_teste import NOMES_TESTE

class SufixoERecortes(unittest.TestCase):
 def test_protocolado_e_protocolizado_ambos_generos(self):
  for nome in NOMES_TESTE:
   for sufixo in ('protocolado','protocolada','protocolizado','protocolizada'):
    with self.subTest(nome=nome,sufixo=sufixo):
     self.assertEqual(o.validar_nome(nome+' ('+sufixo+' por SERVIDOR DE TESTE)'),nome)
     self.assertEqual(d.extrair_juiz(nome+' ('+sufixo+' por SERVIDOR DE TESTE)'),nome)
 def test_nome_nativo_com_acento_nbsp_e_protocolizado(self):
  meta=dict(texto='Dados da Ordem Judicial de Bloqueio de Valores\nJuiz Solicitante:\nMARCO ANTôNIO CHAZAINE PEREIRA\xa0 (protocolizado por SERVIDOR DE TESTE)\nTipo/Natureza da Ação:\nExecução Fiscal')
  self.assertEqual(o.nome_no_cabecalho(meta,NOMES_TESTE),NOMES_TESTE[3])
 def test_protocolador_na_lista_nao_se_torna_juiz(self):
  for sufixo in ('protocolado','protocolizado'):
   linhas=[dict(text=NOMES_TESTE[0]+' ('+sufixo+' por '+NOMES_TESTE[1]+')')]
   self.assertEqual(o.identificar_juiz(linhas,NOMES_TESTE),NOMES_TESTE[0])
 def test_recorte_sem_parentese_final_nao_apaga_recorte_seguinte(self):
  parcial=[dict(text='FERNANDA CHUEIRI WEI (protocolizado por SERVIDOR')]
  inteiro=[dict(text=NOMES_TESTE[0]+' (protocolizado por SERVIDOR DE TESTE)')]
  # A limpeza de um texto concatenado consumia o nome do segundo recorte.
  with self.assertRaises(o.NomeNaoIdentificado):o.identificar_juiz(parcial+inteiro,NOMES_TESTE)
  self.assertEqual(o.identificar_trechos_ocr([parcial,inteiro],NOMES_TESTE),NOMES_TESTE[0])
 def test_recortes_com_juizes_diferentes_permanecem_ambiguos(self):
  with self.assertRaises(o.NomeAmbiguo):o.identificar_trechos_ocr([[dict(text=NOMES_TESTE[0])],[dict(text=NOMES_TESTE[1])]],NOMES_TESTE)

class PaginaEFluxo(unittest.TestCase):
 setUpClass=q.AprovacaoPendente.__dict__['setUpClass'];tearDownClass=q.AprovacaoPendente.__dict__['tearDownClass']
 setUp=q.AprovacaoPendente.setUp;tearDown=q.AprovacaoPendente.tearDown;contador=q.AprovacaoPendente.contador
 def site(self,ordens):
  js=(base.JS+f.EXTRA).replace('(protocolado por (NOME DO ASSESSOR))','(protocolizado por SERVIDOR DE TESTE)')
  p=patch.object(base,'JS',js);p.start();self.addCleanup(p.stop);q.AprovacaoPendente.site(self,ordens)
 def executar(self):
  self.eventos=[]
  with patch('desdobrar_ordens.ocr_windows.ler_arvore_com_ocr_windows',side_effect=AssertionError('O nome correto está no texto nativo')) as leitor:
   ret=d.executar_com_pagina(self.page,[base.registro(base.P1)],self.base/'saidas',periodo=base.PERIODO,estado_base=self.base/'diario',encaminhar_aprovacao=True,exportar_resultado=True,transferir=True,juizes=NOMES_TESTE,evento=lambda t,v:self.eventos.append((t,copy.deepcopy(v))))
  leitor.assert_not_called();return ret
 def test_desbloqueio_protocolizado_sem_recorrer_a_ocr(self):
  self.site([f.item(cabecalho_metadados=True)]);ret=self.executar();self.assertEqual(ret['motivo'],'CONCLUIDO',str(self.eventos));self.assertEqual(self.contador('confirmar'),1);self.assertEqual(self.contador('aprovar_final'),0)
 def test_transferencia_protocolizado_sem_recorrer_a_ocr(self):
  self.site([f.item(cabecalho_metadados=True,bloqueado='300,00',divida='1.000,00',transferencia=True)]);ret=self.executar();self.assertEqual(ret['motivo'],'CONCLUIDO',str(self.eventos));self.assertEqual(self.contador('transferir'),2);self.assertEqual(self.contador('aprovar_final'),0)
 def test_estrutura_sisbajud_valor_em_span_separado(self):
  self.page.set_content('<section><h3>Dados da Ordem Judicial de Bloqueio de Valores</h3><div>Número do Processo: PROCESSO FICTÍCIO</div><div>Número do Protocolo: PROTOCOLO FICTÍCIO</div><div class="col-md-3"><div class="sisbajud-label">Juiz Solicitante: </div><span class="sisbajud-label-valor">MARCO ANTôNIO CHAZAINE PEREIRA&nbsp; </span><span class="sisbajud-label-valor">(protocolizado por SERVIDOR DE TESTE)</span></div><div>Tipo/Natureza da Ação: Execução Fiscal</div></section>')
  self.assertEqual(o.ler_juiz_ocr(self.page,nomes=NOMES_TESTE,leitor=lambda *_:self.fail('Não precisa de OCR')),NOMES_TESTE[3])
 def test_fallback_na_faixa_superior(self):
  self.page.set_content('<section><h3>Dados da Ordem Judicial de Bloqueio de Valores</h3><p>Número do Processo: TESTE</p><p>Número do Protocolo: TESTE</p><p>Juiz Solicitante: TEXTO EM IMAGEM</p></section><div style="height:900px">OUTROS DADOS</div>')
  vistos=[]
  def leitor(imagem,verificar):
   vistos.append(imagem.height)
   return [dict(text=NOMES_TESTE[0])] if imagem.height==600 else [dict(text='WEINGZLL')]
  self.assertEqual(o.ler_juiz_ocr(self.page,nomes=NOMES_TESTE,leitor=leitor),NOMES_TESTE[0]);self.assertIn(600,vistos)

if __name__=='__main__':unittest.main(verbosity=2)
