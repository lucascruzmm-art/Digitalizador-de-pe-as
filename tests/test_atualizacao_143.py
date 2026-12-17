import tempfile,unittest
from pathlib import Path
from unittest.mock import Mock,patch
from types import SimpleNamespace as NS
from openpyxl import Workbook
from minutar_sisbajud.planilha import read_sheet,HEADERS,documento_minutar
from minutar_sisbajud.situacao import situacao
from minutar_sisbajud import servico as minutar
from minutar_sisbajud.avisos import ErroSisbajud
from tabelas_integradas import selecionar
class Atualizacao143(unittest.TestCase):
 def test_colunas_fora_de_ordem_e_aliases(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t)/'entrada.xlsx';w=Workbook();s=w.active;s.append(['doc_exec','Valor','Nome do executado','num_proc','Exequente','Magistrado']);s.append(['52998224725','10,00','José','15000010020268260090','Município','Juiz']);w.save(p);w.close()
   r=read_sheet(p);self.assertEqual(r[0][1],('Juiz','15000010020268260090','Município','José','52998224725','10,00'));self.assertEqual(r[0][2],[])
 def test_aliases_consultas_e_desdobramento(self):
  from relacionamento_bancario.planilhas import ler_planilha
  from desdobramento_sem_transferencia.planilhas import ler_planilha as ler_des
  with tempfile.TemporaryDirectory() as t:
   p=Path(t)/'entrada.xlsx';w=Workbook();s=w.active;s.append(['num_proc','doc_exec','Nome']);s.append(['15000010020268260090','52998224725','José']);w.save(p);w.close()
   self.assertEqual(ler_planilha(p)[0]['documento'],'52998224725')
   self.assertEqual(ler_des(p)[0]['processo'],'1500001-00.2026.8.26.0090')
 def test_cabecalho_ambiguo_rejeitado(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t)/'entrada.xlsx';w=Workbook();w.active.append([*HEADERS,'num_proc']);w.save(p);w.close()
   with self.assertRaisesRegex(ValueError,'única coluna'):read_sheet(p)
 def test_raiz_minutar_e_cpf_completo(self):
  self.assertEqual(documento_minutar('11.222.333/0001-81'),'11222333');self.assertEqual(documento_minutar('529.982.247-25'),'52998224725')
 def test_grade_raiz_e_recuperacao_judicial(self):
  from minutar_sisbajud.grade import classify
  def c(t,h=False):return dict(text=t,header=h,span=1)
  tables=[[[c('Executado',True),c('Relacionamentos',True),c('Atingidas',True),c('Ações',True)], [c('EMPRESA EM REC. JUDICIAL CNPJ 11222333'),c('2'),c('2'),c('Ações')]]]
  r,m=classify(tables,'11222333000181','EMPRESA',raiz_cnpj=True)
  self.assertEqual(r['outcome'],'COM RELACIONAMENTO',m)
  self.assertIn('REC.',r['observado'])
  r,m=classify(tables,'11222333000181','EMPRESA')
  self.assertIsNone(r) # Consulta de nome completo não aceita só a raiz.
 def test_pdf_raiz_cnpj(self):
  import sys
  sys.path.insert(0,str(Path(__file__).resolve().parent))
  from test_minutar_lote import pdf,V
  from minutar_sisbajud.rotinas import check_pdf
  v=list(V);v[4]='11222333000181';texto=list(v);texto[4]='11222333'
  self.assertTrue(check_pdf(pdf(texto,True),v,True))
  texto[4]='99222333';self.assertFalse(check_pdf(pdf(texto,True),v,True))
 def test_situacoes(self):
  for nome in ('Empresa MASSA FALIDA','EMPRESA EM FALÊNCIA','EMPRESA FALIDA'):self.assertIn('MASSA FALIDA',situacao(nome)[0])
  for nome in ('João FALECIDO','Maria falecida'):self.assertIn('FALECIDO',situacao(nome)[0])
  for nome in ('EMPRESA REC. JUDICIAL','EMPRESA EM RECUPERACAO JUDICIAL','Empresa Recuperação Judicial'):
   self.assertEqual(situacao(nome),('','RECUPERAÇÃO JUDICIAL'))
  self.assertEqual(situacao('Empresa Judicial Ltda'),('',''))
 def test_site_tres_tentativas_e_atualiza_pagina(self):
  page=Mock(url='https://sisbajud.cnj.jus.br/minuta');diario=Mock();diario.obter.return_value={};motor=Mock();motor.test_all.side_effect=ErroSisbajud('Erro no servidor')
  with patch.object(minutar,'Preenchimento',return_value=motor),patch('minutar_sisbajud.recuperacao.preparar_lista'),patch('minutar_sisbajud.recuperacao.recuperar_envio',return_value=False):
   with self.assertRaisesRegex(ValueError,'3 tentativas'):minutar.preencher_com_retentativas(page,{'values':['JUIZ','15000010020268260090']},diario,Mock(),'',lambda t:None,lambda:False)
  self.assertEqual(motor.test_all.call_count,3);self.assertEqual(motor.test_all.call_count,3)
 def test_protocolo_enviado_nunca_repetido(self):
  page=Mock(url='https://sisbajud.cnj.jus.br/minuta');diario=Mock();diario.obter.return_value={'estado':'PROTOCOLO_ENVIADO'};motor=Mock();motor.test_all.side_effect=ErroSisbajud('Erro após comando')
  with patch.object(minutar,'Preenchimento',return_value=motor),patch('minutar_sisbajud.recuperacao.preparar_lista'),patch('minutar_sisbajud.recuperacao.recuperar_envio',return_value=False):
   with self.assertRaisesRegex(ValueError,'não repetir'):minutar.preencher_com_retentativas(page,{'values':['JUIZ','15000010020268260090']},diario,Mock(),'',lambda t:None,lambda:False)
  self.assertEqual(motor.test_all.call_count,0);page.goto.assert_not_called()
 def test_impedidos_seguem_lista_sem_preencher(self):
  dados=[dict(linha=i,values=['Juiz',f'150000{i}0020268260090','Município',nome,'52998224725','10,00'],processo=f'p{i}',resultado='PENDENTE',pdf='') for i,nome in enumerate(('José FALECIDO','EMPRESA MASSA FALIDA'),1)]
  with tempfile.TemporaryDirectory() as t,patch.object(minutar,'Preenchimento') as motor:
   r=minutar.executar_com_pagina(NS(url='https://sisbajud.cnj.jus.br/minuta'),dados,t)
   self.assertEqual(r['motivo'],'CONCLUIDO');motor.assert_not_called()
 def test_ctrl_e_shift_intervalos(self):
  class Tree:
   def __init__(self):self.s=[]
   def get_children(self):return ('1','2','3','4','5')
   def selection(self):return self.s
   def selection_set(self,x):self.s=list(x) if not isinstance(x,str) else [x]
   def selection_add(self,x):self.s=list(dict.fromkeys(self.s+(list(x) if not isinstance(x,str) else [x])))
   def selection_remove(self,x):self.s.remove(x)
   def focus(self,x):pass
  for tecla in (1,4):
   t=Tree();selecionar(t,'2',caixa=True);selecionar(t,'5',tecla,caixa=True);self.assertEqual(t.selection(),['2','3','4','5'])
if __name__=='__main__':unittest.main()
