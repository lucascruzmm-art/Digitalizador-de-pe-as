"""Preenchimento conferido e recuperação do editor de observação do SAJ."""
from dataclasses import dataclass
import os
import time
import unicodedata


def normalizar(texto):
    return ''.join(c for c in unicodedata.normalize('NFD', str(texto))
                   if unicodedata.category(c) != 'Mn').upper().strip()


def mesmo_texto(a, b):
    return str(a).replace('\r\n', '\n').replace('\r', '\n') == str(b).replace('\r\n', '\n').replace('\r', '\n')


@dataclass(frozen=True)
class Campo:
    janela: int
    hwnd: int
    pid: int
    classe: str


class LeitorEditorWindows:
    def __init__(self, motor):
        self.motor = motor

    def editor(self):
        if os.name != 'nt':
            return None
        import win32gui as w
        import win32process as p
        ativo = w.GetForegroundWindow()
        pid = getattr(self.motor, 'pid_saj', None)
        consulta = getattr(self.motor, 'janela_consulta', None)
        base = int(getattr(consulta, 'handle', 0) or 0)
        if (not pid or not base or not w.IsWindow(base) or not ativo
                or not w.IsWindowVisible(ativo) or not w.IsWindowEnabled(ativo)
                or normalizar(w.GetWindowText(ativo)) != 'OBSERVACAO'
                or p.GetWindowThreadProcessId(ativo)[1] != pid
                or p.GetWindowThreadProcessId(base)[1] != pid):
            return None
        def cadeia(h):
            vistos = set()
            while h and h not in vistos and p.GetWindowThreadProcessId(h)[1] == pid:
                vistos.add(h)
                h = w.GetWindow(h, 4) or w.GetParent(h)
            return vistos
        # Forms Delphi podem compartilhar o dono oculto da aplicação, em vez
        # de terem a janela principal como dono direto.
        contexto = cadeia(w.GetAncestor(base, 2) or base)
        if cadeia(ativo) & contexto:
            return int(ativo)
        return None

    def campos(self, janela):
        import win32gui as w
        import win32process as p
        achados = []
        def filho(h, extra):
            classe = w.GetClassName(h).upper()
            estilo = w.GetWindowLong(h, -16)
            if (w.IsWindowVisible(h) and w.IsWindowEnabled(h)
                    and any(t in classe for t in ('EDIT', 'MEMO', 'RICH'))
                    and ('MEMO' in classe or 'RICH' in classe or estilo & 4)
                    and not estilo & (0x800 | 0x20)  # ES_READONLY / ES_PASSWORD
                    and p.GetWindowThreadProcessId(h)[1] == self.motor.pid_saj):
                e,t,d,b = w.GetWindowRect(h)
                if d-e >= 40 and b-t >= 30:
                    achados.append(Campo(janela, int(h), self.motor.pid_saj, classe))
        w.EnumChildWindows(janela, filho, None)
        return achados

    def campo(self):
        janela = self.editor()
        if not janela:
            return None
        campos = self.campos(janela)
        if len(campos) > 1:
            raise RuntimeError('Mais de um campo de observação editável; nenhum texto foi enviado.')
        return campos[0] if campos else None

    def exigir(self, campo, foco=False):
        import win32gui as w
        if self.editor() != campo.janela or self.campos(campo.janela) != [campo]:
            raise RuntimeError('A janela ou o campo da observação mudou; Salvar não foi acionado.')
        e,t,d,b = w.GetWindowRect(campo.hwnd)
        x,y = (e+d)//2, (t+b)//2
        sobre = w.WindowFromPoint((x,y))
        if sobre != campo.hwnd and not w.IsChild(campo.hwnd, sobre):
            raise RuntimeError('O campo da observação está encoberto; nenhum texto foi enviado.')
        if foco and self.foco(campo.janela) != campo.hwnd:
            raise RuntimeError('O foco não está no campo da observação; nenhuma tecla foi enviada.')
        return x,y

    def foco(self, janela):
        import ctypes
        from ctypes import wintypes as t
        import win32process
        class Info(ctypes.Structure):
            _fields_ = [('cbSize', t.DWORD), ('flags', t.DWORD),
                        ('ativo', t.HWND), ('foco', t.HWND), ('captura', t.HWND),
                        ('menu', t.HWND), ('movendo', t.HWND), ('cursor', t.HWND), ('rc', t.RECT)]
        info = Info(); info.cbSize = ctypes.sizeof(info)
        ler = ctypes.windll.user32.GetGUIThreadInfo
        ler.argtypes = [t.DWORD, ctypes.POINTER(Info)]; ler.restype = t.BOOL
        if not ler(win32process.GetWindowThreadProcessId(janela)[0], ctypes.byref(info)):
            return 0
        return int(info.foco or 0)

    def ler(self, campo):
        from pywinauto import Desktop
        self.exigir(campo)
        try:
            return Desktop(backend='win32').window(handle=campo.hwnd).wrapper_object().window_text()
        except (OSError, RuntimeError):
            return None

    def escrever_diretamente(self, campo, texto):
        # Mensagens Unicode dirigidas ao controle conferido, com prazo de 1 s.
        # Evita depender da disponibilidade momentânea do clipboard.
        import ctypes
        from ctypes import wintypes as t
        self.exigir(campo, foco=True)
        enviar = ctypes.windll.user32.SendMessageTimeoutW
        enviar.argtypes = [t.HWND, t.UINT, t.WPARAM, t.LPARAM, t.UINT, t.UINT,
                           ctypes.POINTER(ctypes.c_size_t)]
        enviar.restype = t.LPARAM
        buffer = ctypes.create_unicode_buffer(texto)
        resultado = ctypes.c_size_t()
        # EM_REPLACESEL também notifica a alteração ao formulário (EN_CHANGE),
        # habilitando Salvar; WM_SETTEXT não garante isso em editores multilinha.
        for mensagem, wp, lp in ((0x00B1, 0, -1), (0x00C2, 1, ctypes.addressof(buffer))):
            self.exigir(campo, foco=True)
            if not enviar(campo.hwnd, mensagem, wp, lp, 2, 1000, ctypes.byref(resultado)):
                raise RuntimeError('O campo da observação não respondeu ao preenchimento em 1 segundo.')


