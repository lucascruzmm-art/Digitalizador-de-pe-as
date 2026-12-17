"""Minutar: resultados, diário, pausa, arquivos e bloqueio de reenvio."""
import sys,tempfile,copy,io,json,unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock,patch
from openpyxl import Workbook,load_workbook
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from minutar_sisbajud import servico as s,rotinas as rt
from minutar_sisbajud.controle import Diario,Interrompido,marcar
from controle_execucao import SinalExecucao
V=['JUIZ TESTE','1500001-00.2026.8.26.0090','MUNICIPIO','EXECUTADO TESTE','11144477735','123,45']
def row(i=0):
 v=copy.deepcopy(V);v[1]=f'{1500001+i}-00.2026.8.26.0090'
 return dict(linha=i+2,values=v,processo=v[1],erro='',resultado='PENDENTE',pdf='')
def pdf(v,receipt=False):
 from pypdf import PdfWriter
 from pypdf.generic import NameObject,DictionaryObject,DecodedStreamObject
 w=PdfWriter();p=w.add_blank_page(width=600,height=800)
 font=DictionaryObject({NameObject('/Type'):NameObject('/Font'),NameObject('/Subtype'):NameObject('/Type1'),NameObject('/BaseFont'):NameObject('/Helvetica')})
 p[NameObject('/Resources')]=DictionaryObject({NameObject('/Font'):DictionaryObject({NameObject('/F1'):w._add_object(font)})})
 text=('Recibo de Protocolamento de Bloqueio de Valores' if receipt else 'Certidao de impossibilidade de protocolo')+' '+v[4]+' '+v[1]
 stream=DecodedStreamObject();stream.set_data(('BT /F1 12 Tf 20 700 Td ('+text+') Tj ET').encode());p[NameObject('/Contents')]=w._add_object(stream);out=io.BytesIO();w.write(out);return out.getvalue()
