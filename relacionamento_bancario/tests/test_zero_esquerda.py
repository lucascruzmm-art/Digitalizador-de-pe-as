"""Documentos fictícios; preservação do Excel e consulta interceptada localmente."""
import copy
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from openpyxl import Workbook, load_workbook
import planilhas as p
import servico
import test_fluxo_playwright as f

CPF = '01234567890'
CNPJ = '01234567000195'


class ZeroEsquerda(unittest.TestCase):
    def test_cpf_texto_numero_float_e_formatado(self):
        for valor in [CPF[1:], int(CPF), float(int(CPF)), '12.345.678-90']:
            with self.subTest(valor=valor):
                r = p.preparar_registro(f.P1, valor, 2)
                self.assertTrue(r['apto_consulta'])
                self.assertEqual(r['documento'], CPF)
                self.assertEqual(r['documento_original'], CPF)
                self.assertTrue(r['documento_corrigido_automaticamente'])
                self.assertEqual(r['resultado'], 'PENDENTE')

    def test_cnpj_texto_numero_e_formatado(self):
        for valor in [CNPJ[1:], int(CNPJ), '1.234.567/0001-95']:
            with self.subTest(valor=valor):
                r = p.preparar_registro(f.P1, valor, 2)
                self.assertTrue(r['apto_consulta'])
                self.assertEqual(r['documento'], CNPJ)
                self.assertEqual(r['documento_original'], CNPJ)

    def test_restaura_um_zero_em_numero_que_ja_comeca_por_zero(self):
        for curto, completo in [('0123456797', '00123456797'),
                                ('0123456000149', '00123456000149')]:
            self.assertEqual(p.preparar_registro(f.P1, curto, 2)['documento'], completo)

    def test_nao_altera_candidatos_sem_digitos_validos(self):
        for valor in ['1234567891', '1234567000196', '0000000000', '0000000000000']:
            with self.subTest(valor=valor):
                r = p.preparar_registro(f.P1, valor, 2)
                self.assertFalse(r['apto_consulta'])
                self.assertEqual(r['documento_original'], valor)
                self.assertEqual(r['resultado'], 'NÃO APTO')

    def test_nao_adivinha_outros_tamanhos_nem_valores_ambiguos(self):
        for valor in ['123', '123456789', '123456700019', '1E+10',
                      '-1234567890', '+1234567890', '1234567890A', '', None]:
            with self.subTest(valor=valor):
                self.assertFalse(p.preparar_registro(f.P1, valor, 2)['apto_consulta'])

    def test_documentos_completos_mantem_regra_anterior(self):
        # Não acrescenta rejeição matemática aos documentos completos já aceitos.
        for valor in ['012.345.678-90', '01.234.567/0001-89', '12345678901']:
            r = p.preparar_registro(f.P1, valor, 2)
            self.assertTrue(r['apto_consulta'])
            self.assertEqual(r['documento_original'], valor)
            self.assertFalse(r['documento_corrigido_automaticamente'])

    def test_importa_excel_exporta_texto_e_preserva_origem(self):
        with tempfile.TemporaryDirectory() as tmp:
            entrada = Path(tmp)/'entrada.xlsx'
            w = Workbook(); w.active.append(['Processo', 'Documento'])
            w.active.append([f.P1, int(CPF)]); w.active.append([f.P2, int(CNPJ)])
            w.save(entrada); w.close(); antes = entrada.read_bytes()
            registros = p.ler_planilha(entrada)
            self.assertTrue(all(r['apto_consulta'] for r in registros))
            saida = Path(tmp)/'saida.xlsx'; p.exportar_excel(saida, registros)
            w = load_workbook(saida)
            try:
                self.assertEqual(w.active['B2'].value, CPF)
                self.assertEqual(w.active['B3'].value, CNPJ)
                self.assertEqual(w.active['B2'].data_type, 's')
                self.assertEqual(w.active['B2'].number_format, '@')
                self.assertIn(CPF[1:]+' → '+CPF, w['Detalhes']['F2'].value)
            finally:
                w.close()
            self.assertEqual(entrada.read_bytes(), antes)

    def test_csv_restaurado_e_mesmo_numero_no_motor(self):
        with tempfile.TemporaryDirectory() as tmp:
            entrada = Path(tmp)/'entrada.csv'
            entrada.write_text('Processo;Documento\n'+f.P1+';'+CPF[1:]+'\n', encoding='utf-8-sig')
            antes = entrada.read_bytes(); registros = p.ler_planilha(entrada)
            self.assertEqual(registros[0]['documento_original'], CPF)
            saida = Path(tmp)/'motor.csv'; p.escrever_csv_core(saida, registros)
            self.assertIn(CPF, saida.read_text(encoding='utf-8-sig'))
            self.assertEqual(entrada.read_bytes(), antes)

    def test_revalida_nao_apto_antigo_e_preserva_resultado_depois(self):
        r = dict(linha=2, processo=f.P1, documento=CPF[1:], documento_original=CPF[1:],
                 apto_consulta=False, resultado='NÃO APTO', detalhe='formato curto', pdf='antigo.pdf')
        self.assertTrue(p.revalidar(r))
        self.assertEqual(r['resultado'], 'PENDENTE')
        self.assertNotIn('pdf', r)
        r.update(resultado='COM RELACIONAMENTO', quantidade=3, detalhe='Consulta concluída')
        p.revalidar(r); p.revalidar(r)
        self.assertEqual(r['resultado'], 'COM RELACIONAMENTO')
        self.assertEqual(r['documento_recebido'], CPF[1:])
        self.assertEqual(p.detalhe_registro(r).count(CPF[1:]+' → '+CPF), 1)
        self.assertNotIn('restaurado', p.detalhe_registro(r))

    def test_edicao_corrige_documento_e_preserva_rastro_ao_editar_processo(self):
        r = p.preparar_registro(f.P1, '123', 2); dados = [r]
        p.editar_registro(dados, 2, 'documento', CPF[1:])
        self.assertTrue(r['apto_consulta'])
        p.editar_registro(dados, 2, 'processo', f.P2)
        self.assertTrue(r['documento_corrigido_automaticamente'])
        self.assertEqual(r['documento_recebido'], CPF[1:])
        p.editar_registro(dados, 2, 'documento', '1234567891')
        self.assertFalse(r['apto_consulta'])
        self.assertFalse(r['documento_corrigido_automaticamente'])

    def test_documento_corrigido_nao_encobre_processo_invalido(self):
        for processo in ['errado', 15000010020268260090]:
            r = p.preparar_registro(processo, CPF[1:], 2)
            self.assertFalse(r['apto_consulta'])
            self.assertEqual(r['documento'], CPF)
            self.assertIn('processo', r['detalhe'].lower())


