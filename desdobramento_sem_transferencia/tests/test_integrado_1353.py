"""Cenários financeiros fictícios; nenhum acesso ao Sisbajud real."""
import copy,json,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]));sys.path.insert(0,str(Path(__file__).resolve().parents[2]));sys.path.insert(0,str(Path(__file__).resolve().parent))
import test_desbloqueio as f
import test_aprovacao_pendente as q
import desbloqueio as d
import ocr_juiz as o
from nomes_teste import NOMES_TESTE
from navegador import URL_ORDENS
from desdobramento_sem_transferencia import cadastro_juizes as cadastro
from desdobramento_sem_transferencia import apresentacao as a
from openpyxl import load_workbook

EXTRA=r'''
const formularioBase=formularioFinanceiro;
formularioFinanceiro=function(fase='inicial'){
 formularioBase(fase);
 if(selecionada.cabecalho_metadados){const app=document.querySelector('#app');const dados=[...app.children].filter(e=>e.tagName==='DIV').slice(0,3);const cab=document.createElement('section');app.insertBefore(cab,dados[0]);cab.innerHTML='<h3>Dados da Ordem Judicial de Bloqueio de Valores</h3>';dados.forEach(e=>cab.appendChild(e));}
 if(selecionada.segundo_total)document.querySelector('#app').insertAdjacentHTML('beforeend','<p>Valor bloqueado (bloqueio original e reiterações): R$ 2,00</p>');
 if(selecionada.transferencia&&!selecionada.sem_conta){
  document.querySelector('#app').insertAdjacentHTML('beforeend',fase==='inicial'?'<label>Número da conta judicial<input id="judicial" oninput="validarSalvar()"></label>':'<p>Conta judicial: '+(sessionStorage.getItem('conta_judicial')||'1897')+'</p><p>Operações preparadas: Transferência de Valores</p>');
 }
};
function acao(i){
 if(document.querySelector('#juiz').dataset.confirmado!=='sim')throw Error('Juiz antes da ação');
 const el=document.querySelector('#banco'+i+' select')||document.querySelector('#banco'+i+' mat-select');
 const t=el.tagName==='SELECT'?el.value==='T':el.innerText==='Transferir valor';
 if(t!==!!selecionada.transferencia)throw Error('Ação diferente da elegível');
 metrica(t?'transferir':'desbloquear');metrica('acao_selecionada');
 const b=(selecionada.bancos||[{valor:'0,70'},{valor:'0,60'}])[i];
 document.querySelector('#valor'+i).innerHTML='<label>Valor a '+(t?'transferir':'desbloquear')+'<input readonly value="R$ '+(b.valor||'0,01')+'"></label>';validarSalvar();
}
function validarSalvar(){
 const b=document.querySelector('#salvar');if(!b)return;
 const t=!!selecionada.transferencia;
 b.disabled=!(document.querySelector('#juiz').dataset.confirmado==='sim'&&[...document.querySelectorAll('select')].every(s=>s.value===(t?'T':'U'))&&[...document.querySelectorAll('mat-select')].every(s=>s.innerText===(t?'Transferir valor':'Desbloquear valor'))&&(!t||selecionada.sem_conta||document.querySelector('#judicial')?.value==='1897'));
}
function salvarFinanceiro(){
 if(selecionada.transferencia){if(document.querySelector('#judicial')?.value!=='1897')throw Error('Conta judicial inválida');sessionStorage.setItem('conta_judicial',document.querySelector('#judicial').value)}
 metrica('salvar');sessionStorage.setItem('juiz_lido',document.querySelector('#juiz').value);formularioFinanceiro('salvo');
}
if(location.pathname.endsWith('/desdobrar')){selecionada=ordens.find(o=>location.pathname.includes('/'+o.protocolo+'/'));formularioFinanceiro()}
'''

def item(proto=20260084667784,**kw):
 padrao=dict(aprovacao_pendente=True,autocomplete=True);padrao.update(kw);r=f.item(proto,**padrao)
 if kw.get('transferencia'):r['recibo']=f.recibo(r['processo'],r['protocolo'],'RECIBO DE PROTOCOLO DE TRANSFERENCIA DE VALORES')
 return r