class EditorConferido:
    @property
    def leitor_editor(self):
        if not hasattr(self, '_leitor_editor'):
            self._leitor_editor = LeitorEditorWindows(self)
        return self._leitor_editor

    def focar_campo_observacao(self, campo):
        leitor = self.leitor_editor
        self.verificar()
        ponto = leitor.exigir(campo)
        if leitor.foco(campo.janela) != campo.hwnd:
            self.pg.click(*ponto)
        limite = time.monotonic() + 1.5
        while leitor.foco(campo.janela) != campo.hwnd and time.monotonic() < limite:
            self.aguardar(.1)
            leitor.exigir(campo)
        leitor.exigir(campo, foco=True)

    def preencher_observacao(self, titulo, texto):
        import pyperclip
        leitor = self.leitor_editor
        self._titulo_observacao_atual = titulo
        self.etapa('preencher e conferir o campo de observação')
        anterior = None
        try:
            anterior = pyperclip.paste()
        except (pyperclip.PyperclipException, OSError):
            self.log('Clipboard ocupado; o preenchimento direto permanece disponível.')
        try:
            for tentativa in range(1, 4):
                campo = leitor.campo()  # Nunca reutiliza o handle de um editor fechado.
                if campo is None:
                    try:
                        return super().preencher_observacao(self._titulo_observacao_atual, texto)
                    except RuntimeError as exc:
                        if 'Não foi possível conferir o Texto completo' not in str(exc):
                            raise
                        self.log('Texto não conferido pelo método visual/cópia.')
                else:
                    self.focar_campo_observacao(campo)
                    if tentativa == 1:
                        self.selecionar_texto_observacao()
                        try:
                            pyperclip.copy(texto)
                        except (pyperclip.PyperclipException, OSError):
                            self.log('Colagem indisponível; usar preenchimento direto no campo.')
                            self.verificar(); leitor.escrever_diretamente(campo, texto)
                        else:
                            self.verificar(); leitor.exigir(campo, foco=True)
                            self.pg.hotkey('ctrl', 'v')
                    else:
                        self.log(f'Observação: preenchimento direto no campo, tentativa {tentativa}/3.')
                        self.verificar(); leitor.escrever_diretamente(campo, texto)
                    limite = time.monotonic() + 2
                    while time.monotonic() < limite:
                        self.verificar()
                        lido = leitor.ler(campo)
                        if lido is not None and mesmo_texto(lido, texto):
                            self.log('Texto completo conferido diretamente no campo de observação. Seguir para Salvar.')
                            return
                        self.aguardar(.15)
                if tentativa < 3:
                    self.log('Texto não conferido; fechar e reabrir Editar no mesmo processo antes de tentar novamente.')
                    self._titulo_observacao_atual = self.reabrir_editor_observacao()
            raise RuntimeError('Texto da observação não conferido após 3 tentativas. Salvar não foi acionado.')
        finally:
            if anterior is not None:
                try:
                    pyperclip.copy(anterior)
                except (pyperclip.PyperclipException, OSError):
                    self.log('Não foi possível restaurar o clipboard anterior; confira a área de transferência.')

    def reabrir_editor_observacao(self):
        if not self.fechar_editor_apos_erro():
            raise RuntimeError('Editor da observação não identificado para uma nova tentativa.')
        self.verificar_foco_consulta()
        self.etapa('editar observação novamente no mesmo processo')
        self.clicar('obs_editar')
        titulo = self.localizar('obs_titulo')
        self.api_consulta.janela_saj_no_ponto(titulo)
        return titulo

    def processar(self, registro):
        # Mantém consulta, seleção, Limpar e Sim. Após reabrir Editar, os botões
        # devem ser procurados na janela NOVA, nunca no handle anterior.
        self.consultar_processo(registro)
        self.etapa('selecionar o processo conforme o fundo e conferir a caixa')
        self.selecionar_processo(registro)
        self.etapa('limpar observação anterior')
        self.clicar('obs_limpar')
        confirmacao = self.localizar('obs_confirmacao')
        janela = self.api_consulta.janela_saj_no_ponto(confirmacao)
        self.etapa('confirmar limpeza')
        self.clicar('obs_confirmar', regiao=self.regiao_janela(janela))
        self.aguardar_sumir('obs_confirmacao')
        self.verificar_foco_consulta()
        self.etapa('editar observação')
        self.clicar('obs_editar')
        titulo = self.localizar('obs_titulo')
        self.api_consulta.janela_saj_no_ponto(titulo)
        self._titulo_observacao_atual = titulo
        self.preencher_observacao(titulo, registro['status'])
        janela = self.api_consulta.janela_saj_no_ponto(self._titulo_observacao_atual)
        self.etapa('salvar observação')
        self.clicar('obs_salvar', regiao=self.regiao_janela(janela))
        self.etapa('fechar observação')
        self.clicar('obs_fechar', regiao=self.regiao_janela(janela))
        self.aguardar_sumir('obs_titulo')
        self.nova_pesquisa()

    def fechar_editor_apos_erro(self):
        """Usa Fechar do editor conhecido; Esc não fecha essa janela no SAJ."""
        leitor = self.leitor_editor
        janela = leitor.editor()
        if not janela:
            return self.fechar_editor_visual()
        from pywinauto import Desktop
        wrapper = Desktop(backend='win32').window(handle=janela).wrapper_object()
        self.etapa('fechar observação pendente para continuar o lote')
        self.verificar()
        # O botão aprovado fica restrito à janela identificada do mesmo SAJ.
        regiao = self.regiao_janela(wrapper)
        botao = self.localizar('obs_fechar', regiao=regiao, tempo=2)
        if leitor.editor() != janela:
            raise RuntimeError('A janela mudou antes de Fechar a observação pendente.')
        self.api_consulta.janela_saj_no_ponto(botao)
        self.pg.click(int(botao.left+botao.width//2), int(botao.top+botao.height//2))
        limite = time.monotonic()+3
        import win32gui as w
        while w.IsWindow(janela) and w.IsWindowVisible(janela):
            self.verificar()
            if time.monotonic() >= limite:
                raise RuntimeError('A janela Observação não fechou pelo botão Fechar.')
            self.aguardar(.1)
        self.log('Editor fechado pelo botão Fechar.')
        return True

    def fechar_editor_visual(self):
        """Editor desenhado/MDI: Fechar funciona sem um HWND próprio do formulário."""
        titulo = self.localizar('obs_titulo', tempo=.5, opcional=True)
        if titulo is None:
            return False
        janela = self.api_consulta.janela_saj_no_ponto(titulo)
        self.etapa('fechar observação pendente para continuar o lote')
        # Barra do título e Fechar devem pertencer à mesma janela ativa SAJ.
        # A busca fica limitada à vizinhança do editor, não à tela inteira.
        area = self.api_consulta.normalizar_regiao(
            (max(0,titulo.left-35), max(0,titulo.top-15), 700, 550), self.pg.size())
        botao = self.localizar('obs_fechar', regiao=area, tempo=2)
        self.verificar()
        atual = self.api_consulta.janela_saj_no_ponto(botao)
        if int(atual.handle) != int(janela.handle):
            raise RuntimeError('A janela mudou antes de Fechar a observação.')
        confirmado = self.localizar('obs_titulo', regiao=area, tempo=.5)
        self.api_consulta.janela_saj_no_ponto(confirmado)
        self.pg.click(int(botao.left+botao.width//2), int(botao.top+botao.height//2))
        self.aguardar_sumir('obs_titulo', tempo=3)
        self.log('Editor fechado pelo botão Fechar visual; identificação nativa dispensada.')
        return True

    def recuperar(self):
        self.fechar_editor_apos_erro()
        return super().recuperar()
