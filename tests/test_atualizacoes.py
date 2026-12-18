import copy,hashlib,io,tempfile,unittest,json,urllib.error,ssl
from pathlib import Path
from unittest.mock import patch
import atualizacoes as a
class Resposta(io.BytesIO):
 def geturl(self):return 'https://release-assets.githubusercontent.com/teste'
class Atualizacoes(unittest.TestCase):
 def setUp(self):
  self.conteudo=b'instalador ficticio para verificar integridade'
  self.asset=dict(name='Instalar_Robo_Sisbajud_1.4.2.exe',browser_download_url=a.PREFIXO+'v1.4.2/Instalar_Robo_Sisbajud_1.4.2.exe',digest='sha256:'+hashlib.sha256(self.conteudo).hexdigest(),size=len(self.conteudo))
  self.release=dict(tag_name='v1.4.2',draft=False,prerelease=False,assets=[self.asset])
 def test_versoes_numericas(self):
  self.assertLess(a.versao('1.3.100'),a.versao('1.4.0'));self.assertIsNone(a.versao('1.4.2-beta'))
 def test_somente_estavel_mais_nova(self):
  self.assertIsNotNone(a.selecionar(self.release,'1.4.1'))
  self.assertIsNone(a.selecionar(self.release,'1.4.2'))
  for k in ('draft','prerelease'):
   j=copy.deepcopy(self.release);j[k]=True;self.assertIsNone(a.selecionar(j,'1.4.1'))
 def test_origem_e_digest_obrigatorios(self):
  for k,v in [('digest',None),('browser_download_url','https://example.org/a.exe'),('size',0)]:
   j=copy.deepcopy(self.release);j['assets'][0][k]=v;self.assertIsNone(a.selecionar(j,'1.4.1'))
 def resposta(self):return Resposta(json.dumps(self.release).encode())
 def test_site_publico_funciona_sem_api(self):
  with patch.object(a.urllib.request,'urlopen',return_value=self.resposta()) as abrir:
   self.assertEqual(a.consultar('1.4.1')['versao'],'v1.4.2')
   self.assertEqual(abrir.call_count,1);self.assertEqual(abrir.call_args.args[0].full_url,a.MANIFESTO)
   self.assertEqual(abrir.call_args.kwargs['timeout'],10)
 def test_site_indisponivel_usa_api(self):
  erro=urllib.error.HTTPError(a.MANIFESTO,404,'ausente',{},None)
  with patch.object(a.urllib.request,'urlopen',side_effect=[erro,self.resposta()]) as abrir:
   self.assertEqual(a.consultar('1.4.1')['versao'],'v1.4.2');self.assertEqual(abrir.call_args.args[0].full_url,a.URL)
 def test_falha_nas_duas_fontes_tem_motivo(self):
  erros=[TimeoutError(),urllib.error.HTTPError(a.URL,403,'limite',{},None)]
  with patch.object(a.urllib.request,'urlopen',side_effect=erros):
   with self.assertRaisesRegex(RuntimeError,'tempo de conexão esgotado') as exc:a.consultar('1.4.1')
  self.assertIn('HTTP 403',str(exc.exception))
 def test_resposta_invalida_nao_e_confundida_com_sem_atualizacao(self):
  for dado in (b'<html>Proxy</html>',b'{}',b'[]'):
   with patch.object(a.urllib.request,'urlopen',side_effect=[Resposta(dado),Resposta(dado)]):
    with self.assertRaisesRegex(RuntimeError,'inválida'):a.consultar('1.4.1')
 def test_manifesto_sem_integridade_nao_e_aceito(self):
  j=copy.deepcopy(self.release);j['assets'][0]['digest']=None
  with patch.object(a.urllib.request,'urlopen',side_effect=[Resposta(json.dumps(j).encode()),self.resposta()]):
   self.assertEqual(a.consultar('1.4.1')['versao'],'v1.4.2')
 def test_sem_novidade_nao_precisa_api(self):
  with patch.object(a.urllib.request,'urlopen',return_value=self.resposta()) as abrir:
   self.assertIsNone(a.consultar('1.4.2'));self.assertEqual(abrir.call_count,1)
 def test_certificado_tem_diagnostico_sem_desativar_https(self):
  self.assertIn('certificado',a.motivo_consulta(urllib.error.URLError(ssl.SSLCertVerificationError('certificado'))))
 def test_download_integro(self):
  with tempfile.TemporaryDirectory() as d,patch.object(a.urllib.request,'urlopen',return_value=Resposta(self.conteudo)):
   p=a.baixar(a.selecionar(self.release,'1.4.1'),d);self.assertEqual(p.read_bytes(),self.conteudo);self.assertFalse(list(Path(d).glob('*.parcial')))
 def test_corrupcao_truncamento_excesso(self):
  for dados in (b'erro',self.conteudo+b'excesso',b'x'*len(self.conteudo)):
   with tempfile.TemporaryDirectory() as d,patch.object(a.urllib.request,'urlopen',return_value=Resposta(dados)):
    with self.assertRaises(ValueError):a.baixar(a.selecionar(self.release,'1.4.1'),d)
    self.assertFalse(list(Path(d).iterdir()))
 def test_bloqueio_instalacao_durante_rotinas(self):
  class App:executando=False
  app=App();self.assertFalse(a.ocupado(app))
  for nome in ('executando','rel_operando','des_operando','min_operando'):
   setattr(app,nome,True);self.assertTrue(a.ocupado(app));setattr(app,nome,False)
 def test_aviso_download_aguarda_fim_do_lote(self):
  class Root:
   def __init__(self):self.callbacks=[]
   def after(self,ms,f):self.callbacks.append(f)
  class Estado:
   def set(self,s):pass
  class App:
   executando=False
   _controle_dialogo=None
   def __init__(self):self.root=Root();self.estado=Estado();self.avisos=[]
   def mostrar_aviso(self,titulo,texto,botoes):self.avisos.append((titulo,botoes));self._controle_dialogo=True
   def fechar_aviso_controle(self):self._controle_dialogo=None
  class Thread:
   def __init__(self,target,**kw):self.target=target
   def start(self):self.target()
  class Janela:
   def __init__(self,*args):self.pronto=None
   def ocultar(self):pass
   def atualizar(self,*args):pass
   def concluido(self,p):self.pronto=p
  app=App()
  with patch.object(a,'JanelaDownload',Janela),patch.object(a.threading,'Thread',Thread),patch.object(a,'consultar',return_value=a.selecionar(self.release,'1.4.1')),patch.object(a,'baixar',return_value=Path('teste.exe')):
   a.iniciar(app,'1.4.1');app.root.callbacks.pop(0)()
   self.assertEqual(len(app.avisos),1)
   app.avisos[0][1][0][1]()
   app.executando=True;app.root.callbacks.pop(0)()
   self.assertEqual(len(app.avisos),1)
   app.executando=False;app.root.callbacks.pop(0)()
   self.assertEqual(app._atualizacao_janela.pronto,Path('teste.exe'))
   self.assertEqual(len(app.avisos),1)
 def test_cancelar_remove_parcial(self):
  import threading
  evento=threading.Event()
  with tempfile.TemporaryDirectory() as d,patch.object(a.urllib.request,'urlopen',return_value=Resposta(self.conteudo)):
   with self.assertRaises(a.DownloadCancelado):a.baixar(a.selecionar(self.release,'1.4.1'),d,lambda n,t:evento.set(),evento.is_set)
   self.assertFalse(list(Path(d).iterdir()))
 def test_reutiliza_download_verificado(self):
  with tempfile.TemporaryDirectory() as d:
   with patch.object(a.urllib.request,'urlopen',return_value=Resposta(self.conteudo)):p=a.baixar(a.selecionar(self.release,'1.4.1'),d)
   with patch.object(a.urllib.request,'urlopen') as abrir:
    self.assertEqual(a.baixar(a.selecionar(self.release,'1.4.1'),d),p);abrir.assert_not_called()
if __name__=='__main__':unittest.main()
