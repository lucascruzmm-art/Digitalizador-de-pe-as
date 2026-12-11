"""Não-respostas amarelas: cancelamento individual, limites de modo e de excesso."""
import copy,json,sys,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]));sys.path.insert(0,str(Path(__file__).resolve().parents[2]));sys.path.insert(0,str(Path(__file__).resolve().parent))
import test_desbloqueio as base
import test_integrado_1353 as f
import test_deposito_agencia as ag
import test_aprovacao_pendente as q
import desbloqueio as d
import nao_respostas as n
from nomes_teste import NOMES_TESTE
from navegador import URL_ORDENS

EXTRA=r'''
const formularioAntesNao=formularioFinanceiro;
formularioFinanceiro=function(fase='inicial'){
 if(fase==='inicial'&&sessionStorage.getItem('deposito_salvo_'+selecionada.protocolo))fase='salvo';
 formularioAntesNao(fase);const bancos=selecionada.bancos||[];
 bancos.forEach((b,i)=>{if(!b.nao)return;
 const p=document.querySelector('#banco'+i);const th=[...p.querySelectorAll('thead th')].map(e=>e.innerText.trim());const rs=p.querySelectorAll('tbody tr');
 const atual=rs[rs.length-1];atual.style.background='#f5f5d9';atual.querySelectorAll('td')[th.indexOf('Resultado')].innerText=b.respondida?'(02) Sem saldo positivo':'(98) Não-Resposta';
 if(b.respondida){const antiga=atual.cloneNode(true);antiga.querySelectorAll('td')[th.indexOf('Resultado')].innerText='(98) Não-Resposta';t=atual.parentElement;t.prepend(antiga);return;}
 const box=p.querySelector('#conteudo'+i);const ac=document.createElement('label');ac.innerHTML='Ação<select aria-label="Ação"><option value="">Ação</option><option value="C">Cancelar</option><option value="R">Retirar</option></select>';
 ac.querySelector('select').onchange=()=>{if(ac.querySelector('select').value==='C')metrica('cancelar_nao');else metrica('retirar_nao');validarSalvar()};
 box.appendChild(ac);if(fase!=='inicial')ac.querySelector('select').value='C';
 });
 if(fase==='salvo'&&bancos.some(b=>b.nao))document.querySelector('#app').insertAdjacentHTML('beforeend','<p>Operações preparadas: Cancelamento de Não-Respostas</p>');
};
function cancelamentosProntos(){return (selecionada.bancos||[]).every((b,i)=>!b.nao||b.respondida||document.querySelector('#banco'+i+' select')?.value==='C')}
function validarSalvar(){
 const b=document.querySelector('#salvar');if(!b)return;
 const bom=(selecionada.bancos||[]).every((x,i)=>{if(x.nao)return x.respondida||document.querySelector('#banco'+i+' select')?.value==='C';if(x.verde===false)return true;return document.querySelector('#banco'+i+' select')?.value===(selecionada.apenas_cancelar?'':selecionada.transferencia?'T':'U')});
 b.disabled=!(document.querySelector('#juiz').dataset.confirmado==='sim'&&bom);
}
function salvarFinanceiro(){
 if(!cancelamentosProntos())throw Error('Não-respostas não canceladas');metrica('salvar');if(selecionada.id_minuta_novo)history.replaceState({},'','/ordem-judicial/minuta_teste/desdobrar');sessionStorage.setItem('juiz_lido',document.querySelector('#juiz').value);sessionStorage.setItem('deposito_salvo_'+selecionada.protocolo,'sim');formularioFinanceiro('salvo')
}
const confirmarDepositoAntes=confirmarDeposito;
confirmarDeposito=function(){
 if(!cancelamentosProntos())throw Error('Não-respostas não canceladas');
 if(selecionada.deposito_apenas_informa){metrica('confirmar_deposito');sessionStorage.setItem('agencia_confirmada','1897');document.querySelector('#deposito').remove();return}
 confirmarDepositoAntes();
};
if(location.pathname.endsWith('/desdobrar')){selecionada=ordens.find(o=>location.pathname.includes('/'+o.protocolo+'/'));formularioFinanceiro()}
'''

