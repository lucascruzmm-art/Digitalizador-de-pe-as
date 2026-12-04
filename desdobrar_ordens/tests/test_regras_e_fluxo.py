import sys
import tempfile
import unittest
from decimal import Decimal as D
from pathlib import Path
from unittest.mock import Mock, patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from regras import classificar,dinheiro,numero_processo,processos_no_texto,carregar_excel,exportar_excel
from motor import Motor
from openpyxl import Workbook,load_workbook
P='1506296-66.2022.8.26.0090'

class Regras(unittest.TestCase):
    def test_limites(self):
        for b,d,s in [('0','500','IRRISÓRIO'),('149.99','500','IRRISÓRIO'),('150','500','PARCIAL'),('499.99','500','PARCIAL'),('500','500','INTEGRAL'),('500.01','500','INTEGRAL COM EXCESSO'),('152841.33','48012.56','INTEGRAL COM EXCESSO'),('150','150','INTEGRAL')]:
            with self.subTest(b=b,d=d): self.assertEqual(classificar(D(b),D(d)),s)
        with self.assertRaises(ValueError): classificar(D('30'),D('100'))
    def test_moeda(self):
        self.assertEqual(dinheiro('Valor bloqueado: R$ 152.841,33'),D('152841.33'))
        for texto in ('152.84133','R$ 20,00 e R$ 30,00','carregando...'):
            with self.assertRaises(ValueError): dinheiro(texto)
    def test_cnj(self):
        self.assertEqual(numero_processo('15062966620228260090'),P)
        self.assertEqual(processos_no_texto('1506296-\n66.2022.8.26.0090'),[P])
        with self.assertRaises(ValueError): numero_processo('123')
    def test_excel_e_exportacao(self):
        with tempfile.TemporaryDirectory() as tmp:
            f=Path(tmp)/'entrada.xlsx'; wb=Workbook(); ws=wb.active; ws.append(['Processo']); ws.append([P]); wb.save(f)
            self.assertEqual(carregar_excel(f),[P])
            r=Path(tmp)/'resultado.xlsx'; exportar_excel(r,[dict(processo=P,status='INTEGRAL COM EXCESSO',codigo='',resultado='Concluído: classificação e PDF salvo')])
            out=load_workbook(r); self.assertEqual(out.active['B2'].value,'INTEGRAL COM EXCESSO'); self.assertIsNone(out.active['C2'].value); out.close()
            ws.append([P]); wb.save(f)
            with self.assertRaisesRegex(ValueError,'repetido'): carregar_excel(f)
    def test_excel_numero_nao_texto(self):
        with tempfile.TemporaryDirectory() as tmp:
            f=Path(tmp)/'entrada.xlsx'; wb=Workbook(); wb.active.append([15062966620228260090]); wb.save(f)
            with self.assertRaisesRegex(ValueError,'TEXTO'): carregar_excel(f)
    def motor(self,cor='vermelha'):
        m=Motor.__new__(Motor); m.consultar=Mock(return_value=cor)
        m.detalhar=Mock(return_value=(D('152841.33'),D('48012.56')))
        m.salvar_pdf=Mock(return_value='C:/pasta/'+P+'.pdf'); m.evento=Mock(); m.log=Mock()
        return m
    def test_fluxo_vermelho(self):
        m=self.motor(); r=m.executar_processo(P)
        self.assertEqual(r['status'],'INTEGRAL COM EXCESSO'); self.assertEqual(r['codigo'],'')
        m.detalhar.assert_called_once_with(P); m.salvar_pdf.assert_called_once_with(P)
        self.assertTrue(r['resultado'].startswith('Concluído:'))
    def test_fluxo_cinza_nao_exporta(self):
        m=self.motor('cinza'); r=m.executar_processo(P)
        self.assertEqual(r['status'],'BLOQUEIO NEGATIVO'); m.salvar_pdf.assert_not_called(); m.detalhar.assert_not_called()
    def test_pdf_falhou_nao_conclui(self):
        m=self.motor(); m.salvar_pdf.side_effect=RuntimeError('Salvar indisponível')
        with self.assertRaisesRegex(RuntimeError,'Salvar indisponível'): m.executar_processo(P)
        evento,parcial=m.evento.call_args.args; self.assertEqual(evento,'classificado'); self.assertEqual(parcial['resultado'],'')
    def consultar_fake(self,texto,vermelha,cinza):
        m=Motor.__new__(Motor); m.validar_site=Mock(); m.clicar=Mock(); m.pg=Mock(); m.config={}; m.colar=Mock(); m.regiao=Mock(return_value=(0,0,100,100))
        m.texto_estavel=lambda nome,validar:validar(texto)
        m.alvos=lambda nome,regiao:vermelha if nome=='vermelha' else cinza
        return m
    def test_cor_desconhecida_nao_negativo(self):
        m=self.consultar_fake(P+' Respondida',[],[])
        with self.assertRaisesRegex(RuntimeError,'Cor da folhinha'):m.consultar(P)
    def test_multiplas_ordens_nao_escolhe(self):
        m=self.consultar_fake(P+' Respondida '+P+' Respondida',[(1,1)],[])
        with self.assertRaisesRegex(RuntimeError,'Várias ordens'):m.consultar(P)
    def test_outro_processo_nao_avanca(self):
        m=self.consultar_fake('1506296-67.2022.8.26.0090 Respondida',[(1,1)],[])
        with self.assertRaises(ValueError):m.consultar(P)
    def test_nao_respondida_nao_avanca(self):
        m=self.consultar_fake(P+' Protocolada',[(1,1)],[])
        with self.assertRaises(ValueError):m.consultar(P)

    def salvar_fake(self,pasta,conteudo=b'%PDF-1.7\nconteudo'):
        import types
        m=Motor.__new__(Motor); m.pg=Mock(); m.verificar=Mock(); m.navegador_ativo=Mock(); m.esperar=Mock(); m.clicar=Mock()
        original='https://sisbajud.cnj.jus.br/ordem-judicial/123/desdobrar'; nova='blob:https://sisbajud.cnj.jus.br/pdf123'
        m.validar_site=Mock(return_value=original)
        m.copiar_endereco=Mock(side_effect=[nova,str(pasta),nova])
        campo=Mock(); salvar=Mock()
        salvar.invoke.side_effect=lambda:(pasta/(P+'.pdf')).write_bytes(conteudo)
        dlg=Mock(); dlg.element_info.class_name='#32770'
        dlg.descendants.side_effect=lambda **kw:[campo] if kw['auto_id']=='1001' else [salvar]
        desktop=Mock(); desktop.window.return_value=dlg
        modulo=types.SimpleNamespace(Desktop=Mock(return_value=desktop))
        return m,modulo,campo,salvar
    def test_pdf_salvo_mesma_pasta(self):
        with tempfile.TemporaryDirectory() as tmp:
            m,modulo,campo,salvar=self.salvar_fake(Path(tmp))
            with patch.dict(sys.modules,{'pywinauto':modulo}): destino=m.salvar_pdf(P)
            self.assertEqual(destino,str(Path(tmp)/(P+'.pdf')))
            campo.set_edit_text.assert_called_once_with(P+'.pdf'); salvar.invoke.assert_called_once()
            m.pg.hotkey.assert_any_call('ctrl','w')
    def test_pdf_existente_nao_sobrescreve(self):
        with tempfile.TemporaryDirectory() as tmp:
            destino=Path(tmp)/(P+'.pdf'); destino.write_bytes(b'%PDF-original')
            m,modulo,campo,salvar=self.salvar_fake(Path(tmp))
            with patch.dict(sys.modules,{'pywinauto':modulo}):
                with self.assertRaisesRegex(RuntimeError,'Já existe'):m.salvar_pdf(P)
            salvar.invoke.assert_not_called(); self.assertEqual(destino.read_bytes(),b'%PDF-original')
    def test_arquivo_nao_pdf_nao_fecha_aba(self):
        with tempfile.TemporaryDirectory() as tmp:
            m,modulo,campo,salvar=self.salvar_fake(Path(tmp),b'<html>erro</html>')
            with patch.dict(sys.modules,{'pywinauto':modulo}):
                with self.assertRaisesRegex(RuntimeError,'não é um PDF'):m.salvar_pdf(P)
            self.assertNotIn(('ctrl','w'),[c.args for c in m.pg.hotkey.call_args_list])

if __name__=='__main__': unittest.main(verbosity=2)
