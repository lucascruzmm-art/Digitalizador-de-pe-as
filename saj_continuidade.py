"""Supervisão local do SAJ: diálogos, prazos e diagnóstico, sem serviços externos."""
from contextlib import contextmanager
from dataclasses import asdict, dataclass, field
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import time
import unicodedata


def normalizar(texto):
    return ''.join(c for c in unicodedata.normalize('NFD', str(texto))
                   if unicodedata.category(c) != 'Mn').upper().replace('&', '').strip()


class FalhaEtapa(BaseException):
    """Sai também dos antigos loops que capturam Exception e repetem sem prazo.

    A fronteira processo/ação/recuperação sempre converte este sinal em ocorrência.
    Não deriva da parada manual: uma falha local não deve encerrar o lote.
    """


@dataclass
class Botao:
    hwnd: int
    texto: str
    habilitado: bool = True


@dataclass
class Janela:
    hwnd: int
    pid: int
    titulo: str
    texto: str = ''
    botoes: list = field(default_factory=list)
    modal: bool = True
    pertence_saj: bool = True
    retangulo: tuple = ()


FORMULARIOS_LIBERACAO=('LIBERAR OS DOCUMENTOS NOS AUTOS DIGITAIS','ASSINAR E LIBERAR OS DOCUMENTOS NOS AUTOS DIGITAIS')


def esperada(janela, fase, recuperando=False):
    titulo, fase = normalizar(janela.titulo), normalizar(fase)
    texto = normalizar(janela.texto)
    if titulo=='SPFORM' and not texto and not janela.botoes and fase in ('RETORNAR AOS AUTOS APOS LIBERACAO','AGUARDAR GRAVACAO AUTOMATICA DA LIBERACAO, LIMITE DE 15 SEGUNDOS'):
        return True  # Só aguardar/reativar página conhecida; cada rotina possui seu prazo.
    if titulo == 'SPFORM' and not texto and not janela.botoes and fase == 'CLICAR NO BOTAO DE LIBERACAO' and not recuperando:
        return True  # Construção transitória; a rotina de liberação limita a espera.
    if titulo in FORMULARIOS_LIBERACAO:
        return (classificar(janela) not in ('tecnica','conexao','sessao') and
                (recuperando or fase in ('CLICAR NO BOTAO DE LIBERACAO',
                 'LIBERAR COM ALT + L', 'ASSINAR E LIBERAR COM ALT + A', 'AGUARDAR 8 SEGUNDOS PARA O SAJ SALVAR AUTOMATICAMENTE','AGUARDAR GRAVACAO AUTOMATICA DA LIBERACAO, LIMITE DE 15 SEGUNDOS')))
    if titulo.startswith(('DIGITALIZACAO DE PECAS', 'VISUALIZACAO DE AUTOS', 'FLUXO DE TRABALHO')) and classificar(janela) not in ('tecnica', 'conexao', 'sessao'):
        return True
    if (not janela.botoes and titulo in ('AGUARDE','CONSULTANDO','PESQUISANDO')
            and any(t in fase for t in ('CONSULTAR','CONSULTA','AGUARDAR A LINHA'))
            and classificar(janela) == 'desconhecida'):
        return True  # Progresso da consulta: só esperar; nunca enviar teclas ao aviso.
    if recuperando:
        return (titulo in ('PENDENCIAS E PRAZOS','PENDENCIAS E PRAZOS DO PROCESSO') or
                (titulo == 'OBSERVACAO' and 'OBSERVACAO' in fase
                 and classificar(janela) not in ('tecnica','conexao','sessao')))
    if titulo in ('ABRIR', 'OPEN'):
        return False  # O importador aprovado é Importar arquivo, nunca Abrir.
    if titulo == 'IMPORTAR ARQUIVO':
        return any(t in fase for t in ('IMPORTAR O PDF', 'IMPORTADOR', 'CONFIRMAR COM ENTER'))
    if 'PENDENCIAS E PRAZOS' in titulo:
        return True  # Há tratamento próprio, inclusive no cadastro de petições.
    if ('CADASTRO' in titulo and 'PETIC' in titulo):
        return any(t in fase for t in ('PETIC', 'CADASTRO', 'SIGILO', 'SALVAR'))
    if 'OBSERVAC' in titulo:
        return 'OBSERVAC' in fase
    limpeza = fase in ('LIMPAR OBSERVACAO ANTERIOR','CONFIRMAR LIMPEZA')
    if limpeza and classificar(janela) not in ('tecnica','conexao','sessao'):
        if titulo == 'CONFIRMACAO' and (texto in ('','CONFIRMACAO') or 'LIMPEZA' in texto):
            # O SAJ pode desenhar a pergunta sem expor texto nativo. Nesta
            # etapa a rotina acabou de clicar Limpar e trata o Sim aprovado.
            return True
        if 'LIMPEZA' in texto:
            return True
    return False


