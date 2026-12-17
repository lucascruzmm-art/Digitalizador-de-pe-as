"""Preenchimento recebido e pós-classificação em Chromium; sem acesso externo."""
import unittest,sys,tempfile,json,base64
from unittest.mock import patch
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from test_minutar_lote import row,pdf
from minutar_sisbajud import servico
from playwright.sync_api import sync_playwright
HTML=r'''<!doctype html><meta charset="utf-8"><style>input{width:180px}button{margin:2px}td,th{padding:5px}</style><div id=app></div><script>
const cfg=CONFIG;window.counters={save:0,confirm:0,cert:0,recibo:0};
function lista(){history.pushState({},'', '/minuta');app.innerHTML='<button onclick="novo()">Nova</button>';}
function novo(){history.pushState({},'', '/minuta/cadastrar');app.innerHTML=`<input placeholder="Juiz solicitante" id=juiz type=text oninput="juizes()"><ul role=listbox id=opjuiz></ul><button role=combobox id=vara onclick="abrirvara()">Vara</button><div role=listbox id=popvara hidden><input type=text id=filtro><div role=option onclick="escolher('vara',this)">76834 - TESTE</div></div><input aria-label="Número do processo" id=processo type=text><button role=combobox id=natureza onclick="document.querySelector('#popnatureza').hidden=false">Natureza</button><div role=listbox id=popnatureza hidden><div role=option onclick="escolher('natureza',this)">Execução fiscal</div></div><input aria-label="Nome do exequente" id=exeq type=text><input aria-label="CPF/CNPJ" id=doc type=text><button onclick="incluir()">Incluir</button><div><input aria-label="Valor da CDA" id=valor type=text><button id=aplicar onclick="aplicar()">Aplicar</button></div><button onclick="salvar()">Salvar</button><button onclick="lista()">Minutas pendentes</button><div id=grade></div>`;}
function juizes(){opjuiz.innerHTML='<li role=option></li>';let e=opjuiz.firstChild;e.textContent=juiz.value;e.onclick=()=>{opjuiz.hidden=true};opjuiz.hidden=false;}
function abrirvara(){popvara.hidden=false;popvara.querySelector('[role=option]').hidden=true;filtro.onkeyup=e=>{if(/^[0-9]$/.test(e.key))sessionStorage.setItem('digitos_vara',(sessionStorage.getItem('digitos_vara')||'')+e.key);popvara.querySelector('[role=option]').hidden=filtro.value!=='76834';};filtro.focus();}
function escolher(k,e){document.querySelector('#'+k).textContent=e.textContent;e.parentElement.hidden=true;}
function incluir(){window.valores={doc:doc.value,processo:processo.value};sessionStorage.setItem('doc_incluido',doc.value);}
function aplicar(){grade.innerHTML='<table><tr><th>Nome</th><th>Relacionamentos</th><th>Atingidas</th><th>Ações</th></tr><tr><td>'+cfg.nome+' CPF '+doc.value+'</td><td>'+cfg.qtd+'</td><td>'+cfg.qtd+'</td><td><button onclick="abriracoes()">Ações</button><button id=cert hidden onclick="certidao()">Gerar certidão de impossibilidade de protocolo</button></td></tr></table>';}
function abriracoes(){cert.hidden=false;}
function baixar(qual){fetch('/fixture-'+qual+'.pdf').then(r=>r.arrayBuffer());}
function certidao(){window.counters.cert++;baixar('cert');}
function salvar(){window.counters.save++;history.pushState({},'', '/minuta/123');app.innerHTML='<h2>Dados da Minuta de Bloqueio de Valores</h2><p>'+window.valores.processo+'</p><button onclick="dialogo()">Protocolar</button>';}
function dialogo(){let d=document.createElement('div');d.setAttribute('role','dialog');d.innerHTML='Digite sua senha para confirmar a protocolização<input type=password id=senha><button id=confirma onclick="confirmar()">Confirmar</button><button>Cancelar</button>';app.appendChild(d);senha.value=cfg.preenchida?'preenchida-no-site':'';confirma.disabled=!senha.value;senha.oninput=()=>confirma.disabled=!senha.value;}
function confirmar(){window.counters.confirm++;history.pushState({},'', '/ordem-judicial/123/detalhar');app.innerHTML='<h2>Dados da Ordem Judicial de Bloqueio de Valores</h2><p>'+window.valores.processo+'</p><p>Número do protocolo 123</p><p>Data/hora do protocolamento 01/01/2026</p><button onclick="window.counters.recibo++;baixar(\'recibo\')">Gerar Recibo</button>';}
lista();
</script>'''
class PageMapa:
 """DOM equivalente: traduz somente os caminhos estruturais recebidos na fixture."""
 def __init__(self,p):self.p=p;self.original=p.locator
 def __getattr__(self,k):return getattr(self.p,k)
 def locator(self,s,*args,**kw):
  if s.startswith('html:nth-child'):
   if 'div:nth-child(5)' in s:s='#valor' if s.endswith('input:nth-child(1)') else '#aplicar'
   else:s='#natureza' if 'div:nth-child(3) > div:nth-child(2) > *:nth-child(1)' in s else '#vara'
  return self.original(s,*args,**kw)
