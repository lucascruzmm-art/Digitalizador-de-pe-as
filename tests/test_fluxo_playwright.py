"""Navegador Chromium real contra páginas locais simuladas, sem acessar o Sisbajud."""
import sys,io,json,tempfile,threading,subprocess,socket,time
from urllib.request import urlopen
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from reportlab.pdfgen import canvas
from playwright.sync_api import sync_playwright
from motor import Portal,processar,Conferencia,pdf_valido
from dados import Diario,chave,carregar,modelo
from openpyxl import Workbook,load_workbook

CNJ='1500001-00.2026.8.26.0090';DOC='52998224725';PROTO='2026000123456'
def pdf(texto):
 b=io.BytesIO();c=canvas.Canvas(b)
 for n,l in enumerate(texto.split('\n')):c.drawString(35,800-n*20,l)
 c.save();return b.getvalue()
def html(estado,sem=False,vazio=False):
 snap=json.dumps(estado)
 return '''<!doctype html><meta charset="utf-8"><button onclick="document.querySelector('#form').hidden=false">Nova</button>
 <form id=form hidden onsubmit="return false">
 <label>Tipo de ordem<select><option>Bloqueio de valores</option></select></label>
 <label>Juiz solicitante<select><option>Juiz Exemplo</option></select></label>
 <label>Vara/Juízo<select><option value=1>76834 — Vara Exemplo</option></select></label>
 <label>Número do processo<input id=processo></label>
 <label>Tipo/Natureza da Ação<select><option>Execução fiscal</option></select></label>
 <label>Nome do exequente<input></label><label>CPF/CNPJ<input id=doc></label>
 <button onclick="incluir()">Incluir</button>
 <label>Valor<input id=valor></label><button onclick="document.querySelector('#valorrow').textContent='R$ '+document.querySelector('#valor').value">Aplicar</button>
 <table><thead><tr><th>Identificação</th><th>Relacionamentos</th><th>Atingidas</th><th>Valor</th><th>Ações</th></tr></thead><tbody id=rows></tbody></table>
 <button onclick="salvar()">Salvar</button></form><main id=detalhe hidden>
 <h1>Dados da Minuta de Bloqueio de Valores</h1><p>Número do processo: '''+CNJ+'''</p>
 <button id=protocolar onclick="protocolar()">Protocolar</button>
 <div id=estado></div><a href=/receipt.pdf role=button download=recibo.pdf>Exportar PDF</a></main>
 <div role=dialog id=modal hidden><label>Senha<input type=password value="'''+('' if vazio else 'senha-preenchida-no-site')+'''"></label><button onclick="confirmar()">Confirmar</button></div>
 <div id=menu hidden><button role=menuitem onclick="document.querySelector('#cert').click()">Gerar certidão de impossibilidade de protocolo</button><a id=cert href=/cert.pdf download=certidao.pdf></a></div>
 <script>let estado='''+snap+''';async function contar(k){estado[k]=(estado[k]||0)+1;await window.registrar(k)}
 function incluir(){document.querySelector('#rows').innerHTML=`<tr><td>Executado Exemplo<br>${document.querySelector('#doc').value}</td><td>'''+('0' if sem else '2')+'''</td><td>'''+('0' if sem else '1')+'''</td><td id=valorrow>0,00</td><td><button onclick="document.querySelector('#menu').hidden=false">Ações</button></td></tr>`}
 async function salvar(){await contar('salvar');history.pushState({},'', '/detail');document.querySelector('#form').hidden=true;document.querySelector('#detalhe').hidden=false}
 async function protocolar(){await contar('protocolar');document.querySelector('#modal').hidden=false}
 async function confirmar(){await contar('confirmar');estado.concluido=true;document.querySelector('#modal').hidden=true;atualizar()}
 function atualizar(){if(estado.concluido){document.querySelector('#detalhe').hidden=false;document.querySelector('#protocolar').hidden=true;document.querySelector('#estado').textContent='Situação: Aguardando respostas. Número do protocolo: '''+PROTO+''' '}}
 atualizar();</script>'''

