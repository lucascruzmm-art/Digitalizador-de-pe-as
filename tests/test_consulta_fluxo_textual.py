"""Reprodução do rodapé ausente por imagem e de Nova pesquisa ambígua."""
import importlib.machinery,importlib.util
from pathlib import Path
import sys,time,unittest
from types import SimpleNamespace as NS
from unittest.mock import Mock,patch
from collections import namedtuple
from PIL import Image
BASE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(BASE))
loader=importlib.machinery.SourceFileLoader('fluxo1370',str(BASE/'robosisbajud_integrado_5func_v1.PY'))
spec=importlib.util.spec_from_loader(loader.name,loader);m=importlib.util.module_from_spec(spec);loader.exec_module(m)
c=m.consulta_fluxo
Box=namedtuple('Box','left top width height')

class Rodape(unittest.TestCase):
 def test_somente_contagem_completa_unica(self):
  for s in ('Mostrando 1 de 1','Mostrando1de1',' MOSTRANDO 1 DE 1 ','Mostrando 1-1 de 1'):
   self.assertEqual(c.estado_rodape(s),'unico')
  for s in ('Mostrando 1 de 10','Mostrando 1 de 11','Mostrando 1 de 2','Mostrando 2 de 2','Mostrando 1-2 de 2'):
   self.assertEqual(c.estado_rodape(s),'multiplo')
  self.assertEqual(c.estado_rodape('Mostrando 0 de 0'),'vazio')
  for s in ('1 de 1','Mostrando I de I','Mostrando 1 de','Não encontrado','Mostrando 1 de 1 e 2'):
   self.assertIsNone(c.estado_rodape(s))

class BaseConsulta(unittest.TestCase):
 def setUp(self):
  self.clock=100.
  self.patcher=patch.object(c.time,'monotonic',side_effect=lambda:self.clock);self.patcher.start();self.addCleanup(self.patcher.stop)
  x=self.x=object.__new__(m.ObservadorIntegrado)
  self.mocksys=patch.dict(sys.modules,{'pyscreeze':NS(Box=Box)})
  self.mocksys.start();self.addCleanup(self.mocksys.stop)
  x.integrador=NS(monitorar_pendencias=False)
  x.verificar=x.verificar_foco_consulta=x.log=x.etapa=Mock()
  x.aguardar=lambda n:setattr(self,'clock',self.clock+n)
  x.janela_consulta=NS(handle=42);x.aba_pesquisa=Box(160,100,30,20)
  x.pg=NS(size=lambda:(1000,700),screenshot=Mock(return_value=Image.new('RGB',(1000,700),'white')),
          press=Mock(),click=Mock(),hotkey=Mock(),write=Mock(),keyDown=Mock(),keyUp=Mock())
  x.regiao_janela=Mock(return_value=(0,0,1000,700))
  x._leitor_consulta=NS(conferir=Mock(return_value=(42,1)),alvos=Mock(return_value=[]),visivel=Mock(return_value=True))
  x.alvos_imagem_consulta=Mock(return_value=[])
  x.ler_ocr_consulta=Mock(return_value=[])
  x.painel_pesquisa=Mock(return_value=(None,None))
 def alvo(self,texto='Mostrando 1 de 1',caixa=None,hwnd=10):
  return c.Alvo(hwnd,texto,'STATIC',caixa or Box(320,280,130,20))

