"""Nome da ordem sem cadastro local, confirmação oficial e variações de acento."""
import copy,hashlib,json,sys,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]));sys.path.insert(0,str(Path(__file__).resolve().parents[2]));sys.path.insert(0,str(Path(__file__).resolve().parent))
import ocr_juiz as o
import desbloqueio as d
import test_desbloqueio as f
import test_aprovacao_pendente as q

NOVO='RENATA DE ALMEIDA MENDONÇA'
MARCO='MARCO ANTÔNIO CHAZAINE PEREIRA'
META='<h3>Dados da Ordem Judicial de Bloqueio de Valores</h3><p>Número do Protocolo: 20260080000001</p><p>Número do Processo: 1500001-00.2026.8.26.0090</p>'

class NomeDinamico(unittest.TestCase):
 def test_nome_desconhecido_acentos_sem_lista(self):
  self.assertEqual(o.extrair_nome_texto('Juiz Solicitante: '+NOVO+' (protocolado por OUTRO SERVIDOR)\nOrdem sigilosa? Não'),NOVO)
 def test_rotulo_sem_dois_pontos_e_nome_em_linhas(self):
  self.assertEqual(o.extrair_nome_texto('Juiz Solicitante\nMARCO ANTÔNIO\nCHAZAINE PEREIRA\nTipo/Natureza da Ação: Execução fiscal'),MARCO)
 def test_apostrofo_nao_depende_de_alias(self):
  self.assertEqual(o.extrair_nome_texto("Juiz Solicitante: JOÃO D’ÁVILA COSTA (protocolado por ASSESSOR)"),"JOÃO D’ÁVILA COSTA")
 def test_dois_nomes_diferentes_nao_escolhe(self):
  with self.assertRaises(o.NomeAmbiguo):o.extrair_nome_texto('Juiz Solicitante: '+MARCO+'\nJuiz Solicitante: '+NOVO)
 def test_outro_campo_nao_e_nome(self):
  with self.assertRaises(o.NomeNaoIdentificado):o.extrair_nome_texto('Juiz Solicitante: Tribunal de Justiça de São Paulo')
 def test_assinatura_antiga_e_equivalencia_de_acentos(self):
  antigo=dict(processo=f.P1,protocolo='20260084667784',juiz='MARCO ANTONIO CHAZAINE PEREIRA',bloqueado='1.30',contas=[],url='https://sisbajud.cnj.jus.br/ordem-judicial/1/desdobrar')
  # Formato do checkpoint anterior, sem o novo marcador de normalização.
  dados={k:antigo[k] for k in ('processo','protocolo','juiz','bloqueado')};dados['contas']=[]
  legado=hashlib.sha256(json.dumps(dados,ensure_ascii=False,sort_keys=True).encode()).hexdigest();self.assertEqual(d.assinatura(antigo),legado)
  novo=copy.deepcopy(antigo);novo.update(juiz=MARCO,assinatura_juiz_normalizada=True)
  self.assertTrue(d.planos_equivalentes(antigo,novo));novo['juiz']=NOVO;self.assertFalse(d.planos_equivalentes(antigo,novo))

EXTRA=r'''
const renderAnterior=formularioFinanceiro;
formularioFinanceiro=function(fase='inicial'){
 renderAnterior(fase);const app=document.querySelector('#app');const dados=[...app.children].filter(e=>e.tagName==='DIV').slice(0,3);
 if(dados.length===3){const cab=document.createElement('section');app.insertBefore(cab,dados[0]);cab.innerHTML='<h3>Dados da Ordem Judicial de Bloqueio de Valores</h3>';dados.forEach(e=>cab.appendChild(e));}
};
'''