class DOM(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.p=sync_playwright().start();cls.browser=cls.p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox','--disable-dev-shm-usage'])
 @classmethod
 def tearDownClass(cls):cls.browser.close();cls.p.stop()
 def run_case(self,qtd,nome='EXECUTADO TESTE',preenchida=False,cnpj=False):
  r=row()
  if cnpj:r['values'][4]='11222333000181'
  ctx=self.browser.new_context(accept_downloads=True);p=ctx.new_page();logs=[]
  cfg=dict(qtd=qtd,nome=nome,preenchida=preenchida);html=HTML.replace('CONFIG',json.dumps(cfg))
  def route(rt):
   if not rt.request.url.startswith('https://sisbajud.cnj.jus.br/'):rt.abort();return
   if '/fixture-' in rt.request.url:rt.fulfill(status=200,content_type='application/pdf',body=pdf(r['values'],'recibo' in rt.request.url))
   else:rt.fulfill(status=200,content_type='text/html',body=html)
  ctx.route('**/*',route);p.goto('https://sisbajud.cnj.jus.br/minuta')
  try:
   with tempfile.TemporaryDirectory() as tmp:
    mapa=PageMapa(p)
    with patch.object(p,'locator',side_effect=mapa.locator):
     ret=servico.executar_com_pagina(p,[r],tmp,senha='' if preenchida else 'senha-teste',evento=lambda k,v:logs.append(str(v)) if k=='log' else None)
    from openpyxl import load_workbook
    w=load_workbook(ret['resultado_excel']);resultado=w.active['G2'].value;w.close()
    esperado='NÃO MINUTADO — FALECIDO' if 'FALECIDO' in nome else 'MINUTADO | RECUPERAÇÃO JUDICIAL' if 'JUDICIAL' in nome else 'NOME DIVERGENTE' if nome!='EXECUTADO TESTE' else 'MINUTADO' if qtd else 'SEM RELACIONAMENTO'
    self.assertEqual(resultado,esperado,'\n'.join(logs));arquivos=list(Path(tmp).rglob('*.pdf'));self.assertEqual(len(arquivos),int(esperado not in ('NOME DIVERGENTE','NÃO MINUTADO — FALECIDO')))
    self.assertEqual(p.evaluate("sessionStorage.getItem('digitos_vara')"),'76834')
    if cnpj:self.assertEqual(p.evaluate("sessionStorage.getItem('doc_incluido')"),'11222333')
    from minutar_sisbajud.controle import Diario
    self.assertEqual(next(iter(Diario(tmp).dados.values()))['estado'],'CONCLUIDO')
  finally:ctx.close()
 def test_com_relacionamento_protocolo_e_recibo(self):self.run_case(2)
 def test_senha_ja_preenchida_no_site(self):self.run_case(1,preenchida=True)
 def test_sem_relacionamento_certidao(self):self.run_case(0)
 def test_cnpj_somente_raiz(self):self.run_case(1,cnpj=True)
 def test_recuperacao_judicial_prossegue_anotada(self):self.run_case(1,nome='EXECUTADO TESTE EM REC. JUDICIAL')
 def test_falecido_no_site_impede_protocolo(self):self.run_case(1,nome='EXECUTADO TESTE FALECIDO')
 def test_nome_divergente(self):self.run_case(0,nome='OUTRA PESSOA DIFERENTE')
if __name__=='__main__':unittest.main(verbosity=2)
