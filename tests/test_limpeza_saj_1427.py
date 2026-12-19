"""Contrato de limpeza e integração; nenhum SAJ real acessado."""
import sys, unittest
from pathlib import Path
from types import SimpleNamespace as NS
from contextlib import nullcontext
from unittest.mock import Mock, patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import limpeza_saj as l
import test_proximo_autos_1422 as anterior
m=anterior.m

class Ciclo(unittest.TestCase):
    def setUp(self):
        self.tempo=0.;self.motor=NS(verificar=Mock(),log=Mock(),aguardar=self.esperar)
        self.conf=Mock();self.vazio=Mock(return_value=False)
        self.clique=Mock(return_value='clique');self.alt=Mock()
        self.relogio=patch.object(l.time,'monotonic',side_effect=lambda:self.tempo)
        self.relogio.start();self.addCleanup(self.relogio.stop)
    def esperar(self,t):self.tempo+=t
    def executar(self):
        return l.limpar_processo(self.motor,conferir=self.conf,ler_vazio=self.vazio,clicar=self.clique,atalho=self.alt)
    def test_ja_vazio_nao_aciona(self):
        self.vazio.return_value=True;self.executar();self.clique.assert_not_called();self.alt.assert_not_called();self.assertEqual(self.tempo,0)
    def test_clique_efetivo_segue_sem_pausa_fixa(self):
        self.vazio.side_effect=[False,True];self.executar();self.assertEqual(self.tempo,0);self.alt.assert_not_called()
    def test_clique_sem_efeito_alt_uma_vez(self):
        estado=[False];self.vazio.side_effect=lambda:estado[0];self.alt.side_effect=lambda:estado.__setitem__(0,True)
        self.executar();self.alt.assert_called_once();self.assertAlmostEqual(self.tempo,2)
    def test_botao_ausente_atalho_nao_repetido(self):
        self.clique.return_value='atalho'
        with self.assertRaisesRegex(RuntimeError,'próximo número ainda não preenchido'):self.executar()
        self.alt.assert_not_called();self.assertAlmostEqual(self.tempo,5)
    def test_falha_duas_vias_preserva_pendencia(self):
        with self.assertRaisesRegex(RuntimeError,'próximo número ainda não preenchido'):self.executar()
        self.alt.assert_called_once();self.assertAlmostEqual(self.tempo,7)
    def test_nao_identificado_nao_e_vazio(self):
        self.vazio.return_value=None
        with self.assertRaises(RuntimeError):self.executar()
        self.alt.assert_called_once()
    def test_modal_aberto_apos_clique_bloqueia_atalho(self):
        def conf():
            if self.tempo>=2:raise RuntimeError('modal')
        self.conf.side_effect=conf
        with self.assertRaisesRegex(RuntimeError,'modal'):self.executar()
        self.alt.assert_not_called()
    def test_pausa_na_espera_nao_e_sucesso(self):
        class ParadaSolicitada(Exception):pass
        self.motor.aguardar=Mock(side_effect=ParadaSolicitada)
        with self.assertRaises(ParadaSolicitada):self.executar()
        self.alt.assert_not_called()

class Integracao(anterior.Proximo):
    def motor(self):
        x=super().motor();x.autos_iniciados=True
        self.guard=patch.object(m.navegacao,'conferir_limpeza');self.guard.start();self.addCleanup(self.guard.stop)
        return x
    def test_digitalizacao_usa_mesmo_ciclo_e_alt_l(self):
        x=self.motor();x.tela_atual='digitalizacao';x.aguardar=Mock();x.verificar_campo_limpo_visual=Mock(side_effect=[False,False,True]);x.clicar_quando_disponivel=Mock(return_value='clique')
        with patch.object(m.navegacao,'localizar_pagina',return_value=9),patch.object(l,'TEMPO_CLIQUE',0),patch('atalhos_saj.enviar',return_value='atalho') as alt:
            x.limpar_para_proximo()
        x.clicar_quando_disponivel.assert_called_once_with('limpar',pausa=0);alt.assert_called_once_with(x,'Limpar',9)
    def test_autos_apos_liberacao_vazio_conserva_assinatura(self):
        x=self.motor();x._liberacao_concluida_aguarda_limpeza=True;x.verificar_campo_limpo_visual=Mock(return_value=True)
        with patch.object(m.navegacao,'retornar_autos_apos_liberacao') as voltar,patch.object(m.navegacao,'limpar_autos') as alt:
            x.limpar_para_proximo()
        voltar.assert_called_once_with(x);alt.assert_not_called();x.pg.click.assert_not_called();self.assertFalse(x._liberacao_concluida_aguarda_limpeza)
    def test_falha_preserva_marcador_liberacao(self):
        x=self.motor();x._liberacao_concluida_aguarda_limpeza=True;x.verificar_campo_limpo_visual=Mock(return_value=False);x.aguardar=Mock()
        with patch.object(m.navegacao,'retornar_autos_apos_liberacao'),patch.object(l,'TEMPO_CLIQUE',0),patch.object(l,'TEMPO_ATALHO',0),patch.object(m,'comando_rodape_nativo',return_value=None),patch.object(m.navegacao,'limpar_autos'):
            with self.assertRaises(RuntimeError):x.limpar_para_proximo()
        self.assertTrue(x._liberacao_concluida_aguarda_limpeza)
    def test_tela_liberacao_nao_limpa(self):
        x=self.motor();x.tela_atual='liberacao'
        with self.assertRaisesRegex(RuntimeError,'Tela de limpeza não reconhecida'):x.limpar_para_proximo()
        x.pg.click.assert_not_called()

class Contexto(unittest.TestCase):
    def test_modal_bloqueia_autos_e_digitalizacao(self):
        for tela in ('autos','digitalizacao'):
            with self.subTest(tela=tela):
                x=NS(tela_atual=tela,autos_iniciados=True,autos_hwnd=3,supervisor=NS(leitor=NS(ler=Mock(return_value=NS(titulo='Liberar')))))
                with patch.object(m.navegacao,'conferir_pagina'):
                    with self.assertRaisesRegex(RuntimeError,'diálogo'):m.navegacao.conferir_limpeza(x,3,tela)

if __name__=='__main__':unittest.main()