class CampoDaOrdem(unittest.TestCase):
 setUpClass=q.AprovacaoPendente.__dict__['setUpClass'];tearDownClass=q.AprovacaoPendente.__dict__['tearDownClass']
 setUp=q.AprovacaoPendente.setUp;tearDown=q.AprovacaoPendente.tearDown;contador=q.AprovacaoPendente.contador
 def site_nome(self,nome,**opcoes):
  js=f.JS.replace('MARIA HELENA EXEMPLO',nome)+EXTRA
  js=js.replace('lista.appendChild(o);document.body.appendChild(lista)',"lista.appendChild(o);if(selecionada.duas_sugestoes)lista.appendChild(o.cloneNode(true));document.body.appendChild(lista)")
  p=patch.object(f,'JS',js);p.start();self.addCleanup(p.stop);padrao=dict(aprovacao_pendente=True,autocomplete=True);padrao.update(opcoes);q.AprovacaoPendente.site(self,[f.item(**padrao)])
 def executar(self):
  self.eventos=[];o._CACHE.clear()
  with patch('desdobrar_ordens.ocr_windows.ler_arvore_com_ocr_windows',side_effect=AssertionError('Nome nativo já disponível')) as leitor:
   ret=d.executar_com_pagina(self.page,[f.registro(f.P1)],self.base/'saidas',periodo=f.PERIODO,estado_base=self.base/'diario',encaminhar_aprovacao=True,evento=lambda t,v:self.eventos.append((t,copy.deepcopy(v))))
  leitor.assert_not_called();return ret
 def test_novo_juiz_fora_dos_seis_originais_fluxo_completo(self):
  self.site_nome(NOVO);ret=self.executar();self.assertEqual(ret['motivo'],'FINALIZADO COM PENDENCIAS')
  self.assertEqual(self.contador('juiz_opcao'),1);self.assertEqual(self.contador('confirmar'),1);self.assertEqual(self.contador('aprovar_final'),0)
  self.assertTrue((ret['pasta']/(f.P1+'.pdf')).exists());self.assertEqual(self.page.evaluate("sessionStorage.getItem('juiz_lido')"),NOVO)
 def test_marco_antonio_com_acento_seleciona_nome_oficial(self):
  self.site_nome(MARCO);ret=self.executar();self.assertEqual(ret['motivo'],'FINALIZADO COM PENDENCIAS');self.assertEqual(self.contador('juiz_opcao'),1)
  self.assertEqual(self.page.evaluate("sessionStorage.getItem('juiz_lido')"),MARCO);self.assertEqual(self.contador('confirmar'),1)
 def test_sugestao_duplicada_nao_prepara_contas(self):
  self.site_nome(NOVO,duas_sugestoes=True);ret=self.executar();self.assertEqual(ret['motivo'],'FINALIZADO COM ERROS')
  self.assertEqual(self.contador('acao_selecionada'),0);self.assertEqual(self.contador('confirmar'),0)
  self.assertIn('Mais de uma sugestão',str(self.eventos))
 def test_cabecalho_nao_confunde_juiz_da_tabela_ou_campo_editavel(self):
  self.page.set_content('<section>'+META+'<p>Juiz Solicitante: '+NOVO+' (protocolado por OUTRO SERVIDOR)</p></section><input value="'+MARCO+'"><mat-expansion-panel>'+MARCO+'</mat-expansion-panel>')
  self.assertEqual(o.ler_juiz_ocr(self.page),NOVO)
 def test_rolagem_interna_cabecalho_fora_da_tela(self):
  self.page.set_content('<div id="conteudo" style="height:300px;overflow:auto"><section>'+META+'<p>Juiz Solicitante: '+MARCO+'</p></section><div style="height:2000px">OUTROS DADOS</div></div>')
  self.page.locator('#conteudo').evaluate('e=>e.scrollTop=500')
  self.assertEqual(o.ler_juiz_ocr(self.page),MARCO);self.assertEqual(self.page.locator('#conteudo').evaluate('e=>e.scrollTop'),500)
 def test_ocr_por_coluna_sem_nome_pre_cadastrado(self):
  self.page.set_content('<div>Documento com dados renderizados</div>')
  def w(t,x,y,l):return dict(text=t,left=x,top=y,width=l,height=10)
  linhas=[dict(text='Juiz Solicitante: Tipo/Natureza da Ação:',words=[w('Juiz',20,10,20),w('Solicitante:',45,10,60),w('Tipo/Natureza',230,10,80)]),dict(text='MARCO ANTÔNIO CHAZAINE PEREIRA Execução Fiscal',words=[w('MARCO',20,30,35),w('ANTÔNIO',60,30,45),w('CHAZAINE',110,30,45),w('PEREIRA',160,30,35),w('Execução',230,30,45),w('Fiscal',280,30,30)])]
  self.assertEqual(o.ler_juiz_ocr(self.page,leitor=lambda *_:linhas),MARCO)

 def test_sem_sugestao_oficial_nao_adivinha_juiz(self):
  self.site_nome(NOVO,autocomplete=False);ret=self.executar();self.assertEqual(ret['motivo'],'FINALIZADO COM ERROS')
  self.assertEqual(self.contador('acao_selecionada'),0);self.assertEqual(self.contador('confirmar'),0)
  self.assertIn('Sisbajud não apresentou sugestão única',str(self.eventos))

if __name__=='__main__':unittest.main(verbosity=2)
