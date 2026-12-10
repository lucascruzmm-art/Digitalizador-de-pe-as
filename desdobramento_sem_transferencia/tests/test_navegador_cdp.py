"""Conecta e desconecta de Chromium de teste; nunca fecha navegador do usuário."""
import sys,socket,subprocess,tempfile,time,unittest,os,signal
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from playwright.sync_api import sync_playwright
from navegador import verificar_conexao,listar_abas,abrir_navegador
class Conexao(unittest.TestCase):
 def test_cdp_aba_e_desconexao_preserva_browser(self):
  with tempfile.TemporaryDirectory() as tmp:
   with socket.socket() as sock:sock.bind(('127.0.0.1',0));porta=sock.getsockname()[1]
   endpoint=f'http://127.0.0.1:{porta}'
   processo=subprocess.Popen(['/usr/bin/chromium','--headless','--no-sandbox','--disable-dev-shm-usage',f'--remote-debugging-port={porta}',f'--user-data-dir={tmp}','about:blank'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,start_new_session=True)
   try:
    for _ in range(100):
     try:verificar_conexao(endpoint);break
     except RuntimeError:time.sleep(.1)
    else:self.fail('Chromium de teste não iniciou')
    with sync_playwright() as p:
     browser=p.chromium.connect_over_cdp(endpoint)
     ctx=browser.contexts[0]
     ctx.route('**/*',lambda route:route.fulfill(status=200,content_type='text/html',body='<title>SISBAJUD - TESTE LOCAL</title><p>Fixture sem rede</p>'))
     pag=ctx.new_page();pag.goto('https://sisbajud.cnj.jus.br/ordem-judicial',wait_until='load');pag.wait_for_timeout(300)
    self.assertIsNone(processo.poll())
    abas=listar_abas(endpoint);self.assertEqual(len(abas),1);self.assertEqual(abas[0]['titulo'],'SISBAJUD - TESTE LOCAL')
    self.assertTrue(abas[0]['id']);self.assertIsNone(processo.poll());verificar_conexao(endpoint)
    with patch('navegador.localizar_executavel',side_effect=AssertionError('Não relançar navegador já conectado')):
     self.assertIn('já aberto',abrir_navegador(endpoint,Path(tmp)/'outro_perfil'))
   finally:
    # O Chromium pertence integralmente ao teste. Encerrar também seus filhos
    # antes de remover o perfil, pois eles podem ainda gravar em Default/.
    try:os.killpg(processo.pid,signal.SIGTERM)
    except ProcessLookupError:pass
    try:processo.wait(timeout=10)
    except subprocess.TimeoutExpired:
     try:os.killpg(processo.pid,signal.SIGKILL)
     except ProcessLookupError:pass
     processo.wait(timeout=5)
    try:os.killpg(processo.pid,signal.SIGKILL)
    except ProcessLookupError:pass
    time.sleep(.1)

if __name__=='__main__':unittest.main(verbosity=2)