class ConsultaLocal(unittest.TestCase):
    setUpClass = f.Fluxo.__dict__['setUpClass']
    tearDownClass = f.Fluxo.__dict__['tearDownClass']
    setUp = f.Fluxo.setUp
    tearDown = f.Fluxo.tearDown
    site = f.Fluxo.site

    def test_corrigidos_consultados_duplicado_nao_vira_multiplos_inapto_pulado(self):
        self.site(qtd=3)
        dados = [p.preparar_registro(f.P1, CPF[1:], 2),
                 p.preparar_registro(f.P1, CPF, 3),
                 p.preparar_registro(f.P2, '1234567891', 4),
                 p.preparar_registro(f.P3, CNPJ[1:], 5)]
        with tempfile.TemporaryDirectory() as tmp:
            eventos = []
            ret = servico.executar_com_pagina(self.pag, dados, tmp,
                evento=lambda k, v: eventos.append((k, copy.deepcopy(v))))
            self.assertEqual(ret['pesquisados'], 2)
            self.assertEqual(ret['nao_aptos'], 1)
            self.assertEqual(self.pag.evaluate('consultas'), [CPF, CNPJ[:8]])
            linhas = [v for k, v in eventos if k == 'linhas'][-1]
            self.assertEqual([r['resultado'] for r in linhas],
                ['COM RELACIONAMENTO', 'COM RELACIONAMENTO', 'NÃO APTO', 'COM RELACIONAMENTO'])
            self.assertEqual(linhas[0]['documento_original'], CPF)
            self.assertEqual(linhas[3]['documento_original'], CNPJ)
            self.assertTrue(linhas[0]['documento_corrigido_automaticamente'])


if __name__ == '__main__':
    unittest.main(verbosity=2)
