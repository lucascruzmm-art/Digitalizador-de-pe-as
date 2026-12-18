"""Falhas intermitentes de colagem, foco, escrita limitada e escopo da recuperação."""
import importlib.util
import sys
import types
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))
import editor_observacao as e
import saj_continuidade as c


class Base:
    def preencher_observacao(self, titulo, texto):
        self.legado(titulo, texto)


class Motor(e.EditorConferido, Base):
    def __init__(self):
        self.campo = e.Campo(20,21,42,'TMEMO')
        self._leitor_editor = Mock()
        self._leitor_editor.campo.return_value = self.campo
        self._leitor_editor.foco.return_value = 21
        self._leitor_editor.exigir.return_value = (100,150)
        self._leitor_editor.ler.return_value = 'Ação\r\nTexto'
        self.pg = Mock(); self.verificar = Mock(); self.etapa = Mock(); self.log = Mock()
        self.selecionar_texto_observacao = Mock(); self.aguardar = Mock(); self.legado = Mock()
        self.reabrir_editor_observacao = Mock(return_value='novo titulo')


class Preenchimento(unittest.TestCase):
    def setUp(self):
        self.x = Motor()
        self.clip = types.SimpleNamespace(paste=Mock(return_value='anterior'),copy=Mock(),PyperclipException=OSError)
        self.ctx = patch.dict(sys.modules, pyperclip=self.clip); self.ctx.start(); self.addCleanup(self.ctx.stop)

    def test_campo_com_foco_nao_exige_clique_nem_pixels_brancos(self):
        self.x.preencher_observacao(None,'Ação\nTexto')
        self.x.pg.click.assert_not_called()
        self.x.pg.hotkey.assert_called_once_with('ctrl','v')
        self.x._leitor_editor.escrever_diretamente.assert_not_called()
        self.clip.copy.assert_any_call('anterior')

    def test_primeira_colagem_falha_e_preenchimento_direto_confere(self):
        self.x._leitor_editor.ler.side_effect = ['', 'Ação\nTexto']
        with patch.object(e.time,'monotonic',side_effect=range(30)):
            self.x.preencher_observacao(None,'Ação\nTexto')
        self.x._leitor_editor.escrever_diretamente.assert_called_once_with(self.x.campo,'Ação\nTexto')
        self.x.reabrir_editor_observacao.assert_called_once()
        self.assertEqual(self.x._titulo_observacao_atual,'novo titulo')

    def test_texto_parcial_nao_e_aceito_como_completo(self):
        self.x._leitor_editor.ler.side_effect = ['Ação', 'Ação', 'Ação\nTexto']
        with patch.object(e.time,'monotonic',side_effect=range(50)):
            self.x.preencher_observacao(None,'Ação\nTexto')
        self.assertEqual(self.x._leitor_editor.escrever_diretamente.call_count,2)

    def test_reabertura_busca_novo_controle_antes_de_escrever(self):
        novo=e.Campo(30,31,42,'TMEMO')
        self.x._leitor_editor.campo.side_effect=[self.x.campo,novo]
        self.x._leitor_editor.foco.side_effect=lambda h:21 if h==20 else 31
        self.x._leitor_editor.ler.side_effect=['','Ação\nTexto']
        with patch.object(e.time,'monotonic',side_effect=range(50)):
            self.x.preencher_observacao(None,'Ação\nTexto')
        self.x._leitor_editor.escrever_diretamente.assert_called_once_with(novo,'Ação\nTexto')

    def test_tres_falhas_tem_limite_e_nao_aciona_salvar(self):
        self.x._leitor_editor.ler.return_value = ''
        with patch.object(e.time,'monotonic',side_effect=range(50)):
            with self.assertRaisesRegex(RuntimeError,'3 tentativas'):
                self.x.preencher_observacao(None,'Ação\nTexto')
        self.assertEqual(self.x._leitor_editor.escrever_diretamente.call_count,2)
        self.assertEqual(self.x.pg.hotkey.call_args_list,[unittest.mock.call('ctrl','v')])

    def test_mudanca_de_janela_impede_qualquer_escrita(self):
        self.x._leitor_editor.exigir.side_effect = RuntimeError('mudou')
        with self.assertRaisesRegex(RuntimeError,'mudou'):
            self.x.preencher_observacao(None,'Ação\nTexto')
        self.x.pg.hotkey.assert_not_called();self.x._leitor_editor.escrever_diretamente.assert_not_called()

    def test_sem_controle_nativo_mantem_metodo_aprovado(self):
        self.x._leitor_editor.campo.return_value = None
        self.x.preencher_observacao('titulo','texto');self.x.legado.assert_called_once_with('titulo','texto')

    def test_sem_controle_nativo_falha_de_conferencia_tambem_reabre(self):
        self.x._leitor_editor.campo.return_value=None
        self.x.legado.side_effect=[RuntimeError('Não foi possível conferir o Texto completo'),None]
        self.x.preencher_observacao('titulo','texto')
        self.x.reabrir_editor_observacao.assert_called_once()
        self.assertEqual(self.x.legado.call_args_list[-1],unittest.mock.call('novo titulo','texto'))

    def test_clipboard_ocupado_usa_escrita_direta(self):
        self.clip.paste.side_effect = OSError('ocupado')
        self.clip.copy.side_effect = OSError('ocupado')
        self.x.preencher_observacao(None,'Ação\nTexto')
        self.x._leitor_editor.escrever_diretamente.assert_called_once()

    def test_erro_ao_restaurar_clipboard_nao_invalida_texto_conferido(self):
        self.clip.copy.side_effect = [None,OSError('ocupado')]
        self.x.preencher_observacao(None,'Ação\nTexto')
        self.x.log.assert_called()