def classificar(janela):
    texto = normalizar(janela.titulo + ' ' + janela.texto)
    if any(t in texto for t in ('SESSAO EXPIR', 'SESSAO ENCERR', 'EFETUE LOGIN',
                                'AUTENTICACAO NECESSARIA', 'USUARIO NAO AUTENTICADO')):
        return 'sessao'
    if any(t in texto for t in ('APLICACAO NAO CONECTADA', 'RECONECT', 'DESCONECT', 'CONNECTION LOST', 'ERRO DE COMUNICACAO', 'FALHA DE COMUNICACAO', 'CONEXAO PERDIDA', 'PERDA DE CONEXAO',
                                'SEM CONEXAO', 'SERVIDOR INDISPONIVEL',
                                'CONEXAO COM O SERVIDOR', 'NAO FOI POSSIVEL CONECTAR')):
        return 'conexao'
    if any(t in texto for t in ('DESEJA ', 'TEM CERTEZA', 'SALVAR ALTERAC',
                                'DESCARTAR', 'EXCLUIR', 'PROTOCOLAR', 'CONFIRMA ')):
        return 'confirmacao'
    if any(t in texto for t in ('ERRO', 'ERROR', 'EXCEPTION', 'FALHA', 'INVALID',
                                'NAO ENCONTRAD', 'NAO LOCALIZAD', 'NAO DISPONIVEL',
                                'NAO FOI POSSIVEL', 'ACESSO NEGADO')):
        return 'tecnica'
    return 'desconhecida'


def botao_dispensa(janela, tipo):
    # Nunca interpretar Sim, Salvar, Excluir, Confirmar etc. como dispensa.
    permitidos = ('CANCELAR', 'FECHAR', 'OK') if tipo == 'tecnica' else ('CANCELAR', 'FECHAR')
    for nome in permitidos:
        encontrados = [b for b in janela.botoes if b.habilitado and normalizar(b.texto) == nome]
        if len(encontrados) == 1:
            return encontrados[0]
        if len(encontrados) > 1:
            return None
    ativos = [b for b in janela.botoes if b.habilitado]
    if tipo == 'desconhecida' and len(ativos) == 1 and normalizar(ativos[0].texto) == 'OK':
        return ativos[0]
    return None


