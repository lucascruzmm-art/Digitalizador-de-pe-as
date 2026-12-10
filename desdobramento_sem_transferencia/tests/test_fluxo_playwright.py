"""Páginas de teste locais com todas as requisições interceptadas."""
import sys,tempfile,unittest,json,base64,io,copy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from playwright.sync_api import sync_playwright
from pypdf import PdfWriter,PdfReader
from pypdf.generic import DictionaryObject,NameObject,DecodedStreamObject
from motor import executar_com_pagina,ler_valores
from navegador import URL_ORDENS

P1='1500001-00.2026.8.26.0090';P2='1500002-00.2026.8.26.0090';PERIODO=('01/08/2026','30/09/2026')
def pdf(proc,protocolo):
 w=PdfWriter();p=w.add_blank_page(width=600,height=800)
 font=DictionaryObject({NameObject('/Type'):NameObject('/Font'),NameObject('/Subtype'):NameObject('/Type1'),NameObject('/BaseFont'):NameObject('/Helvetica')})
 p[NameObject('/Resources')]=DictionaryObject({NameObject('/Font'):DictionaryObject({NameObject('/F1'):w._add_object(font)})})
 s=DecodedStreamObject();s.set_data(('BT /F1 10 Tf 20 700 Td (DETALHAMENTO DA ORDEM JUDICIAL DE BLOQUEIO DE VALORES '+proc+' '+protocolo+') Tj ET').encode());p[NameObject('/Contents')]=w._add_object(s);out=io.BytesIO();w.write(out);w.close();return base64.b64encode(out.getvalue()).decode()
def ordem(protocolo,**kw):
 o=dict(protocolo=str(protocolo),processo=P1,situacao='Respondida',data='31/08/2026',bloqueado='5.394,76',divida='207.354,40');o.update(kw);o['pdf']=pdf(o['processo'],o.get('pdf_protocolo',o['protocolo']));return o
def registro(p,n=2):return dict(linha=n,processo=p,observacao='',resultado='PENDENTE',estado='PENDENTE',ordens=[],pdf='',data_hora='')
HTML=r'''<!doctype html><meta charset="utf-8"><style>button{margin:2px}input{width:220px}mat-calendar{display:block;background:#eee;padding:10px}</style><div id="app"></div><div id="cal"></div><script>
const ordens=CONFIG;let processo='',ini='',fim='',filtrado=false,tab=false,pagina=0,selecionada=null;
window.consultas=[];window.cliquesCalendario=[];window.proibidos=0;
function tabela(){let achadas=ordens.filter(o=>o.processo===processo);let rows=achadas.slice(pagina,pagina+1);return `<table><thead><tr><th>Número Protocolo</th><th>Processo</th><th>Data Protocolamento/Tipo da Ordem Inicial</th><th>Situação</th><th>Ações</th></tr></thead><tbody>${rows.map(o=>`<tr class="mat-row"><td>${o.protocolo}</td><td>${o.processo}</td><td>${o.data} 11:16 Bloqueio de valores</td><td>${o.situacao}</td><td><button aria-label="Ações" onclick="abrirMenu('${o.protocolo}')">...</button></td></tr>`).join('')}</tbody></table>${achadas.length?`<button class="mat-paginator-navigation-previous" aria-label="Página anterior" ${pagina===0?'disabled':''} onclick="pagina--;render()">Anterior</button><button class="mat-paginator-navigation-next" aria-label="Próxima página" ${pagina+1>=achadas.length?'disabled':''} onclick="pagina++;render()">Próxima</button>`:'Nenhuma ordem encontrada'}`;}
function render(){document.querySelector('#app').innerHTML=`<h2>Ordens Judiciais</h2><button onclick="consultar()">Consultar</button><button onclick="limpar()">Limpar</button><button role="tab" onclick="tab=true;render()">Busca por filtros de pesquisa</button>${tab?`<input placeholder="Número do Processo:" value="${processo}" oninput="processo=this.value"><div><input placeholder="Data inicial" readonly value="${ini}"><mat-datepicker-toggle><button aria-label="Abrir calendário" onclick="calendario('inicial')">Calendário inicial</button></mat-datepicker-toggle></div><div><input placeholder="Data final" readonly value="${fim}"><mat-datepicker-toggle><button aria-label="Abrir calendário" onclick="calendario('final')">Calendário final</button></mat-datepicker-toggle></div>`:'<input placeholder="Protocolo:">'}${filtrado?tabela():''}<div id="menu"></div>`;}
function limpar(){processo='';ini='';fim='';filtrado=false;tab=false;pagina=0;render();}
function consultar(){window.consultas.push({processo,ini,fim});if(!ini||!fim)throw Error('Período ausente');filtrado=true;pagina=0;render();}
let alvo='',ano=2026,mes=12,modo='dias';
function calendario(nome){alvo=nome;modo='dias';window.cliquesCalendario.push(nome);desenharCal();}
function desenharCal(){let conteudo='';if(modo==='anos')conteudo=[2024,2025,2026,2027].map(y=>`<button class="mat-calendar-body-cell" onclick="ano=${y};modo='meses';desenharCal()">${y}</button>`).join('');else if(modo==='meses')conteudo=['JAN','FEV','MAR','ABR','MAI','JUN','JUL','AGO','SET','OUT','NOV','DEZ'].map((m,i)=>`<button class="mat-calendar-body-cell" onclick="mes=${i+1};modo='dias';desenharCal()">${m}</button>`).join('');else conteudo=Array.from({length:31},(_,i)=>`<button class="mat-calendar-body-cell" onclick="escolherDia(${i+1})">${i+1}</button>`).join('');document.querySelector('#cal').innerHTML=`<mat-calendar><button class="mat-calendar-period-button" onclick="modo='anos';desenharCal()">DEZ. DE ${ano}</button>${conteudo}</mat-calendar>`;}
function escolherDia(d){const valor=String(d).padStart(2,'0')+'/'+String(mes).padStart(2,'0')+'/'+ano;if(alvo==='inicial')ini=valor;else fim=valor;document.querySelector('#cal').innerHTML='';render();}
function abrirMenu(p){selecionada=ordens.find(o=>o.protocolo===p);document.querySelector('#menu').innerHTML='<button role="menuitem" onclick="detalhar()">Detalhar</button>';}
function detalhar(){history.pushState({},'','/ordem-judicial/'+selecionada.protocolo+'/desdobrar');const o=selecionada;document.querySelector('#app').innerHTML=`<button aria-label="Voltar" onclick="voltar()">Voltar</button><a href="/ordem-judicial">Ordens Judiciais</a><button onclick="exportar()">Exportar PDF</button><button onclick="window.proibidos++">Salvar</button><div>Número do Protocolo: ${o.protocolo}</div><div>Número do Processo: ${o.processo}</div><div>Valor bloqueado (bloqueio original e reiterações): R$ ${o.bloqueado}</div><table><thead><tr><th>Tipo de Ordem</th><th>Valor</th></tr></thead><tbody><tr><td>Bloqueio de Valores</td><td>R$ ${o.divida}</td></tr><tr><td>Bloqueio de Valores</td><td>R$ ${o.divida}</td></tr></tbody></table>`;}
function exportar(){const bytes=Uint8Array.from(atob(selecionada.pdf),c=>c.charCodeAt(0));window.open(URL.createObjectURL(new Blob([bytes],{type:'application/pdf'})));}
function voltar(){history.pushState({},'','/ordem-judicial');render();}
render();</script>'''

