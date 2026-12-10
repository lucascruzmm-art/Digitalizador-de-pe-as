"""Reproduz um exportador com estado antigo e comprova a consulta nova por ordem."""
import sys,tempfile,unittest,json,copy,base64,io
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]));sys.path.insert(0,str(Path(__file__).resolve().parent))
from playwright.sync_api import sync_playwright
from pypdf import PdfWriter
from pypdf.generic import DictionaryObject,NameObject,DecodedStreamObject
from test_fluxo_playwright import HTML,P1,PERIODO,ordem,registro
from motor import executar_com_pagina,abrir_ordem,exportar_pdf,voltar
from navegador import URL_ORDENS
from test_pdf_titulos import pdf_titulo


def outro_pdf(protocolo):
 w=PdfWriter();p=w.add_blank_page(width=600,height=800)
 font=DictionaryObject({NameObject('/Type'):NameObject('/Font'),NameObject('/Subtype'):NameObject('/Type1'),NameObject('/BaseFont'):NameObject('/Helvetica')})
 p[NameObject('/Resources')]=DictionaryObject({NameObject('/Font'):DictionaryObject({NameObject('/F1'):w._add_object(font)})})
 stream=DecodedStreamObject();stream.set_data(('BT /F1 10 Tf 20 700 Td (RELATORIO DE OUTRA CONSULTA '+P1+' '+protocolo+') Tj ET').encode());p[NameObject('/Contents')]=w._add_object(stream)
 out=io.BytesIO();w.write(out);w.close();return base64.b64encode(out.getvalue()).decode()

