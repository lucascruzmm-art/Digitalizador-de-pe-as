"""Diálogos, falhas e prazos simulados; não acessa SAJ/Sisbajud real."""
import importlib.machinery
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import threading
from types import SimpleNamespace as NS
import unittest
from unittest.mock import Mock, patch

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))
loader = importlib.machinery.SourceFileLoader('integrado_continuidade_teste', str(BASE / 'robosisbajud_integrado_5func_v1.PY'))
spec = importlib.util.spec_from_loader(loader.name, loader)
m = importlib.util.module_from_spec(spec)
loader.exec_module(m)
c = m.continuidade

class Relogio:
    def __init__(self): self.t = 0.
    def __call__(self): return self.t
    def avancar(self, t=1): self.t += t

class Base(unittest.TestCase):
    def setUp(self):
        self.pasta = tempfile.TemporaryDirectory()
        self.addCleanup(self.pasta.cleanup)
        self.clock = Relogio()
        self.eventos = []
        self.motor = object.__new__(m.MotorIntegrado)
        x = self.motor
        x.parar = threading.Event()
        x.evento = lambda t,d: self.eventos.append((t,d))
        x.pg = NS(failSafeCheck=Mock(), FailSafeException=type('MouseStop', (Exception,), {}))
        x.fase = 'conferir documento'
        x.registro_corrente = {'processo':'1500001-00.2026.8.26.0090'}
        self.leitor = NS(ler=Mock(return_value=None), dispensar=Mock(return_value=True),
                         capturar=Mock(), autos_valido=Mock(return_value=True))
        x.supervisor = c.Supervisor(x, self.pasta.name, self.leitor, self.clock)
        x.conferir_pendencia = Mock()
        x.fechar_dialogo_pendencias_sem_encerrar = Mock()
        x.aguardar = lambda t: (self.clock.avancar(t), x.verificar())

    def janela(self, texto='Erro ao carregar o documento', botoes=None, **kw):
        return c.Janela(20,42,'SAJ', texto, botoes or [c.Botao(21,'OK')], **kw)

