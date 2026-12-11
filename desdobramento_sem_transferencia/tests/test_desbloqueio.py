"""Desbloqueio simulado: revisão por ordem, contas verdes, protocolo único e recibo."""
import base64,copy,io,json,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]));sys.path.insert(0,str(Path(__file__).resolve().parent))
from playwright.sync_api import sync_playwright,TimeoutError as PlaywrightTimeout
from pypdf import PdfWriter
from pypdf.generic import DictionaryObject,NameObject,DecodedStreamObject
import desbloqueio as d
from test_fluxo_playwright import HTML,P1,PERIODO,ordem,registro
from navegador import URL_ORDENS

def recibo(processo,protocolo,titulo='RECIBO DE PROTOCOLO DE DESBLOQUEIO DE VALORES'):
 w=PdfWriter();p=w.add_blank_page(width=600,height=800)
 f=DictionaryObject({NameObject('/Type'):NameObject('/Font'),NameObject('/Subtype'):NameObject('/Type1'),NameObject('/BaseFont'):NameObject('/Helvetica')})
 p[NameObject('/Resources')]=DictionaryObject({NameObject('/Font'):DictionaryObject({NameObject('/F1'):w._add_object(f)})})
 st=DecodedStreamObject();st.set_data(('BT /F1 9 Tf 20 700 Td ('+titulo+' '+processo+' '+protocolo+') Tj ET').encode());p[NameObject('/Contents')]=w._add_object(st)
 b=io.BytesIO();w.write(b);w.close();return base64.b64encode(b.getvalue()).decode()

