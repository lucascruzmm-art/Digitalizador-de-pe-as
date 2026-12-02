"""Retomada pelo HWND: janela movida, foco no principal e cadastro fechado."""
import importlib.util
import sys
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock, patch

p = Path(__file__).resolve().parents[1] / 'robo_retira_sigilo_peticao_v1.py'
spec = importlib.util.spec_from_file_location('pet_beta13', p)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
CNJ = '0000001-00.0000.8.26.0000'
TITULO = 'Cadastro de Petições Intermediárias e Incidentes Processuais'

for modo in ('movido', 'foco_no_principal', 'fechado'):
    estado = dict(aberto=True, ativo=2, geracao=0, caret=200, marcado=True, fechado=False)
    x = object.__new__(m.Motor)
    x.pid = 42
    x.janela_saj = 1
    x.processo = m.digitos(CNJ)
    x.processo_confirmado = True
    x.arvore_nativa = None
    x.itens_nativos = []
    x.mapa_itens = {}
    x.modo_identidade = x.rotulos_iniciais = None
    x.ancora = NS(left=10, top=10)
    x.salvas = x.conferidas = x.nao_identificadas = 0
    def handles(): return [200 + estado['geracao'] * 100 + i for i in range(4)]
    def codigo(): return handles().index(estado['caret'])
    def filhos(hwnd, callback, extra):
        if hwnd == 2 and estado['aberto']: callback(3, extra)
    def enumerar(callback, extra):
        callback(1, extra)
        if estado['aberto']: callback(2, extra)
    def mensagem(hwnd, msg, param=0, item=0):
        if msg == 0x1105: return 5
        if msg == 0x110A:
            if param == 0: return 100
            if param == 4: return handles()[0] if item == 100 else 0
            if param == 1: return handles()[handles().index(item)+1] if item != handles()[-1] else 0
            if param == 9: return estado['caret']
        if msg == 0x110B: estado['caret'] = item
        return 1
    gui = NS(EnumWindows=enumerar, EnumChildWindows=filhos,
             IsWindowVisible=lambda h: h in (1,4) or estado['aberto'],
             IsWindowEnabled=lambda h: True, IsWindow=lambda h: True,
             GetWindowText=lambda h: TITULO if h == 2 else 'Sistema de Automação da Justiça',
             GetClassName=lambda h: 'TTreeView' if h == 3 else 'TForm',
             GetAncestor=lambda h, f: 2 if h in (2,3) else h,
             GetForegroundWindow=lambda: estado['ativo'], SendMessage=mensagem,
             WindowFromPoint=Mock(side_effect=AssertionError('Não pode buscar árvore pelo ponto antigo')))
    proc = NS(GetWindowThreadProcessId=lambda h: (1, 42 if h != 4 else 999))
    desktop = Mock()
    desktop.return_value.window.return_value.set_focus.side_effect = lambda: estado.__setitem__('ativo',2)
    roots = lambda: [NS(text=lambda: CNJ, children=lambda: [NS(elem=h,text=lambda i=i: str(80000+i)+' - Pedido repetido') for i,h in enumerate(handles())])]
    tree = lambda h: NS(roots=roots)
    x.verificar = x.log = x.aguardar = x.ativar_saj = Mock()
    x.pg = Mock()
    x.localizar = Mock(side_effect=lambda chave, **kw: None if estado['fechado'] else NS(left=310,top=210))
    x.area = Mock(side_effect=AssertionError('Descoberta não depende da área calibrada'))
    x.focar_lista_nativa = Mock()
    x.protocolo = Mock(side_effect=lambda: 'P'+str(codigo()))
    x.esperar_dados = Mock(side_effect=lambda **kw: (estado['marcado'] if codigo()==1 else False,NS(left=1,top=1,width=10,height=10),x.protocolo()))
    x.esperar_desmarcado = Mock()
    x.clicar_ponto = Mock(side_effect=lambda *a: estado.__setitem__('marcado',False))
    def salvar(protocolo):
        assert protocolo == 'P1'
        estado['geracao'] += 1
        estado['caret'] = handles()[0]
        if modo == 'fechado': estado['aberto'] = False
        if modo != 'movido': estado['ativo'] = 1
    x.salvar = Mock(side_effect=salvar)
    def abrir():
        estado['aberto'] = True
        estado['ativo'] = 2
        # Representa abrir_cadastro: reconfere o CNJ completo antes de retornar.
        x.conferir_raiz_processo(CNJ)
    x.abrir_cadastro = Mock(side_effect=abrir)
    def inventario():
        assert x.descobrir_arvore_nativa()
        return x.inventario_nativo()
    x.inventario = inventario
    visitadas = []
    x.registrar = Mock(side_effect=lambda n,i,r: visitadas.append(i))
    x.clicar = Mock(side_effect=lambda *a,**kw: estado.__setitem__('fechado',True))
    x.tecla = Mock()
    mods={'win32gui':gui,'win32process':proc,'pywinauto':NS(Desktop=desktop),
          'pywinauto.controls.common_controls':NS(TreeViewWrapper=tree)}
    with patch.dict(sys.modules,mods):
        x.executar()
        assert visitadas == ['peticao:'+str(80000+i) for i in range(4)]
        assert x.conferidas == 4 and x.salvas == 1
        x.salvar.assert_called_once_with('P1')
        assert x.ancora is None  # Close concluído e F5.
        assert x.abrir_cadastro.call_count == (2 if modo == 'fechado' else 1)
        assert desktop.call_count == (1 if modo == 'foco_no_principal' else 0)
        x.tecla.assert_called_once_with('f5')
        gui.WindowFromPoint.assert_not_called()
        # Diálogo do mesmo SAJ também bloqueia: não tomar foco de uma confirmação.
        estado['ativo'] = 4
        proc.GetWindowThreadProcessId = lambda h: (1,42)
        antes = desktop.call_count
        try: x.ativar_cadastro_nativo(2)
        except m.ContextoIndisponivel: pass
        else: raise AssertionError('Outro diálogo do SAJ deve bloquear a retomada')
        assert desktop.call_count == antes
        proc.GetWindowThreadProcessId = lambda h: (1,42 if h != 4 else 999)
        # Outro aplicativo em primeiro plano bloqueia sem buscar/clique por coordenadas.
        estado['ativo'] = 4
        try: x.localizar_cadastro_nativo()
        except m.ContextoIndisponivel: pass
        else: raise AssertionError('Outro aplicativo deve bloquear a retomada')
        # Cadastro fechado: a reabertura não permite continuar se carregar outro CNJ.
        estado.update(aberto=False, ativo=1)
        x._reabertura_tentada = False
        x.abrir_cadastro = Mock(side_effect=lambda: x.conferir_raiz_processo('0000002-00.0000.8.26.0000'))
        try: x.preparar_retomada_cadastro(reabrir=True)
        except RuntimeError as exc: assert 'diferente' in str(exc)
        else: raise AssertionError('Processo diferente na reabertura deve bloquear')
        assert not x.processo_confirmado
        try: x.preparar_retomada_cadastro(reabrir=True)
        except m.ArvoreEmAtualizacao: pass
        else: raise AssertionError('Não deve repetir a reabertura')
        x.abrir_cadastro.assert_called_once()
        x.salvar.assert_called_once_with('P1')
    print('PASSOU: modo',modo,'— quatro petições, Save único, retomada nativa e Fechar/F5.')