class Dialogos(Base):
    def test_erro_tecnico_fecha_botao_unico_e_sai_da_espera(self):
        self.leitor.ler.return_value = self.janela()
        with self.assertRaises(c.FalhaEtapa): self.motor.verificar()
        self.leitor.dispensar.assert_called_once()
        dado = json.loads(next(Path(self.pasta.name).glob('*.json')).read_text())
        self.assertEqual(dado['processo'], self.motor.registro_corrente['processo'])
        self.assertIn('Erro ao carregar', dado['janela']['texto'])

    def test_janela_outro_programa_nao_recebe_clique(self):
        self.leitor.ler.return_value = self.janela(pertence_saj=False)
        self.motor.verificar()
        self.leitor.dispensar.assert_not_called()

    def test_janela_nao_modal_nao_recebe_clique(self):
        self.leitor.ler.return_value = self.janela(modal=False)
        self.motor.verificar()
        self.leitor.dispensar.assert_not_called()

    def test_mensagem_nova_apenas_ok_pode_ser_dispensada(self):
        j=self.janela('Operação temporariamente indisponível')
        self.assertEqual(c.botao_dispensa(j,'desconhecida').texto,'OK')

    def test_pergunta_nao_confirma_sim_salvar_excluir(self):
        for texto in ('Deseja salvar as alterações?', 'Tem certeza que deseja excluir?'):
            j=self.janela(texto,[c.Botao(21,'Sim'),c.Botao(22,'Não')])
            self.assertEqual(c.classificar(j),'confirmacao')
            self.assertIsNone(c.botao_dispensa(j,c.classificar(j)))

    def test_desconhecida_prefere_cancelar(self):
        j=self.janela('Nova mensagem',[c.Botao(21,'Confirmar'),c.Botao(22,'Cancelar')])
        self.assertEqual(c.botao_dispensa(j,'desconhecida').texto,'Cancelar')

    def test_botoes_ambiguos_ou_desabilitados_nao_sao_clicados(self):
        for botoes in ([c.Botao(21,'OK'),c.Botao(22,'OK')],[c.Botao(21,'OK',False)]):
            self.assertIsNone(c.botao_dispensa(self.janela(botoes=botoes),'tecnica'))

    def test_catalogo_nao_repete_captura_da_mesma_ocorrencia(self):
        j=self.janela(retangulo=(1,1,100,100))
        for _ in range(3):
            self.motor.supervisor.registrar(j,'tecnica','repetida');self.clock.avancar()
        self.assertEqual(len(list(Path(self.pasta.name).glob('*.json'))),1)
        self.leitor.capturar.assert_called_once()

    def test_diagnostico_auxiliar_falha_mantem_log(self):
        x=self.motor
        x.supervisor.pasta=Path(self.pasta.name)/'arquivo'
        x.supervisor.pasta.write_text('ocupado')
        x.supervisor.registrar(self.janela(),'tecnica')
        self.assertTrue(any('Diagnóstico auxiliar' in str(d) for t,d in self.eventos))

    def test_importador_depende_da_etapa(self):
        j=c.Janela(20,42,'Importar arquivo')
        self.assertTrue(c.esperada(j,'importar o PDF correspondente'))
        self.assertFalse(c.esperada(j,'preencher número do processo'))
        self.assertFalse(c.esperada(j,'importar o PDF correspondente',recuperando=True))
        self.assertFalse(c.esperada(c.Janela(20,42,'Abrir'),'preencher código 938'))

    def test_confirmacao_prevista_observacao_preservada(self):
        j=c.Janela(20,42,'Confirmação','Confirma a limpeza da observação?')
        self.assertTrue(c.esperada(j,'limpar observação anterior'))
        self.assertTrue(c.esperada(j,'confirmar limpeza'))
        self.assertFalse(c.esperada(j,'preencher código'))

    def test_sessao_expirada_pausa_sem_clicar(self):
        self.leitor.ler.return_value=self.janela('Sessão expirada. Efetue login novamente.')
        with self.assertRaises(m.RecuperacaoBloqueada):self.motor.verificar()
        self.assertTrue(any(t=='pausa_saj' for t,d in self.eventos))
        self.leitor.dispensar.assert_not_called()

