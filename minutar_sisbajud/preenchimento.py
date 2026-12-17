"""Preenchimento extraído do app 0.15.0 recebido; seletores e ordem preservados."""
from .planilha import digits,parse_money,documento_minutar
from .controle import Interrompido,Valor
from urllib.parse import urlsplit

def official(url):
    u=urlsplit(url)
    return u.scheme=='https' and u.hostname=='sisbajud.cnj.jus.br' and u.port in (None,443)

class Preenchimento:
    def __init__(self,page,values,log,cancelar):
        self.page=page;self.rows=[(1,values)];self.chosen=Valor('1');self.status=Valor('');self.stage=Valor('')
        self.log=log;self.cancelar=cancelar;self.attempted=set();self.erro_sisbajud=None
    def verificar(self):
        if self.cancelar():raise Interrompido('Pausa ou parada solicitada.')
        from .avisos import conferir,ErroSisbajud
        try:conferir(self.page)
        except ErroSisbajud as exc:self.erro_sisbajud=exc;raise
    def select_page(self):
        self.verificar()
        if not official(self.page.url):raise ValueError('A aba saiu do Sisbajud.')
        return self.page
    def test_juiz(self):
        self.verificar()
        etapa = 'planilha'
        try:
            self.log('Juiz: iniciando teste de pesquisa.')
            matches = [v for n, v in self.rows if str(n) == self.chosen.get()]
            if len(matches) != 1:
                raise ValueError('Carregue a planilha e selecione uma linha válida.')
            name = matches[0][0].strip()
            if not name:
                raise ValueError('Nome do magistrado ausente.')
            self.log('Juiz: linha válida e nome recebido da planilha.')
            etapa = 'aba'
            page = self.select_page()
            etapa = 'cadastro'
            if not official(page.url):
                raise ValueError('Página oficial não confirmada.')
            save = page.get_by_role('button', name='Salvar', exact=True)
            save.wait_for(state='visible', timeout=5000)
            if save.count() != 1:
                raise ValueError('Cadastro não identificado unicamente. Abra Nova.')
            self.log('Juiz: tela de cadastro reconhecida.')
            etapa = 'localização'
            structural = 'html:nth-child(1) > body:nth-child(2) > *:nth-child(1) > *:nth-child(1) > *:nth-child(1) > *:nth-child(4) > *:nth-child(4) > div:nth-child(1) > div:nth-child(2) > *:nth-child(3) > *:nth-child(3) > div:nth-child(1) > div:nth-child(1) > *:nth-child(1) > *:nth-child(1) > div:nth-child(1) > div:nth-child(1) > div:nth-child(1) > input:nth-child(1)'

            def identify():
                self.verificar()
                found = []
                for i, fr in enumerate(page.frames):
                    self.verificar()
                    if not official(fr.url):
                        continue
                    inputs = fr.locator('input')
                    for k in range(inputs.count()):
                        self.verificar()
                        loc = inputs.nth(k)
                        try:
                            if not loc.is_visible() or not loc.is_editable():
                                continue
                            evidence = loc.evaluate('\n                            e => {\n                                if (e.type !== "text") return false;\n                                const norm=s=>(s||"").normalize("NFD").replace(/[\\u0300-\\u036f]/g,"").toLowerCase().replace(/[*:]/g,"").replace(/\\s+/g," ").trim();\n                                const exact=s=>norm(s)==="juiz solicitante";\n                                return [e.getAttribute("placeholder"),e.getAttribute("aria-label"),e.getAttribute("title"),...Array.from(e.labels||[],x=>x.textContent)].some(exact);\n                            }\n                            ')
                            if evidence:
                                found.append((i, loc))
                        except Interrompido:
                            raise
                        except Exception:
                            continue
                    self.log(f'Juiz: frame {i}, campos input={inputs.count()}, caminho estrutural={fr.locator(structural).count()}.')
                return found
            page.bring_to_front()
            found = []
            for _ in range(5):
                self.verificar()
                if not official(page.url):
                    raise ValueError('Página oficial não confirmada.')
                found = identify()
                if found:
                    break
                page.wait_for_timeout(400)
            self.log(f'Juiz: candidatos semânticos visíveis e editáveis = {len(found)}.')
            if len(found) != 1:
                raise ValueError('Campo Juiz solicitante não confirmado unicamente. Mapeie o cadastro atual.')
            frame_index, judge = found[0]
            judge = judge.element_handle(timeout=3000)
            if judge is None:
                raise ValueError('Campo desapareceu antes da interação.')
            self.log(f'Juiz: campo confirmado no frame {frame_index}.')
            etapa = 'foco'
            page.bring_to_front()
            if not official(page.url):
                raise ValueError('Página oficial não confirmada.')
            judge.click(timeout=5000)
            if not judge.evaluate('(e) => document.activeElement === e'):
                raise ValueError('Campo do magistrado não recebeu foco.')
            self.log('Juiz: foco confirmado.')
            etapa = 'digitação'
            if not official(page.url) or not judge.evaluate('(e) => e.isConnected && document.activeElement === e'):
                raise ValueError('Cadastro alterado antes da digitação.')
            judge.fill('', timeout=5000)
            judge.fill(name, timeout=5000)
            if judge.input_value() != name:
                raise ValueError('Texto de pesquisa não conferido após digitação.')
            self.log('Juiz: texto de pesquisa digitado e conferido.')
            etapa = 'opções'
            fr = page.frames[frame_index]
            options = fr.get_by_text(name, exact=True)
            visible = []
            for _ in range(20):
                self.verificar()
                if not official(page.url) or not official(fr.url):
                    raise ValueError('Página oficial não confirmada.')
                visible = [options.nth(i) for i in range(options.count()) if options.nth(i).is_visible()]
                if len(visible) == 1:
                    break
                page.wait_for_timeout(250)
            self.log(f'Juiz: opções com texto exato visíveis = {len(visible)}.')
            if len(visible) != 1:
                raise ValueError('Opção exata não identificada unicamente.')
            option = visible[0].element_handle(timeout=3000)
            if option is None:
                raise ValueError('Opção desapareceu.')
            evidence = option.evaluate('\n            e => {\n                const target=e.closest(\'[role="option"],[role="menuitem"],li,mat-option,ng-option,nb-option,ui-select-choice, .ng-option,.p-autocomplete-item,.p-dropdown-item,.ui-autocomplete-list-item,.ui-autocomplete-item,.mat-option,.mat-mdc-option,.select2-results__option\');\n                if (!target || target.closest(\'[aria-disabled="true"],[disabled]\')) return false;\n                if(target.matches(\'li\') && !target.closest(\'[role="listbox"],[role="menu"],[role="list"],.ui-autocomplete-panel,.p-autocomplete-panel,.dropdown-menu,.ng-dropdown-panel,.autocomplete,.mat-autocomplete-panel,.mat-mdc-autocomplete-panel\')) return false;\n                return true;\n            }\n            ')
            self.log('Juiz: estrutura de opção selecionável confirmada = ' + ('sim' if evidence else 'não') + '.')
            if not evidence:
                raise ValueError('Texto encontrado, mas estrutura de opção não confirmada. Não houve clique.')
            etapa = 'seleção'
            option.click(timeout=5000, trial=True)
            if not official(page.url) or not official(fr.url) or (not option.evaluate("(e, name) => e.isConnected && (e.textContent || '').replace(/\\s+/g,' ').trim() === name.replace(/\\s+/g,' ').trim()", name)):
                raise ValueError('Opção alterada antes do clique.')
            if not judge.evaluate('(e) => e.isConnected') or judge.input_value() != name:
                raise ValueError('Pesquisa do magistrado alterada antes da seleção.')
            option.click(timeout=5000)
            self.log('Juiz: clique na opção exata enviado uma única vez.')
            etapa = 'conferência'
            page.wait_for_timeout(700)
            if not official(page.url):
                raise ValueError('Página alterada após seleção.')
            retained = judge.evaluate('(e) => e.isConnected') and judge.input_value().strip() == name
            remaining = sum((options.nth(i).is_visible() for i in range(options.count())))
            self.log('Juiz: nome mantido após clique = ' + ('sim' if retained else 'não') + '.')
            if not retained or remaining:
                raise ValueError('Seleção não confirmada pelo DOM; confira manualmente.')
            self.log('Juiz: texto mantido e lista de opções fechada.')
            self.status.set('Seleção do magistrado conferida pelo DOM. Nenhuma minuta salva.')
            return page
        except Interrompido:
            raise
        except ValueError as exc:
            msg = 'Juiz: interrompido em ' + etapa + ' — ' + str(exc)
            self.log(msg)
            self.status.set(msg)
        except Exception as exc:
            msg = 'Juiz: falha em ' + etapa + ' — ' + type(exc).__name__
            self.log(msg)
            self.status.set(msg + '. Confira o cadastro; nenhum salvamento solicitado.')

    def test_all(self, finalize=False, report=None, password=None):
        self.verificar()
        etapa = 'início'
        completed = []
        try:
            selected = [v for n, v in self.rows if str(n) == self.chosen.get()]
            if len(selected) != 1:
                raise ValueError('Carregue a planilha e escolha uma linha válida.')
            v = selected[0]
            if finalize:
                from .rotinas import destino
                process = digits(v[1])
                if process in self.attempted or any((destino(v, folder).exists() for folder in ('Sem relacionamento', 'Com relacionamento'))):
                    raise ValueError('Processo já encaminhado nesta sessão ou PDF local existente; confira antes de repetir.')
            page = self.select_page()
            nova = page.get_by_role('button', name='Nova', exact=True)
            if nova.count() != 1 or not nova.is_visible() or (not nova.is_enabled()):
                raise ValueError('Inicie na lista de minutas para abrir um cadastro novo.')
            nova.click(timeout=5000)
            self.verificar()
            self.stage.set('Cadastro de minuta')
            etapa = 'Juiz solicitante'
            page = self.test_juiz()
            if page is None:
                raise ValueError('Pesquisa ou seleção do juiz não confirmada.')
            completed.append(etapa)

            def guard():
                self.verificar()
                if not official(page.url):
                    raise ValueError('Página oficial não confirmada.')
                save = page.get_by_role('button', name='Salvar', exact=True)
                if save.count() != 1 or not save.is_visible():
                    raise ValueError('Cadastro não confirmado.')

            def unique(loc):
                visible = [loc.nth(i) for i in range(loc.count()) if loc.nth(i).is_visible()]
                return visible[0] if len(visible) == 1 else None

            def field(labels):
                guard()
                candidates = []
                for loc in page.locator('input,textarea').all():
                    self.verificar()
                    if not loc.is_visible() or not loc.is_editable():
                        continue
                    if loc.evaluate('\n                    (e, labels) => {\n                        const n=s=>(s||"").normalize("NFD").replace(/[\\u0300-\\u036f]/g,"").toLowerCase().replace(/[*:]/g,"").replace(/\\s+/g," ").trim();\n                        const keys=labels.map(n);\n                        const direct=[e.getAttribute("placeholder"),e.getAttribute("aria-label"),e.getAttribute("title"),...Array.from(e.labels||[],x=>x.textContent)];\n                        const ids=(e.getAttribute("aria-labelledby")||"").split(/\\s+/);\n                        direct.push(...ids.map(id=>document.getElementById(id)?.textContent));\n                        if(direct.some(x=>keys.includes(n(x)))) return true;\n                        let p=e.parentElement;\n                        for(let d=0;p && d<4;d++,p=p.parentElement){\n                            if(p.querySelectorAll(\'input:not([type=hidden]),textarea\').length!==1) break;\n                            if(Array.from(p.querySelectorAll(\'label,span,strong,div\')).some(x=>x.children.length===0 && keys.includes(n(x.textContent)))) return true;\n                        }\n                        return false;\n                    }\n                    ', labels):
                        candidates.append(loc)
                base = 'html:nth-child(1) > body:nth-child(2) > *:nth-child(1) > *:nth-child(1) > *:nth-child(1) > *:nth-child(4) > *:nth-child(4) > div:nth-child(1) > div:nth-child(2) > '
                mapped = {'Nome do exequente': base + '*:nth-child(3) > *:nth-child(3) > div:nth-child(3) > div:nth-child(4) > *:nth-child(1) > div:nth-child(1) > div:nth-child(1) > div:nth-child(3) > input:nth-child(1)', 'CPF/CNPJ': base + 'div:nth-child(5) > *:nth-child(1) > *:nth-child(3) > div:nth-child(1) > div:nth-child(1) > div:nth-child(1) > div:nth-child(1) > *:nth-child(1) > div:nth-child(1) > div:nth-child(1) > div:nth-child(3) > input:nth-child(1)', 'Valor da CDA': base + 'div:nth-child(5) > *:nth-child(1) > *:nth-child(3) > div:nth-child(1) > div:nth-child(2) > div:nth-child(1) > div:nth-child(1) > *:nth-child(1) > div:nth-child(1) > div:nth-child(1) > div:nth-child(3) > div:nth-child(1) > input:nth-child(1)'}
                if not candidates and etapa in mapped:
                    ref = page.locator(mapped[etapa])
                    if ref.count() == 1 and ref.is_visible() and ref.is_editable() and ref.evaluate("e=>e.matches('input[type=text]')"):
                        raise ValueError('Campo sem identificação semântica; execução interrompida.')
                if len(candidates) != 1:
                    raise ValueError('Campo sem correspondência semântica única.')
                return candidates[0].element_handle(timeout=3000)

            def fill(labels, value, mode='text'):
                self.verificar()
                h = field(labels)
                guard()
                if h is None or not h.is_editable():
                    raise ValueError('Campo deixou de estar editável.')
                h.click(timeout=5000)
                if not h.evaluate('(e) => e.isConnected && document.activeElement===e'):
                    raise ValueError('Foco não confirmado.')
                h.fill('', timeout=5000)
                h.fill(value, timeout=5000)
                actual = h.input_value()
                if mode == 'digits':
                    ok = digits(actual) == digits(value)
                elif mode == 'money':
                    try:
                        ok = parse_money(actual) == parse_money(value)
                    except Interrompido:
                        raise
                    except Exception:
                        ok = False
                else:
                    ok = actual.strip() == value.strip()
                if not ok:
                    raise ValueError('Valor após digitação não corresponde à planilha.')
                self.log(etapa + ': preenchido e conferido.')

            def choose(labels, value, code=False):
                self.verificar()
                import re
                guard()
                base = 'html:nth-child(1) > body:nth-child(2) > *:nth-child(1) > *:nth-child(1) > *:nth-child(1) > *:nth-child(4) > *:nth-child(4) > div:nth-child(1) > div:nth-child(2) > *:nth-child(3) > *:nth-child(3) > '
                paths = {'Vara/Juízo': base + 'div:nth-child(1) > div:nth-child(3) > *:nth-child(2) > *:nth-child(1) > div:nth-child(1) > div:nth-child(1) > div:nth-child(1) > *:nth-child(1)', 'Natureza da ação': base + 'div:nth-child(3) > div:nth-child(2) > *:nth-child(1) > div:nth-child(1) > div:nth-child(1) > div:nth-child(1) > *:nth-child(1)'}
                ref = page.locator(paths[etapa])
                if ref.count() != 1 or not ref.is_visible() or (not ref.is_enabled()):
                    raise ValueError('Controle mapeado indisponível.')
                trigger = ref.element_handle(timeout=3000)
                if not trigger.evaluate("e=>!e.matches('input,textarea,[disabled],[aria-disabled=true]') && e.matches('select,button,[role=combobox],[role=button],[aria-haspopup],mat-select,ng-select,.ui-dropdown,.p-dropdown,.select2-selection,.ui-select-match,.ui-selectmenu-button')"):
                    raise ValueError('Tipo do controle mapeado mudou.')
                before = [x.element_handle(timeout=2000) for x in page.locator('input[type=text],input[type=search],input:not([type])').all() if x.is_visible() and x.is_editable()]
                option_selector = '[role=option],[role=menuitem],mat-option,ng-option,.ng-option,.ui-dropdown-item,.p-dropdown-item,.ui-autocomplete-list-item,.select2-results__option,.mat-mdc-option'
                previous = [x.element_handle(timeout=2000) for x in page.locator(option_selector).all() if x.is_visible()]
                trigger.click(timeout=5000)
                self.log(etapa + ': seletor mapeado aberto.')

                def new_element(h, old):
                    return h is not None and (not any((p is not None and h.evaluate('(e,o)=>e===o', p) for p in old)))
                if code:
                    self.log(etapa + ': aguardando pesquisa no painel.')
                    search_path = 'html:nth-child(1) > body:nth-child(2) > div:nth-child(12) > div:nth-child(2) > div:nth-child(1) > div:nth-child(1) > div:nth-child(1) > *:nth-child(1) > span:nth-child(1) > *:nth-child(1) > div:nth-child(2) > input:nth-child(1)'
                    search_js = '\n                    (path) => {\n                        const visible=e=>{const r=e.getBoundingClientRect();return !!(r.width&&r.height)&&getComputedStyle(e).visibility!=="hidden"&&!e.disabled&&!e.readOnly;};\n                        const usable=e=>e && e.matches(\'input[type=text],input[type=search],input:not([type])\')&&visible(e);\n                        const mapped=document.querySelectorAll(path);\n                        if(mapped.length===1&&usable(mapped[0])) return mapped[0];\n                        const active=document.activeElement;\n                        const popup=\'[role=listbox],[role=dialog],[aria-modal=true],.ui-dropdown-panel,.p-dropdown-panel,.ui-select-container,.select2-dropdown,.ng-dropdown-panel,body > div:nth-child(12)\';\n                        if(usable(active)&&active.closest(popup)) return active;\n                        const items=Array.from(document.querySelectorAll(\'input\')).filter(e=>usable(e)&&e.closest(popup));\n                        return items.length===1?items[0]:null;\n                    }\n                    '
                    search = None
                    for _ in range(20):
                        self.verificar()
                        guard()
                        handle = page.evaluate_handle(search_js, search_path)
                        search = handle.as_element()
                        if search is not None:
                            break
                        handle.dispose()
                        page.wait_for_timeout(200)
                    if search is not None:
                        self.log(etapa + ': pesquisa localizada no painel.')
                        search.evaluate('(e)=>e.focus()')
                        if not search.evaluate('(e)=>e.isConnected && document.activeElement===e'):
                            raise ValueError('Pesquisa não recebeu foco.')
                        self.log(etapa + ': foco da pesquisa confirmado.')
                        guard()
                        page.wait_for_timeout(1000)
                        for attempt in range(3):
                            self.verificar()
                            guard()
                            current = page.evaluate_handle(search_js, search_path).as_element()
                            if current is None:
                                raise ValueError('Pesquisa deixou de estar disponível.')
                            search = current
                            search.evaluate('(e)=>e.focus()')
                            if not search.evaluate('(e)=>e.isConnected && document.activeElement===e'):
                                raise ValueError('Foco da pesquisa perdido.')
                            search.press('Control+a', timeout=2500)
                            search.press('Backspace', timeout=2500)
                            page.wait_for_timeout(500)
                            if not search.evaluate('(e)=>e.isConnected && document.activeElement===e') or search.input_value(timeout=2500) != '':
                                raise ValueError('Pesquisa não ficou vazia e focada.')
                            prefix = ''
                            matched = True
                            for digit in value:
                                self.verificar()
                                guard()
                                if not search.evaluate('(e)=>e.isConnected && document.activeElement===e'):
                                    matched = False
                                    break
                                page.keyboard.type(digit)
                                prefix += digit
                                page.wait_for_timeout(350)
                                current = page.evaluate_handle(search_js, search_path).as_element()
                                if current is None:
                                    matched = False
                                    break
                                search = current
                                if search.input_value(timeout=2500) != prefix:
                                    matched = False
                                    break
                            if matched and search.input_value(timeout=2500) == value:
                                page.wait_for_timeout(600)
                                current = page.evaluate_handle(search_js, search_path).as_element()
                                if current is not None and current.input_value(timeout=2500) == value:
                                    search = current
                                    break
                            self.log(etapa + ': digitação incompleta; nova tentativa ' + str(attempt + 1) + ' de 3.')
                            page.wait_for_timeout(800)
                        else:
                            raise ValueError('Código completo não confirmado após três tentativas.')
                        self.log(etapa + ': código digitado e conferido.')
                    else:
                        raise ValueError('Pesquisa da Vara não identificada.')
                pattern = re.compile('^\\s*' + re.escape(value) + ('(?:\\s*[-–—]\\s*.+)?\\s*$' if code else '\\s*$'), re.I)
                found = []
                for _ in range(30):
                    self.verificar()
                    guard()
                    batch = page.evaluate_handle('\n                    ([selector,pattern])=>{\n                        const re=new RegExp(pattern,"i");\n                        return Array.from(document.querySelectorAll(selector)).filter(e=>{\n                            const r=e.getBoundingClientRect();\n                            return !!(r.width&&r.height)&&getComputedStyle(e).visibility!=="hidden"&&!e.closest(\'[disabled],[aria-disabled=true]\')&&re.test((e.innerText||"").replace(/\\s+/g," ").trim());\n                        });\n                    }\n                    ', [option_selector, pattern.pattern])
                    found = [h.as_element() for k, h in batch.get_properties().items() if k.isdigit() and h.as_element() is not None]
                    found = [h for h in found if new_element(h, previous)]
                    if len(found) > 1:
                        raise ValueError('Mais de uma opção corresponde ao valor esperado.')
                    if len(found) == 1:
                        break
                    page.wait_for_timeout(250)
                self.log(etapa + ': opções correspondentes = ' + str(len(found)) + '.')
                if len(found) != 1:
                    raise ValueError('Opção exata não encontrada na lista recém-aberta.')
                h = found[0]
                guard()
                if not h.is_visible() or not h.is_enabled() or (not pattern.fullmatch(' '.join(h.inner_text().split()))):
                    raise ValueError('Opção alterada antes do clique.')
                h.click(timeout=5000)
                page.wait_for_timeout(400)
                guard()
                if h.evaluate('(e)=>e.isConnected && !!(e.getBoundingClientRect().width && e.getBoundingClientRect().height)'):
                    raise ValueError('Lista continua aberta.')
                selected = ref.inner_text().strip() if ref.count() == 1 else ''
                if not pattern.fullmatch(' '.join(selected.split())):
                    raise ValueError('Clique enviado, mas texto selecionado não confirmado no controle.')
                self.log(etapa + ': seleção conferida.')

            def run(label, fn):
                nonlocal etapa
                etapa = label
                self.log('Teste integrado: ' + label)
                fn()
                completed.append(label)
            run('Vara/Juízo', lambda: choose(['Vara/Juízo', 'Vara', 'Juízo'], '76834', True))
            run('Número do processo', lambda: fill(['Número do processo'], digits(v[1]), 'digits'))
            run('Natureza da ação', lambda: choose(['Natureza da ação', 'Natureza'], 'Execução fiscal'))
            run('Nome do exequente', lambda: fill(['Nome do exequente', 'Exequente', 'Nome do autor/exequente da ação', 'Nome do autor/exequente', 'Nome do exequente da ação', 'Nome do autor da ação'], v[2].strip()))
            run('CPF/CNPJ', lambda: fill(['CPF/CNPJ', 'CPF ou CNPJ', 'Documento do executado', 'CPF/CNPJ do réu/executado', 'CPF/CNPJ do executado', 'CPF/CNPJ do réu', 'CPF ou CNPJ do réu/executado'], documento_minutar(v[4]), 'digits'))

            def close_known_notice(phrase):
                import re
                pattern = re.compile('^\\s*' + re.escape(phrase.rstrip('.')) + '\\.?\\s*$', re.I)
                for _ in range(10):
                    self.verificar()
                    guard()
                    notices = [x for x in page.get_by_text(pattern).all() if x.is_visible()]
                    if len(notices) > 1:
                        raise ValueError('Aviso conhecido ambíguo.')
                    if notices:
                        h = notices[0].element_handle(timeout=2000)
                        button = h.evaluate_handle("\n                        e=>{\n                            let p=e.parentElement;\n                            for(let i=0;p&&i<5;i++,p=p.parentElement){\n                                if(p===document.body||p===document.documentElement) break;\n                                const bs=Array.from(p.querySelectorAll('button,[role=button]')).filter(b=>{const r=b.getBoundingClientRect();return r.width&&r.height&&!b.disabled&&!b.closest('[aria-disabled=true]');});\n                                if(bs.length===1 && /^\\s*ok\\s*$/i.test(bs[0].innerText||bs[0].getAttribute('aria-label')||'')) return bs[0];\n                                if(bs.length>1) break;\n                            }\n                            return null;\n                        }\n                        ").as_element()
                        if button is None:
                            raise ValueError('OK do aviso específico não identificado.')
                        guard()
                        button.click(timeout=5000)
                        page.wait_for_timeout(400)
                        if any((x.is_visible() for x in page.get_by_text(pattern).all())):
                            raise ValueError('Aviso específico continua aberto.')
                        self.log('Aviso conhecido fechado pelo OK.')
                        return
                    page.wait_for_timeout(200)
            etapa = 'Incluir executado'
            guard()
            btn = unique(page.get_by_role('button', name='Incluir', exact=True))
            if btn is None:
                path = 'html:nth-child(1) > body:nth-child(2) > *:nth-child(1) > *:nth-child(1) > *:nth-child(1) > *:nth-child(4) > *:nth-child(4) > div:nth-child(1) > div:nth-child(2) > div:nth-child(5) > *:nth-child(1) > *:nth-child(3) > div:nth-child(1) > div:nth-child(1) > div:nth-child(1) > div:nth-child(2) > button:nth-child(1)'
                ref = page.locator(path)
                if ref.count() == 1 and ref.is_visible() and ref.is_enabled():
                    h = ref.element_handle(timeout=3000)
                    cpf_path = path.rsplit(' > div:nth-child(2) > button:nth-child(1)', 1)[0] + ' > div:nth-child(1) > *:nth-child(1) > div:nth-child(1) > div:nth-child(1) > div:nth-child(3) > input:nth-child(1)'
                    cpf = page.locator(cpf_path)
                    if cpf.count() != 1 or not cpf.is_visible() or digits(cpf.input_value()) != documento_minutar(v[4]):
                        raise ValueError('CPF/CNPJ adjacente ao botão Incluir não conferido.')
                    anchor = cpf.element_handle(timeout=3000)
                    if h is None or not h.evaluate("(e,a)=>{const x=e.getBoundingClientRect(),y=a.getBoundingClientRect();return e.isConnected&&a.isConnected&&e.matches('button')&&x.left>=y.right-20&&Math.abs((x.top+x.bottom-y.top-y.bottom)/2)<Math.max(40,y.height)&&!e.closest('[disabled],[aria-disabled=true]');}", anchor):
                        raise ValueError('Botão Incluir mapeado não está ao lado do CPF/CNPJ.')
                    btn = h
                    self.log('Incluir: referência estrutural validada e CPF/CNPJ adjacente conferido.')
            if btn is None or not btn.is_enabled():
                raise ValueError('Botão Incluir não confirmado.')
            guard()
            btn.click(timeout=5000)
            self.log('Incluir: clique único enviado; consulta do executado.')
            page.wait_for_timeout(700)
            close_known_notice('O CPF/CNPJ informado não está com situação cadastral regular/ativo na Receita Federal.')
            dialogs = page.locator('[role=dialog],[aria-modal=true]')
            if any((x.is_visible() for x in dialogs.all())):
                raise ValueError('Janela de diálogo após Incluir: confira manualmente.')
            run('Valor da CDA', lambda: fill(['Valor da CDA', 'Valor aplicado a todos os réus/executados', 'Valor aplicado a todos os réus/executados (R$)'], format(parse_money(v[5]), '.2f').replace('.', ','), 'money'))
            etapa = 'Aplicar valor da CDA'
            guard()
            amount = parse_money(v[5])
            base = 'html:nth-child(1) > body:nth-child(2) > *:nth-child(1) > *:nth-child(1) > *:nth-child(1) > *:nth-child(4) > *:nth-child(4) > div:nth-child(1) > div:nth-child(2) > div:nth-child(5) > *:nth-child(1) > *:nth-child(3) > div:nth-child(1) > div:nth-child(2) > div:nth-child(1) > '
            amount_ref = page.locator(base + 'div:nth-child(1) > *:nth-child(1) > div:nth-child(1) > div:nth-child(1) > div:nth-child(3) > div:nth-child(1) > input:nth-child(1)')
            apply_ref = page.locator(base + 'div:nth-child(2) > div:nth-child(1) > button:nth-child(1)')
            if amount_ref.count() != 1 or not amount_ref.is_visible() or parse_money(amount_ref.input_value()) != amount:
                raise ValueError('Valor global não confirmado antes de Aplicar.')
            if apply_ref.count() != 1 or not apply_ref.is_visible() or (not apply_ref.is_enabled()):
                raise ValueError('Botão Aplicar mapeado indisponível.')
            h = apply_ref.element_handle(timeout=3000)
            anchor = amount_ref.element_handle(timeout=3000)
            if not h.evaluate("(e,a)=>{const x=e.getBoundingClientRect(),y=a.getBoundingClientRect();return e.matches('button')&&x.left>=y.right-20&&Math.abs((x.top+x.bottom-y.top-y.bottom)/2)<Math.max(40,y.height)&&!e.closest('[disabled],[aria-disabled=true]');}", anchor):
                raise ValueError('Botão não está ao lado do campo de valor.')
            guard()
            if not h.evaluate('(e)=>e.isConnected') or not anchor.evaluate('(e)=>e.isConnected') or (not h.is_enabled()) or (parse_money(anchor.input_value()) != amount):
                raise ValueError('Campo ou botão alterado antes de Aplicar.')
            h.click(timeout=5000)
            self.log('Aplicar: clique único enviado.')
            close_known_notice('Ordem transformada em solidária.')
            if any((x.is_visible() for x in dialogs.all())):
                raise ValueError('Janela de diálogo após Aplicar: confira manualmente.')
            completed.append(etapa)
            etapa = 'Conferência do executado e relacionamentos'
            from .grade import classify
            result = None
            reason = 'grade ainda indisponível'
            for _ in range(25):
                self.verificar()
                guard()
                from .grade import read_tables
                tables = read_tables(page)
                result, reason = classify(tables, v[4], v[3],raiz_cnpj=True)
                if result is not None:
                    break
                page.wait_for_timeout(300)
            if result is None:
                raise ValueError('Leitura da grade inconclusiva: ' + reason)
            self.log('Grade: similaridade do nome = ' + format(result['score'], '.2%') + ' (exigido: superior a 75%).')
            if result['outcome'] != 'NOME DIVERGENTE':
                self.log('Grade: Relacionamentos=' + str(result['relacionamentos']) + '; Atingidas=' + str(result['atingidas']) + '.')
            self.log('Classificação de teste: ' + result['outcome'] + '.')
            completed.append(etapa)
            if finalize:
                etapa = 'Encaminhamento da rotina'
                from .rotinas import execute
                self.attempted.add(digits(v[1]))
                outcome = execute(page, v, result, official, self.log, report, password)
                from .rotinas import return_to_list
                return_to_list(page, official, self.log, result['outcome'])
                completed.append(etapa)
                self.status.set(outcome)
                self.log('Encaminhamento: ' + outcome + '.')
                return True
            else:
                self.status.set('Teste concluído: ' + result['outcome'] + '. Não foi salvo, protocolado ou gerado PDF.')
        except Interrompido:
            raise
        except ValueError as exc:
            self.log('Teste integrado: interrompido em ' + etapa + ' — ' + str(exc))
            self.status.set('Interrompido em ' + etapa + '. Confira o cadastro; não repita sobre a mesma minuta.')
        except Exception as exc:
            self.log('Teste integrado: falha em ' + etapa + ' — ' + type(exc).__name__)
            self.status.set('Falha em ' + etapa + '. Confira o cadastro.')
        finally:
            self.log('Teste integrado: etapas concluídas: ' + (', '.join(completed) if completed else 'nenhuma') + '.')
