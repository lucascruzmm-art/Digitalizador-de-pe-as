"""Combinações das três caixas: página e PDFs com dados fictícios."""
import copy,json,sys,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]));sys.path.insert(0,str(Path(__file__).resolve().parent))
import test_nao_respostas as n
import test_desbloqueio as base
import desbloqueio as d
from funcoes import decidir
from apresentacao import texto_ordem
from nomes_teste import NOMES_TESTE

# Matriz independente da implementação: negativo, irrisório, parcial, integral, excesso.
MATRIZ={
 (False,False,False):('ignorar','ignorar','ignorar','ignorar','excesso'),
 (True,False,False):('negativo','resultado','resultado','resultado','excesso'),
 (False,True,False):('ignorar','desbloqueio','ignorar','ignorar','excesso'),
 (False,False,True):('ignorar','ignorar','transferencia','transferencia','excesso'),
 (True,True,False):('negativo','desbloqueio','resultado','resultado','excesso'),
 (True,False,True):('negativo','resultado','transferencia','transferencia','excesso'),
 (False,True,True):('ignorar','desbloqueio','transferencia','transferencia','excesso'),
 (True,True,True):('negativo','desbloqueio','transferencia','transferencia','excesso'),
}
CATEGORIAS=[('NEGATIVO','0.00','1000.00'),('IRRISÓRIO','1.30','1000.00'),('PARCIAL','300.00','1000.00'),('INTEGRAL','1000.00','1000.00'),('INTEGRAL','1000.01','1000.00')]

class MatrizDecisoes(unittest.TestCase):
 def test_nenhuma_caixa_nao_inicia_consulta(self):
  with self.assertRaisesRegex(ValueError,'pelo menos uma função'):d.executar_com_pagina(None,[],'.',desbloquear=False,transferir=False,exportar_resultado=False)
 def test_oito_combinacoes_cinco_classificacoes(self):
  for flags,esperados in MATRIZ.items():
   for valores,esperado in zip(CATEGORIAS,esperados):
    with self.subTest(flags=flags,valores=valores):self.assertEqual(decidir(dict(zip(('classificacao','bloqueado','divida'),valores)),resultado=flags[0],desbloquear=flags[1],transferir=flags[2]),esperado)
 def test_excesso_prevalece_sobre_texto_e_pdf_antigos(self):
  self.assertEqual(texto_ordem(dict(classificacao='INTEGRAL',bloqueado='1000.01',divida='1000',pdf='antigo.pdf',estado='CONCLUIDO',texto_resultado='texto antigo')),'Valor excedente | Pendente de desbloqueio')

