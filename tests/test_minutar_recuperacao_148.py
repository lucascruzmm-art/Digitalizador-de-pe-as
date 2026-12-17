"""Retentativas, isolamento de linhas e proteção de comandos enviados."""
import sys,tempfile,unittest,copy
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock,patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]));sys.path.insert(0,str(Path(__file__).parent))
from test_minutar_lote import row
from minutar_sisbajud import servico as s,recuperacao as rec
from minutar_sisbajud.controle import Diario,executar_contexto,marcar,Interrompido
from minutar_sisbajud.magistrados import escolher
from minutar_sisbajud.avisos import ReuNaoParte
from openpyxl import load_workbook
class Recuperacao(unittest.TestCase):
 def executar(self,tmp,rows,motor):
  with patch.object(s,'Preenchimento',motor),patch.object(rec,'preparar_lista') as preparar:
   ret=s.executar_com_pagina(Mock(url=rec.LISTA),rows,tmp)
  return ret,preparar
 def test_mesma_linha_tres_vezes_antes_da_proxima(self):
  with tempfile.TemporaryDirectory() as tmp:
   rows=[row(),row(1)];vistos=[]
   class Motor:
    def __init__(self,p,v,log,c):self.v=v;self.erro_sisbajud=None;self.etapa='Juiz solicitante';self.erro_original=ValueError('Opção não carregou');self.status=NS(get=lambda:'falha')
    def test_all(self,f,report,password):
     vistos.append(self.v[1])
     if len(vistos)<3:return False
     report.registrar(self.v[1],'nome_divergente');return True
   ret,preparar=self.executar(tmp,rows,Motor)
   self.assertEqual(vistos,[rows[0]['processo']]*3+[rows[1]['processo']]);self.assertEqual(ret['motivo'],'CONCLUIDO')
   self.assertEqual(preparar.call_count,4)
   w=load_workbook(ret['resultado_excel']);self.assertEqual(w.active['J2'].value,'3');self.assertIn('não carregou',w.active['L2'].value);w.close()
 def test_falha_na_primeira_nao_contamina_segunda(self):
  with tempfile.TemporaryDirectory() as tmp:
   rows=[row(),row(1)];vistos=[]
   class Motor:
    def __init__(self,p,v,l,c):self.v=v;self.status=NS(get=lambda:'cadastro indisponível');self.erro_original=ValueError('cadastro indisponível');self.erro_sisbajud=None;self.etapa='início'
    def test_all(self,f,report,password):
     vistos.append(self.v[1])
     if self.v[1]==rows[0]['processo']:return False
     report.registrar(self.v[1],'nome_divergente');return True
   ret,_=self.executar(tmp,rows,Motor)
   self.assertEqual(vistos,[rows[0]['processo']]*3+[rows[1]['processo']]);self.assertEqual(Diario(tmp).obter(rows[1])['estado'],'CONCLUIDO')
 def test_salvamento_incerto_nao_repetido_e_proxima_linha_continua(self):
  with tempfile.TemporaryDirectory() as tmp:
   rows=[row(),row(1)];vistos=[]
   class Motor:
    def __init__(self,p,v,l,c):self.v=v;self.p=p
    def test_all(self,f,report,password):
     vistos.append(self.v[1])
     if self.v[1]==rows[0]['processo']:
      marcar('SALVAMENTO_ENVIADO',self.p);raise ValueError('Detalhamento não confirmou')
     report.registrar(self.v[1],'nome_divergente');return True
   with patch.object(rec,'recuperar_envio',return_value=False):self.executar(tmp,rows,Motor)
   self.assertEqual(vistos,[r['processo'] for r in rows]);self.assertEqual(Diario(tmp).obter(rows[0])['estado'],'SALVAMENTO_ENVIADO')
 def test_protocolo_incerto_nao_repetido(self):
  with tempfile.TemporaryDirectory() as tmp:
   r=row();d=Diario(tmp);d.gravar(r,'PROTOCOLO_ENVIADO');report=Mock();motor=Mock()
   with executar_contexto(NS(registro=r,diario=d,cancelar=lambda:False)),patch.object(s,'Preenchimento',motor),patch.object(rec,'recuperar_envio',return_value=False):
    with self.assertRaisesRegex(ValueError,'não repetir'):s.preencher_com_retentativas(Mock(),r,d,report,'',lambda x:None,lambda:False)
   motor.assert_not_called()
 def test_rejeicao_explicita_pode_repetir_sem_criar_ordem(self):
  with tempfile.TemporaryDirectory() as tmp:
   r=row();n=[]
   class Motor:
    def __init__(self,p,v,l,c):self.p=p;self.v=v
    def test_all(self,f,report,password):
     n.append(1);marcar('SALVAMENTO_REJEITADO',self.p);raise ReuNaoParte('O réu informado não é parte do processo.')
   self.executar(tmp,[r],Motor);self.assertEqual(len(n),3);self.assertEqual(Diario(tmp).obter(r)['estado'],'SALVAMENTO_REJEITADO')
 def test_envio_confirmado_retoma_sem_novo_preenchimento(self):
  with tempfile.TemporaryDirectory() as tmp:
   r=row();d=Diario(tmp);d.gravar(r,'SALVAMENTO_ENVIADO');page=Mock(url=rec.LISTA)
   def recuperar(*a):d.gravar(r,'MINUTA_SALVA',url=rec.LISTA+'/123');return True
   with executar_contexto(NS(registro=r,diario=d,cancelar=lambda:False)),patch.object(rec,'recuperar_envio',side_effect=recuperar),patch.object(rec,'continuar_existente') as continuar,patch.object(s,'Preenchimento') as motor:
    s.preencher_com_retentativas(page,r,d,Mock(),'',lambda x:None,lambda:False)
   motor.assert_not_called();continuar.assert_called_once()
 def test_pausa_na_recuperacao_e_imediata(self):
  with executar_contexto(NS(cancelar=lambda:True)):
   with self.assertRaises(Interrompido):rec.preparar_lista(Mock(),lambda x:None)
 def test_nova_precisa_ser_conferido_mesmo_url_lista(self):
  p=Mock(url=rec.LISTA);p.is_closed.return_value=False
  with patch.object(rec.rotinas,'unique_button',side_effect=[None,Mock()]):rec.preparar_lista(p,lambda x:None)
  p.goto.assert_called_once()
 def test_juiz_acentos_espacos_e_abreviacao(self):
  self.assertEqual(escolher('Mariana Falavigna Brandao',['MARIANA FALAVIGNA BRANDÃO']),0)
  self.assertEqual(escolher('Marco Antonio Chazaine\xa0Pereira',['Marco Antonio Chazaine Pereira']),0)
  self.assertEqual(escolher('Marco A. Chazaine Pereira',['Marco Antonio Chazaine Pereira']),0)
 def test_juiz_ambiguo_ou_sobrenome_diferente_nao_selecionado(self):
  self.assertIsNone(escolher('Marco A Pereira',['Marco Antonio Pereira','Marco Alberto Pereira']))
  self.assertIsNone(escolher('Mariana Falavigna Brandao',['Mariana Falavigna Andrade']))
  self.assertIsNone(escolher('MARIA SILVA',['MARIA SILVA','Maria Silva']))
if __name__=='__main__':unittest.main()