with tempfile.TemporaryDirectory() as d,sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox'])
 for caso in ('normal','senha_interface','sem_relacionamento','pdf_pendente','conexao_cdp'):
  proc=None
  if caso=='conexao_cdp':
   sock=socket.socket();sock.bind(('127.0.0.1',0));porta=sock.getsockname()[1];sock.close()
   proc=subprocess.Popen(['/usr/bin/chromium','--headless','--no-sandbox','--remote-debugging-port='+str(porta),'--user-data-dir='+str(Path(d)/'perfil_cdp'),'about:blank'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
   for tentativa in range(100):
    try:
     with urlopen('http://127.0.0.1:'+str(porta)+'/json/version',timeout=.2):break
    except Exception:time.sleep(.1)
   conectado=pw.chromium.connect_over_cdp('http://127.0.0.1:'+str(porta));ctx=conectado.contexts[0]
  else:ctx=browser.new_context(accept_downloads=True)
  estado={};falha=[caso=='pdf_pendente']
  ctx.expose_binding('registrar',lambda source,k:estado.update({k:estado.get(k,0)+1,**({'concluido':True} if k=='confirmar' else {})}))
  class Handler(BaseHTTPRequestHandler):
   def log_message(self,*args):pass
   def do_GET(self):
    if self.path.endswith('/receipt.pdf'):
     conteudo=b'PDF indisponivel' if falha[0] else pdf('Comprovante de protocolo\nProcesso: '+CNJ+'\nProtocolo: '+PROTO);tipo='application/pdf';anexo=True
    elif self.path.endswith('/cert.pdf'):
     conteudo=pdf('CERTIDAO DE IMPOSSIBILIDADE DE PROTOCOLO\nCPF: 529.982.247-25');tipo='application/pdf';anexo=True
    else:conteudo=html(estado,caso=='sem_relacionamento',caso=='senha_interface').encode();tipo='text/html; charset=utf-8';anexo=False
    self.send_response(200);self.send_header('Content-Type',tipo);self.send_header('Content-Length',str(len(conteudo)))
    if anexo:self.send_header('Content-Disposition','attachment; filename="recibo.pdf"')
    self.end_headers();self.wfile.write(conteudo)
  server=ThreadingHTTPServer(('127.0.0.1',0),Handler);thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
  p=ctx.new_page();p.goto('http://127.0.0.1:'+str(server.server_port)+'/list')
  portal=Portal(p,senha='segredo-interface' if caso=='senha_interface' else '',teste=True)
  reg=dict(linha=2,values=['Juiz Exemplo',CNJ,'Exequente Exemplo','Executado Exemplo',DOC,'100,00'])
  config=dict(vara='76834',natureza='Execução fiscal');diario=Diario(Path(d)/caso)
  if caso=='pdf_pendente':
   try:processar(portal,reg,config,diario)
   except Conferencia:pass
   else:raise AssertionError('PDF inválido precisa ficar pendente')
   assert diario.atual[chave(reg,config)]['estado']=='PDF_PENDENTE'
   assert estado==dict(salvar=1,protocolar=1,confirmar=1,concluido=True),estado
   falha[0]=False
  r=processar(portal,reg,config,diario)
  assert r['resultado'].startswith('Concluído') and Path(r['pdf']).is_file()
  if caso=='sem_relacionamento':assert not estado
  else:assert estado==dict(salvar=1,protocolar=1,confirmar=1,concluido=True),estado
  antes=dict(estado);processar(portal,reg,config,diario);assert estado==antes
  assert 'segredo-interface' not in diario.path.read_text() and 'senha-preenchida-no-site' not in diario.path.read_text()
  portal.mapear(Path(d)/'mapa.json');assert 'segredo-interface' not in (Path(d)/'mapa.json').read_text()
  ctx.close();server.shutdown();server.server_close()
  if proc:proc.terminate();proc.wait(timeout=10)
  print('PASSOU:',caso,flush=True)
 p=browser.new_page();p.set_content('<label for=p>Processo</label><input id=p>')
 p.locator('#p').evaluate('(e)=>e.addEventListener("blur",()=>{e.value="'+CNJ+'"})')
 Portal(p,teste=True).campo(['Processo'],''.join(x for x in CNJ if x.isdigit()));assert p.locator('#p').input_value()==CNJ;p.close()
 browser.close()
 # PDF incorreto não é aceito, e CNPJ raiz é reconhecido em certidão.
 try:pdf_valido(pdf('Outro processo 1500002-00.2026.8.26.0090\n'+PROTO),CNJ,PROTO)
 except Conferencia:pass
 else:raise AssertionError('PDF de outro processo')
 pdf_valido(pdf('CERTIDAO DE IMPOSSIBILIDADE DE PROTOCOLO\nCNPJ RAIZ 12.345.678'),CNJ,documento='12345678000195')
 # Checkpoint incerto impede qualquer nova criação ou envio.
 diario=Diario(Path(d)/'incerto');reg=dict(linha=2,values=['Juiz Exemplo',CNJ,'Exequente','Executado',DOC,'100,00']);config=dict(vara='76834',natureza='Execução fiscal')
 diario.registrar(chave(reg,config),'PROTOCOLO_PODE_TER_SIDO_ENVIADO',processo=CNJ)
 try:processar(None,reg,config,diario)
 except Conferencia:pass
 else:raise AssertionError('não repetir protocolo incerto')
 modelo(Path(d)/'MODELO.xlsx');w=load_workbook(Path(d)/'MODELO.xlsx');w.active.append(['Juiz Exemplo',CNJ,'Exequente','Executado',DOC,100]);w.save(Path(d)/'modelo_preenchido.xlsx');w.close()
 dados=carregar(Path(d)/'modelo_preenchido.xlsx');assert len(dados)==1 and not dados[0]['erro']
 print('PASSOU: PDF incorreto recusado, CNPJ raiz, histórico incerto, planilha e dados sem senha',flush=True)