class NaoRespostas(unittest.TestCase):
 setUpClass=q.AprovacaoPendente.__dict__['setUpClass'];tearDownClass=q.AprovacaoPendente.__dict__['tearDownClass']
 tearDown=q.AprovacaoPendente.tearDown;contador=q.AprovacaoPendente.contador
 def setUp(self):q.AprovacaoPendente.setUp(self);self.ctx.route('**/*',lambda r:r.abort())
 def site(self,**kw):
  js=base.JS+f.EXTRA+ag.EXTRA+EXTRA;p=patch.object(base,'JS',js);p.start();self.addCleanup(p.stop)
  defaults=dict(bancos=[dict(nome='BANCO VERDE',valor='1,30'),dict(nome='AMARELO A',nao=True,verde=False,fechado=True),dict(nome='CINZA',verde=False),dict(nome='AMARELO B',nao=True,verde=False,fechado=True)])
  defaults.update(kw);self.ordem=f.item(**defaults)
  if kw.get('apenas_cancelar'):self.ordem['recibo']=base.recibo(base.P1,self.ordem['protocolo'],'RECIBO DE CANCELAMENTO DE NAO RESPOSTAS')
  q.AprovacaoPendente.site(self,[self.ordem])
 def executar(self,**kw):
  self.eventos=[];defaults=dict(desbloquear=True,transferir=True,exportar_resultado=True,juizes=NOMES_TESTE);defaults.update(kw)
  with patch('desdobrar_ordens.ocr_windows.ler_arvore_com_ocr_windows',return_value=[dict(text='Juiz Solicitante: '+NOMES_TESTE[0])]):
   r=d.executar_com_pagina(self.page,[base.registro(base.P1)],self.base/'saidas',periodo=base.PERIODO,estado_base=self.base/'diario',encaminhar_aprovacao=True,evento=lambda k,v:self.eventos.append((k,copy.deepcopy(v))),**defaults)
  self.linha=[v for k,v in self.eventos if k=='linhas'][-1][0];return r
 def test_irrisorio_cancela_todos_amarelos_ignora_cinzas(self):
  self.site();r=self.executar();self.assertEqual(self.contador('cancelar_nao'),2,str(self.eventos));self.assertEqual(self.contador('desbloquear'),1);self.assertEqual(self.contador('confirmar'),1);self.assertEqual(self.contador('retirar_nao'),0);self.assertEqual(self.contador('abrir_2'),0);self.assertEqual(self.contador('aprovar_final'),0);self.assertEqual(self.linha['resultado'],'Valor desbloqueado | Recibo Salvo | Pendente de conferência')
 def test_parcial_cancela_antes_deposito_e_protocolo(self):
  self.site(transferencia=True,bloqueado='300,00',divida='1.000,00');self.executar();self.assertEqual(self.contador('cancelar_nao'),2,str(self.eventos));self.assertEqual(self.contador('confirmar_deposito'),1);self.assertEqual(self.contador('confirmar'),1);self.assertEqual(self.linha['resultado'],'Valor transferido | Recibo Salvo | Pendente de conferência')
 def test_integral_cancela_e_transfere(self):
  self.site(transferencia=True,bloqueado='1.000,00',divida='1.000,00');self.executar();self.assertEqual(self.contador('cancelar_nao'),2,str(self.eventos));self.assertEqual(self.contador('confirmar'),1)
 def test_excesso_nao_cancela_nem_transfere(self):
  self.site(transferencia=True,bloqueado='1.000,01',divida='1.000,00');r=self.executar();self.assertEqual(self.contador('cancelar_nao'),0);self.assertEqual(self.contador('acao_selecionada'),0);self.assertEqual(self.contador('confirmar'),0);self.assertEqual(self.contador('exportar'),0);self.assertEqual(self.linha['observacao'],'INTEGRAL COM EXCESSO');self.assertFalse(list(r['pasta'].rglob('*.pdf')))
 def test_somente_resultado_nao_cancela(self):
  self.site();self.executar(desbloquear=False,transferir=False,juizes=[]);self.assertEqual(self.contador('cancelar_nao'),0);self.assertEqual(self.contador('confirmar'),0);self.assertEqual(self.contador('exportar'),1)
 def test_negativo_com_resultado_cancela_e_salva_so_recibo(self):
  self.site(bloqueado='0,00',apenas_cancelar=True,bancos=[dict(nome='AMARELO',nao=True,verde=False,fechado=True),dict(nome='CINZA',verde=False)]);r=self.executar()
  self.assertEqual(self.contador('cancelar_nao'),1,str(self.eventos));self.assertEqual(self.contador('desbloquear'),0);self.assertEqual(self.contador('confirmar'),1);self.assertEqual(self.linha['resultado'],'Resultado Salvo');self.assertTrue((r['pasta']/(base.P1+'.pdf')).exists());self.assertEqual(len(list(r['pasta'].rglob('*.pdf'))),1);self.assertEqual(self.contador('exportar'),0)
 def test_parcial_sem_transferencia_nao_cancela_amarelos(self):
  self.site(bloqueado='300,00',divida='1.000,00',apenas_cancelar=True);self.executar(transferir=False);self.assertEqual(self.contador('cancelar_nao'),0,str(self.eventos));self.assertEqual(self.contador('transferir'),0);self.assertEqual(self.contador('desbloquear'),0);self.assertEqual(self.contador('exportar'),1);self.assertEqual(self.linha['resultado'],'Resultado Salvo | Sem Transferência')
 def test_irrisorio_sem_desbloqueio_nao_cancela_amarelos(self):
  self.site(apenas_cancelar=True);self.executar(desbloquear=False);self.assertEqual(self.contador('cancelar_nao'),0,str(self.eventos));self.assertEqual(self.contador('desbloquear'),0);self.assertEqual(self.contador('exportar'),1);self.assertEqual(self.linha['resultado'],'Resultado Salvo | Sem Desbloqueio')
 def test_apos_confirmar_deposito_salva_se_salvar_continuar_ativo(self):
  self.site(transferencia=True,bloqueado='300,00',divida='1.000,00',deposito_apenas_informa=True);self.executar();self.assertEqual(self.contador('confirmar'),1,str(self.eventos));self.assertEqual(self.contador('confirmar_deposito'),1);self.assertEqual(self.contador('salvar'),1)
 def test_salvar_com_novo_id_preserva_confirmacao_de_agencia(self):
  self.site(transferencia=True,bloqueado='300,00',divida='1.000,00',deposito_apenas_informa=True,id_minuta_novo=True);self.executar()
  self.assertEqual(self.contador('confirmar'),1,str(self.eventos));self.assertEqual(self.contador('salvar'),1)
 def test_cancelamento_puro_retomado_preserva_pdf_sem_reenviar(self):
  self.site(bloqueado='0,00',apenas_cancelar=True,bancos=[dict(nome='AMARELO',nao=True,verde=False)]);self.executar();self.assertEqual(self.contador('confirmar'),1,str(self.eventos));self.page.goto(URL_ORDENS);self.executar();self.assertEqual(self.contador('confirmar'),1);self.assertEqual(self.linha['resultado'],'Resultado Salvo');self.assertTrue(Path(self.linha['ordens'][0]['pdf_cancelamento']).exists())
 def test_resposta_atual_prevalece_sobre_98_historico(self):
  self.site(bancos=[dict(nome='RESPOSTA ATUAL CINZA',nao=True,verde=False,respondida=True),dict(nome='BANCO VERDE',valor='1,30')]);self.executar();self.assertEqual(self.contador('cancelar_nao'),0);self.assertEqual(self.contador('confirmar'),1,str(self.eventos))