class LeitorWindows:
    """Lê controles nativos do processo SAJ; não usa Enter/Esc globais."""
    def __init__(self, motor):
        self.motor = motor
        self.pid = None

    def _pid_saj(self, ativo):
        import win32gui as w
        import win32process as p
        conhecido = getattr(getattr(self.motor, 'observador', None), 'pid_saj', None)
        autos = getattr(self.motor, 'autos_hwnd', None)
        if conhecido:
            self.pid = conhecido
        elif autos and w.IsWindow(autos):
            self.pid = p.GetWindowThreadProcessId(autos)[1]
        if self.pid:
            return self.pid
        atual, vistos = ativo, set()
        while atual and atual not in vistos:
            vistos.add(atual)
            nome = normalizar(w.GetWindowText(atual))
            pid = p.GetWindowThreadProcessId(atual)[1]
            if pid != os.getpid() and ('SAJ' in nome or 'SISTEMA DE AUTOMACAO DA JUSTICA' in nome):
                self.pid = pid
                return pid
            atual = w.GetWindow(atual, 4) or w.GetParent(atual)
        return None

    def ler(self):
        if os.name != 'nt':
            return None
        import win32gui as w
        import win32process as p
        ativo = w.GetForegroundWindow()
        if not ativo or not w.IsWindowVisible(ativo):
            return None
        pid = self._pid_saj(ativo)
        if not pid or p.GetWindowThreadProcessId(ativo)[1] != pid:
            return None
        consulta = getattr(getattr(self.motor, 'observador', None), 'janela_consulta', None)
        base = int(getattr(consulta, 'handle', 0) or 0)
        if base and w.IsWindow(base) and ativo == (w.GetAncestor(base, 2) or base):
            return None  # A moldura principal conhecida não é um diálogo inesperado.
        # Mesmo antes da primeira pesquisa, a moldura do SAJ não é modal.
        titulo_ativo=normalizar(w.GetWindowText(ativo))
        if ('SISTEMA DE AUTOMACAO DA JUSTICA' in titulo_ativo or titulo_ativo.startswith('SAJPG')):
            if (w.GetAncestor(ativo,2) or ativo)==ativo and w.IsWindowEnabled(ativo):
                return None
        dono = w.GetWindow(ativo, 4)
        classe = normalizar(w.GetClassName(ativo))
        modal = bool(dono and not w.IsWindowEnabled(dono)) or classe in (
            '#32770', 'TMESSAGEFORM', 'TMESSAGEDLG', 'TERRORDIALOG')
        if not modal:
            return None
        textos, botoes = [], []
        def filho(hwnd, extra):
            if not w.IsWindowVisible(hwnd):
                return
            texto = w.GetWindowText(hwnd).strip()
            classe_filho = normalizar(w.GetClassName(hwnd))
            if 'BUTTON' in classe_filho:
                botoes.append(Botao(int(hwnd), texto, bool(w.IsWindowEnabled(hwnd))))
            elif texto and not any(t in classe_filho for t in ('EDIT', 'MEMO', 'RICH', 'PASSWORD')):
                textos.append(texto)  # Não registrar senhas/campos editáveis.
        w.EnumChildWindows(ativo, filho, None)
        return Janela(int(ativo), pid, w.GetWindowText(ativo), '\n'.join(dict.fromkeys(textos)),
                      botoes, True, True, tuple(w.GetWindowRect(ativo)))

    def dispensar(self, janela, botao):
        import win32gui as w
        import win32process as p
        if (w.GetForegroundWindow() != janela.hwnd or not w.IsWindow(janela.hwnd)
                or p.GetWindowThreadProcessId(janela.hwnd)[1] != janela.pid
                or not w.IsChild(janela.hwnd, botao.hwnd)
                or not w.IsWindowVisible(botao.hwnd) or not w.IsWindowEnabled(botao.hwnd)
                or normalizar(w.GetWindowText(botao.hwnd)) != normalizar(botao.texto)):
            if (normalizar(botao.texto)=='FECHAR' and janela.pertence_saj
                and w.GetForegroundWindow()==janela.hwnd and w.IsWindow(janela.hwnd)
                and p.GetWindowThreadProcessId(janela.hwnd)[1]==janela.pid):
                import atalhos_saj
                atalhos_saj.enviar(self.motor,'Fechar',janela.hwnd,pid=janela.pid)
                return True
            return False
        w.PostMessage(botao.hwnd, 0x00F5, 0, 0)  # BM_CLICK somente no botão conferido.
        return True

    def capturar(self, janela, caminho):
        from PIL import ImageGrab
        ImageGrab.grab(bbox=janela.retangulo).save(caminho)

    def autos_valido(self, hwnd):
        if os.name != 'nt':
            return True
        import win32gui as w
        import win32process as p
        return bool(hwnd and w.IsWindow(hwnd) and
                    (self.pid is None or p.GetWindowThreadProcessId(hwnd)[1] == self.pid))