class Lote(unittest.TestCase):
 def run_lote(self,tmp,rows,func,cancelar=lambda:False):
  class Motor:
   def __init__(self,page,values,log,can):self.v=values;self.status=NS(get=lambda:'Falha fictícia')
   def test_all(self,finalize,report,password):return func(self.v,report,password)
  page=NS(url='https://sisbajud.cnj.jus.br/minuta')
  with patch.object(s,'Preenchimento',Motor),patch('minutar_sisbajud.recuperacao.preparar_lista'):return s.executar_com_pagina(page,rows,tmp,cancelar=cancelar)
 def test_tres_destinos_e_historico_evitar_repetir(self):
  with tempfile.TemporaryDirectory() as tmp:
   rows=[row(i) for i in range(3)];n=[0]
   def f(v,report,password):
    k=n[0];n[0]+=1
    if k<2:
     arq=rt.destino(v,'Com relacionamento' if k==0 else 'Sem relacionamento');rt.publish_pdf(arq,pdf(v,k==0))
    report.registrar(v[1],('confirmacao_enviada','certidao','nome_divergente')[k]);return True
   r=self.run_lote(tmp,rows,f);self.assertEqual(r['motivo'],'CONCLUIDO')
   w=load_workbook(r['resultado_excel']);self.assertEqual([x[0] for x in w.active.iter_rows(min_row=2,min_col=7,max_col=7,values_only=True)],['MINUTADO '+__import__('datetime').datetime.now().strftime('%d/%m'),'SEM RELACIONAMENTO','NOME DIVERGENTE']);w.close()
   self.run_lote(tmp,rows,lambda *a:self.fail('Não repetir concluídos'))
   self.assertEqual(n[0],3);self.assertEqual(len(list(Path(tmp).rglob('*.pdf'))),2)
 def test_pausa_retoma_mesma_linha(self):
  with tempfile.TemporaryDirectory() as tmp:
   rows=[row(),row(1)];signal=SinalExecucao();signal.pausa_imediata=True;signal.iniciar([(r['processo'],r['processo']) for r in rows])
   def f(v,report,password):signal.interromper('EMERGENCIA');raise Interrompido()
   r=self.run_lote(tmp,rows,f,signal.is_set);self.assertEqual(r['motivo'],'PAUSADO');self.assertEqual(signal.finalizar(False),'PAUSADO');self.assertEqual(signal.pendentes()[0][0],rows[0]['processo'])
 def test_protocolo_enviado_sem_confirmacao_nao_e_repetido(self):
  with tempfile.TemporaryDirectory() as tmp:
   r=row();Diario(tmp).gravar(r,'PROTOCOLO_ENVIADO',url='https://sisbajud.cnj.jus.br/minuta/123')
   self.run_lote(tmp,[r],lambda *a:self.fail('Não criar outra ordem'))
   w=load_workbook(Path(tmp)/'RESULTADO_MINUTAR.xlsx');self.assertIn('conferência',w.active['G2'].value);w.close()
 def test_pdf_incorreto_nao_e_sobrescrito(self):
  with tempfile.TemporaryDirectory() as tmp:
   p=Path(tmp)/'Com relacionamento'/f'{V[1]}.pdf';p.parent.mkdir();p.write_bytes(b'nao e PDF')
   self.run_lote(tmp,[row()],lambda *a:self.fail('Não protocolar'))
   self.assertEqual(p.read_bytes(),b'nao e PDF')
 def test_mudanca_de_valor_bloqueia_reenvio(self):
  with tempfile.TemporaryDirectory() as tmp:
   r=row();Diario(tmp).gravar(r,'CONCLUIDO',resultado='MINUTADO');r['values'][5]='999,99'
   self.run_lote(tmp,[r],lambda *a:self.fail('Não repetir com valor diferente'))
   self.assertEqual(Diario(tmp).dados[s.digits(r['processo'])]['estado'],'CONCLUIDO')
 def test_linha_invalida_anota_e_passa_proxima(self):
  with tempfile.TemporaryDirectory() as tmp:
   rows=[row(),row(1)];rows[0]['values'][4]='errado';ch=[]
   def f(v,r,p):ch.append(v[1]);r.registrar(v[1],'nome_divergente');return True
   self.run_lote(tmp,rows,f);self.assertEqual(ch,[rows[1]['processo']])
 def test_planilha_preserva_seis_colunas(self):
  with tempfile.TemporaryDirectory() as tmp:
   p=Path(tmp)/'entrada.xlsx';w=Workbook();w.active.append(s.HEADERS);w.active.append(V);w.save(p);w.close();antes=p.read_bytes();r=s.ler_planilha(p)
   self.assertFalse(r[0]['erro']);self.assertEqual(r[0]['values'][4],V[4]);self.assertEqual(p.read_bytes(),antes)
 def test_senha_nao_e_persistida(self):
  with tempfile.TemporaryDirectory() as tmp:
   senha='senha-ficticia-secreta'
   with patch.object(s,'Preenchimento',side_effect=ValueError('Falhou '+senha)):
    s.executar_com_pagina(NS(url='https://sisbajud.cnj.jus.br/minuta'),[row()],tmp,senha=senha)
   for p in Path(tmp).glob('*.json*'):self.assertNotIn(senha,p.read_text())
   w=load_workbook(Path(tmp)/'RESULTADO_MINUTAR.xlsx');self.assertNotIn(senha,str(list(w.active.values)));w.close()
 def test_trava_impede_duas_execucoes_na_mesma_pasta(self):
  from minutar_sisbajud.controle import trava_execucao
  with tempfile.TemporaryDirectory() as tmp:
   with trava_execucao(tmp):
    with self.assertRaisesRegex(RuntimeError,'Outra execução'):
     with trava_execucao(tmp):pass
   with trava_execucao(tmp):pass
 def test_excel_ocupado_preserva_diario_e_continua(self):
  with tempfile.TemporaryDirectory() as tmp:
   with patch.object(s,'exportar',side_effect=PermissionError('Teste Excel aberto')):
    ret=self.run_lote(tmp,[row(),row(1)],lambda v,r,p:(r.registrar(v[1],'nome_divergente') or True))
   self.assertTrue(ret['relatorio_pendente']);self.assertEqual(len(Diario(tmp).dados),2)
 def test_ultima_linha_incompleta_pode_ser_retomada(self):
  with tempfile.TemporaryDirectory() as tmp:
   d=Diario(tmp);d.gravar(row(),'MINUTA_SALVA')
   with d.path.open('ab') as f:f.write(b'{"incompleto')
   d=Diario(tmp);d.gravar(row(),'PROTOCOLO_CONFIRMADO');self.assertEqual(Diario(tmp).obter(row())['estado'],'PROTOCOLO_CONFIRMADO')
 def test_recibo_pendente_retoma_pdf_sem_protocolar(self):
  with tempfile.TemporaryDirectory() as tmp:
   r=row();url='https://sisbajud.cnj.jus.br/ordem-judicial/123/detalhar';Diario(tmp).gravar(r,'PROTOCOLO_CONFIRMADO',url=url)
   page=Mock();page.url=url;page.get_by_text.return_value.all.return_value=[NS(is_visible=lambda:True)];page.locator.return_value.inner_text.return_value=r['processo']
   def capturar(page,values,official,log,receipt,path,recibo):rt.publish_pdf(path,pdf(values,True));return None,[]
   with patch.object(rt,'capture_pdf',side_effect=capturar),patch.object(rt,'unique_button',return_value=Mock()),patch.object(rt,'close_pdf_tab'),patch.object(rt,'return_to_list'),patch.object(rt,'protocol_and_receipt',side_effect=AssertionError('Não repetir protocolo')):
    ret=s.executar_com_pagina(page,[r],tmp)
   self.assertEqual(Diario(tmp).obter(r)['resultado'],'MINUTADO')
   arquivo=Path(Diario(tmp).obter(r)['pdf']);arquivo.unlink()
   with patch.object(rt,'capture_pdf',side_effect=capturar),patch.object(rt,'unique_button',return_value=Mock()),patch.object(rt,'close_pdf_tab'),patch.object(rt,'return_to_list'),patch.object(rt,'protocol_and_receipt',side_effect=AssertionError('Não repetir protocolo')):
    s.executar_com_pagina(page,[r],tmp)
   self.assertTrue(arquivo.exists());self.assertEqual(Diario(tmp).obter(r)['estado'],'CONCLUIDO')
 def test_aba_escolhida_continua_identificavel_apos_protocolo(self):
  from minutar_sisbajud import navegador as nav
  pagina=NS(url='https://sisbajud.cnj.jus.br/minuta',is_closed=lambda:False)
  session=Mock();session.send.return_value={'targetInfo':{'targetId':'mesma-aba'}}
  browser=NS(contexts=[NS(pages=[pagina],new_cdp_session=lambda p:session)])
  self.assertIs(nav.escolher_pagina(browser,'mesma-aba'),pagina)
  pagina.url='https://sisbajud.cnj.jus.br/ordem-judicial/123/detalhar'
  self.assertIs(nav.escolher_pagina(browser,'mesma-aba'),pagina)
 def test_navegacao_rejeita_outro_site_login_e_aba_pdf(self):
  from minutar_sisbajud.navegador import pagina_minutar
  for url in ['http://sisbajud.cnj.jus.br/minuta','https://outro.invalid/minuta','https://sisbajud.cnj.jus.br/login','https://sisbajud.cnj.jus.br/minuta/arquivo.pdf','https://usuario:senha@sisbajud.cnj.jus.br/minuta']:
   self.assertFalse(pagina_minutar(url),url)
 def test_falha_de_navegacao_nao_apaga_resultado_confirmado(self):
  with tempfile.TemporaryDirectory() as tmp:
   def f(v,report,p):report.registrar(v[1],'nome_divergente');raise ValueError('Falha ao retornar')
   ret=self.run_lote(tmp,[row()],f)
   w=load_workbook(ret['resultado_excel']);self.assertEqual(w.active['G2'].value,'NOME DIVERGENTE');w.close()
   self.assertEqual(Diario(tmp).obter(row())['estado'],'CONCLUIDO')
if __name__=='__main__':unittest.main(verbosity=2)