class ControleCancelamentos(unittest.TestCase):
 setUpClass=q.AprovacaoPendente.__dict__['setUpClass'];tearDownClass=q.AprovacaoPendente.__dict__['tearDownClass']
 setUp=NaoRespostas.setUp;tearDown=q.AprovacaoPendente.tearDown;site=NaoRespostas.site;executar=NaoRespostas.executar;contador=NaoRespostas.contador
 def test_menu_material_cancelar_nao_retira(self):
  self.page.set_content('''<mat-expansion-panel id="p"><mat-expansion-panel-header>EMPRESA FICTICIA 00.000.000/0001-00</mat-expansion-panel-header><mat-expansion-panel id="b"><mat-expansion-panel-header>BANCO FICTICIO</mat-expansion-panel-header><table><thead><tr><th>Resultado</th></tr></thead><tbody><tr><td>(98) Não-Resposta</td></tr></tbody></table><mat-select role="listbox" aria-label="Ação" onclick="if(document.querySelector('#ops'))return;const m=document.createElement('div');m.id='ops';m.innerHTML='<div role=option>Retirar</div><div role=option>Cancelar</div>';m.querySelectorAll('[role=option]').forEach(o=>o.onclick=()=>{this.innerText=o.innerText;window.escolha=o.innerText;m.remove()});document.body.appendChild(m)">Ação</mat-select></mat-expansion-panel></mat-expansion-panel>''')
  plano=dict(nao_respostas=n.listar(self.page));n.selecionar(self.page,plano,lambda:False,lambda t:None);self.assertEqual(self.page.evaluate('escolha'),'Cancelar')
 def test_painel_identificado_pelo_corpo_material(self):
  self.page.set_content('''<mat-expansion-panel><mat-expansion-panel-header aria-expanded="true">EMPRESA 123</mat-expansion-panel-header><mat-expansion-panel><mat-expansion-panel-header aria-expanded="false" onclick="this.setAttribute('aria-expanded','true');this.nextElementSibling.style.display='block'">BANCO</mat-expansion-panel-header><div class="mat-expansion-panel-content" role="region" id="conteudo-nao" style="display:none"><table><thead><tr><th>Resultado</th></tr></thead><tbody><tr><td>(98) Não-Resposta</td></tr></tbody></table><label>Ação<select aria-label="Ação"><option>Ação</option><option>Cancelar</option><option>Retirar</option></select></label></div></mat-expansion-panel></mat-expansion-panel>''')
  plano=dict(nao_respostas=n.listar(self.page));self.assertEqual(plano['nao_respostas'][0]['id'],'conteudo-nao');d.abrir_respostas(self.page,lambda:False,incluir_nao_respostas=True);n.selecionar(self.page,plano,lambda:False,lambda t:None);self.assertEqual(self.page.locator('select').input_value(),'Cancelar')
 def test_assinatura_inclui_nao_respostas_sem_alterar_plano_antigo(self):
  p=dict(processo=base.P1,protocolo='1234',juiz=NOMES_TESTE[0],bloqueado='1.30',contas=[]);antiga=d.assinatura(p);p['nao_respostas']=[];self.assertEqual(d.assinatura(p),antiga)
  p['nao_respostas']=[dict(id='x',banco='BANCO A',executado='EMPRESA 123')];self.assertNotEqual(d.assinatura(p),antiga);p['operacao']='cancelamento_nao_respostas';self.assertNotEqual(d.assinatura(p),antiga)
 def test_retomada_cancelamento_puro_salvo_confere_instituicoes(self):
  self.site(bloqueado='0,00',apenas_cancelar=True,bancos=[dict(nome='AMARELO',nao=True,verde=False,fechado=True)])
  with patch.object(d,'protocolar_salvo',side_effect=d.ConferenciaNecessaria('Teste: pausa após salvar')):self.executar()
  self.assertEqual(self.contador('salvar'),1,str(self.eventos));self.assertEqual(self.contador('confirmar'),0);self.page.goto(URL_ORDENS);self.executar()
  self.assertEqual(self.contador('salvar'),1);self.assertEqual(self.contador('confirmar'),1,str(self.eventos));self.assertEqual(self.linha['resultado'],'Resultado Salvo')

if __name__=='__main__':unittest.main(verbosity=2)