class Recuperacao(unittest.TestCase):
    def test_sem_identificacao_nativa_usa_fechar_visual_e_confere_fechamento(self):
        x=Motor();x.leitor_editor.editor.return_value=None
        caixa=types.SimpleNamespace(left=100,top=100,width=70,height=23)
        x.localizar=Mock(return_value=caixa);x.pg.size.return_value=(1600,1000)
        x.api_consulta=types.SimpleNamespace(janela_saj_no_ponto=Mock(return_value=types.SimpleNamespace(handle=42)),normalizar_regiao=lambda a,t:a)
        x.aguardar_sumir=Mock();x.clicar=Mock()
        self.assertTrue(x.fechar_editor_apos_erro())
        x.clicar.assert_called_once_with('obs_fechar',regiao=unittest.mock.ANY,pausa=0)
        x.aguardar_sumir.assert_called_once_with('obs_titulo',tempo=3)

    def test_editor_esperado_na_recuperacao_so_no_contexto_observacao(self):
        for fase in ('preencher e conferir o campo de observação','fechar observação pendente para continuar o lote'):
            self.assertTrue(c.esperada(c.Janela(20,42,'Observação'),fase,recuperando=True))
        self.assertFalse(c.esperada(c.Janela(20,42,'Observação'),'juntar PDF',recuperando=True))

    def test_nao_ignora_erro_conexao_sessao_nem_confirmacao_de_descarte(self):
        for titulo,texto in [('Observação','Erro no servidor'),('Observação','Sessão expirada'),('Observação','Conexão perdida'),('Confirmação','Deseja descartar alterações?')]:
            self.assertFalse(c.esperada(c.Janela(20,42,titulo,texto),'preencher observação',recuperando=True))


class IdentidadeWindows(unittest.TestCase):
    def setUp(self):
        self.ativo = 20; self.pid = 42; self.dono = 10
        self.nomes = {10:'Sistema de Automação da Justiça - Primeiro Grau',20:'Observação',21:'',22:''}
        self.classes = {21:'TMemo',22:'EDIT'};self.estilos = {21:4,22:4}
        self.filhos = [21]
        self.w = types.SimpleNamespace(GetForegroundWindow=lambda:self.ativo,
            IsWindow=lambda h:True,IsWindowVisible=lambda h:True,IsWindowEnabled=lambda h:True,
            GetWindowText=lambda h:self.nomes[h],GetAncestor=lambda h,n:10,
            GetWindow=lambda h,n:self.dono if h==20 else 0,GetParent=lambda h:0,
            GetClassName=lambda h:self.classes[h],GetWindowLong=lambda h,n:self.estilos[h],
            GetWindowRect=lambda h:(50,100,350,250),WindowFromPoint=lambda pt:21,
            IsChild=lambda h,c:False,EnumChildWindows=lambda h,fn,e:[fn(x,e) for x in self.filhos])
        self.p = types.SimpleNamespace(GetWindowThreadProcessId=lambda h:(1,self.pid))
        self.ctx = patch.dict(sys.modules,win32gui=self.w,win32process=self.p)
        self.ctx.start();self.addCleanup(self.ctx.stop)
        self.osctx=patch.object(e.os,'name','nt');self.osctx.start();self.addCleanup(self.osctx.stop)
        self.leitor=e.LeitorEditorWindows(types.SimpleNamespace(pid_saj=42,janela_consulta=types.SimpleNamespace(handle=10)))
    def test_editor_pertence_ao_mesmo_saj(self):
        self.assertEqual(self.leitor.campo(),e.Campo(20,21,42,'TMEMO'))
    def test_janela_de_outro_programa_com_mesmo_titulo_e_recusada(self):
        self.pid=99;self.assertIsNone(self.leitor.editor())
    def test_mesmo_pid_mas_sem_vinculo_com_saj_e_recusado(self):
        self.dono=0;self.assertIsNone(self.leitor.editor())
    def test_form_delphi_com_dono_oculto_compartilhado(self):
        self.w.GetWindow=lambda h,n:30 if h in (10,20) else 0
        self.assertEqual(self.leitor.editor(),20)
    def test_titulo_diferente_e_recusado(self):
        self.nomes[20]='Confirmação';self.assertIsNone(self.leitor.editor())
    def test_sem_pid_conhecido_nao_escreve(self):
        self.leitor.motor.pid_saj=None;self.assertIsNone(self.leitor.editor())
    def test_ambiguidade_entre_campos_nao_escolhe_um(self):
        self.filhos=[21,22]
        with self.assertRaisesRegex(RuntimeError,'Mais de um'):self.leitor.campo()
    def test_campo_senha_e_somente_leitura_nao_sao_alvos(self):
        for estilo in (4|0x20,4|0x800):
            self.estilos[21]=estilo;self.assertIsNone(self.leitor.campo())
    def test_edit_de_uma_linha_nao_e_alvo(self):
        self.classes[21]='EDIT';self.estilos[21]=0;self.assertIsNone(self.leitor.campo())
    def test_campo_encoberto_impede_escrita(self):
        campo=self.leitor.campo();self.w.WindowFromPoint=lambda pt:99
        with self.assertRaisesRegex(RuntimeError,'encoberto'):self.leitor.exigir(campo)
    def test_foco_fora_do_campo_impede_escrita(self):
        campo=self.leitor.campo();self.leitor.foco=lambda h:20
        with self.assertRaisesRegex(RuntimeError,'foco'):self.leitor.exigir(campo,foco=True)
    def test_troca_de_controle_durante_a_escrita_e_detectada(self):
        campo=self.leitor.campo();self.filhos=[22]
        with self.assertRaisesRegex(RuntimeError,'mudou'):self.leitor.exigir(campo)


if __name__ == '__main__':
    unittest.main(verbosity=2)
