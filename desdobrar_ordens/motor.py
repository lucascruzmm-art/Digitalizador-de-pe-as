"""Automação visual do Sisbajud já autenticado; sem envio de ordens judiciais."""
import json
import re
import time
from pathlib import Path
from urllib.parse import urlparse
from regras import classificar, dinheiro, processos_no_texto
from ocr_windows import ler_arvore_com_ocr_windows
from reconhecimento import encontrar_imagem, encontrar_texto

IMAGENS = {
 'menu':'Botão de três listras (menu fechado)',
 'ordem':'Opção Ordem judicial no menu aberto',
 'filtros':'Aba Busca por filtros de pesquisa',
 'processo':'Rótulo Número do Processo (sem o número digitado)',
 'consultar':'Botão azul Consultar na página Ordens Judiciais',
 'vermelha':'Somente a folhinha vermelha na linha do resultado',
 'cinza':'Somente a folhinha cinza na linha do resultado',
 'acoes':'Três pontinhos da coluna Ações',
 'detalhar':'Opção Detalhar no menu dos três pontinhos',
 'exportar':'Botão Exportar PDF na página de detalhamento',
}
REGIOES = {
 'resultados':'Toda a tabela de resultados, incluindo todas as linhas visíveis',
 'cnj_detalhe':'Número do Processo no cabeçalho do detalhamento (rótulo e número)',
 'bloqueado':'Valor bloqueado (bloqueio original e reiterações): rótulo e valor total',
 'divida':'Somente o valor numérico da dívida na coluna Valor da primeira tabela verde',
}

class Interrompido(Exception): pass

