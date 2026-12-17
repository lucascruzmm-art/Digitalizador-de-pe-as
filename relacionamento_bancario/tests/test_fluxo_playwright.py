"""DOM e PDFs reais em Chromium local; todas as requisições são interceptadas."""
import sys,tempfile,unittest,json,base64,io,csv
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from playwright.sync_api import sync_playwright
from pypdf import PdfWriter
from pypdf.generic import DictionaryObject,NameObject,DecodedStreamObject
from openpyxl import load_workbook
import sisbajud_core as core
from servico import executar_com_pagina
from navegador import preparar_pagina

P1='1500001-00.2026.8.26.0090';P2='1500002-00.2026.8.26.0090';P3='1500003-00.2026.8.26.0090'
D1='01234567000189';D2='01234567890'
def pdf_bytes(doc='01.234.567'):
 w=PdfWriter();p=w.add_blank_page(width=600,height=800)
 font=DictionaryObject({NameObject('/Type'):NameObject('/Font'),NameObject('/Subtype'):NameObject('/Type1'),NameObject('/BaseFont'):NameObject('/Helvetica')})
 p[NameObject('/Resources')]=DictionaryObject({NameObject('/Font'):DictionaryObject({NameObject('/F1'):w._add_object(font)})})
 s=DecodedStreamObject();s.set_data(('BT /F1 12 Tf 30 700 Td (CERTIDAO DE IMPOSSIBILIDADE DE PROTOCOLO CNPJ RAIZ '+doc+') Tj ET').encode())
 p[NameObject('/Contents')]=w._add_object(s);out=io.BytesIO();w.write(out);return out.getvalue()