JS=r'''
function sugerirJuiz(campo){
 if(selecionada.autocomplete===false)return;
 setTimeout(()=>{document.querySelector('#sugestoes')?.remove();const lista=document.createElement('div');lista.id='sugestoes';lista.setAttribute('role','listbox');const o=document.createElement('div');o.setAttribute('role','option');o.innerText='MARIA HELENA EXEMPLO';o.onclick=()=>{campo.value=o.innerText;campo.dataset.confirmado='sim';metrica('juiz_opcao');lista.remove();validarSalvar()};lista.appendChild(o);document.body.appendChild(lista)},150);
}

function metrica(k){sessionStorage.setItem(k,Number(sessionStorage.getItem(k)||0)+1)}
function formularioFinanceiro(fase='inicial'){
 const o=selecionada;let bancos=(o.bancos||[{nome:'BANCO A',valor:'0,70'},{nome:'BANCO B',valor:'0,60'},{nome:'BANCO SEM SALDO',verde:false}]);
 let corpo=bancos.map((b,i)=>`<mat-expansion-panel ${o.sem_id?'':`id="banco${i}"`} style="display:block;margin-bottom:150px"><mat-expansion-panel-header aria-controls="conteudo${i}" aria-expanded="${b.fechado?'false':'true'}" onclick="metrica('abrir_${i}');this.setAttribute('aria-expanded','true');this.nextElementSibling.style.display='block'">${b.nome}</mat-expansion-panel-header><div id="conteudo${i}" style="display:${b.fechado?'none':'block'}"><table><thead><tr><th>Tipo de Ordem</th>${o.juiz_tabela?'<th>Juiz Solicitante</th>':''}<th>Valor</th><th>Resultado</th><th>Saldo Bloqueado Remanescente</th></tr></thead><tbody><tr style="background:${b.verde===false?'#eeeeee':'#e0ffe0'}"><td>Bloqueio de Valores</td>${o.juiz_tabela?`<td>${b.juiz||'MARIA HELENA EXEMPLO (protocolado por (ASSESSOR FICTÍCIO))'}</td>`:''}<td>R$ ${o.divida}</td><td>${b.verde===false?'(02) Sem saldo positivo':'(03) Cumprida parcialmente'}</td><td>${b.ilegivel?'não usado para classificação':b.valor||'-'}</td></tr></tbody></table>${b.verde===false?'':`<label>Ação<select aria-label="Ação" onchange="acao(${i})"><option value="">Ação</option><option value="U">Desbloquear valor</option><option value="T">Transferir valor</option><option value="TD">Transferir valor e desbloquear saldo remanescente</option></select></label><div id="valor${i}"></div>`}</div></mat-expansion-panel>`).join('');
 let barra=fase==='inicial'?`<button id="salvar" ${o.rascunho?'':'disabled'} onclick="salvarFinanceiro()">Salvar</button><button onclick="metrica('exportar');exportar()">Exportar PDF</button>`:fase==='salvo'?'<button onclick="protocolarFinanceiro()">Protocolar</button>':'<button onclick="gerarRecibo()">Gerar Recibo</button>';
 document.querySelector('#app').innerHTML=barra+`<div>Número do Processo: ${o.processo}</div><div>Número do Protocolo: ${o.protocolo}</div><div><b>Juiz Solicitante:</b><span>MARIA HELENA EXEMPLO (protocolado por (NOME DO ASSESSOR))</span></div><label>Juiz Solicitante *<input id="juiz" oninput="this.dataset.confirmado='';validarSalvar();sugerirJuiz(this)" onkeydown="if(event.key==='Enter'){event.preventDefault();this.dataset.confirmado='sim';metrica('juiz_enter');validarSalvar()}"></label><mat-expansion-panel id="parte"><mat-expansion-panel-header aria-expanded="true">EXECUTADO DE TESTE 00.000.000/0001-00 <span id="total">Valor bloqueado (bloqueio original e reiterações): R$ ${o.bloqueado}</span></mat-expansion-panel-header>${corpo}</mat-expansion-panel>`;
 if(o.sem_juiz_cabecalho)document.querySelector('#app > div:nth-of-type(3)').remove();
 if(o.material)document.querySelectorAll('select').forEach((el,i)=>{const combo=document.createElement('mat-select');combo.setAttribute('role','combobox');combo.setAttribute('aria-label','Ação');combo.innerText='Ação';const indice=Number(el.closest('mat-expansion-panel').querySelector('mat-expansion-panel-header').getAttribute('aria-controls').replace('conteudo',''));combo.onclick=()=>menuMaterial(indice,combo);el.replaceWith(combo)});
}
function detalhar(){history.pushState({},'','/ordem-judicial/'+selecionada.protocolo+'/desdobrar');formularioFinanceiro()}
function acao(i){if(selecionada.exigir_juiz_antes&&document.querySelector('#juiz').dataset.confirmado!=='sim')throw Error('Juiz deve ser selecionado antes da Ação');metrica('acao_selecionada');let banco=(selecionada.bancos||[{valor:'0,70'},{valor:'0,60'}])[i];document.querySelector('#valor'+i).innerHTML=`<label>Valor a desbloquear<input readonly value="R$ ${banco.valor||'0,01'}"></label>`;validarSalvar()}
function menuMaterial(i,combo){
 const menu=document.createElement('div');menu.setAttribute('role','listbox');
 for(const nome of ['Desbloquear valor','Transferir valor','Transferir valor e desbloquear saldo remanescente']){const op=document.createElement('div');op.setAttribute('role','option');op.innerText=nome;op.onclick=()=>{combo.innerText=nome;menu.remove();metrica('menu_material');acao(i)};menu.appendChild(op)}document.body.appendChild(menu);
}
function validarSalvar(){const b=document.querySelector('#salvar');if(b)b.disabled=!(document.querySelector('#juiz').value==='MARIA HELENA EXEMPLO'&&document.querySelector('#juiz').dataset.confirmado==='sim'&&[...document.querySelectorAll('select')].every(s=>s.value==='U')&&[...document.querySelectorAll('mat-select')].every(s=>s.innerText==='Desbloquear valor'))}
function salvarFinanceiro(){if([...document.querySelectorAll('select')].some(s=>s.value!=='U')||[...document.querySelectorAll('mat-select')].some(s=>s.innerText!=='Desbloquear valor'))throw Error('Ação incorreta');metrica('salvar');sessionStorage.setItem('juiz_lido',document.querySelector('#juiz').value);formularioFinanceiro('salvo')}
function protocolarFinanceiro(){const el=document.createElement('div');el.setAttribute('role','dialog');el.innerHTML='<h2>Protocolar</h2><label>Senha<input type="password" value="'+(selecionada.sem_senha?'':'segredo_apenas_do_navegador')+'"></label><button '+(selecionada.confirmar_desabilitado?'disabled':'')+' onclick="confirmarFinanceiro()">Confirmar</button><button onclick="this.parentElement.remove()">Cancelar</button>';document.body.appendChild(el)}
function confirmarFinanceiro(){metrica('confirmar');document.querySelector('[role=dialog]').remove();history.pushState({},'','/ordem-judicial/'+selecionada.protocolo+'/detalhar');formularioFinanceiro('enviado')}
function gerarRecibo(){metrica('recibo');const bytes=Uint8Array.from(atob(selecionada.recibo),c=>c.charCodeAt(0));window.open(URL.createObjectURL(new Blob([bytes],{type:'application/pdf'})))}
if(location.pathname.endsWith('/detalhar')){selecionada=ordens.find(o=>location.pathname.includes(o.protocolo));formularioFinanceiro('enviado')}
'''