class Motor:
    def __init__(self,pasta,parar,evento):
        import pyautogui as pg
        import pyperclip
        self.pg=pg; self.clip=pyperclip; self.pasta=Path(pasta)
        self.parar=parar; self.evento=evento
        self.config=json.loads((self.pasta/'calibracao.json').read_text(encoding='utf-8'))
        pg.FAILSAFE=True; pg.PAUSE=.15
        if list(pg.size())!=self.config['tela']:
            raise RuntimeError('Resolução diferente da calibração. Recalibre na resolução atual.')
        for nome in IMAGENS:
            # Cinza pode ser calibrada depois, mas nunca é inferida da ausência da vermelha.
            if nome!='cinza' and not (self.pasta/'imagens'/f'{nome}.png').is_file():
                raise RuntimeError('Calibre a referência: '+IMAGENS[nome])
        for nome in REGIOES:
            if nome not in self.config['regioes']: raise RuntimeError('Calibre a região: '+REGIOES[nome])

    def verificar(self):
        if self.parar.is_set(): raise Interrompido('Interrompido pelo usuário')
        try: self.pg.failSafeCheck()
        except self.pg.FailSafeException as exc: raise Interrompido("Parada de emergência pelo mouse") from exc

    def esperar(self,segundos):
        limite=time.monotonic()+segundos
        while time.monotonic()<limite:
            self.verificar(); time.sleep(min(.1,max(0,limite-time.monotonic())))

    def log(self,texto): self.evento('log',texto)

    def navegador_ativo(self):
        import win32gui, win32process
        import win32api, win32con
        hwnd=win32gui.GetForegroundWindow()
        _,pid=win32process.GetWindowThreadProcessId(hwnd)
        h=win32api.OpenProcess(win32con.PROCESS_QUERY_INFORMATION|win32con.PROCESS_VM_READ,False,pid)
        try: nome=Path(win32process.GetModuleFileNameEx(h,0)).name.lower()
        finally: win32api.CloseHandle(h)
        if nome not in ('msedge.exe','chrome.exe','firefox.exe'):
            raise RuntimeError('O navegador não está em primeiro plano; nenhum clique foi enviado.')

    def copiar_endereco(self,dialogo=False):
        if not dialogo: self.navegador_ativo()
        anterior=self.clip.paste(); marcador='__SISBAJUD_SEM_LEITURA__'
        try:
            self.clip.copy(marcador)
            self.pg.hotkey('alt','d') if dialogo else self.pg.hotkey('ctrl','l')
            self.pg.hotkey('ctrl','c'); self.esperar(.25)
            texto=self.clip.paste().strip(); self.pg.press('esc')
            if texto==marcador: raise RuntimeError('Não foi possível ler o endereço atual.')
            return texto
        finally: self.clip.copy(anterior)

    def validar_site(self):
        endereco=self.copiar_endereco()
        u=urlparse(endereco)
        if u.scheme!='https' or u.hostname!='sisbajud.cnj.jus.br':
            raise RuntimeError('A aba ativa não pertence ao Sisbajud autenticado.')
        return endereco

    def colar(self,texto):
        anterior=self.clip.paste()
        try:
            self.clip.copy(texto); self.pg.hotkey('ctrl','v'); self.esperar(.2)
        finally: self.clip.copy(anterior)

    def regiao(self,nome):
        x,y,w,h=self.config['regioes'][nome]
        if min(x,y)<0 or min(w,h)<2 or x+w>self.pg.size().width or y+h>self.pg.size().height:
            raise RuntimeError('Região inválida: '+nome)
        return (int(x),int(y),int(w),int(h))

    def ler(self,nome):
        self.verificar(); self.navegador_ativo()
        return '\n'.join(x['text'] for x in ler_arvore_com_ocr_windows(self.pg.screenshot(region=self.regiao(nome)),self.verificar))

    def alvos(self,nome,regiao=None):
        from PIL import Image
        caminho=self.pasta/'imagens'/f'{nome}.png'
        if not caminho.is_file(): return []
        self.verificar(); self.navegador_ativo()
        tela=self.pg.screenshot(region=regiao)
        with Image.open(caminho) as ref:
            try: return encontrar_imagem(tela,ref,regiao[:2] if regiao else (0,0))
            except ValueError as exc: raise RuntimeError(f'Referência {nome}: {exc}') from exc

    def alvos_texto(self,nome):
        frases={'filtros':'Busca por filtros de pesquisa','ordem':'Ordem judicial'}
        self.validar_site()
        self.log('Confirmar pelo texto local: '+frases[nome])
        linhas=ler_arvore_com_ocr_windows(self.pg.screenshot(),self.verificar)
        return encontrar_texto(linhas,frases[nome])

    def localizar(self,nome,tempo=25,regiao=None):
        inicio=time.monotonic(); limite=inicio+tempo; tentou_texto=False
        while time.monotonic()<limite:
            alvos=self.alvos(nome,regiao)
            if len(alvos)==1: return alvos[0]
            if nome in ('filtros','ordem') and regiao is None:
                if not tentou_texto and (len(alvos)>1 or time.monotonic()-inicio>=2):
                    tentou_texto=True
                    textos=self.alvos_texto(nome)
                    if len(textos)==1:
                        self.log('Alvo único confirmado pelo texto: '+nome)
                        return textos[0]
                    if len(textos)>1:
                        raise RuntimeError('Mais de um texto confirmado: '+nome+'; nenhum clique foi enviado.')
                # A página pode estar terminando de abrir. Tentar novamente pela imagem.
            elif len(alvos)>1:
                raise RuntimeError('Mais de um alvo encontrado: '+nome)
            self.esperar(.4)
        raise RuntimeError('Referência não confirmada por imagem/texto: '+nome)

    def clicar(self,nome,regiao=None):
        self.log('Clicar: '+nome)
        p=self.localizar(nome,regiao=regiao); self.verificar(); self.pg.click(*p); self.esperar(.4)

    def texto_estavel(self,nome,validar,tempo=40):
        limite=time.monotonic()+tempo; ultimo=None
        while time.monotonic()<limite:
            texto=self.ler(nome)
            try: valor=validar(texto)
            except ValueError: valor=None
            if valor is not None and valor==ultimo: return valor
            ultimo=valor; self.esperar(.5)
        raise RuntimeError('Leitura não confirmada ou página ainda carregando: '+nome)

    def consultar(self,processo):
        self.validar_site()
        self.clicar('menu'); self.clicar('ordem'); self.clicar('filtros')
        self.clicar('processo'); self.pg.press('tab') if self.config.get('rotulo_tab',False) else None
        # A referência deve incluir uma faixa dentro do campo, onde o clique dê foco ao input.
        self.pg.hotkey('ctrl','a'); self.colar(processo)
        self.clicar('consultar')
        def validar(texto):
            encontrados=processos_no_texto(texto)
            if len(encontrados)>1: raise RuntimeError('Várias ordens na consulta. Critério de escolha ainda não definido.')
            if encontrados!=[processo]: raise ValueError('Aguardar o processo consultado.')
            if re.search(r'\b[Nn][ãa]o\s+respondida\b',texto,re.I):
                raise ValueError('Ordem ainda não respondida.')
            if len(re.findall(r'\bRespondida\b',texto,re.I))!=1:
                raise ValueError('Ordem ainda não confirmada como Respondida.')
            return processo
        self.texto_estavel('resultados',validar)
        regiao=self.regiao('resultados')
        vermelhas=self.alvos('vermelha',regiao); cinzas=self.alvos('cinza',regiao)
        if len(vermelhas)+len(cinzas)!=1:
            raise RuntimeError('Cor da folhinha não confirmada. Calibre a vermelha e a cinza; não se presume bloqueio negativo.')
        return 'vermelha' if vermelhas else 'cinza'

    def detalhar(self,processo):
        self.clicar('acoes',self.regiao('resultados')); self.clicar('detalhar')
        self.localizar('exportar')
        def confirmar(texto):
            if processos_no_texto(texto)!=[processo]: raise ValueError('Outro processo ou página incompleta.')
            return processo
        self.texto_estavel('cnj_detalhe',confirmar)
        bloqueado=self.texto_estavel('bloqueado',dinheiro)
        divida=self.texto_estavel('divida',dinheiro)
        return bloqueado,divida

    def salvar_pdf(self,processo):
        from pywinauto import Desktop
        url_anterior=self.validar_site(); self.clicar('exportar')
        limite=time.monotonic()+35; nova_url=''
        while time.monotonic()<limite:
            self.esperar(.7)
            nova_url=self.copiar_endereco()
            if nova_url!=url_anterior:
                u=urlparse(nova_url.removeprefix('blob:'))
                if u.scheme=='https' and u.hostname=='sisbajud.cnj.jus.br': break
                raise RuntimeError('A nova aba não pertence ao Sisbajud. PDF não salvo.')
        else: raise RuntimeError('A nova aba do PDF não foi confirmada.')
        self.esperar(2); self.pg.hotkey('ctrl','s')
        desktop=Desktop(backend='uia'); limite=time.monotonic()+30; dlg=None
        while time.monotonic()<limite:
            self.verificar()
            janela=desktop.window(active_only=True)
            try:
                if janela.element_info.class_name=='#32770':
                    candidatos=janela.descendants(auto_id='1001',control_type='Edit')
                    if len(candidatos)==1: dlg=janela; campo=candidatos[0]; break
            except Exception: pass
            self.esperar(.3)
        if dlg is None: raise RuntimeError('Janela Salvar como não encontrada; nenhuma confirmação foi enviada.')
        pasta=Path(self.copiar_endereco(dialogo=True))
        if not pasta.is_absolute() or not pasta.is_dir(): raise RuntimeError('Pasta atual da janela Salvar como não pôde ser confirmada.')
        destino=pasta/(processo+'.pdf')
        if destino.exists(): raise RuntimeError('Já existe um PDF com este nome; preservado sem sobrescrever: '+str(destino))
        self.verificar(); campo.set_edit_text(processo+'.pdf')
        botoes=dlg.descendants(auto_id='1',control_type='Button')
        if len(botoes)!=1: raise RuntimeError('Botão Salvar ambíguo.')
        botoes[0].invoke()
        limite=time.monotonic()+40; anterior=None
        while time.monotonic()<limite:
            self.verificar()
            if destino.is_file():
                tamanho=destino.stat().st_size
                if tamanho>5 and tamanho==anterior:
                    with destino.open('rb') as f:
                        if f.read(5)!=b'%PDF-': raise RuntimeError('O arquivo salvo não é um PDF válido.')
                    self.navegador_ativo()
                    if self.copiar_endereco()!=nova_url: raise RuntimeError('PDF salvo, mas a aba ativa mudou. Confira antes de continuar.')
                    self.pg.hotkey('ctrl','w'); self.esperar(.5)
                    if self.validar_site()!=url_anterior: raise RuntimeError('PDF salvo, mas retorno à ordem não confirmado.')
                    return str(destino)
                anterior=tamanho
            self.esperar(.7)
        raise RuntimeError('Não foi possível confirmar a gravação do PDF na pasta atual.')

    def executar_processo(self,processo):
        resultado={'processo':processo,'status':'','codigo':'','resultado':'','bloqueado':'','divida':'','pdf':''}
        cor=self.consultar(processo)
        if cor=='cinza':
            resultado.update(status='BLOQUEIO NEGATIVO',resultado='Concluído: bloqueio negativo; sem exportação de PDF nesta etapa.')
            return resultado
        bloqueado,divida=self.detalhar(processo)
        resultado.update(status=classificar(bloqueado,divida),bloqueado=str(bloqueado),divida=str(divida))
        self.evento('classificado',resultado.copy())
        self.log(f'{processo}: {resultado["status"]} — bloqueado {bloqueado}; dívida {divida}')
        resultado['pdf']=self.salvar_pdf(processo)
        resultado['resultado']='Concluído: classificação e PDF salvo'
        return resultado
