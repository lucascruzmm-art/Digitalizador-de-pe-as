"""Serviço importado como pacote pelo integrado, com CDP real e site local simulado."""
import base64,copy,os,signal,socket,subprocess,sys,tempfile,threading,time,unittest
from pathlib import Path
b=Path(__file__).resolve().parents[1];sys.path.insert(0,str(b));sys.path.insert(0,str(b/'desdobramento_sem_transferencia/tests'))
from playwright.sync_api import sync_playwright
from desdobramento_sem_transferencia import navegador,servico
from relacionamento_bancario import navegador as rel_nav
from test_fluxo_playwright import HTML,P1,P2,PERIODO,ordem,registro
from test_pdf_titulos import pdf_titulo
from test_desbloqueio import JS,item
import json
class DesbloqueioPacoteCdp(unittest.TestCase):
 def test_servico_desbloqueio_revisado_e_recibo(self):
  with tempfile.TemporaryDirectory() as tmp:
   with socket.socket() as sock:sock.bind(('127.0.0.1',0));porta=sock.getsockname()[1]
   endpoint=f'http://127.0.0.1:{porta}'
   proc=subprocess.Popen(['/usr/bin/chromium','--headless','--no-sandbox','--disable-dev-shm-usage',f'--remote-debugging-port={porta}',f'--user-data-dir={tmp}/perfil','about:blank'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,start_new_session=True)
   try:
    for _ in range(100):
     try:navegador.verificar_conexao(endpoint);break
     except RuntimeError:time.sleep(.1)
    else:self.fail('Chromium não iniciou')
    a=item();lista=[a]
    eventos=[];resultado={}
    with sync_playwright() as p:
     browser=p.chromium.connect_over_cdp(endpoint);ctx=browser.contexts[0]
     ctx.route('**/*',lambda route:route.fulfill(status=200,content_type='text/html',body=HTML.replace('CONFIG',json.dumps(lista)).replace('render();</script>','render();'+JS+'</script>')))
     page=ctx.new_page();page.goto(navegador.URL_ORDENS)
     minuta=ctx.new_page();minuta.goto('https://sisbajud.cnj.jus.br/minuta')
     def paralelo(func):
      saida={}
      def chamar():
       try:saida['ret']=func()
       except Exception as exc:saida['erro']=exc
      t=threading.Thread(target=chamar,daemon=True);t.start();fim=time.monotonic()+20
      while t.is_alive() and time.monotonic()<fim:page.wait_for_timeout(50)
      self.assertFalse(t.is_alive());self.assertNotIn('erro',saida,saida.get('erro'));return saida['ret']
     abas=paralelo(lambda:navegador.listar_abas(endpoint));self.assertEqual(len(abas),1)
     self.assertEqual(len(paralelo(lambda:rel_nav.listar_abas(endpoint))),1)
     def executar():
      try:resultado['ret']=servico.executar_sessao(endpoint,abas[0]['id'],[registro(P1)],Path(tmp)/'saidas',periodo=PERIODO,desbloquear_irrisorios=True,revisar=lambda plano:plano['assinatura'],estado_base=Path(tmp)/'diario',evento=lambda t,d:eventos.append((t,copy.deepcopy(d))))
      except Exception as exc:resultado['erro']=exc
     worker=threading.Thread(target=executar,daemon=True);worker.start();prazo=time.monotonic()+120
     while worker.is_alive() and time.monotonic()<prazo:page.wait_for_timeout(100)
     self.assertFalse(worker.is_alive(),'Serviço não finalizou');self.assertNotIn('erro',resultado,resultado.get('erro'))
     self.assertEqual(resultado['ret']['motivo'],'CONCLUIDO')
     dados=[d for t,d in eventos if t=='linhas'][-1]
     self.assertEqual([r['observacao'] for r in dados],['IRRISÓRIO'])
     pasta=resultado['ret']['pasta']
     self.assertEqual((pasta/(P1+'.pdf')).read_bytes(),base64.b64decode(a['recibo']))
     self.assertEqual(page.evaluate("sessionStorage.getItem('confirmar')"),'1')
     self.assertIsNone(page.evaluate("sessionStorage.getItem('exportar')"))
     self.assertFalse((pasta/'_diagnostico_pdf').exists())
     self.assertIn(minuta,ctx.pages);self.assertIn(page,ctx.pages);self.assertEqual(minuta.url,'https://sisbajud.cnj.jus.br/minuta')
     self.assertIsNone(proc.poll());navegador.verificar_conexao(endpoint)
   finally:
    try:os.killpg(proc.pid,signal.SIGTERM)
    except ProcessLookupError:pass
    try:proc.wait(timeout=10)
    except subprocess.TimeoutExpired:
     os.killpg(proc.pid,signal.SIGKILL);proc.wait(timeout=5)
    try:os.killpg(proc.pid,signal.SIGKILL)
    except ProcessLookupError:pass
    time.sleep(.1)
if __name__=='__main__':unittest.main(verbosity=2)