class Prazos(Base):
    def test_prazo_escapa_loop_antigo_que_engole_exception(self):
        with self.assertRaises(c.FalhaEtapa):
            with self.motor.supervisor.prazo('Limpar',3):
                while True:
                    try:self.clock.avancar();self.motor.verificar()
                    except Exception:pass
        self.assertEqual(self.clock.t,3)
        self.assertFalse(self.motor.supervisor.prazos)

    def test_etapa_normal_tem_limite_sem_avanco(self):
        self.motor.verificar();self.clock.avancar(90)
        with self.assertRaises(c.FalhaEtapa):self.motor.verificar()

    def test_avanco_real_da_etapa_renova_prazo(self):
        self.motor.verificar();self.clock.avancar(89)
        self.motor.fase='documento seguinte';self.motor.verificar()
        self.clock.avancar(89);self.motor.verificar()

    def test_fase_alternada_nao_renova_limpeza(self):
        with self.assertRaises(c.FalhaEtapa):
            with self.motor.supervisor.prazo('Limpar',3):
                for n in range(5):
                    self.motor.fase=str(n);self.clock.avancar();self.motor.verificar()

    def test_conexao_persistente_pausa_em_180s(self):
        self.leitor.ler.return_value=self.janela('Reconectando ao servidor')
        with self.assertRaises(c.FalhaEtapa):self.motor.verificar()
        self.clock.avancar(180)
        with self.assertRaises(m.RecuperacaoBloqueada):self.motor.verificar()
        self.assertTrue(any(t=='pausa_saj' and '3 minutos' in d for t,d in self.eventos))

    def test_conexao_antes_da_primeira_linha_tambem_recupera(self):
        x=self.motor;x.registro_corrente=None;x.acoes_integradas=('sigilo',)
        x.recuperar_apos_erro=Mock()
        self.leitor.ler.return_value=self.janela('Reconectando ao servidor')
        x.conferir_continuidade()
        x.recuperar_apos_erro.assert_called_once()

    def test_reconstrucao_unica_por_chamada_sem_limite_antigo_10s(self):
        def recuperar():self.clock.avancar(12)
        self.motor.reconstruir_navegacao=Mock(side_effect=recuperar)
        self.motor.recuperar_apos_erro()
        self.motor.reconstruir_navegacao.assert_called_once()
        self.assertEqual(self.clock.t,12)
        self.assertFalse(self.motor.supervisor.recuperando)

    def test_falha_reconstrucao_volta_ao_orcamento_do_processo(self):
        self.motor.reconstruir_navegacao=Mock(side_effect=RuntimeError('transitório'))
        with self.assertRaisesRegex(RuntimeError,'transitório'):self.motor.recuperar_apos_erro()
        self.motor.reconstruir_navegacao.assert_called_once()
        self.assertFalse(self.motor.supervisor.recuperando)

    def test_conexao_retorna_e_sai_do_modo_aguardando(self):
        self.motor.supervisor.conexao_desde=0
        self.motor.reconstruir_navegacao=Mock()
        self.motor.recuperar_apos_erro()
        self.assertIsNone(self.motor.supervisor.conexao_desde)

    def test_conexao_durante_recuperacao_respeita_180s(self):
        self.leitor.ler.return_value=self.janela('Reconectando ao servidor')
        self.motor.reconstruir_navegacao=Mock(side_effect=RuntimeError('sem tela'))
        with self.assertRaises(m.RecuperacaoBloqueada):self.motor.recuperar_apos_erro()
        self.assertLessEqual(self.clock.t,181)
        self.assertGreaterEqual(self.clock.t,180)

    def test_parada_manual_e_mouse_prevalecem_sobre_recuperacao(self):
        self.motor.parar.set()
        self.motor.reconstruir_navegacao=Mock()
        with self.assertRaises(m.principal.ParadaSolicitada):self.motor.recuperar_apos_erro()
        self.motor.reconstruir_navegacao.assert_not_called()
        self.motor.parar.clear()
        self.motor.pg.failSafeCheck.side_effect=self.motor.pg.FailSafeException('canto')
        with self.assertRaises(m.principal.ParadaSolicitada):self.motor.recuperar_apos_erro()

