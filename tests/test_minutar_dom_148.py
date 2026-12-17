"""Playwright real contra páginas simuladas. Nenhuma conexão com o site judicial."""
import os,sys,unittest,time,tempfile
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch,Mock
sys.path.insert(0,str(Path(__file__).resolve().parents[1]));sys.path.insert(0,str(Path(__file__).parent))
from playwright.sync_api import sync_playwright
from minutar_sisbajud import recuperacao as rec,rotinas as rt
from minutar_sisbajud.preenchimento import Preenchimento,official
from minutar_sisbajud.controle import executar_contexto,Diario
from minutar_sisbajud.avisos import conferir,ReuNaoParte
from minutar_sisbajud.campos import digitar_codigo
from test_minutar_lote import row
class Dom(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.pw=sync_playwright().start()
  opts={'headless':True}
  if os.name=='nt':opts['channel']='chrome'
  else:opts['executable_path']='/usr/bin/chromium';opts['args']=['--no-sandbox']
  cls.browser=cls.pw.chromium.launch(**opts)
 @classmethod
 def tearDownClass(cls):cls.browser.close();cls.pw.stop()
 def setUp(self):self.ctx=self.browser.new_context();self.page=self.ctx.new_page();self.ctx.route('**/*',lambda r:r.fulfill(status=200,content_type='text/html; charset=utf-8',body=self.html));self.html=''
 def tearDown(self):self.ctx.close()
 def abrir(self,html):self.html=html;self.page.goto(rec.LISTA+'/cadastrar')
 def test_juiz_acentos_e_espacos_preenchido_uma_vez(self):
  self.abrir('''<ul><li>Menu inicial</li></ul><label>Juiz solicitante<input type=text></label><button>Salvar</button><ul role=listbox hidden><li role=option>MARIANA FALAVIGNA BRANDÃO</li></ul><script>let i=document.querySelector('input'),ul=document.querySelector('[role=listbox]');i.oninput=()=>ul.hidden=!i.value;document.querySelector('[role=option]').onclick=e=>{i.value=e.target.textContent;ul.hidden=true};</script>''')
  v=row()['values'];v[0]='Mariana  Falavigna Brandao';m=Preenchimento(self.page,v,lambda x:None,lambda:False)
  self.assertIs(m.test_juiz(),self.page);self.assertEqual(self.page.locator('input').input_value(),'MARIANA FALAVIGNA BRANDÃO')
 def test_codigo_rapido_preserva_keydown_e_suporta_rerender(self):
  self.abrir('''<div role=dialog><input type=text></div><script>window.keys=0;function bind(){document.querySelector('input').addEventListener('keydown',e=>{if(/[0-9]/.test(e.key))window.keys++});document.querySelector('input').oninput=e=>{let v=e.target.value;document.querySelector('div').innerHTML='<input type=text>';let i=document.querySelector('input');i.value=v;i.focus();bind()}}bind()</script>''')
  inicio=time.monotonic();digitar_codigo(self.page,lambda:self.page.locator('input').element_handle(),'76834',lambda:None,lambda:None)
  self.assertEqual(self.page.locator('input').input_value(),'76834');self.assertEqual(self.page.evaluate('keys'),5);self.assertLess(time.monotonic()-inicio,2.5)
 def test_lista_com_url_igual_mas_cadastro_aberto_e_recuperada(self):
  self.abrir('<button>Salvar</button>');self.page.evaluate("history.replaceState({},'', '/minuta')");self.html='<button>Nova</button>'
  rec.preparar_lista(self.page,lambda x:None);self.assertTrue(self.page.get_by_role('button',name='Nova').is_visible())
 def test_salvar_rejeitado_e_registrado_sem_protocolo(self):
  r=row()
  self.abrir(f'''<label>Número do processo<input value="{r['values'][1]}"></label><button onclick="document.querySelector('[role=alert]').hidden=false">Salvar</button><div role=alert hidden style="background:red;color:white">O réu informado não é parte do processo.<button>FECHAR</button></div>''')
  with tempfile.TemporaryDirectory() as tmp:
   d=Diario(tmp)
   with executar_contexto(NS(registro=r,diario=d,cancelar=lambda:False)),patch.object(rt,'confirm_classification'):
    with self.assertRaises(ReuNaoParte):rt.save_minuta(self.page,r['values'],{},official,lambda x:None)
   self.assertEqual(d.obter(r)['estado'],'SALVAMENTO_REJEITADO')
 def test_comando_confirmado_requer_processo_correto(self):
  r=row();self.abrir(f"<h1>Dados da Minuta de Bloqueio de Valores</h1><p>{r['values'][1]}</p><button>Protocolar</button>")
  with tempfile.TemporaryDirectory() as tmp:
   d=Diario(tmp)
   with executar_contexto(NS(registro=r,diario=d,cancelar=lambda:False)):
    self.assertTrue(rec.confirmar_envio(self.page,r,'SALVAMENTO_ENVIADO'))
    self.page.locator('p').evaluate("e=>e.textContent='1500002-00.2026.8.26.0090'")
    self.assertFalse(rec.confirmar_envio(self.page,r,'SALVAMENTO_ENVIADO'))
 def test_lista_com_cinco_juizes_e_menu_lateral_fora_do_campo(self):
  nomes=['MARIANA FALAVIGNA BRANDAO','LUCAS GIACOMINI PRIULE','FERNANDA CHUEIRI WEINGRILL','TAIANA JOSVIAK D AVILA','MARCO ANTONIO CHAZAINE PEREIRA']
  itens=''.join('<li><span>'+n+'</span></li>' for n in nomes)
  self.abrir('<nav style="position:absolute;left:800px;top:20px"><ul><li>MARIANA FALAVIGNA BRANDAO</li></ul></nav><label>Juiz solicitante<input type=text></label><button>Salvar</button><div class="md-autocomplete-suggestions-container" hidden><ul class="md-autocomplete-suggestions">'+itens+'</ul></div><script>let i=document.querySelector("input"),p=document.querySelector(".md-autocomplete-suggestions-container");i.oninput=()=>p.hidden=false;p.onclick=e=>{i.value=e.target.closest("li").textContent;p.hidden=true};</script>')
  v=row()['values'];v[0]=nomes[0];m=Preenchimento(self.page,v,lambda x:None,lambda:False)
  self.assertIs(m.test_juiz(),self.page,m.status.get());self.assertEqual(self.page.locator('input').input_value(),nomes[0])
 def test_lista_div_sem_role(self):
  self.abrir('<label>Juiz solicitante<input type=text></label><button>Salvar</button><div class="autocomplete" hidden><div><span>LUCAS GIACOMINI PRIULE</span></div></div><script>let i=document.querySelector("input"),p=document.querySelector(".autocomplete");i.oninput=()=>p.hidden=false;p.onclick=e=>{i.value=e.target.textContent;p.hidden=true};</script>')
  v=row()['values'];v[0]='Lucas Giacomini Priule';m=Preenchimento(self.page,v,lambda x:None,lambda:False)
  self.assertIs(m.test_juiz(),self.page,m.status.get())
 def test_lista_aria_controls_prioritaria(self):
  self.abrir('<label>Juiz solicitante<input type=text aria-controls="juizes"></label><button>Salvar</button><div role=listbox><div role=option>MARIANA FALAVIGNA BRANDAO</div></div><div role=listbox id=juizes hidden style="position:absolute;left:900px;top:300px"><div role=option>MARIANA FALAVIGNA BRANDAO</div></div><script>let i=document.querySelector("input"),p=document.querySelector("#juizes");i.oninput=()=>p.hidden=false;p.onclick=e=>{i.value=e.target.textContent;p.hidden=true};</script>')
  v=row()['values'];v[0]='Mariana Falavigna Brandao';m=Preenchimento(self.page,v,lambda x:None,lambda:False)
  self.assertIs(m.test_juiz(),self.page,m.status.get())
if __name__=='__main__':unittest.main()