class Fluxos(unittest.TestCase):
 setUpClass=q.AprovacaoPendente.__dict__['setUpClass'];tearDownClass=q.AprovacaoPendente.__dict__['tearDownClass']
 setUp=q.AprovacaoPendente.setUp;tearDown=q.AprovacaoPendente.tearDown;contador=q.AprovacaoPendente.contador
 def site(self,ordens):
  p=patch.object(f,'JS',f.JS+EXTRA);p.start();self.addCleanup(p.stop);q.AprovacaoPendente.site(self,ordens)
 def executar(self,**kw):
  self.eventos=[];o._CACHE.clear();args=dict(desbloquear=True,transferir=True,juizes=NOMES_TESTE,exportar_resultado=True);args.update(kw)
  with patch('desdobrar_ordens.ocr_windows.ler_arvore_com_ocr_windows',return_value=[dict(text='Juiz Solicitante: '+NOMES_TESTE[0])]):
   ret=d.executar_com_pagina(self.page,[f.registro(f.P1)],self.base/'saidas',periodo=f.PERIODO,estado_base=self.base/'diario',encaminhar_aprovacao=True,evento=lambda t,v:self.eventos.append((t,copy.deepcopy(v))),**args)
  self.linha=[v for t,v in self.eventos if t=='linhas'][-1][0];return ret
 def test_parcial_transfere_todas_as_verdes_conta_1897(self):
  self.site([item(bloqueado='300,00',divida='1.000,00',transferencia=True,bancos=[dict(nome='BANCO A',valor='200,00'),dict(nome='BANCO CINZA',verde=False,fechado=True),dict(nome='BANCO B',valor='100,00',fechado=True)])]);ret=self.executar()
  self.assertEqual(self.contador('confirmar'),1,str(self.eventos));self.assertEqual(self.contador('transferir'),2);self.assertEqual(self.contador('desbloquear'),0);self.assertEqual(self.contador('abrir_1'),0)
  self.assertEqual(self.page.evaluate("sessionStorage.getItem('conta_judicial')"),'1897');self.assertEqual(self.contador('aprovar_final'),0);self.assertEqual(self.contador('exportar'),0)
  self.assertEqual(self.linha['observacao'],'PARCIAL');self.assertEqual(self.linha['resultado'],'Valor transferido | Recibo Salvo | Pendente de conferência');self.assertTrue((ret['pasta']/(f.P1+'.pdf')).exists())
 def test_integral_exato_transfere(self):
  self.site([item(bloqueado='1.000,00',divida='1.000,00',transferencia=True)]);self.executar();self.assertEqual(self.contador('confirmar'),1,str(self.eventos));self.assertEqual(self.linha['observacao'],'INTEGRAL')
 def test_150_transfere_e_149_99_desbloqueia(self):
  self.site([item(bloqueado='150,00',divida='1.000,00',transferencia=True),item(20260084667785,bloqueado='149,99')]);self.executar()
  self.assertEqual(self.contador('confirmar'),2,str(self.eventos));self.assertEqual(self.contador('transferir'),2);self.assertEqual(self.contador('desbloquear'),2);self.assertIn('Concluído 2/2',self.linha['resultado'])
 def test_excesso_um_centavo_sem_pdf_azul(self):
  self.site([item(bloqueado='1.000,01',divida='1.000,00')]);ret=self.executar()
  self.assertEqual(self.contador('confirmar'),0);self.assertEqual(self.contador('acao_selecionada'),0);self.assertEqual(self.contador('exportar'),0)
  self.assertEqual(self.linha['observacao'],'INTEGRAL COM EXCESSO');self.assertEqual(self.linha['resultado'],'Valor excedente | Pendente de desbloqueio');self.assertFalse(list(ret['pasta'].rglob('*.pdf')))
  wb=load_workbook(ret['resultado_excel']);self.assertEqual(wb['Resultado']['B2'].fill.fgColor.rgb[-6:],'dbeafe');wb.close()
 def test_negativo_sempre_somente_pdf(self):
  self.site([item(bloqueado='0,00',bancos=[dict(nome='SEM SALDO',verde=False)])]);self.executar();self.assertEqual(self.contador('exportar'),1);self.assertEqual(self.contador('confirmar'),0);self.assertEqual(self.linha['resultado'],'Resultado Salvo')
 def test_resultado_sem_robos_financeiros(self):
  self.site([item(bloqueado='300,00',divida='1.000,00'),item(20260084667785,bloqueado='1,30')]);self.executar(desbloquear=False,transferir=False,juizes=[])
  self.assertEqual(self.contador('exportar'),2);self.assertEqual(self.contador('acao_selecionada'),0);self.assertIn('Resultado Salvo | Sem Transferência',self.linha['resultado']);self.assertIn('Resultado Salvo | Sem Desbloqueio',self.linha['resultado']);self.assertIn('Concluído 2/2',self.linha['resultado'])
 def test_irrisorio_desbloqueia_sem_exportar_original(self):
  self.site([item()]);self.executar();self.assertEqual(self.contador('desbloquear'),2);self.assertEqual(self.contador('confirmar'),1,str(self.eventos));self.assertEqual(self.contador('exportar'),0);self.assertEqual(self.linha['resultado'],'Valor desbloqueado | Recibo Salvo | Pendente de conferência')
 def test_conta_judicial_ausente_nao_salva_nem_confirma(self):
  self.site([item(bloqueado='300,00',divida='1.000,00',transferencia=True,sem_conta=True)]);self.executar();self.assertEqual(self.contador('salvar'),0);self.assertEqual(self.contador('confirmar'),0);self.assertEqual(self.linha['resultado'],'Pendente | Conta judicial não confirmada')
 def test_juiz_fora_do_cadastro_nao_seleciona_contas(self):
  self.site([item()]);self.executar(juizes=['OUTRO JUIZ COMPLETO']);self.assertEqual(self.contador('acao_selecionada'),0);self.assertEqual(self.linha['resultado'],'Pendente | Juiz não identificado')
 def test_recibo_recuperado_nao_repete_transferencia(self):
  self.site([item(bloqueado='300,00',divida='1.000,00',transferencia=True)]);self.executar();self.assertEqual(self.contador('confirmar'),1,str(self.eventos))
  self.page.goto(URL_ORDENS);self.executar();self.assertEqual(self.contador('confirmar'),1);self.assertEqual(self.linha['resultado'],'Recibo Salvo | Pendente de conferência')
 def test_recibo_de_acao_errada_nao_marca_salvo(self):
  ordem=item(bloqueado='300,00',divida='1.000,00',transferencia=True);ordem['recibo']=f.recibo(f.P1,ordem['protocolo']);self.site([ordem]);self.executar();self.assertEqual(self.contador('confirmar'),1,str(self.eventos));self.assertNotIn('Recibo Salvo',self.linha['resultado']);self.assertEqual(self.linha['estado'],'ERRO')

 def test_resultado_multiplos_executados_preserva_consulta(self):
  self.site([item(segundo_total=True)]);self.executar(desbloquear=False,transferir=False,juizes=[])
  self.assertEqual(self.contador('exportar'),1,str(self.eventos));self.assertEqual(self.linha['ordens'][0]['bloqueado'],'3.30');self.assertEqual(self.contador('acao_selecionada'),0)
 def test_transferencia_material(self):
  self.site([item(bloqueado='300,00',divida='1.000,00',transferencia=True,material=True)]);self.executar()
  self.assertEqual(self.contador('confirmar'),1,str(self.eventos));self.assertEqual(self.contador('menu_material'),2);self.assertEqual(self.contador('desbloquear'),0)
 def test_negativo_sem_resultado_selecionado_nao_salva_pdf(self):
  self.site([item(bloqueado='0,00',bancos=[dict(nome='SEM SALDO',verde=False)])]);ret=self.executar(exportar_resultado=False)
  self.assertEqual(self.contador('exportar'),0);self.assertNotIn('Salvo',self.linha['resultado']);self.assertFalse(list(ret['pasta'].rglob('*.pdf')))
 def test_excesso_sem_resultado_selecionado_nao_salva_pdf(self):
  self.site([item(bloqueado='1.000,01',divida='1.000,00')]);ret=self.executar(exportar_resultado=False)
  self.assertEqual(self.contador('exportar'),0);self.assertEqual(self.contador('confirmar'),0);self.assertFalse(list(ret['pasta'].rglob('*.pdf')))

 def test_erro_transferencia_continua_proxima_ordem(self):
  self.site([item(bloqueado='300,00',divida='1.000,00',transferencia=True,sem_conta=True),item(20260084667785)])
  self.executar();self.assertEqual(self.contador('confirmar'),1,str(self.eventos));self.assertEqual(self.linha['estado'],'ERRO');self.assertIn('Concluído 1/2',self.linha['resultado']);self.assertIn('Valor desbloqueado',self.linha['resultado'])
 def test_envio_transferencia_incerto_nao_repete(self):
  self.site([item(bloqueado='300,00',divida='1.000,00',transferencia=True)]);real=self.page.wait_for_url
  def esperar(url,**kw):
   if hasattr(url,'pattern') and 'detalhar' in url.pattern:raise f.PlaywrightTimeout('Resposta incerta simulada')
   return real(url,**kw)
  with patch.object(self.page,'wait_for_url',side_effect=esperar):self.executar()
  self.assertEqual(self.contador('confirmar'),1,str(self.eventos));self.page.goto(URL_ORDENS);self.executar();self.assertEqual(self.contador('confirmar'),1);self.assertIn('Conferir protocolo anterior',self.linha['resultado'])

 def test_cadastro_confere_nome_no_cabecalho_sem_nome_do_operador(self):
  self.site([item(cabecalho_metadados=True)]);self.executar()
  self.assertEqual(self.contador('confirmar'),1,str(self.eventos));self.assertTrue(any('Juiz lido no campo da própria ordem' in str(v) for t,v in self.eventos if t=='log'))