class Acoes(Base):
    def preparar_pipeline(self):
        x=self.motor
        for nome in ('preparar_tela','preparar_autos_do_processo','carregar_processo',
                     'limpar_para_proximo','fechar_digitalizacao','conferir_processo_recuperado','preparar_documentos_na_digitalizacao'):
            setattr(x,nome,Mock())
        x.ha_pecas_sigilosas=Mock(side_effect=lambda:getattr(x,'acao_atual','')!='liberacao')
        x.retirar_sigilo_peticoes=Mock(return_value='Petição salva')
        x.tratar_sigilo=Mock(return_value=True)
        x.liberar_pecas=Mock(return_value='Peças liberadas')
        x.juntar_pdf=Mock(return_value='PDF salvo')
        x.mudar_observacao=Mock(return_value='Observação salva')
        x.reconstruir_navegacao=Mock()
        return x

    def test_falha_em_peticao_preserva_decisao_liberacao_e_proximo_processo(self):
        x=self.preparar_pipeline()
        x.retirar_sigilo_peticoes.side_effect=[RuntimeError('janela de erro'), 'Petição salva','Petição salva']
        tarefas=[('1',{'processo':'1','erro':''}),('2',{'processo':'2','erro':''})]
        x.aguardar=lambda t:None
        with patch.object(m.principal,'gravar_historico') as hist,patch.object(m,'validar_calibracao_peticoes'):
            x.executar(tarefas,('peticoes','sigilo','liberacao'),False)
        self.assertEqual(x.tratar_sigilo.call_count,2)
        self.assertEqual(x.liberar_pecas.call_count,2)
        self.assertEqual(x.retirar_sigilo_peticoes.call_count,3)
        x.conferir_processo_recuperado.assert_called()
        self.assertTrue(any(t=='linha' and d[0]=='1' and d[1].startswith('Concluído') for t,d in self.eventos))
        self.assertTrue(any(t=='linha' and d[0]=='2' and d[1].startswith('Concluído') for t,d in self.eventos))
        self.assertTrue(any(t=='log' and 'janela de erro' in str(d) for t,d in self.eventos))

    def test_juntada_incerta_nao_repete_mas_observacao_independente_continua(self):
        x=self.preparar_pipeline()
        def incerto(reg):x._acao_gravacao_incerta='juntada';raise RuntimeError('salvamento sem confirmação')
        x.juntar_pdf.side_effect=incerto
        registro={'processo':'1','_iid_lote':'1'}
        with patch.object(m.principal,'gravar_historico'):
            with self.assertRaisesRegex(RuntimeError,'Processo pendente'):
                x.processo(registro,('juntada','observacao'))
        x.juntar_pdf.assert_called_once()
        x.mudar_observacao.assert_called_once()
        self.assertNotIn('juntada',x.concluidas)
        self.assertIn('observacao',x.concluidas)
        self.assertNotIn(('checkpoint_acao',('1','juntada',True)),self.eventos)

    def test_falha_contexto_nao_executa_acao_sem_processo_confirmado(self):
        x=self.preparar_pipeline()
        x._exigir_reconferencia=True
        x.conferir_processo_recuperado.side_effect=RuntimeError('processo não confirmado')
        with patch.object(m.principal,'gravar_historico'):
            with self.assertRaises(RuntimeError):x.processo({'processo':'1'},('sigilo',))
        x.tratar_sigilo.assert_not_called()

    def test_autos_fechados_descarta_handle_e_retorna_fluxo(self):
        x=self.motor;x.autos_hwnd=42;x.autos_iniciados=True;x.autos_rotulo_relativo=(1,2,3,4)
        x.supervisor.leitor.autos_valido.return_value=False
        x.descartar_autos_fechados()
        self.assertIsNone(x.autos_hwnd);self.assertFalse(x.autos_iniciados)
        self.assertEqual(x.tela_atual,'fluxo')

    def test_linha_invalida_na_retomada_nao_bloqueia_linha_valida(self):
        a=object.__new__(m.AplicativoVersao11)
        a.conferencia=('sessao',);a.assinatura_conferencia=Mock(return_value=('sessao',))
        a.lote_retomavel=NS(assinatura=('sessao',),acoes=('observacao',),
                           pendentes=Mock(return_value=['1','2']),concluidas={},tentadas={},resumos={})
        a.registros={'1':{'processo':'invalido','erro':'Processo incompleto'},
                     '2':{'processo':'1500001-00.2026.8.26.0090','erro':'','codigo':''}}
        a.tabela=Mock();a.evento=Mock()
        tarefas,_=a.preparar_tarefas_interface(True,True,('observacao',))
        self.assertEqual([iid for iid,r in tarefas],['2'])
        a.tabela.set.assert_called_once_with('1','resultado','Erro de entrada | Processo pendente')

    def test_checkpoint_concluido_nao_repete_juntada(self):
        x=self.preparar_pipeline()
        reg={'processo':'1','_retomada_concluidas':('juntada',)}
        with patch.object(m.principal,'gravar_historico'):
            x.processo(reg,('juntada',))
        x.juntar_pdf.assert_not_called()
        x.carregar_processo.assert_not_called()

    def test_historico_essencial_indisponivel_avisa_e_nao_vai_proxima_linha(self):
        x=self.preparar_pipeline();x.aguardar=lambda t:None
        with patch.object(m.principal,'gravar_historico',side_effect=OSError('sem espaço')):
            with self.assertRaises(m.RecuperacaoBloqueada):
                x.executar([('1',{'processo':'1','erro':''}),('2',{'processo':'2','erro':''})],('juntada',),False)
        x.juntar_pdf.assert_not_called() # a gravação de início falhou antes da alteração.
        self.assertTrue(any(t=='pausa_saj' and 'histórico' in d for t,d in self.eventos))

if __name__=='__main__':unittest.main(verbosity=2)