class Cenario(unittest.TestCase):
 setUpClass=n.NaoRespostas.__dict__['setUpClass'];tearDownClass=n.NaoRespostas.__dict__['tearDownClass']
 setUp=n.NaoRespostas.setUp;tearDown=n.NaoRespostas.tearDown;site=n.NaoRespostas.site;contador=n.NaoRespostas.contador
 def executar(self,flags,periodo=base.PERIODO):
  eventos=[]
  with patch('desdobrar_ordens.ocr_windows.ler_arvore_com_ocr_windows',return_value=[dict(text='Juiz Solicitante: '+NOMES_TESTE[0])]):
   ret=d.executar_com_pagina(self.page,[base.registro(base.P1)],self.base/'saidas',periodo=periodo,estado_base=self.base/'diario',encaminhar_aprovacao=True,evento=lambda k,v:eventos.append((k,copy.deepcopy(v))),exportar_resultado=flags[0],desbloquear=flags[1],transferir=flags[2],juizes=NOMES_TESTE)
  self.eventos=eventos;self.linha=[v for k,v in eventos if k=='linhas'][-1][0];return ret
 def conferir(self,flags,indice,com_nao=True):
  c,total,divida=CATEGORIAS[indice];operacao=MATRIZ[flags][indice]
  bancos=[] if indice==0 else [dict(nome='VERDE',valor=total.replace('.',','))]
  bancos.append(dict(nome='AMARELO',nao=True,verde=False,fechado=True) if com_nao else dict(nome='CINZA',verde=False))
  self.site(bloqueado=total.replace('.',','),divida=divida.replace('.',','),transferencia=indice in (2,3),apenas_cancelar=indice==0,bancos=bancos)
  ret=self.executar(flags);eventos=str(self.eventos)[-1800:]
  financeiro=operacao in ('desbloqueio','transferencia');neg=operacao=='negativo' and com_nao
  self.assertEqual(self.contador('cancelar_nao'),int((financeiro or neg) and com_nao),eventos)
  self.assertEqual(self.contador('confirmar'),int(financeiro or neg),eventos)
  self.assertEqual(self.contador('desbloquear'),int(operacao=='desbloqueio'),eventos)
  self.assertEqual(self.contador('transferir'),int(operacao=='transferencia'),eventos)
  self.assertEqual(self.contador('exportar'),int(operacao=='resultado' or operacao=='negativo' and not com_nao),eventos)
  self.assertEqual(self.contador('aprovar_final'),0)
  pdfs=list(ret['pasta'].rglob('*.pdf'));salvo=financeiro or operacao=='resultado' or operacao=='negativo'
  self.assertEqual(len(pdfs),int(salvo),(pdfs,eventos));self.assertNotEqual(self.linha['estado'],'ERRO',eventos)
  if operacao=='excesso':self.assertEqual(self.linha['resultado'],'Valor excedente | Pendente de desbloqueio')
  if operacao=='negativo':self.assertEqual(self.linha['resultado'],'Resultado Salvo')
  if financeiro:self.assertEqual(self.linha['resultado'],'Valor '+('desbloqueado' if operacao=='desbloqueio' else 'transferido')+' | Recibo Salvo | Pendente de conferência')

class Negativos(Cenario):pass
class Irrisorios(Cenario):pass
class Transferencias(Cenario):pass
class Excessos(Cenario):pass
for flags in MATRIZ:
 if not any(flags):continue
 sufixo='R%d_D%d_T%d'%flags
 for classe,indices in [(Negativos,[0]),(Irrisorios,[1]),(Transferencias,[2,3]),(Excessos,[4])]:
  for indice in indices:
   def teste(self,flags=flags,indice=indice):self.conferir(flags,indice)
   setattr(classe,'test_'+sufixo+'_categoria'+str(indice),teste)
 def teste(self,flags=flags):self.conferir(flags,0,False)
 setattr(Negativos,'test_'+sufixo+'_negativo_sem_nao_resposta',teste)

class RetomadaEscopo(Cenario):
 def test_transferencia_anterior_nao_recupera_pdf_com_somente_desbloqueio(self):
  self.site(transferencia=True,bloqueado='300,00',divida='1.000,00',bancos=[dict(nome='VERDE',valor='300,00')]);self.executar((False,False,True));self.assertEqual(self.contador('confirmar'),1,str(self.eventos))
  self.page.goto(n.URL_ORDENS);ret=self.executar((False,True,False));self.assertFalse(list(ret['pasta'].rglob('*.pdf')));self.assertEqual(self.contador('confirmar'),1);self.assertNotIn('Salvo',self.linha['resultado'])
 def test_negativo_anterior_nao_recupera_pdf_sem_resultado(self):
  self.site(bloqueado='0,00',apenas_cancelar=True,bancos=[dict(nome='AMARELO',nao=True,verde=False)]);self.executar((True,False,False));self.assertEqual(self.contador('confirmar'),1,str(self.eventos))
  self.page.goto(n.URL_ORDENS);ret=self.executar((False,True,True));self.assertFalse(list(ret['pasta'].rglob('*.pdf')));self.assertEqual(self.contador('confirmar'),1)

if __name__=='__main__':unittest.main(verbosity=2)