class CadastroETextos(unittest.TestCase):
 def test_cadastro_persistente_adicionar_excluir_acentos(self):
  with tempfile.TemporaryDirectory() as tmp:
   p=Path(tmp)/'juizes.json';self.assertEqual(len(cadastro.carregar(p)),6)
   cadastro.salvar(['MARCO ANTÔNIO CHAZAINE PEREIRA','NOVA JUÍZA COMPLETA'],p);self.assertEqual(len(cadastro.carregar(p)),2)
   with self.assertRaises(ValueError):cadastro.salvar(['MARCO ANTÔNIO CHAZAINE PEREIRA','MARCO ANTONIO CHAZAINE PEREIRA'],p)
   self.assertEqual(len(cadastro.carregar(p)),2);cadastro.salvar([],p);self.assertEqual(cadastro.carregar(p),[])
 def test_ocr_lista_nao_usa_nome_do_protocolador(self):
  nome=o.identificar_juiz([dict(text='Juiz Solicitante: '+NOMES_TESTE[0]+' (protocolado por '+NOMES_TESTE[1]+')')],NOMES_TESTE)
  self.assertEqual(nome,NOMES_TESTE[0])
 def test_nome_incompleto_rejeitado_com_mensagem_tratavel(self):
  with self.assertRaises(ValueError):cadastro.validar(['MARCO'])
 def test_cadastro_corrompido_preservado(self):
  with tempfile.TemporaryDirectory() as tmp:
   p=Path(tmp)/'juizes.json';p.write_text('inválido')
   with self.assertRaises(ValueError):cadastro.carregar(p)
   self.assertEqual(p.read_text(),'inválido')
 def test_prioridade_cores_mistas(self):
  for texto,cor in [('NEGATIVO','#fee2e2'),('IRRISÓRIO','#ffedd5'),('PARCIAL','#fef9c3'),('INTEGRAL','#dcfce7'),('INTEGRAL COM EXCESSO','#dbeafe'),('NEGATIVO/PARCIAL/INTEGRAL','#dcfce7'),('INTEGRAL/INTEGRAL COM EXCESSO','#dbeafe')]:self.assertEqual(a.cor_classificacao(texto)[1],cor)
 def test_textos_e_contagem_apenas_multiplas(self):
  ordem=dict(estado='CONCLUIDO',classificacao='NEGATIVO',pdf='x.pdf');r=dict(ordens=[ordem]);a.resumir(r);self.assertEqual(r['resultado'],'Resultado Salvo');self.assertNotIn('1/1',r['resultado'])
  r['ordens']+=[dict(estado='ERRO',classificacao='IRRISÓRIO',detalhe='OCR do juiz não identificado')];a.resumir(r);self.assertIn('Concluído 1/2',r['resultado']);self.assertIn('Pendente | Juiz não identificado',r['resultado'])
 def test_assinatura_inclui_operacao_e_conta_transferencia(self):
  p=dict(processo=f.P1,protocolo='1234',juiz=NOMES_TESTE[0],bloqueado='300.00',divida='1000.00',contas=[]);u=d.assinatura(p)
  p.update(operacao='transferencia',conta_judicial='1897');t=d.assinatura(p);self.assertNotEqual(u,t);p['conta_judicial']='0000';self.assertNotEqual(t,d.assinatura(p))

if __name__=='__main__':unittest.main(verbosity=2)