class Fluxo(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.p=sync_playwright().start();cls.browser=cls.p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox','--disable-dev-shm-usage'])
 @classmethod
 def tearDownClass(cls):cls.browser.close();cls.p.stop()
 def setUp(self):self.ctx=self.browser.new_context();self.page=self.ctx.new_page()
 def tearDown(self):self.ctx.close()
 def site(self,ordens):
  html=HTML.replace('CONFIG',json.dumps(ordens));self.ctx.route('**/*',lambda r:r.fulfill(status=200,content_type='text/html',body=html));self.page.goto(URL_ORDENS)
 def executar(self,registros):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.eventos=[]
  retorno=executar_com_pagina(self.page,registros,self.tmp.name,periodo=PERIODO,evento=lambda t,d:self.eventos.append((t,copy.deepcopy(d))))
  self.dados=[d for t,d in self.eventos if t=='linhas'][-1];return retorno
 def test_duas_ordens_pdfs_separados_paginacao_e_proximo_processo(self):
  self.site([ordem(20260080150776,bloqueado='0,00'),ordem(20260080150777),ordem(20260080150778,processo=P2,bloqueado='149,99')])
  ret=self.executar([registro(P1),registro(P2,3)]);self.assertEqual(ret['motivo'],'CONCLUIDO')
  self.assertEqual(self.dados[0]['observacao'],'NEGATIVO/PARCIAL');self.assertEqual(self.dados[1]['observacao'],'IRRISÓRIO')
  self.assertEqual(self.dados[0]['estado'],'CONCLUIDO');self.assertEqual(len(self.dados[0]['ordens']),2)
  self.assertEqual([Path(p).name for p in self.dados[0]['pdfs']],[P1+'.pdf',P1+' (1).pdf'])
  for arquivo in self.dados[0]['pdfs']:
   with open(arquivo,'rb') as f:self.assertEqual(len(PdfReader(f).pages),1)
  self.assertTrue(Path(ret['pasta'],P1+'.pdf').is_file());self.assertEqual(len(self.ctx.pages),1)
  consultas=self.page.evaluate('window.consultas');self.assertEqual(len(consultas),2)
  self.assertTrue(all((c['ini'],c['fim'])==PERIODO for c in consultas));self.assertEqual(self.page.evaluate('window.cliquesCalendario'),['inicial','final']*2)
  self.assertEqual(self.page.evaluate('window.proibidos'),0)
 def test_consolidando_nao_abre_pdf_e_continua_outras(self):
  self.site([ordem(20260080150776,situacao='Consolidando respostas'),ordem(20260080150777)])
  self.executar([registro(P1)]);r=self.dados[0];self.assertEqual(r['estado'],'AGUARDANDO');self.assertEqual(r['observacao'],'PARCIAL');self.assertIn('Consolidando respostas',r['resultado']);self.assertTrue(Path(r['pdf']).is_file())
 def test_pdf_errado_nao_vira_sucesso(self):
  self.site([ordem(20260080150776,pdf_protocolo='99999999999999')]);self.executar([registro(P1)])
  self.assertEqual(self.dados[0]['estado'],'ERRO');self.assertIn('PDF não validado',self.dados[0]['resultado']);self.assertFalse(self.dados[0]['pdf']);arquivos=list(Path(self.tmp.name).rglob('*.pdf'));self.assertEqual(len(arquivos),1);self.assertEqual(arquivos[0].parent.name,'_diagnostico_pdf')
 def test_ordem_fora_do_periodo_nao_e_aberta(self):
  self.site([ordem(20260080150776,data='01/01/2020')]);self.executar([registro(P1)])
  self.assertEqual(self.dados[0]['estado'],'ERRO');self.assertIn('fora do período',self.dados[0]['resultado']);self.assertFalse(list(Path(self.tmp.name).rglob('*.pdf')))
 def test_sem_ordens(self):
  self.site([]);self.executar([registro(P1)]);self.assertEqual(self.dados[0]['estado'],'SEM ORDENS');self.assertFalse(self.dados[0]['observacao'])
 def test_soma_bloqueado_sem_somar_divida_repetida(self):
  self.page.set_content('<div>Valor bloqueado (bloqueio original e reiterações): R$ 50,00</div><div>Valor bloqueado (bloqueio original e reiterações): R$ 100,00</div><table><tr><th>Tipo de Ordem</th><th>Valor</th></tr><tr><td>Bloqueio de valores</td><td>R$ 200,00</td></tr><tr><td>Bloqueio de valores</td><td>R$ 200,00</td></tr></table>')
  r=ler_valores(self.page);self.assertEqual(r['bloqueado'],'150.00');self.assertEqual(r['divida'],'200.00');self.assertEqual(r['classificacao'],'PARCIAL')
 def test_dividas_divergentes_e_total_ausente(self):
  self.page.set_content('<div>Valor bloqueado (bloqueio original e reiterações): R$ 150,00</div><table><tr><th>Tipo de Ordem</th><th>Valor</th></tr><tr><td>Bloqueio de valores</td><td>R$ 200,00</td></tr><tr><td>Bloqueio de valores</td><td>R$ 300,00</td></tr></table>')
  with self.assertRaises(RuntimeError):ler_valores(self.page)
  self.page.set_content('<div>Carregando...</div>')
  with self.assertRaises(RuntimeError):ler_valores(self.page)
 def test_duplicados_consultados_uma_vez(self):
  self.site([ordem(20260080150776)])
  self.executar([registro(P1),registro(P1,3)])
  self.assertEqual(len(self.page.evaluate('window.consultas')),1)
  self.assertEqual(self.dados[0]['observacao'],self.dados[1]['observacao']);self.assertEqual(self.dados[1]['estado'],'CONCLUIDO')
 def test_limite_interrompe_sem_tentar_proximo(self):
  self.site([ordem(20260080150776),ordem(20260080150777,processo=P2)])
  self.page.evaluate("() => {window.consultar=()=>{window.consultas.push({processo,ini,fim});document.querySelector('#app').innerHTML='<div role=alert>Limite de requisições</div>'}}")
  ret=self.executar([registro(P1),registro(P2,3)])
  self.assertIn('INTERROMPIDO',ret['motivo']);self.assertEqual(self.dados[0]['estado'],'ERRO');self.assertEqual(self.dados[1]['estado'],'PENDENTE')
 def test_parada_manual_preserva_snapshot(self):
  self.site([ordem(20260080150776)]);tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
  ret=executar_com_pagina(self.page,[registro(P1)],tmp.name,periodo=PERIODO,cancelar=lambda:True)
  self.assertIn('INTERROMPIDO',ret['motivo']);self.assertTrue(Path(ret['resultado_excel']).exists());self.assertEqual(len(self.ctx.pages),1)

if __name__=='__main__':unittest.main(verbosity=2)