class Consulta(BaseConsulta):
 def test_texto_nativo_substitui_imagem_e_rodape_fora_da_faixa_antiga(self):
  x=self.x;x._ultima_caixa_resultado=Box(320,220,14,14)
  x._leitor_consulta.alvos.return_value=[self.alvo()]
  self.assertEqual(x.localizar('obs_rodape',tempo=0),Box(320,280,130,20))
  area=x._leitor_consulta.alvos.call_args.args[1]
  self.assertLessEqual(area[1],280);self.assertLess(area[1],700*.65)
  x.ler_ocr_consulta.assert_not_called()
 def test_referencia_visual_com_margem_livre_continua_valida(self):
  x=self.x;x.alvos_imagem_consulta.return_value=[Box(300,300,100,20)]
  x.pg.screenshot.side_effect=lambda region:Image.new('RGB',(region[2],region[3]),'white')
  self.assertEqual(x.localizar('obs_rodape',tempo=0),Box(300,300,100,20))
  x.ler_ocr_consulta.assert_not_called()

 def test_imagem_nao_aceita_prefixo_de_contagem_1_de_10(self):
  from PIL import ImageDraw
  x=self.x;x.alvos_imagem_consulta.return_value=[Box(300,300,100,20)]
  def capturar(region):
   im=Image.new('RGB',(region[2],region[3]),'white')
   if region[2]<=20:ImageDraw.Draw(im).text((0,2),'0',fill='black')
   return im
  x.pg.screenshot.side_effect=capturar
  x.ler_ocr_consulta.return_value=[dict(text='Mostrando 1 de 10',left=300,top=300,width=140,height=20)]
  self.assertIsNone(x.localizar('obs_rodape',tempo=0,opcional=True))
  x.ler_ocr_consulta.assert_called_once()

 def test_sem_texto_nativo_tenta_ocr_local(self):
  x=self.x;x.ler_ocr_consulta.return_value=[dict(text='Mostrando 1 de 1',left=300,top=300,width=130,height=20)]
  self.assertEqual(x.localizar('obs_rodape',tempo=0),Box(300,300,130,20))
  x.ler_ocr_consulta.assert_called_once()
 def test_parada_durante_ocr_nao_e_tratada_como_rodape_ausente(self):
  x=self.x;x.ler_ocr_consulta.side_effect=m.principal.ParadaSolicitada('Parar')
  with self.assertRaises(m.principal.ParadaSolicitada):x.localizar('obs_rodape',tempo=0)

 def test_cache_ocr_exige_mesma_imagem(self):
  x=self.x;x.ler_ocr_consulta.return_value=[dict(text='Mostrando 1 de 1',left=300,top=300,width=130,height=20)]
  self.assertIsNotNone(x.localizar('obs_rodape',tempo=0))
  self.assertIsNotNone(x.localizar('obs_rodape',tempo=0));x.ler_ocr_consulta.assert_called_once()
  x.pg.screenshot.return_value=Image.new('RGB',(1000,700),'gray');self.clock+=3
  x.ler_ocr_consulta.return_value=[dict(text='Mostrando 1 de 10',left=300,top=300,width=130,height=20)]
  self.assertIsNone(x.localizar('obs_rodape',tempo=0,opcional=True));self.assertEqual(x.ler_ocr_consulta.call_count,2)
 def test_animacao_fora_do_rodape_nao_invalida_ocr(self):
  from PIL import ImageDraw
  x=self.x;antes=Image.new('RGB',(1000,700),'white');depois=antes.copy();ImageDraw.Draw(depois).rectangle((0,0,40,40),fill='blue')
  x.pg.screenshot.side_effect=[antes,depois]
  x.ler_ocr_consulta.return_value=[dict(text='Mostrando 1 de 1',left=300,top=300,width=130,height=20)]
  self.assertEqual(x.localizar('obs_rodape',tempo=0),Box(300,300,130,20))
 def test_tela_mudou_durante_ocr_nao_confirma(self):
  x=self.x;x.pg.screenshot.side_effect=[Image.new('RGB',(1000,700),'white'),Image.new('RGB',(1000,700),'gray')]
  x.ler_ocr_consulta.return_value=[dict(text='Mostrando 1 de 1',left=300,top=300,width=130,height=20)]
  self.assertIsNone(x.localizar('obs_rodape',tempo=0,opcional=True))
 def test_zero_ou_multiplo_bloqueia_mesmo_com_falsa_imagem_unica(self):
  x=self.x;x.alvos_imagem_consulta.return_value=[Box(300,300,100,20)]
  for texto in ('Mostrando 0 de 0','Mostrando 1 de 10'):
   x._leitor_consulta.alvos.return_value=[self.alvo(texto)]
   self.assertIsNone(x.localizar('obs_rodape',tempo=0,opcional=True))
  x.alvos_imagem_consulta.assert_not_called()
 def test_contagens_conflitantes_nao_seleciona_primeira(self):
  x=self.x;x._leitor_consulta.alvos.return_value=[self.alvo(),self.alvo('Mostrando 1 de 2',Box(500,300,130,20),11)]
  self.assertIsNone(x.localizar('obs_rodape',tempo=0,opcional=True))
 def test_nova_nativa_resolve_duplicatas_visuais_globais(self):
  x=self.x;x._leitor_consulta.alvos.return_value=[self.alvo('&Nova Pesquisa',Box(20,550,150,30))]
  x.alvos_imagem_consulta.side_effect=RuntimeError('Mais de um alvo global')
  self.assertEqual(x.localizar('obs_nova',tempo=0),Box(20,550,150,30))
  x.alvos_imagem_consulta.assert_not_called()
 def test_nova_duplicada_prefere_painel_pesquisa(self):
  x=self.x;x._leitor_consulta.alvos.return_value=[self.alvo('Nova Pesquisa',Box(20,550,150,30)),self.alvo('Nova Pesquisa',Box(600,550,150,30),11)]
  x.painel_pesquisa.return_value=(NS(rectangle=lambda:NS(left=0,top=90,right=250,bottom=650)),{})
  self.assertEqual(x.localizar('obs_nova',tempo=0),Box(20,550,150,30))
 def test_ambiguidade_dentro_mesmo_painel_continua_bloqueada(self):
  x=self.x;x._leitor_consulta.alvos.return_value=[self.alvo('Nova Pesquisa',Box(20,550,150,30)),self.alvo('Nova Pesquisa',Box(20,600,150,30),11)]
  with self.assertRaisesRegex(RuntimeError,'Mais de um botão'):x.localizar('obs_nova',tempo=0)
  x.pg.click.assert_not_called()
 def test_janela_desabilitada_enquanto_consulta_aguarda_sem_clicar(self):
  x=self.x;x._leitor_consulta.conferir.side_effect=c.ConsultaIndisponivel('Carregando')
  self.assertIsNone(x.localizar('obs_rodape',tempo=0,opcional=True))
  x._leitor_consulta.alvos.assert_not_called();x.pg.click.assert_not_called()

 def test_outra_janela_bloqueia_antes_de_ler_ou_clicar(self):
  x=self.x;x._leitor_consulta.conferir.side_effect=RuntimeError('Outra janela')
  with self.assertRaisesRegex(RuntimeError,'Outra janela'):x.localizar('obs_nova',tempo=0)
  x._leitor_consulta.alvos.assert_not_called();x.pg.click.assert_not_called()
 def test_rodape_sozinho_nao_substitui_linha_resultado(self):
  x=self.x;x._leitor_consulta.alvos.return_value=[self.alvo()]
  x.linha_resultado_visivel=Mock(return_value=None)
  self.assertFalse(x.aguardar_consulta());x.pg.press.assert_not_called()