def registro(proc,doc,n):return dict(linha=n,processo=proc,documento=doc,documento_original=doc,resultado='PENDENTE',quantidade='',detalhe='',data_hora='')
HTML=r'''<!doctype html><meta charset="utf-8"><style>input{width:200px}button{margin:2px}.swal2-popup{padding:10px}</style><div id="app"></div>
<script>
const config=CONFIG;
window.consultas=[];
function formulario(){document.querySelector('#app').innerHTML=`<input placeholder="CPF/CNPJ do réu/executado" ${config.truncar?'maxlength="10"':''}><button class="btn-adicionar" onclick="adicionar()">Adicionar</button><table><tbody></tbody></table><div id="menu" hidden><button class="mat-menu-item" onclick="excluir()">Excluir</button><button class="mat-menu-item" onclick="certidao()">Gerar Certidão de Impossibilidade de Protocolo</button></div>`;}
function nova(){history.pushState({},'', '/minuta/cadastrar');formulario();}
function adicionar(){const campo=document.querySelector('input');const doc=campo.value;window.consultas.push(doc);campo.value='';
if(config.aviso){const v=document.createElement('div');v.className='swal2-popup';v.style.color=config.cor||'red';v.innerHTML=config.aviso+'<button onclick="this.parentElement.remove()">OK</button>';document.body.appendChild(v);if(config.cor!=='blue')return;}
const qtd=config.qtd!==undefined?config.qtd:(doc==='01234567'?0:3);
document.querySelector('tbody').innerHTML=`<tr class="mat-row"><td class="mat-column-qtdeRelacionamentos"><button>${qtd}</button></td><td class="mat-column-acoes"><button onclick="document.querySelector('#menu').hidden=false">Ações</button></td></tr>`;}
function excluir(){document.querySelector('tbody').innerHTML='';document.querySelector('#menu').hidden=true;}
function certidao(){let bin=atob(config.pdf);let a=Uint8Array.from(bin,c=>c.charCodeAt(0));window.open(URL.createObjectURL(new Blob([a],{type:'application/pdf'})));}
if(location.pathname==='/minuta')document.querySelector('#app').innerHTML='<button onclick="nova()">Nova</button>';else formulario();
</script>'''
class Fluxo(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.p=sync_playwright().start()
  opts={'channel':'chrome'} if sys.platform=='win32' else {'executable_path':'/usr/bin/chromium','args':['--no-sandbox','--disable-dev-shm-usage']}
  cls.browser=cls.p.chromium.launch(headless=True,**opts)
 @classmethod
 def tearDownClass(cls):cls.browser.close();cls.p.stop()
 def setUp(self):self.ctx=self.browser.new_context();self.pag=self.ctx.new_page()
 def tearDown(self):self.ctx.close()
 def site(self,**config):
  config.setdefault('pdf',base64.b64encode(pdf_bytes()).decode());html=HTML.replace('CONFIG',json.dumps(config))
  def rota(route):
   if route.request.url.startswith('https://sisbajud.cnj.jus.br/'):
    route.fulfill(status=200,content_type='text/html',body=html)
   else:route.abort()
  self.ctx.route('**/*',rota);self.pag.goto('https://sisbajud.cnj.jus.br/minuta')
 def formulario(self):self.pag.get_by_role('button',name='Nova',exact=True).click()
 def test_lote_pdf_excel_e_retomada(self):
  self.site();dados=[registro(P1,D1,2),registro(P2,D2,3),registro(P3,D2,4),registro(P3,'99999999999',5)]
  with tempfile.TemporaryDirectory() as tmp:
   eventos=[];r=executar_com_pagina(self.pag,dados,tmp,evento=lambda t,d:eventos.append((t,d)))
   self.assertEqual(r['pesquisados'],2);self.assertEqual(r['sem_relacionamento'],1);self.assertEqual(r['com_relacionamento'],1)
   self.assertEqual(self.pag.evaluate('window.consultas'),['01234567',D2]);self.assertEqual(self.pag.locator('tr.mat-row').count(),0)
   pasta=Path(r['pasta']);pdf=pasta/(P1+'.pdf');core.validar_certidao(pdf,D1)
   self.assertEqual(len(list(pasta.glob('*.pdf'))),1);self.assertFalse(list(pasta.glob('*.parcial.pdf')))
   w=load_workbook(r['resultado_excel']);self.assertEqual(w.active['C2'].value,'SEM RELACIONAMENTO');self.assertEqual(w.active['C3'].value,'COM RELACIONAMENTO');self.assertEqual(w.active['C4'].value,'MULTIPLOS_EXECUTADOS');self.assertEqual(w.active['B2'].value,D1);w.close()
   rel=core.ler_relatorio(pasta/'RESULTADO_TOTAL.xlsx')[1]
   self.assertEqual(rel[0]['DOCUMENTO'],D1)
   retomada=executar_com_pagina(None,dados,tmp,historicos=[pasta/'RESULTADO_TOTAL.xlsx'])
   self.assertEqual(retomada['pesquisados'],2);self.assertEqual((Path(retomada['pasta'])/(P1+'.pdf')).read_bytes(),pdf.read_bytes())
   outros=[registro(P1,D1,2),registro(P2,'11111111111',3)]
   erro=executar_com_pagina(None,outros,tmp,historicos=[pasta/'RESULTADO_TOTAL.xlsx'])
   self.assertIn('Documento do histórico difere',erro['motivo'])
 def test_certidao_salva_so_com_cnj_mesmo_com_titulo_prefixado(self):
  from io import BytesIO
  from pypdf import PdfReader,PdfWriter
  w=PdfWriter();w.append(PdfReader(BytesIO(pdf_bytes())))
  w.add_metadata({'/Title':'CERTIDAO_'+P1});buf=BytesIO();w.write(buf)
  self.site(pdf=base64.b64encode(buf.getvalue()).decode())
  with tempfile.TemporaryDirectory() as tmp:
   r=executar_com_pagina(self.pag,[registro(P1,D1,2)],tmp)
   pasta=Path(r['pasta']);self.assertEqual([f.name for f in pasta.glob('*.pdf')],[P1+'.pdf'])
   core.validar_certidao(pasta/(P1+'.pdf'),D1)
   self.assertEqual(PdfReader(str(pasta/(P1+'.pdf'))).metadata.title,'CERTIDAO_'+P1)

 def test_historico_com_certidao_prefixada_cria_copia_apenas_cnj(self):
  with tempfile.TemporaryDirectory() as tmp:
   raiz=Path(tmp);legado=raiz/('CERTIDÃO_'+P1+'.pdf');legado.write_bytes(pdf_bytes())
   historico=raiz/'historico.csv'
   with historico.open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.writer(f,delimiter=';');w.writerow(['PROCESSO','STATUS','RELACIONAMENTOS','DETALHE','DOCUMENTO'])
    w.writerow([P1,'SEM RELACIONAMENTO',0,str(legado),D1])
   r=executar_com_pagina(None,[registro(P1,D1,2)],raiz,historicos=[historico])
   self.assertEqual(r['motivo'],'CONCLUIDO')
   self.assertEqual([f.name for f in Path(r['pasta']).glob('*.pdf')],[P1+'.pdf'])
   self.assertEqual(legado.read_bytes(),pdf_bytes())

 def test_truncamento_sem_adicionar(self):
  self.site(truncar=True);self.formulario()
  with self.assertRaises(core.DocumentoTruncado):core.consultar(self.pag,D2)
  self.assertEqual(self.pag.evaluate('window.consultas'),[])
 def test_aviso_azul_nao_e_erro(self):
  self.site(aviso='Aviso informativo de cadastro',cor='blue');self.formulario()
  qtd,_=core.consultar(self.pag,D2);self.assertEqual(qtd,3)
 def test_limite_pode_ser_interrompido_sem_marcar_negativo(self):
  self.site(aviso='Excesso de requisições. Aguarde 2 minutos.',cor='red')
  from unittest.mock import patch
  parada={'valor':False}
  def esperar(page,segundos,cancelar,log):
   self.assertEqual(segundos,3);parada['valor']=True
   core._esperar_original_teste(page,segundos,cancelar,log)
  with tempfile.TemporaryDirectory() as tmp,patch.object(core,'_esperar_original_teste',core._esperar_nova_tentativa,create=True),patch.object(core,'_esperar_nova_tentativa',side_effect=esperar):
   r=executar_com_pagina(self.pag,[registro(P1,D1,2),registro(P2,D2,3)],tmp,cancelar=lambda:parada['valor'])
   self.assertEqual(r['pesquisados'],0);self.assertIn('INTERROMPIDO',r['motivo'])
   w=load_workbook(r['resultado_excel']);self.assertEqual(w.active['C2'].value,'INTERROMPIDO');self.assertEqual(w.active['C3'].value,'PENDENTE');w.close()
 def test_rfb_nao_e_negativo(self):
  self.site(aviso='Erro de cadastro na base de dados RFB Receita Federal',cor='red');self.formulario()
  with self.assertRaises(core.ErroCadastroRFB):core._consultar_uma_vez(self.pag,D2)
 def test_certidao_outro_doc_nao_conclui(self):
  self.site(pdf=base64.b64encode(pdf_bytes('99.999.999')).decode())
  with tempfile.TemporaryDirectory() as tmp:
   r=executar_com_pagina(self.pag,[registro(P1,D1,2)],tmp)
   self.assertEqual(r['sem_relacionamento'],0);self.assertFalse(list(Path(r['pasta']).glob('*.pdf')))
   w=load_workbook(r['resultado_excel']);self.assertEqual(w.active['C2'].value,'ERRO NA CONSULTA');w.close()
 def test_parada_preserva_pendentes(self):
  self.site()
  cancelar=lambda:bool(self.pag.evaluate('window.consultas.length'))
  with tempfile.TemporaryDirectory() as tmp:
   r=executar_com_pagina(self.pag,[registro(P1,D1,2),registro(P2,D2,3)],tmp,cancelar=cancelar)
   self.assertEqual(r['motivo'],'INTERROMPIDO');self.assertEqual(r['pesquisados'],0)
   self.assertEqual(self.pag.evaluate('window.consultas'),['01234567'])
   w=load_workbook(r['resultado_excel']);self.assertEqual(w.active['C2'].value,'INTERROMPIDO');self.assertEqual(w.active['C3'].value,'PENDENTE');w.close()
 def test_minuta_com_dados_nao_navega(self):
  self.site();self.formulario();self.pag.get_by_placeholder('CPF/CNPJ do réu/executado').fill(D2)
  with self.assertRaisesRegex(RuntimeError,'contém dados'):preparar_pagina(self.pag)
  self.assertTrue(self.pag.url.endswith('/minuta/cadastrar'));self.assertEqual(self.pag.get_by_placeholder('CPF/CNPJ do réu/executado').input_value(),D2)
if __name__=='__main__':unittest.main(verbosity=2)