class Supervisor:
    def __init__(self, motor, pasta, leitor=None, relogio=time.monotonic):
        self.motor, self.pasta = motor, Path(pasta)
        self.leitor = leitor or LeitorWindows(motor)
        self.agora = relogio
        self.prazos = []
        self.ocupado = False
        self.ultima_leitura = -1.
        self.catalogados = set()
        self.conexao_desde = None
        self.recuperando = False
        self.spform_importacao_desde = None
        self.fase_observada = None
        self.inicio_fase = self.agora()

    @contextmanager
    def prazo(self, nome, segundos=30):
        item = (str(nome), self.agora() + segundos)
        self.prazos.append(item)
        try:
            yield
        finally:
            self.prazos.remove(item)

    def registrar(self, janela, tipo, detalhe=''):
        registro = getattr(self.motor, 'registro_corrente', None) or {}
        dado = {'data': datetime.now().isoformat(timespec='seconds'),
                'processo': registro.get('processo', ''),
                'acao': getattr(self.motor, 'acao_atual', ''),
                'etapa': getattr(self.motor, 'fase', ''), 'tipo': tipo,
                'detalhe': detalhe, 'janela': asdict(janela) if janela else None}
        resumo = json.dumps(dado, ensure_ascii=False, sort_keys=True)
        chave = hashlib.sha256(resumo.encode('utf-8')).hexdigest()[:16]
        # Data não participa da deduplicação: não gerar milhares de capturas da mesma janela.
        assinatura = (dado['processo'], dado['acao'], dado['etapa'], tipo,
                      janela.titulo if janela else '', janela.texto if janela else '', detalhe)
        if assinatura in self.catalogados:
            return
        self.catalogados.add(assinatura)
        self.motor.log('Ocorrência SAJ: ' + tipo + ' | ' + detalhe +
                       (' | ' + janela.titulo + ' | ' + janela.texto if janela else ''))
        try:
            self.pasta.mkdir(parents=True, exist_ok=True)
            if janela and janela.retangulo:
                try:
                    self.leitor.capturar(janela, self.pasta / (chave + '.png'))
                    dado['captura'] = chave + '.png'
                except Exception as exc:
                    dado['captura_indisponivel'] = str(exc)
            (self.pasta / (chave + '.json')).write_text(json.dumps(dado, ensure_ascii=False, indent=2), encoding='utf-8')
        except Exception as exc:
            # O Histórico essencial continua obrigatório; a captura é auxiliar.
            self.motor.log('Diagnóstico auxiliar não gravado: ' + str(exc))

    def verificar(self):
        if self.ocupado:
            return
        self.ocupado = True
        try:
            agora = self.agora()
            if self.conexao_desde is not None and agora - self.conexao_desde >= 180:
                self.motor.pausar_indisponibilidade('O SAJ não recuperou a conexão em 3 minutos.')
            if agora - self.ultima_leitura >= .3:
                self.ultima_leitura = agora
                try:
                    janela = self.leitor.ler()
                except Exception as exc:
                    self.registrar(None, 'leitura', str(exc))
                    janela = None
                transitorio = (janela and normalizar(janela.titulo) == 'SPFORM'
                    and not janela.texto.strip() and not janela.botoes
                    and normalizar(getattr(self.motor,'fase','')) == 'IMPORTAR O PDF CORRESPONDENTE'
                    and not self.recuperando)
                if transitorio:
                    if self.spform_importacao_desde is None:
                        self.spform_importacao_desde = agora
                    if agora-self.spform_importacao_desde < 3:
                        janela = None  # Só aguardar a construção; não enviar teclas.
                else:
                    self.spform_importacao_desde = None
                if janela and janela.pertence_saj and janela.modal and not esperada(
                        janela, getattr(self.motor, 'fase', ''), self.recuperando):
                    tipo = classificar(janela)
                    self.registrar(janela, tipo, 'Janela inesperada identificada')
                    if tipo == 'sessao':
                        self.motor.pausar_indisponibilidade('Sessão do SAJ encerrada; entre novamente e use Continuar.')
                    if tipo == 'conexao':
                        if self.conexao_desde is None:
                            self.conexao_desde = agora
                        botao = botao_dispensa(janela, 'tecnica')
                        if botao:
                            self.leitor.dispensar(janela, botao)
                        self.motor.evento('fase', 'Aguardando SAJ: recuperação da conexão (até 3 minutos)')
                        raise FalhaEtapa('Conexão do SAJ interrompida; recuperar antes de continuar.')
                    else:
                        dispensar=getattr(self.motor,'dispensar_janela_recuperacao',None)
                        if self.recuperando and dispensar and dispensar(janela):
                            return
                        botao = botao_dispensa(janela, tipo)
                        if botao:
                            self.leitor.dispensar(janela, botao)
                        raise FalhaEtapa('Janela SAJ: ' + janela.titulo + ' | ' + janela.texto)
            if self.conexao_desde is not None and agora - self.conexao_desde >= 180:
                self.motor.pausar_indisponibilidade('O SAJ não recuperou a conexão em 3 minutos.')
            fase = getattr(self.motor, 'fase', '')
            if fase != self.fase_observada:
                self.fase_observada, self.inicio_fase = fase, agora
            elif (not self.recuperando and getattr(self.motor, 'registro_corrente', None)
                  and agora - self.inicio_fase >= 90):
                self.registrar(None, 'prazo', 'etapa sem avanço: ' + fase)
                raise FalhaEtapa('Etapa sem avanço por 90 segundos: ' + fase)
            for nome, limite in self.prazos:
                if agora >= limite:
                    self.registrar(None, 'prazo', nome)
                    raise FalhaEtapa('Prazo esgotado: ' + nome)
        finally:
            self.ocupado = False

    def recuperou(self):
        self.conexao_desde = None