class FluxoCompleto(BaseConsulta):
 def test_consultar_selecionar_limpar_editar_salvar_e_proximo(self):
  x=self.x;passos=[];estado=dict(consultado=False,marcado=False,texto='Antigo')
  real_localizar=x.localizar
  def localizar(chave,**kw):
   if chave in ('obs_rodape','obs_nova'):return real_localizar(chave,**kw)
   return Box(20,20,100,20)
  x.localizar=localizar;x.garantir_pesquisar=Mock()
  x.campo_processo=Mock(return_value=(None,(60,160)))
  def alvos(janela,area,botoes=False):
   return [self.alvo('Nova Pesquisa',Box(20,550,150,30))] if botoes else ([self.alvo()] if estado['consultado'] else [])
  x._leitor_consulta.alvos.side_effect=alvos
  def caixa():return (Box(320,220,14,14),estado['marcado'],'azul') if estado['consultado'] else (None,None,None)
  x.caixa_resultado_visivel=caixa
  def hotkey(*teclas):
   if teclas==('alt','c'):estado['consultado']=True;passos.append('consultar')
  x.pg.hotkey.side_effect=hotkey
  def press(tecla):
   if tecla=='space':estado['marcado']=not estado['marcado'];passos.append('selecionar')
  x.pg.press.side_effect=press
  def clicar(chave,**kw):
   if chave=='obs_nova':
    self.assertIsNotNone(real_localizar(chave,tempo=0));estado.update(consultado=False,marcado=False);passos.append('nova')
   else:
    self.assertTrue(estado['marcado']);passos.append(chave)
   return Box(20,20,100,20)
  x.clicar=clicar;x.aguardar_sumir=Mock()
  x.preencher_observacao=Mock(side_effect=lambda janela,texto:estado.update(texto=texto))
  registro={'processo':'1506296-66.2022.8.26.0090','status':'Novo texto com ação'}
  with patch.object(m.observacao,'janela_saj_no_ponto',return_value=NS(handle=42)):
   x.processar(registro)
  self.assertEqual(passos,['nova','consultar','selecionar','obs_limpar','obs_confirmar','obs_editar','obs_salvar','obs_fechar','nova'])
  self.assertEqual(estado['texto'],registro['status']);self.assertFalse(estado['consultado'])
  x.ler_ocr_consulta.assert_not_called()

if __name__=='__main__':unittest.main(verbosity=2)
