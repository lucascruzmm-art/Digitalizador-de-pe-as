import tempfile,unittest,sys,json
from pathlib import Path
from openpyxl import Workbook,load_workbook
from playwright.sync_api import sync_playwright
from relacionamento_bancario.planilhas import ler_planilha
from relacionamento_bancario.servico import executar_com_pagina
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'relacionamento_bancario/tests'))
from test_fluxo_playwright import HTML,P1,P2,D1,D2,pdf_bytes
import base64
class Consultas(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.p=sync_playwright().start();cls.browser=cls.p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox'])
 @classmethod
 def tearDownClass(cls):cls.browser.close();cls.p.stop()
 def executar(self,nomes=True,rel=False,cnpj=False,divergente=False,ausente=False,raiz_erro=False,nome_erro=False,pausa=False):
  with tempfile.TemporaryDirectory() as tmp,self.browser.new_context() as ctx:
   doc=D1 if cnpj else D2;esperado='Outra Empresa' if divergente else 'José da Silva'
   wb=Workbook();ws=wb.active;ws.append(['Processo','Nome do executado','Documento']);ws.append([P1,esperado,doc]);ws.append([P2,'José da Silva',doc]);entrada=Path(tmp)/'entrada.xlsx';wb.save(entrada);wb.close();dados=ler_planilha(entrada)
   html=HTML.replace('CONFIG',json.dumps({'qtd':0 if rel else 3,'pdf':base64.b64encode(pdf_bytes('01.234.567' if cnpj else D2)).decode()}))
   html=html.replace('window.consultas=[];',"window.consultas=JSON.parse(sessionStorage.getItem('consultas')||'[]');").replace('window.consultas.push(doc);',"window.consultas.push(doc);sessionStorage.setItem('consultas',JSON.stringify(window.consultas));")
   if raiz_erro or nome_erro:
    cond="doc.length===8" if raiz_erro else "doc.length===14"
    html=html.replace('if(config.aviso)',"if("+cond+"){document.body.insertAdjacentHTML('beforeend',`<div class='swal2-popup' style='color:red'>CPF/CNPJ inexistente na base de dados da Receita Federal<button onclick='this.parentElement.remove()'>OK</button></div>`);return;} if(config.aviso)")
   html=html.replace('<table><tbody>', '<table><thead><tr><th>Executado</th><th>Relacionamentos</th><th>Atingidas</th><th>Ações</th></tr></thead><tbody>')
   html=html.replace('<tr class="mat-row"><td class="mat-column-qtdeRelacionamentos">','<tr class="mat-row"><td>'+('Sem nome' if ausente else 'José da Silva CPF/CNPJ: ${doc}')+'</td><td class="mat-column-qtdeRelacionamentos">')
   html=html.replace('</button></td><td class="mat-column-acoes">','</button></td><td>0</td><td class="mat-column-acoes">')
   ctx.route('**/*',lambda route:route.fulfill(status=200,content_type='text/html',body=html));page=ctx.new_page();page.goto('https://sisbajud.cnj.jus.br/minuta')
   eventos=[]
   class Sinal:
    motivo='PAUSA'
    flag=False
    def is_set(self):return self.flag
   sinal=Sinal()
   def evento(t,d):
    eventos.append((t,d))
    if pausa and t=='linhas_alteradas' and d[0]['resultado']=='SEM RELACIONAMENTO' and not d[0].get('resultado_nome'):sinal.flag=True
   if pausa:
    for r in dados:r.update(consulta_nome=nomes,consulta_relacionamento=rel)
   ret=executar_com_pagina(page,dados,tmp,consulta_nome=nomes,consulta_relacionamento=rel,evento=evento,cancelar=sinal.is_set)
   if pausa:
    self.assertEqual(ret['motivo'],'PAUSADO')
    from relacionamento_bancario.persistencia import recuperar_execucao
    rec=recuperar_execucao(tmp,dados);self.assertIsNotNone(rec)
    primeira=Path(ret['pasta'])/(P1+'.pdf');antes=primeira.read_bytes()
    sinal.flag=False;page.goto('https://sisbajud.cnj.jus.br/minuta')
    ret=executar_com_pagina(page,dados,tmp,consulta_nome=nomes,consulta_relacionamento=rel,historicos=[rec['registro']],retomar_pasta=rec['pasta'],evento=lambda t,d:eventos.append((t,d)))
    self.assertEqual(primeira.read_bytes(),antes)
   rows=[d for t,d in eventos if t=='linhas_alteradas' and d[0].get('resultado_nome')];self.assertEqual(len(rows),2,ret)
   if ausente or nome_erro:self.assertEqual(rows[0][0]['resultado_nome'],'CONFERÊNCIA NÃO REALIZADA')
   else:
    self.assertEqual(rows[0][0]['resultado_nome'],'NOME DIVERGENTE' if divergente else 'NOME VALIDADO')
    self.assertEqual(rows[0][0]['nome_encontrado'],'José da Silva')
   pasta=Path(ret['pasta']);self.assertEqual(len(list(pasta.glob('*.pdf'))),2 if rel and not raiz_erro else 0)
   if not ausente:self.assertEqual(page.evaluate('window.consultas'),[doc[:8],doc,doc[:8],doc] if rel and cnpj else [doc,doc])
   if raiz_erro:self.assertEqual(rows[0][0]['resultado'],'CPF/CNPJ INEXISTENTE')
   if nome_erro:self.assertEqual(rows[0][0]['resultado'],'SEM RELACIONAMENTO')
   self.assertEqual(page.locator('tr.mat-row').count(),0)
   w=load_workbook(ret['resultado_excel']);self.assertIn('Nome no Sisbajud',[c.value for c in w.active[1]]);w.close()
 def test_apenas_nome(self):self.executar()
 def test_cnpj_completo(self):self.executar(cnpj=True)
 def test_divergente(self):self.executar(divergente=True)
 def test_combinado_certidao(self):self.executar(rel=True,cnpj=True)
 def test_pausa_entre_relacionamento_e_nome(self):self.executar(rel=True,cnpj=True,pausa=True)
 def test_raiz_inexistente_nao_impede_nome(self):self.executar(rel=True,cnpj=True,raiz_erro=True)
 def test_erro_no_nome_preserva_relacionamento(self):self.executar(rel=True,cnpj=True,nome_erro=True)
 def test_nome_ausente_segue_proximo(self):self.executar(ausente=True)
if __name__=='__main__':unittest.main()