class ConsultaIndependente(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.p=sync_playwright().start();cls.browser=cls.p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox','--disable-dev-shm-usage'])
 @classmethod
 def tearDownClass(cls):cls.browser.close();cls.p.stop()
 def setUp(self):
  self.ctx=self.browser.new_context();self.page=self.ctx.new_page();self.consultas=[];self.cargas=0
  self.page.expose_function('registrarConsultaTeste',lambda d:self.consultas.append(d))
 def tearDown(self):self.ctx.close()
 def site(self,registros,reordenar=False):
  ruins={o['protocolo']:outro_pdf(o['protocolo']) for o in registros}
  extra=r'''
  let detalhesNaMesmaCarga=0;
  const abrirBase=detalhar,exportarBase=exportar,consultarBase=consultar;
  detalhar=()=>{detalhesNaMesmaCarga++;abrirBase()};
  consultar=()=>{registrarConsultaTeste({processo,ini,fim});consultarBase()};
  const ruins=RUINS;
  exportar=()=>{
    if(detalhesNaMesmaCarga<=1){exportarBase();return;}
    const bytes=Uint8Array.from(atob(ruins[selecionada.protocolo]),c=>c.charCodeAt(0));
    window.open(URL.createObjectURL(new Blob([bytes],{type:'application/pdf'})));
  };
  render();'''.replace('RUINS',json.dumps(ruins))
  def rota(r):
   self.cargas+=1;lista=list(reversed(registros)) if reordenar and self.cargas>1 else registros
   html=HTML.replace('CONFIG',json.dumps(lista)).replace('render();</script>',extra+'</script>')
   r.fulfill(status=200,content_type='text/html',body=html)
  self.ctx.route('**/*',rota);self.page.goto(URL_ORDENS)
 def test_reproduz_segundo_pdf_incorreto_sem_nova_consulta(self):
  a=ordem(20260080150776,bloqueado='0,00');b=ordem(20260080150777)
  self.site([a,b]);self.page.evaluate('(d)=>{processo=d.processo;ini=d.ini;fim=d.fim;tab=true;filtrado=true;render()}',dict(processo=P1,ini=PERIODO[0],fim=PERIODO[1]))
  with tempfile.TemporaryDirectory() as tmp:
   abrir_ordem(self.page,P1,a,lambda:False);exportar_pdf(self.page,P1,a['protocolo'],Path(tmp)/'primeiro.pdf',lambda:False)
   voltar(self.page,P1,lambda:False,PERIODO);abrir_ordem(self.page,P1,b,lambda:False)
   with self.assertRaisesRegex(RuntimeError,'Título do PDF'):exportar_pdf(self.page,P1,b['protocolo'],Path(tmp)/'segundo.pdf',lambda:False)
 def executar_e_conferir(self,registros,reordenar=False):
  self.site(registros,reordenar);eventos=[]
  with tempfile.TemporaryDirectory() as tmp:
   ret=executar_com_pagina(self.page,[registro(P1)],tmp,periodo=PERIODO,evento=lambda t,d:eventos.append((t,copy.deepcopy(d))))
   dados=[d for t,d in eventos if t=='linhas'][-1][0]
   self.assertEqual(ret['motivo'],'CONCLUIDO');self.assertEqual(ret['resumo']['erros'],0)
   self.assertEqual(self.cargas,len(registros));self.assertEqual(len(self.consultas),len(registros))
   self.assertTrue(all((c['processo'],c['ini'],c['fim'])==(P1,*PERIODO) for c in self.consultas))
   self.assertEqual([o['protocolo'] for o in dados['ordens']],[o['protocolo'] for o in registros])
   for i,(caminho,o) in enumerate(zip(dados['pdfs'],registros)):
    self.assertEqual(Path(caminho).name,P1+('' if i==0 else f' ({i})')+'.pdf')
    self.assertEqual(Path(caminho).read_bytes(),base64.b64decode(o['pdf']))
   self.assertEqual(len(self.ctx.pages),1)
   return dados['observacao']
 def test_segunda_ordem_rejeitada_preserva_primeiro_e_evidencia(self):
  a=ordem(20260080150776,bloqueado='0,00');b=ordem(20260080150777);b['pdf']=outro_pdf('20260080150777')
  self.site([a,b]);eventos=[]
  with tempfile.TemporaryDirectory() as tmp:
   ret=executar_com_pagina(self.page,[registro(P1)],tmp,periodo=PERIODO,evento=lambda t,d:eventos.append((t,copy.deepcopy(d))))
   dados=[d for t,d in eventos if t=='linhas'][-1][0]
   self.assertEqual(ret['resumo']['erros'],1)
   self.assertEqual(dados['observacao'],'NEGATIVO')
   self.assertEqual(dados['ordens'][0]['estado'],'CONCLUIDO')
   self.assertEqual(dados['ordens'][1]['estado'],'ERRO')
   self.assertEqual(len(dados['pdfs']),1)
   self.assertEqual(Path(dados['pdfs'][0]).read_bytes(),base64.b64decode(a['pdf']))
   pasta=Path(dados['pdfs'][0]).parent
   self.assertFalse((pasta/(P1+' (1).pdf')).exists())
   self.assertEqual((pasta/'_diagnostico_pdf'/(P1+' (1).pdf')).read_bytes(),base64.b64decode(b['pdf']))
   self.assertIn('PDF rejeitado preservado',dados['resultado'])
   self.assertEqual(len(self.ctx.pages),1)
 def test_segunda_ordem_com_titulo_de_desdobramento(self):
  a=ordem(20260080150776,bloqueado='22,73');b=ordem(20260080150777,bloqueado='437,81')
  b['pdf']=base64.b64encode(pdf_titulo(P1,b['protocolo'])).decode()
  self.assertEqual(self.executar_e_conferir([a,b]),'IRRISÓRIO/PARCIAL')
 def test_titulos_mistos_e_tres_ordens_reordenadas(self):
  a=ordem(20260080150776,bloqueado='0,00');b=ordem(20260080150777,bloqueado='437,81');c=ordem(20260080150778,bloqueado='207.354,40')
  b['pdf']=base64.b64encode(pdf_titulo(P1,b['protocolo'])).decode()
  self.assertEqual(self.executar_e_conferir([a,b,c],reordenar=True),'NEGATIVO/PARCIAL/INTEGRAL')
 def test_duas_ordens_consultadas_independentemente(self):
  self.assertEqual(self.executar_e_conferir([ordem(20260080150776,bloqueado='0,00'),ordem(20260080150777)]),'NEGATIVO/PARCIAL')
 def test_tres_ordens_e_lista_reordenada_preservam_protocolos(self):
  obs=self.executar_e_conferir([ordem(20260080150776,bloqueado='0,00'),ordem(20260080150777),ordem(20260080150778,bloqueado='149,99')],reordenar=True)
  self.assertEqual(obs,'NEGATIVO/PARCIAL/IRRISÓRIO')

if __name__=='__main__':unittest.main(verbosity=2)