def item(proto=20260084667784,**kwargs):
 o=ordem(proto,bloqueado='1,30');o.update(kwargs);o['recibo']=recibo(o['processo'],o['protocolo']);return o

class Desbloqueio(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.p=sync_playwright().start();cls.browser=cls.p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox','--disable-dev-shm-usage'])
 @classmethod
 def tearDownClass(cls):cls.browser.close();cls.p.stop()
 def setUp(self):
  self.ctx=self.browser.new_context();self.page=self.ctx.new_page();self.tmp=tempfile.TemporaryDirectory();self.base=Path(self.tmp.name);self.planos=[]
 def tearDown(self):self.ctx.close();self.tmp.cleanup()
 def site(self,lista):
  self.lista=lista
  def rota(route):route.fulfill(status=200,content_type='text/html',body=HTML.replace('CONFIG',json.dumps(self.lista)).replace('render();</script>','render();'+JS+'</script>'))
  self.ctx.route('**/*',rota);self.page.goto(URL_ORDENS)
 def executar(self,revisar=None,**kwargs):
  self.eventos=[]
  def revisar_padrao(plano):
   self.planos.append(copy.deepcopy(plano));return plano['assinatura']  # Aprovação de dados fictícios desta fixture.
  ret=d.executar_com_pagina(self.page,[registro(P1)],self.base/'saidas',periodo=PERIODO,estado_base=self.base/'diario',revisar=revisar or revisar_padrao,evento=lambda t,v:self.eventos.append((t,copy.deepcopy(v))),**kwargs)
  self.rows=[v for t,v in self.eventos if t=='linhas'][-1];return ret
 def contador(self,nome):return int(self.page.evaluate('(k)=>sessionStorage.getItem(k)||0',nome))
 def test_total_cabecalho_e_todas_verdes_sem_somar_contas(self):
  o=item(divida='NÃO ANALISADA PELO DESBLOQUEIO',bancos=[dict(nome='BANCO A',valor='0,70',ilegivel=True),dict(nome='BANCO B',valor='0,60',fechado=True),dict(nome='BANCO C',valor='0,01'),dict(nome='SEM BLOQUEIO',verde=False,fechado=True)])
  self.site([o]);ret=self.executar()
  self.assertEqual(ret['motivo'],'CONCLUIDO');self.assertEqual(len(self.planos[0]['contas']),3);self.assertEqual(self.planos[0]['bloqueado'],'1.30')
  self.assertTrue(all('saldo' not in c for c in self.planos[0]['contas']))
  self.assertEqual(self.planos[0]['juiz'],'MARIA HELENA EXEMPLO');self.assertEqual(self.contador('salvar'),1);self.assertEqual(self.contador('confirmar'),1);self.assertEqual(self.contador('exportar'),0)
  arquivo=ret['pasta']/(P1+'.pdf');self.assertEqual(arquivo.read_bytes(),base64.b64decode(o['recibo']));self.assertEqual(len(self.ctx.pages),1)
  self.assertEqual(self.page.evaluate("sessionStorage.getItem('juiz_lido')"),'MARIA HELENA EXEMPLO')
  self.assertEqual(self.contador('juiz_opcao'),1);self.assertEqual(self.contador('abrir_3'),0);self.assertEqual(self.contador('abrir_1'),1)
 def test_uma_conta_verde_e_demais_sem_bloqueio(self):
  self.site([item(bancos=[dict(nome='BANCO SEM SALDO A',verde=False),dict(nome='BANCO VERDE',valor='1,30'),dict(nome='BANCO SEM SALDO B',verde=False)])]);ret=self.executar()
  self.assertEqual(ret['motivo'],'CONCLUIDO');self.assertEqual(len(self.planos[0]['contas']),1)
  self.assertEqual(self.contador('juiz_opcao'),1);self.assertEqual(self.contador('salvar'),1);self.assertEqual(self.contador('confirmar'),1)
  self.assertEqual(self.contador('exportar'),0);self.assertTrue((ret['pasta']/(P1+'.pdf')).exists())
 def test_juiz_selecionado_na_sugestao_do_sisbajud(self):
  self.site([item(autocomplete=True)]);ret=self.executar()
  self.assertEqual(ret['motivo'],'CONCLUIDO');self.assertEqual(self.contador('juiz_opcao'),1)
  self.assertEqual(self.contador('juiz_enter'),0);self.assertEqual(self.contador('confirmar'),1)
 def test_juiz_da_tabela_verde_menu_material_e_sequencia(self):
  self.site([item(juiz_tabela=True,sem_juiz_cabecalho=True,material=True,autocomplete=True,exigir_juiz_antes=True,bancos=[dict(nome='VERDE A',valor='0,70'),dict(nome='CINZA',verde=False,fechado=True,juiz='OUTRO MAGISTRADO EXEMPLO'),dict(nome='VERDE B',valor='0,60',fechado=True)])]);ret=self.executar()
  self.assertEqual(ret['motivo'],'CONCLUIDO');self.assertEqual(self.planos[0]['juiz'],'MARIA HELENA EXEMPLO')
  self.assertEqual(self.contador('juiz_opcao'),1);self.assertEqual(self.contador('menu_material'),2);self.assertEqual(self.contador('acao_selecionada'),2)
  self.assertEqual(self.contador('abrir_1'),0);self.assertEqual(self.contador('confirmar'),1);self.assertTrue((ret['pasta']/(P1+'.pdf')).exists())
 def test_juizes_divergentes_nas_contas_verdes_nao_enviam(self):
  self.site([item(juiz_tabela=True,bancos=[dict(nome='VERDE A',valor='0,70'),dict(nome='VERDE B',valor='0,60',juiz='OUTRO MAGISTRADO EXEMPLO')])]);ret=self.executar()
  self.assertIn('juízes diferentes',ret['motivo']);self.assertEqual(self.contador('salvar'),0);self.assertEqual(self.contador('confirmar'),0);self.assertFalse(self.planos)
 def test_juiz_tabela_vazio_nao_e_substituido_pelo_cabecalho(self):
  self.site([item(juiz_tabela=True,bancos=[dict(nome='VERDE A',valor='1,30',juiz='   ')])]);ret=self.executar()
  self.assertIn('ilegível',ret['motivo']);self.assertEqual(self.contador('acao_selecionada'),0);self.assertEqual(self.contador('confirmar'),0)
 def test_resultado_com_desbloqueio_preserva_recibo_na_raiz(self):
  self.site([item()]);ret=self.executar(exportar_resultado=True)
  self.assertEqual(ret['motivo'],'CONCLUIDO');self.assertEqual(self.contador('exportar'),1)
  self.assertTrue((ret['pasta']/(P1+'.pdf')).exists());self.assertTrue((ret['pasta']/'resultados'/(P1+'.pdf')).exists())
 def test_trava_impede_duas_execucoes_no_mesmo_perfil(self):
  with d.diario_exclusivo(self.base/'trava'):
   with self.assertRaises(d.ConferenciaNecessaria):
    with d.diario_exclusivo(self.base/'trava'):pass
 def test_paineis_material_identificados_pelo_conteudo(self):
  self.site([item(sem_id=True)]);ret=self.executar()
  self.assertEqual(ret['motivo'],'CONCLUIDO');self.assertEqual(self.contador('confirmar'),1)
  self.assertTrue(all(c['id'].startswith('conteudo') for c in self.planos[0]['contas']))
 def test_zero_e_150_nao_sao_desbloqueados(self):
  self.site([item(bloqueado='0,00'),item(20260084667785,bloqueado='150,00')]);ret=self.executar()
  self.assertEqual(ret['motivo'],'CONCLUIDO');self.assertFalse(self.planos);self.assertEqual(self.contador('salvar'),0);self.assertFalse(list(ret['pasta'].glob('*.pdf')))
 def test_duas_ordens_recibos_separados(self):
  self.site([item(),item(20260084667785,bloqueado='149,99')]);ret=self.executar()
  self.assertEqual(ret['motivo'],'CONCLUIDO');self.assertEqual(self.contador('confirmar'),2)
  self.assertTrue((ret['pasta']/(P1+'.pdf')).exists());self.assertTrue((ret['pasta']/(P1+' (1).pdf')).exists())
 def test_parar_na_revisao_interrompe_sem_enviar(self):
  self.site([item()]);ret=self.executar(revisar=lambda plano:'parar')
  self.assertIn('INTERROMPIDO',ret['motivo']);self.assertEqual(self.contador('salvar'),0);self.assertEqual(self.contador('confirmar'),0)
 def test_pular_revisao_nao_salva_nem_protocola(self):
  self.site([item()]);ret=self.executar(revisar=lambda p:'pular');self.assertEqual(ret['resumo']['aguardando'],1)
  self.assertEqual(self.contador('salvar'),0);self.assertEqual(self.contador('confirmar'),0)
 def test_dados_alterados_depois_da_revisao_nao_enviam(self):
  self.site([item()])
  def revisar(p):self.page.locator('#total').evaluate("el=>el.innerText='Valor bloqueado (bloqueio original e reiterações): R$ 2,00'");return p['assinatura']
  ret=self.executar(revisar=revisar);self.assertIn('ERRO',ret['motivo']);self.assertEqual(self.contador('salvar'),0)
 def test_sem_callback_de_revisao_nao_executa(self):
  self.site([item()])
  with self.assertRaisesRegex(ValueError,'revisão humana'):d.executar_com_pagina(self.page,[registro(P1)],self.base,periodo=PERIODO)
  self.assertEqual(self.contador('salvar'),0)
 def test_confirmar_desabilitado_nao_confirma_nem_repete_salvar(self):
  self.site([item(confirmar_desabilitado=True)]);ret=self.executar();self.assertIn('ERRO',ret['motivo']);self.assertEqual(self.contador('salvar'),1);self.assertEqual(self.contador('confirmar'),0)
  self.page.goto(URL_ORDENS);ret=self.executar();self.assertEqual(ret['motivo'],'FINALIZADO COM ERROS');self.assertEqual(self.contador('salvar'),1)
 def test_recibo_rejeitado_retoma_sem_reenviar_ordem(self):
  o=item();o['recibo']=recibo(P1,o['protocolo'],titulo='OUTRO DOCUMENTO');self.site([o]);ret=self.executar()
  self.assertIn('ERRO',ret['motivo']);self.assertEqual(self.contador('confirmar'),1);self.assertTrue(list(ret['pasta'].rglob('_diagnostico_pdf/*.pdf')))
  o['recibo']=recibo(P1,o['protocolo']);self.page.goto(URL_ORDENS);ret=self.executar()
  self.assertEqual(ret['motivo'],'CONCLUIDO');self.assertEqual(self.contador('confirmar'),1);self.assertEqual(self.contador('salvar'),1)
  self.assertTrue((ret['pasta']/(P1+'.pdf')).exists())
 def test_timeout_de_confirmacao_nao_repete_protocolo(self):
  self.site([item()]);real=self.page.wait_for_url
  def esperar(url,**kw):
   if hasattr(url,'pattern') and 'detalhar' in url.pattern:raise PlaywrightTimeout('Resposta de protocolo não confirmada no teste')
   return real(url,**kw)
  with patch.object(self.page,'wait_for_url',side_effect=esperar):ret=self.executar()
  self.assertIn('ERRO',ret['motivo']);self.assertEqual(self.contador('confirmar'),1)
  self.page.goto(URL_ORDENS);ret=self.executar();self.assertIn('PROTOCOLO_SOLICITADO',ret['motivo']);self.assertEqual(self.contador('confirmar'),1)
 def test_erro_identidade_e_rascunho_preexistente_nao_enviam(self):
  self.site([item(rascunho=True)]);ret=self.executar();self.assertIn('preexistente',ret['motivo']);self.assertEqual(self.contador('confirmar'),0);self.assertFalse(self.planos)
 def test_juiz_remove_apenas_protocolado_por(self):
  self.assertEqual(d.extrair_juiz('MARIA HELENA EXEMPLO (protocolado por (ASSESSOR))'),'MARIA HELENA EXEMPLO')
  with self.assertRaises(d.ConferenciaNecessaria):d.extrair_juiz('123')

if __name__=='__main__':unittest.main(verbosity=2)
