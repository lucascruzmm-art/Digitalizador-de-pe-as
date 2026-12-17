"""ROB-STJ2 0.15.0: diagnóstico DOM, sem operações judiciais."""
import tkinter as tk
from tkinter import ttk, messagebox
from pathlib import Path
from tkinter import filedialog
from planilha import HEADERS, read_sheet, digits, parse_money
import json
from datetime import datetime
from urllib.parse import urlsplit

URL = "https://sisbajud.cnj.jus.br/"
HOST = "sisbajud.cnj.jus.br"
LABELS = ("Nova","+ Nova","Minuta","Minutas","Menu","Cadastro de minuta",
          "Juiz solicitante","Magistrado","Juiz","Vara/Juízo","Vara","Juízo","Número do processo","Processo","Número do Processo",
          "Natureza da ação","Natureza","Nome do exequente","Exequente","CPF/CNPJ","CPF ou CNPJ","Documento do executado","Réu/Executado","Executado",
          "Incluir","Valor da CDA","Valor","Valor a bloquear","Aplicar","Salvar","Relacionamentos","Atingidas",
          "Ações","Gerar certidão de impossibilidade de protocolo","Protocolar",
          "Senha","Confirmar","Cancelar","Gerar Recibo",
          "Dados da Minuta de Bloqueio de Valores","Dados da Ordem Judicial de Bloqueio de Valores")
ROLES=("button","link","textbox","combobox","columnheader","heading","menuitem","spinbutton","tab")
STAGES=("Lista de minutas","Cadastro de minuta","Grade do executado","Detalhe da minuta","Ordem judicial","Outro")
def official(url):
    u=urlsplit(url)
    return u.scheme=="https" and u.hostname==HOST and u.port in (None,443)
def map_page(page):
    if not official(page.url):
        raise ValueError("Abra a página oficial do SISBAJUD após autenticar.")
    results=[]
    for i,frame in enumerate(page.frames):
        if not official(frame.url):
            continue
        for label in LABELS:
            for role in ROLES:
                locator=frame.get_by_role(role,name=label,exact=True)
                count=locator.count()
                if count:
                    results.append(dict(frame=i,metodo="role",role=role,rotulo=label,total=count,
                                        visiveis=sum(locator.nth(n).is_visible() for n in range(count))))
            locator=frame.get_by_label(label,exact=True)
            count=locator.count()
            if count:
                results.append(dict(frame=i,metodo="label",rotulo=label,total=count,
                                    visiveis=sum(locator.nth(n).is_visible() for n in range(count))))
        # Structural information only, no IDs, names, values, raw HTML or URLs.
        counts={}
        for selector in ("button","input","select","textarea","table","[role=grid]","[role=dialog]","input[type=password]"):
            counts[selector]=frame.locator(selector).count()
        results.append(dict(frame=i,contagem=counts))
        # Only predefined generic terms and structural positions leave the DOM.
        # Never export arbitrary attributes, field values or text.
        if counts["input"] or counts["select"] or counts["textarea"]:
            fields=frame.locator("input,select,textarea").evaluate_all(r"""
            (elements, labels) => {
                const normalize = s => (s || "").normalize("NFD")
                    .replace(/[\u0300-\u036f]/g,"").toLowerCase()
                    .replace(/\s+/g," ").trim();
                const safe = s => labels.filter(l => normalize(s) === normalize(l));
                const types = ["text","search","number","tel","email","date","checkbox","radio","hidden","password","button","submit"];
                return elements.map((el,index) => {
                    const type=el.type || "";
                    if (type==="hidden" || type==="password") return null;
                    const rect=el.getBoundingClientRect();
                    const visible=!!(rect.width && rect.height && getComputedStyle(el).visibility!=="hidden");
                    const direct=[el.getAttribute("placeholder"),el.getAttribute("aria-label"),
                        el.getAttribute("title"),...Array.from(el.labels || [], l=>l.textContent)];
                    const nearby=[];
                    let parent=el.parentElement;
                    for(let depth=1;parent && depth<=4;depth++,parent=parent.parentElement){
                        if(parent.querySelectorAll("input,select,textarea").length>4) break;
                        const hints=Array.from(parent.querySelectorAll("label,span,div,strong"))
                            .filter(x=>x.children.length===0)
                            .flatMap(x=>safe(x.textContent));
                        if(hints.length) nearby.push({nivel:depth,rotulos:[...new Set(hints)]});
                    }
                    return {indice:index,tag:el.tagName.toLowerCase(),
                        tipo:types.includes(type)?type:"outro",
                        visivel:visible,habilitado:!el.disabled,somente_leitura:!!el.readOnly,
                        rotulos:[...new Set(direct.flatMap(safe))],proximos:nearby};
                }).filter(Boolean);
            }
            """, list(LABELS))
            results.append(dict(frame=i,campos=fields))

    if not official(page.url):
        raise ValueError("Página mudou durante o diagnóstico.")
    return results

BG="#101216"
PANEL="#1B1E24"
FG="#F4F4F4"
MUTED="#B3B3B3"
ACCENT="#D8B56A"
LINE="#353942"

def aplicar_tema(root):
    root.configure(bg=BG)
    root.option_add("*Font", ("Segoe UI",10))
    style=ttk.Style(root)
    style.theme_use("clam")
    style.configure(".",background=BG,foreground=FG,font=("Segoe UI",10))
    style.configure("TFrame",background=BG)
    style.configure("Panel.TFrame",background=PANEL)
    style.configure("TLabel",background=BG,foreground=FG)
    style.configure("Muted.TLabel",foreground=MUTED)
    style.configure("Title.TLabel",font=("Segoe UI",24,"bold"),foreground=FG)
    style.configure("Accent.TLabel",foreground=ACCENT,font=("Segoe UI",10,"bold"))
    style.configure("Panel.TLabel",background=PANEL,foreground=FG)
    style.configure("Metric.TLabel",background=PANEL,foreground=ACCENT,font=("Segoe UI",20,"bold"))
    style.configure("TNotebook",background=BG,borderwidth=0,tabmargins=(0,0,0,8))
    style.configure("TNotebook.Tab",background=PANEL,foreground=MUTED,padding=(22,12),borderwidth=0)
    style.map("TNotebook.Tab",background=[("selected",LINE),("active",PANEL)],foreground=[("selected",ACCENT)])
    style.configure("TButton",background=PANEL,foreground=FG,bordercolor=LINE,lightcolor=PANEL,darkcolor=PANEL,padding=(12,7),relief="flat")
    style.map("TButton",background=[("active",LINE),("pressed",LINE)])
    style.configure("Primary.TButton",background=ACCENT,foreground=BG,font=("Segoe UI",10,"bold"),padding=(18,10))
    style.map("Primary.TButton",background=[("active","#E8CB89"),("pressed","#BFA05D")],foreground=[("active",BG)])
    style.configure("Compact.TButton",padding=(10,3))
    style.configure("Stop.TButton",foreground="#FF9292",background=PANEL)
    style.configure("Treeview",background=PANEL,fieldbackground=PANEL,foreground=FG,rowheight=30,borderwidth=0)
    style.configure("Treeview.Heading",background="#262A32",foreground=ACCENT,font=("Segoe UI",10,"bold"),padding=(5,8))
    style.map("Treeview",background=[("selected",ACCENT)],foreground=[("selected",BG)])
    style.configure("TCombobox",fieldbackground=PANEL,background=LINE,foreground=FG,arrowcolor=ACCENT,padding=5)
    style.map("TCombobox",fieldbackground=[("readonly",PANEL)],foreground=[("readonly",FG)],selectbackground=[("readonly",PANEL)],selectforeground=[("readonly",FG)])
    style.configure("TScrollbar",background=LINE,troughcolor=BG,arrowcolor=MUTED,bordercolor=BG)
    root.option_add("*TCombobox*Listbox.background",PANEL)
    root.option_add("*TCombobox*Listbox.foreground",FG)
    root.option_add("*TCombobox*Listbox.selectBackground",ACCENT)
    root.option_add("*TCombobox*Listbox.selectForeground",BG)

def main():
    root=tk.Tk()
    root.title("ROB-STJ2 | 0.15.0 experimental")
    root.geometry("1200x690")
    root.minsize(950,580)
    aplicar_tema(root)
    header=ttk.Frame(root,padding=(24,16))
    header.pack(fill="x")
    ttk.Label(header,text="ROB-STJ2",style="Title.TLabel").pack(side="left")
    ttk.Label(header,text="  |  AUTOMAÇÃO JUDICIAL",style="Accent.TLabel").pack(side="left",padx=8)
    ttk.Label(header,text="v0.15.0  •  SISBAJUD",style="Muted.TLabel").pack(side="right")
    tk.Frame(root,bg=ACCENT,height=1).pack(fill="x",padx=22)
    cred=ttk.Frame(root,padding=(24,4))
    cred.pack(fill="x")
    senha_protocolo=tk.StringVar()
    ttk.Label(cred,text="Senha para protocolar",style="Accent.TLabel").pack(side="left",padx=(0,12))
    tk.Entry(cred,textvariable=senha_protocolo,show="•",width=28,bg=PANEL,fg=FG,insertbackground=FG,exportselection=False).pack(side="left",ipady=6)
    ttk.Button(cred,text="Limpar",style="Compact.TButton",command=lambda:senha_protocolo.set("")).pack(side="left",padx=8)
    ttk.Label(cred,text="Somente em memória • não gravada em disco",style="Muted.TLabel").pack(side="left")
    tabs=ttk.Notebook(root)
    tabs.pack(fill="both",expand=True,padx=22,pady=12)
    sheet=ttk.Frame(tabs,padding=12)
    mapping=ttk.Frame(tabs,padding=12)
    frame=ttk.Frame(tabs,padding=12)
    tabs.add(sheet,text="Planilha")
    tabs.add(mapping,text="Mapeamento DOM")
    tabs.add(frame,text="Iniciar testes")
    session={"pw":None,"browser":None,"context":None}
    status=tk.StringVar(value="Abra o Edge por este aplicativo e faça login manualmente.")
    stage=tk.StringVar(value=STAGES[0])
    output=tk.Text(frame,wrap="word",height=18,bg="#1b1e24",fg="#f4f4f4")
    def log(msg):
        output.insert("end",msg+"\n")
        output.see("end")
    def close_browser():
        for key in ("context","browser","pw"):
            obj=session[key]
            session[key]=None
            if obj is not None:
                try:
                    obj.stop() if key=="pw" else obj.close()
                except Exception:
                    pass
        status.set("Sessão encerrada.")
    def launch():
        if session["browser"] is not None:
            status.set("Edge já aberto por esta aplicação.")
            return
        try:
            from playwright.sync_api import sync_playwright
            session["pw"]=sync_playwright().start()
            session["browser"]=session["pw"].chromium.launch(channel="msedge",headless=False)
            session["context"]=session["browser"].new_context(accept_downloads=True)
            page=session["context"].new_page()
            page.goto(URL,wait_until="domcontentloaded",timeout=30000)
            status.set("Edge aberto. Faça login manualmente e navegue até a tela desejada.")
        except Exception as exc:
            close_browser()
            log("Falha ao abrir Edge: "+type(exc).__name__)
            status.set("Verifique instalação do Edge, Playwright e políticas do Tribunal.")
    def select_page():
        ctx=session["context"]
        if ctx is None:
            raise ValueError("Abra o Edge primeiro.")
        # Pump pending browser events after manual login in another window.
        ctx.pages[0].wait_for_timeout(200) if ctx.pages else None
        all_pages=[p for p in ctx.pages if not p.is_closed()]
        pages=[p for p in all_pages if official(p.url)]
        log(f"Abas abertas: {len(all_pages)} | Abas SISBAJUD reconhecidas: {len(pages)}")
        for i,p in enumerate(all_pages,1):
            host=urlsplit(p.url).hostname or "(sem domínio)"
            log(f"Aba {i}: {host}")
        if not pages:
            raise ValueError("Nenhuma aba oficial reconhecida. Conclua o login no Edge aberto pelo robô e confira os domínios no registro.")
        if len(pages)>1:
            # An active tab is normally the only visible document.
            visible=[]
            for p in pages:
                try:
                    if p.evaluate("document.visibilityState === 'visible'"):
                        visible.append(p)
                except Exception:
                    continue
            if len(visible)!=1:
                raise ValueError("Mais de uma aba oficial encontrada. Deixe apenas a aba que deseja mapear.")
            page=visible[0]
        else:
            page=pages[0]
        return page
    def test_nova():
        try:
            page=select_page()
            target=page.get_by_role("button",name="Nova",exact=True)
            if target.count()!=1 or not target.is_visible() or not target.is_enabled():
                raise ValueError("Botão Nova não identificado unicamente, visível e habilitado.")
            if not official(page.url):
                raise ValueError("Página oficial não confirmada.")
            target.click(timeout=5000,trial=True)
            if not official(page.url) or target.count()!=1:
                raise ValueError("Tela alterada antes do clique.")
            target.click(timeout=5000)
            log("Nova: clique enviado uma única vez pelo Playwright.")
            stage.set("Cadastro de minuta")
            status.set("Confira a abertura do cadastro vazio e clique em Mapear tela atual.")
        except ValueError as exc:
            status.set(str(exc))
        except Exception as exc:
            log("Teste Nova interrompido: "+type(exc).__name__)
            status.set("Confira a tela antes de repetir o teste; nenhum preenchimento realizado.")
    # Manual focus identification: the operator clicks the empty field in Edge,
    # then returns here without changing the focused DOM element.
    field_names=("Juiz solicitante","Vara/Juízo","Número do processo","Natureza da ação",
                 "Nome do exequente","CPF/CNPJ","Valor da CDA")
    field_name=tk.StringVar(value=field_names[0])
    def identify_field():
        # Arm the capture first. A new trusted click in the browser is required.
        # No reliance on document.activeElement from an earlier operation.
        selected=field_name.get()
        page=None
        armed=[]
        try:
            page=select_page()
            if page.get_by_role("button",name="Salvar",exact=True).count()!=1:
                raise ValueError("Abra o cadastro antes de identificar um campo.")
            for i,fr in enumerate(page.frames):
                if not official(fr.url):
                    continue
                fr.evaluate(r"""
                () => {
                    if(window.__robFieldCaptureCleanup) window.__robFieldCaptureCleanup();
                    window.__robFieldCaptureResult=null;
                    const norm=s=>(s||"").normalize("NFD").replace(/[\u0300-\u036f]/g,"").toLowerCase().replace(/[*:]/g,"").replace(/\s+/g," ").trim();
                    const groups={
                        "Juiz solicitante":["Juiz solicitante","Magistrado","Juiz"],
                        "Vara/Juízo":["Vara/Juízo","Vara","Juízo"],
                        "Número do processo":["Número do processo"],
                        "Natureza da ação":["Natureza da ação","Natureza"],
                        "Nome do exequente":["Nome do exequente","Exequente"],
                        "CPF/CNPJ":["CPF/CNPJ","CPF ou CNPJ","Documento do executado"],
                        "Valor da CDA":["Valor da CDA","Valor a bloquear","Valor"]
                    };
                    function capture(ev){
                        if(!ev.isTrusted || window.__robFieldCaptureResult) return;
                        const raw=ev.target;
                        if(!raw || !raw.closest) return;
                        const e=raw.closest('input,select,textarea,[role="combobox"],button,[role="button"],[aria-haspopup],mat-select,ng-select,.ui-dropdown,.p-dropdown,.select2-selection,.ui-select-match,.ui-selectmenu-button');
                        if(!e || ["hidden","password"].includes(e.type)) return;
                        const rect=e.getBoundingClientRect();
                        if(!rect.width || !rect.height) return;
                        const list=Array.from(document.querySelectorAll('input,select,textarea,[role="combobox"],button,[role="button"],[aria-haspopup],mat-select,ng-select,.ui-dropdown,.p-dropdown,.select2-selection,.ui-select-match,.ui-selectmenu-button'));
                        const path=[];
                        const tags=["html","body","main","header","footer","nav","article","aside","input","select","textarea","div","span","label","form","section","fieldset","td","tr","tbody","table","button","li","ul","p"];
                        let node=e;
                        while(node && path.length<80){
                            const siblings=node.parentElement?Array.from(node.parentElement.children):[node];
                            const t=node.tagName.toLowerCase();
                            path.unshift((tags.includes(t)?t:"*")+":nth-child("+(siblings.indexOf(node)+1)+")");
                            node=node.parentElement;
                        }
                        const selector=path.join(" > ");
                        const found=document.querySelectorAll(selector);
                        const direct=[e.getAttribute("placeholder"),e.getAttribute("aria-label"),e.getAttribute("title"),...Array.from(e.labels||[],x=>x.textContent)];
                        const evidence=Object.entries(groups).filter(([_,values])=>direct.some(x=>values.some(v=>norm(x)===norm(v)))).map(([key])=>key);
                        window.__robFieldCaptureResult={indice:list.indexOf(e),tag:tags.includes(e.tagName.toLowerCase())?e.tagName.toLowerCase():"outro",tipo:["text","search","number","tel","radio","checkbox",""].includes(e.type||"")?(e.type||""):"outro",caminho:selector,unico:found.length===1 && found[0]===e,rotulos_confirmados:evidence,visivel:true,habilitado:!e.disabled,somente_leitura:!!e.readOnly};
                        cleanup();
                    }
                    function cleanup(){document.removeEventListener("click",capture,true);window.__robFieldCaptureCleanup=null;}
                    window.__robFieldCaptureCleanup=cleanup;
                    document.addEventListener("click",capture,true);
                }
                """)
                armed.append((i,fr))
            status.set("Clique agora no campo "+selected+" no Edge. A captura aguarda até 20 segundos.")
            log("Captura armada: "+selected+". Clique no campo no navegador.")
            root.update_idletasks()
            page.bring_to_front()
            matches=[]
            for _ in range(80):
                if not official(page.url):
                    raise ValueError("Página oficial não confirmada.")
                for i,fr in armed:
                    if official(fr.url):
                        item=fr.evaluate("() => window.__robFieldCaptureResult || null")
                        if item:
                            matches.append(dict(frame=i,**item))
                if matches:
                    break
                page.wait_for_timeout(250)
            if len(matches)!=1 or not matches[0]["unico"]:
                raise ValueError("Nenhum clique único em um campo foi capturado. Tente novamente.")
            item=matches[0]
            evidence=item["rotulos_confirmados"]
            if evidence and evidence!=[selected]:
                raise ValueError("Rótulo incompatível com o campo escolhido: captura rejeitada.")
            folder=Path(__file__).resolve().parent/"Mapeamentos"
            folder.mkdir(exist_ok=True)
            path=folder/"Campos_identificados_v0102.json"
            data=json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"versao":"0.15.0","campos":{}}
            if any(k!=selected and v["frame"]==item["frame"] and v["caminho"]==item["caminho"] for k,v in data["campos"].items()):
                raise ValueError("Elemento já associado a outro campo: captura rejeitada.")
            data["campos"][selected]=item
            path.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding="utf-8")
            log("Captura por clique registrada: "+selected+" | "+json.dumps(item,ensure_ascii=False))
            status.set("Referência salva. Selecione o próximo campo e arme nova captura.")
        except ValueError as exc:
            log("Captura: "+str(exc))
            status.set(str(exc))
        except Exception as exc:
            log("Captura interrompida: "+type(exc).__name__)
            status.set("Não foi possível capturar o campo.")
        finally:
            for _,fr in armed:
                try:
                    if official(fr.url):
                        fr.evaluate("() => { if(window.__robFieldCaptureCleanup) window.__robFieldCaptureCleanup(); window.__robFieldCaptureResult=null; }")
                except Exception:
                    pass
    def test_fields():
        try:
            page=select_page()
            if page.get_by_role("button",name="Salvar",exact=True).count()!=1:
                raise ValueError("Abra primeiro o cadastro vazio.")
            for name in ("Juiz solicitante","Número do processo"):
                matches=[]
                for selector in ("input[placeholder]","input[aria-label]","input[title]"):
                    for loc in page.locator(selector).all():
                        for attr in ("placeholder","aria-label","title"):
                            val=loc.get_attribute(attr)
                            if val and val.strip().casefold()==name.casefold():
                                # Deduplicate by DOM identity without exporting attributes.
                                handle=loc.element_handle(timeout=2000)
                                if handle and not any(handle.evaluate("(e, other) => e === other",old) for old in matches):
                                    matches.append(handle)
                if len(matches)!=1 or not matches[0].is_visible() or not matches[0].is_enabled() or not matches[0].is_editable():
                    log(name+": seletor genérico não confirmado.")
                else:
                    log(name+": elemento único, visível, habilitado e editável confirmado.")
            status.set("Teste somente leitura concluído. Nenhum valor inserido.")
        except ValueError as exc:
            status.set(str(exc))
        except Exception as exc:
            log("Teste de campos interrompido: "+type(exc).__name__)
    rows=[]
    chosen=tk.StringVar(value="")
    def load_sheet():
        if running:
            return
        filename=filedialog.askopenfilename(filetypes=[("Excel","*.xlsx")])
        if not filename:
            return
        try:
            data=read_sheet(filename)
            rows.clear()
            rows.extend((n,v) for n,v,e in data if not e)
            table.delete(*table.get_children())
            for n,v,e in data:
                table.insert("","end",iid=str(n),values=[n,*v,"; ".join(e) or "Válido"],tags=("erro",) if e else ())
            for var,value in zip(totals,(len(data),len(rows),len(data)-len(rows))):
                var.set(str(value))
            row_picker.configure(values=[str(n) for n,v in rows])
            chosen.set(str(rows[0][0]) if rows else "")
            status.set(f"Planilha carregada: {len(rows)} linhas válidas. Selecione a linha autorizada.")
        except Exception as exc:
            status.set("Falha na planilha: "+type(exc).__name__)
    def test_juiz():
        etapa="planilha"
        try:
            log("Juiz: iniciando teste de pesquisa.")
            matches=[v for n,v in rows if str(n)==chosen.get()]
            if len(matches)!=1:
                raise ValueError("Carregue a planilha e selecione uma linha válida.")
            name=matches[0][0].strip()
            if not name:
                raise ValueError("Nome do magistrado ausente.")
            log("Juiz: linha válida e nome recebido da planilha.")
            etapa="aba"
            page=select_page()
            etapa="cadastro"
            if not official(page.url):
                raise ValueError("Página oficial não confirmada.")
            save=page.get_by_role("button",name="Salvar",exact=True)
            save.wait_for(state="visible",timeout=5000)
            if save.count()!=1:
                raise ValueError("Cadastro não identificado unicamente. Abra Nova.")
            log("Juiz: tela de cadastro reconhecida.")
            etapa="localização"
            # The placeholder can contain extra whitespace, an asterisk,
            # or be altered when the autocomplete is focused.
            structural="html:nth-child(1) > body:nth-child(2) > *:nth-child(1) > *:nth-child(1) > *:nth-child(1) > *:nth-child(4) > *:nth-child(4) > div:nth-child(1) > div:nth-child(2) > *:nth-child(3) > *:nth-child(3) > div:nth-child(1) > div:nth-child(1) > *:nth-child(1) > *:nth-child(1) > div:nth-child(1) > div:nth-child(1) > div:nth-child(1) > input:nth-child(1)"
            def identify():
                # Return only locators with verified semantic evidence.
                # Structural match alone is insufficient for judicial fields.
                found=[]
                for i,fr in enumerate(page.frames):
                    if not official(fr.url):
                        continue
                    inputs=fr.locator("input")
                    for k in range(inputs.count()):
                        loc=inputs.nth(k)
                        try:
                            if not loc.is_visible() or not loc.is_editable():
                                continue
                            evidence=loc.evaluate(r"""
                            e => {
                                if (e.type !== "text") return false;
                                const norm=s=>(s||"").normalize("NFD").replace(/[\u0300-\u036f]/g,"").toLowerCase().replace(/[*:]/g,"").replace(/\s+/g," ").trim();
                                const exact=s=>norm(s)==="juiz solicitante";
                                return [e.getAttribute("placeholder"),e.getAttribute("aria-label"),e.getAttribute("title"),...Array.from(e.labels||[],x=>x.textContent)].some(exact);
                            }
                            """)
                            if evidence:
                                found.append((i,loc))
                        except Exception:
                            continue
                    log(f"Juiz: frame {i}, campos input={inputs.count()}, caminho estrutural={fr.locator(structural).count()}.")
                return found
            page.bring_to_front()
            found=[]
            for _ in range(5):
                if not official(page.url):
                    raise ValueError("Página oficial não confirmada.")
                found=identify()
                if found:
                    break
                page.wait_for_timeout(400)
            log(f"Juiz: candidatos semânticos visíveis e editáveis = {len(found)}.")
            if len(found)!=1:
                raise ValueError("Campo Juiz solicitante não confirmado unicamente. Mapeie o cadastro atual.")
            frame_index,judge=found[0]
            judge=judge.element_handle(timeout=3000)
            if judge is None:
                raise ValueError("Campo desapareceu antes da interação.")
            log(f"Juiz: campo confirmado no frame {frame_index}.")
            etapa="foco"
            page.bring_to_front()
            if not official(page.url):
                raise ValueError("Página oficial não confirmada.")
            judge.click(timeout=5000)
            if not judge.evaluate("(e) => document.activeElement === e"):
                raise ValueError("Campo do magistrado não recebeu foco.")
            log("Juiz: foco confirmado.")
            etapa="digitação"
            if not official(page.url) or not judge.evaluate("(e) => e.isConnected && document.activeElement === e"):
                raise ValueError("Cadastro alterado antes da digitação.")
            judge.fill("",timeout=5000)
            judge.type(name,delay=70,timeout=30000)
            if judge.input_value()!=name:
                raise ValueError("Texto de pesquisa não conferido após digitação.")
            log("Juiz: texto de pesquisa digitado e conferido.")
            etapa="opções"
            fr=page.frames[frame_index]
            options=fr.get_by_text(name,exact=True)
            visible=[]
            for _ in range(20):
                if not official(page.url) or not official(fr.url):
                    raise ValueError("Página oficial não confirmada.")
                visible=[options.nth(i) for i in range(options.count()) if options.nth(i).is_visible()]
                if len(visible)==1:
                    break
                page.wait_for_timeout(250)
            log(f"Juiz: opções com texto exato visíveis = {len(visible)}.")
            if len(visible)!=1:
                raise ValueError("Opção exata não identificada unicamente.")
            option=visible[0].element_handle(timeout=3000)
            if option is None:
                raise ValueError("Opção desapareceu.")
            # Reject labels, headings and ordinary text outside a selectable
            # dropdown. Require semantic or component-specific option ancestry.
            evidence=option.evaluate(r"""
            e => {
                const target=e.closest('[role="option"],[role="menuitem"],li,mat-option,ng-option,nb-option,ui-select-choice, .ng-option,.p-autocomplete-item,.p-dropdown-item,.ui-autocomplete-list-item,.ui-autocomplete-item,.mat-option,.mat-mdc-option,.select2-results__option');
                if (!target || target.closest('[aria-disabled="true"],[disabled]')) return false;
                if(target.matches('li') && !target.closest('[role="listbox"],[role="menu"],[role="list"],.ui-autocomplete-panel,.p-autocomplete-panel,.dropdown-menu,.ng-dropdown-panel,.autocomplete,.mat-autocomplete-panel,.mat-mdc-autocomplete-panel')) return false;
                return true;
            }
            """)
            log("Juiz: estrutura de opção selecionável confirmada = "+("sim" if evidence else "não")+".")
            if not evidence:
                raise ValueError("Texto encontrado, mas estrutura de opção não confirmada. Não houve clique.")
            etapa="seleção"
            option.click(timeout=5000,trial=True)
            if not official(page.url) or not official(fr.url) or not option.evaluate("(e, name) => e.isConnected && (e.textContent || '').replace(/\\s+/g,' ').trim() === name.replace(/\\s+/g,' ').trim()",name):
                raise ValueError("Opção alterada antes do clique.")
            if not judge.evaluate("(e) => e.isConnected") or judge.input_value()!=name:
                raise ValueError("Pesquisa do magistrado alterada antes da seleção.")
            option.click(timeout=5000)
            log("Juiz: clique na opção exata enviado uma única vez.")
            etapa="conferência"
            page.wait_for_timeout(700)
            if not official(page.url):
                raise ValueError("Página alterada após seleção.")
            retained=judge.evaluate("(e) => e.isConnected") and judge.input_value().strip()==name
            remaining=sum(options.nth(i).is_visible() for i in range(options.count()))
            log("Juiz: nome mantido após clique = "+("sim" if retained else "não")+".")
            if not retained or remaining:
                raise ValueError("Seleção não confirmada pelo DOM; confira manualmente.")
            log("Juiz: texto mantido e lista de opções fechada.")
            status.set("Seleção do magistrado conferida pelo DOM. Nenhuma minuta salva.")
            return page
        except ValueError as exc:
            msg="Juiz: interrompido em "+etapa+" — "+str(exc)
            log(msg)
            status.set(msg)
        except Exception as exc:
            msg="Juiz: falha em "+etapa+" — "+type(exc).__name__
            log(msg)
            status.set(msg+". Confira o cadastro; nenhum salvamento solicitado.")
    attempted=set()
    def test_all(finalize=False,report=None,password=None):
        etapa="início"
        completed=[]
        try:
            selected=[v for n,v in rows if str(n)==chosen.get()]
            if len(selected)!=1:
                raise ValueError("Carregue a planilha e escolha uma linha válida.")
            v=selected[0]
            if finalize:
                from rotinas import destino
                process=digits(v[1])
                if process in attempted or any(destino(v,folder).exists() for folder in ("Sem relacionamento","Com relacionamento")):
                    raise ValueError("Processo já encaminhado nesta sessão ou PDF local existente; confira antes de repetir.")
            page=select_page()
            nova=page.get_by_role("button",name="Nova",exact=True)
            if nova.count()!=1 or not nova.is_visible() or not nova.is_enabled():
                raise ValueError("Inicie na lista de minutas para abrir um cadastro novo.")
            nova.click(timeout=5000)
            stage.set("Cadastro de minuta")
            etapa="Juiz solicitante"
            page=test_juiz()
            if page is None:
                raise ValueError("Pesquisa ou seleção do juiz não confirmada.")
            completed.append(etapa)
            def guard():
                if not official(page.url):
                    raise ValueError("Página oficial não confirmada.")
                save=page.get_by_role("button",name="Salvar",exact=True)
                if save.count()!=1 or not save.is_visible():
                    raise ValueError("Cadastro não confirmado.")
            def unique(loc):
                visible=[loc.nth(i) for i in range(loc.count()) if loc.nth(i).is_visible()]
                return visible[0] if len(visible)==1 else None
            def field(labels):
                guard()
                candidates=[]
                for loc in page.locator("input,textarea").all():
                    if not loc.is_visible() or not loc.is_editable():
                        continue
                    if loc.evaluate(r"""
                    (e, labels) => {
                        const n=s=>(s||"").normalize("NFD").replace(/[\u0300-\u036f]/g,"").toLowerCase().replace(/[*:]/g,"").replace(/\s+/g," ").trim();
                        const keys=labels.map(n);
                        const direct=[e.getAttribute("placeholder"),e.getAttribute("aria-label"),e.getAttribute("title"),...Array.from(e.labels||[],x=>x.textContent)];
                        const ids=(e.getAttribute("aria-labelledby")||"").split(/\s+/);
                        direct.push(...ids.map(id=>document.getElementById(id)?.textContent));
                        if(direct.some(x=>keys.includes(n(x)))) return true;
                        let p=e.parentElement;
                        for(let d=0;p && d<4;d++,p=p.parentElement){
                            if(p.querySelectorAll('input:not([type=hidden]),textarea').length!==1) break;
                            if(Array.from(p.querySelectorAll('label,span,strong,div')).some(x=>x.children.length===0 && keys.includes(n(x.textContent)))) return true;
                        }
                        return false;
                    }
                    """,labels):
                        candidates.append(loc)
                # Structural references independently captured in earlier
                # operator-labelled maps and observed in the continuous map.
                base="html:nth-child(1) > body:nth-child(2) > *:nth-child(1) > *:nth-child(1) > *:nth-child(1) > *:nth-child(4) > *:nth-child(4) > div:nth-child(1) > div:nth-child(2) > "
                mapped={
                    "Nome do exequente":base+"*:nth-child(3) > *:nth-child(3) > div:nth-child(3) > div:nth-child(4) > *:nth-child(1) > div:nth-child(1) > div:nth-child(1) > div:nth-child(3) > input:nth-child(1)",
                    "CPF/CNPJ":base+"div:nth-child(5) > *:nth-child(1) > *:nth-child(3) > div:nth-child(1) > div:nth-child(1) > div:nth-child(1) > div:nth-child(1) > *:nth-child(1) > div:nth-child(1) > div:nth-child(1) > div:nth-child(3) > input:nth-child(1)",
                    "Valor da CDA":base+"div:nth-child(5) > *:nth-child(1) > *:nth-child(3) > div:nth-child(1) > div:nth-child(2) > div:nth-child(1) > div:nth-child(1) > *:nth-child(1) > div:nth-child(1) > div:nth-child(1) > div:nth-child(3) > div:nth-child(1) > input:nth-child(1)"
                }
                if not candidates and etapa in mapped:
                    ref=page.locator(mapped[etapa])
                    if ref.count()==1 and ref.is_visible() and ref.is_editable() and ref.evaluate("""e=>e.matches('input[type=text]')"""):
                        raise ValueError("Campo sem identificação semântica; execução interrompida.")
                if len(candidates)!=1:
                    raise ValueError("Campo sem correspondência semântica única.")
                return candidates[0].element_handle(timeout=3000)
            def fill(labels,value,mode="text"):
                h=field(labels)
                guard()
                if h is None or not h.is_editable():
                    raise ValueError("Campo deixou de estar editável.")
                h.click(timeout=5000)
                if not h.evaluate("(e) => e.isConnected && document.activeElement===e"):
                    raise ValueError("Foco não confirmado.")
                h.fill("",timeout=5000)
                h.type(value,delay=35,timeout=30000)
                actual=h.input_value()
                if mode=="digits":
                    ok=digits(actual)==digits(value)
                elif mode=="money":
                    try:
                        ok=parse_money(actual)==parse_money(value)
                    except Exception:
                        ok=False
                else:
                    ok=actual.strip()==value.strip()
                if not ok:
                    raise ValueError("Valor após digitação não corresponde à planilha.")
                log(etapa+": preenchido e conferido.")
            def choose(labels,value,code=False):
                import re
                guard()
                base="html:nth-child(1) > body:nth-child(2) > *:nth-child(1) > *:nth-child(1) > *:nth-child(1) > *:nth-child(4) > *:nth-child(4) > div:nth-child(1) > div:nth-child(2) > *:nth-child(3) > *:nth-child(3) > "
                paths={
                    "Vara/Juízo":base+"div:nth-child(1) > div:nth-child(3) > *:nth-child(2) > *:nth-child(1) > div:nth-child(1) > div:nth-child(1) > div:nth-child(1) > *:nth-child(1)",
                    "Natureza da ação":base+"div:nth-child(3) > div:nth-child(2) > *:nth-child(1) > div:nth-child(1) > div:nth-child(1) > div:nth-child(1) > *:nth-child(1)"
                }
                ref=page.locator(paths[etapa])
                if ref.count()!=1 or not ref.is_visible() or not ref.is_enabled():
                    raise ValueError("Controle mapeado indisponível.")
                trigger=ref.element_handle(timeout=3000)
                if not trigger.evaluate("""e=>!e.matches('input,textarea,[disabled],[aria-disabled=true]') && e.matches('select,button,[role=combobox],[role=button],[aria-haspopup],mat-select,ng-select,.ui-dropdown,.p-dropdown,.select2-selection,.ui-select-match,.ui-selectmenu-button')"""):
                    raise ValueError("Tipo do controle mapeado mudou.")
                # Compare before/after the opening click. The filter can be a
                # plain input with no label, as in the mapped overlay.
                before=[x.element_handle(timeout=2000) for x in page.locator('input[type=text],input[type=search],input:not([type])').all() if x.is_visible() and x.is_editable()]
                option_selector='[role=option],[role=menuitem],mat-option,ng-option,.ng-option,.ui-dropdown-item,.p-dropdown-item,.ui-autocomplete-list-item,.select2-results__option,.mat-mdc-option'
                previous=[x.element_handle(timeout=2000) for x in page.locator(option_selector).all() if x.is_visible()]
                trigger.click(timeout=5000)
                log(etapa+": seletor mapeado aberto.")
                def new_element(h,old):
                    return h is not None and not any(p is not None and h.evaluate("(e,o)=>e===o",p) for p in old)
                if code:
                    log(etapa+": aguardando pesquisa no painel.")
                    search_path="html:nth-child(1) > body:nth-child(2) > div:nth-child(12) > div:nth-child(2) > div:nth-child(1) > div:nth-child(1) > div:nth-child(1) > *:nth-child(1) > span:nth-child(1) > *:nth-child(1) > div:nth-child(2) > input:nth-child(1)"
                    # Inspect DOM in one synchronous evaluation, without
                    # walking live nth() locators or waiting on stale handles.
                    search_js=r"""
                    (path) => {
                        const visible=e=>{const r=e.getBoundingClientRect();return !!(r.width&&r.height)&&getComputedStyle(e).visibility!=="hidden"&&!e.disabled&&!e.readOnly;};
                        const usable=e=>e && e.matches('input[type=text],input[type=search],input:not([type])')&&visible(e);
                        const mapped=document.querySelectorAll(path);
                        if(mapped.length===1&&usable(mapped[0])) return mapped[0];
                        const active=document.activeElement;
                        const popup='[role=listbox],[role=dialog],[aria-modal=true],.ui-dropdown-panel,.p-dropdown-panel,.ui-select-container,.select2-dropdown,.ng-dropdown-panel,body > div:nth-child(12)';
                        if(usable(active)&&active.closest(popup)) return active;
                        const items=Array.from(document.querySelectorAll('input')).filter(e=>usable(e)&&e.closest(popup));
                        return items.length===1?items[0]:null;
                    }
                    """
                    search=None
                    for _ in range(20):
                        guard()
                        handle=page.evaluate_handle(search_js,search_path)
                        search=handle.as_element()
                        if search is not None:
                            break
                        handle.dispose()
                        page.wait_for_timeout(200)
                    if search is not None:
                        log(etapa+": pesquisa localizada no painel.")
                        # focus() avoids a second pointer click closing a
                        # custom overlay. Type only into the verified input.
                        search.evaluate("(e)=>e.focus()")
                        if not search.evaluate("(e)=>e.isConnected && document.activeElement===e"):
                            raise ValueError("Pesquisa não recebeu foco.")
                        log(etapa+": foco da pesquisa confirmado.")
                        guard()
                        # Allow the custom search widget to finish mounting.
                        page.wait_for_timeout(1000)
                        for attempt in range(3):
                            guard()
                            current=page.evaluate_handle(search_js,search_path).as_element()
                            if current is None:
                                raise ValueError("Pesquisa deixou de estar disponível.")
                            search=current
                            search.evaluate("(e)=>e.focus()")
                            if not search.evaluate("(e)=>e.isConnected && document.activeElement===e"):
                                raise ValueError("Foco da pesquisa perdido.")
                            search.press("Control+a",timeout=2500)
                            search.press("Backspace",timeout=2500)
                            page.wait_for_timeout(500)
                            if not search.evaluate("(e)=>e.isConnected && document.activeElement===e") or search.input_value(timeout=2500)!="":
                                raise ValueError("Pesquisa não ficou vazia e focada.")
                            # Send one digit at a time, checking the prefix
                            # and reacquiring the search if the DOM rerenders.
                            prefix=""
                            matched=True
                            for digit in value:
                                guard()
                                if not search.evaluate("(e)=>e.isConnected && document.activeElement===e"):
                                    matched=False
                                    break
                                page.keyboard.type(digit)
                                prefix+=digit
                                page.wait_for_timeout(350)
                                current=page.evaluate_handle(search_js,search_path).as_element()
                                if current is None:
                                    matched=False
                                    break
                                search=current
                                if search.input_value(timeout=2500)!=prefix:
                                    matched=False
                                    break
                            if matched and search.input_value(timeout=2500)==value:
                                page.wait_for_timeout(600)
                                current=page.evaluate_handle(search_js,search_path).as_element()
                                if current is not None and current.input_value(timeout=2500)==value:
                                    search=current
                                    break
                            log(etapa+": digitação incompleta; nova tentativa "+str(attempt+1)+" de 3.")
                            page.wait_for_timeout(800)
                        else:
                            raise ValueError("Código completo não confirmado após três tentativas.")
                        log(etapa+": código digitado e conferido.")
                    else:
                        raise ValueError("Pesquisa da Vara não identificada.")
                # Same rule as stable v0.8.48: exact text, or code followed
                # by a hyphen and description. Never select the first result.
                pattern=re.compile(r"^\s*"+re.escape(value)+(r"(?:\s*[-–—]\s*.+)?\s*$" if code else r"\s*$"),re.I)
                found=[]
                for _ in range(30):
                    guard()
                    batch=page.evaluate_handle(r"""
                    ([selector,pattern])=>{
                        const re=new RegExp(pattern,"i");
                        return Array.from(document.querySelectorAll(selector)).filter(e=>{
                            const r=e.getBoundingClientRect();
                            return !!(r.width&&r.height)&&getComputedStyle(e).visibility!=="hidden"&&!e.closest('[disabled],[aria-disabled=true]')&&re.test((e.innerText||"").replace(/\s+/g," ").trim());
                        });
                    }
                    """,[option_selector,pattern.pattern])
                    found=[h.as_element() for k,h in batch.get_properties().items() if k.isdigit() and h.as_element() is not None]
                    found=[h for h in found if new_element(h,previous)]
                    if len(found)>1:
                        raise ValueError("Mais de uma opção corresponde ao valor esperado.")
                    if len(found)==1:
                        break
                    page.wait_for_timeout(250)
                log(etapa+": opções correspondentes = "+str(len(found))+".")
                if len(found)!=1:
                    raise ValueError("Opção exata não encontrada na lista recém-aberta.")
                h=found[0]
                guard()
                if not h.is_visible() or not h.is_enabled() or not pattern.fullmatch(" ".join(h.inner_text().split())):
                    raise ValueError("Opção alterada antes do clique.")
                h.click(timeout=5000)
                page.wait_for_timeout(400)
                guard()
                if h.evaluate("(e)=>e.isConnected && !!(e.getBoundingClientRect().width && e.getBoundingClientRect().height)"):
                    raise ValueError("Lista continua aberta.")
                # Verify the selected display, not merely the disappearance of
                # the option. Custom controls expose their displayed text here.
                selected=ref.inner_text().strip() if ref.count()==1 else ""
                if not pattern.fullmatch(" ".join(selected.split())):
                    raise ValueError("Clique enviado, mas texto selecionado não confirmado no controle.")
                log(etapa+": seleção conferida.")
            def run(label,fn):
                nonlocal etapa
                etapa=label
                log("Teste integrado: "+label)
                fn()
                completed.append(label)
            run("Vara/Juízo",lambda:choose(["Vara/Juízo","Vara","Juízo"],"76834",True))
            run("Número do processo",lambda:fill(["Número do processo"],digits(v[1]),"digits"))
            run("Natureza da ação",lambda:choose(["Natureza da ação","Natureza"],"Execução fiscal"))
            run("Nome do exequente",lambda:fill(["Nome do exequente","Exequente","Nome do autor/exequente da ação","Nome do autor/exequente","Nome do exequente da ação","Nome do autor da ação"],v[2].strip()))
            run("CPF/CNPJ",lambda:fill(["CPF/CNPJ","CPF ou CNPJ","Documento do executado","CPF/CNPJ do réu/executado","CPF/CNPJ do executado","CPF/CNPJ do réu","CPF ou CNPJ do réu/executado"],digits(v[4]),"digits"))
            def close_known_notice(phrase):
                # Only dismiss the specific notification from the stable robot.
                import re
                pattern=re.compile(r"^\s*"+re.escape(phrase.rstrip("."))+r"\.?\s*$",re.I)
                for _ in range(10):
                    guard()
                    notices=[x for x in page.get_by_text(pattern).all() if x.is_visible()]
                    if len(notices)>1:
                        raise ValueError("Aviso conhecido ambíguo.")
                    if notices:
                        h=notices[0].element_handle(timeout=2000)
                        button=h.evaluate_handle(r"""
                        e=>{
                            let p=e.parentElement;
                            for(let i=0;p&&i<5;i++,p=p.parentElement){
                                if(p===document.body||p===document.documentElement) break;
                                const bs=Array.from(p.querySelectorAll('button,[role=button]')).filter(b=>{const r=b.getBoundingClientRect();return r.width&&r.height&&!b.disabled&&!b.closest('[aria-disabled=true]');});
                                if(bs.length===1 && /^\s*ok\s*$/i.test(bs[0].innerText||bs[0].getAttribute('aria-label')||'')) return bs[0];
                                if(bs.length>1) break;
                            }
                            return null;
                        }
                        """).as_element()
                        if button is None:
                            raise ValueError("OK do aviso específico não identificado.")
                        guard()
                        button.click(timeout=5000)
                        page.wait_for_timeout(400)
                        if any(x.is_visible() for x in page.get_by_text(pattern).all()):
                            raise ValueError("Aviso específico continua aberto.")
                        log("Aviso conhecido fechado pelo OK.")
                        return
                    page.wait_for_timeout(200)
            etapa="Incluir executado"
            guard()
            btn=unique(page.get_by_role("button",name="Incluir",exact=True))
            if btn is None:
                path="html:nth-child(1) > body:nth-child(2) > *:nth-child(1) > *:nth-child(1) > *:nth-child(1) > *:nth-child(4) > *:nth-child(4) > div:nth-child(1) > div:nth-child(2) > div:nth-child(5) > *:nth-child(1) > *:nth-child(3) > div:nth-child(1) > div:nth-child(1) > div:nth-child(1) > div:nth-child(2) > button:nth-child(1)"
                ref=page.locator(path)
                if ref.count()==1 and ref.is_visible() and ref.is_enabled():
                    h=ref.element_handle(timeout=3000)
                    cpf_path=path.rsplit(" > div:nth-child(2) > button:nth-child(1)",1)[0]+" > div:nth-child(1) > *:nth-child(1) > div:nth-child(1) > div:nth-child(1) > div:nth-child(3) > input:nth-child(1)"
                    cpf=page.locator(cpf_path)
                    if cpf.count()!=1 or not cpf.is_visible() or digits(cpf.input_value())!=digits(v[4]):
                        raise ValueError("CPF/CNPJ adjacente ao botão Incluir não conferido.")
                    anchor=cpf.element_handle(timeout=3000)
                    if h is None or not h.evaluate("""(e,a)=>{const x=e.getBoundingClientRect(),y=a.getBoundingClientRect();return e.isConnected&&a.isConnected&&e.matches('button')&&x.left>=y.right-20&&Math.abs((x.top+x.bottom-y.top-y.bottom)/2)<Math.max(40,y.height)&&!e.closest('[disabled],[aria-disabled=true]');}""",anchor):
                        raise ValueError("Botão Incluir mapeado não está ao lado do CPF/CNPJ.")
                    btn=h
                    log("Incluir: referência estrutural validada e CPF/CNPJ adjacente conferido.")
            if btn is None or not btn.is_enabled():
                raise ValueError("Botão Incluir não confirmado.")
            guard()
            btn.click(timeout=5000)
            log("Incluir: clique único enviado; consulta do executado.")
            page.wait_for_timeout(700)
            close_known_notice("O CPF/CNPJ informado não está com situação cadastral regular/ativo na Receita Federal.")
            # Unknown dialogs require operator review, never auto-confirm.
            dialogs=page.locator('[role=dialog],[aria-modal=true]')
            if any(x.is_visible() for x in dialogs.all()):
                raise ValueError("Janela de diálogo após Incluir: confira manualmente.")
            run("Valor da CDA",lambda:fill(["Valor da CDA","Valor aplicado a todos os réus/executados","Valor aplicado a todos os réus/executados (R$)"],format(parse_money(v[5]),".2f").replace(".",","),"money"))
            etapa="Aplicar valor da CDA"
            guard()
            amount=parse_money(v[5])
            # The previously filled global value must still match before
            # clicking the adjacent, mapped button.
            base="html:nth-child(1) > body:nth-child(2) > *:nth-child(1) > *:nth-child(1) > *:nth-child(1) > *:nth-child(4) > *:nth-child(4) > div:nth-child(1) > div:nth-child(2) > div:nth-child(5) > *:nth-child(1) > *:nth-child(3) > div:nth-child(1) > div:nth-child(2) > div:nth-child(1) > "
            amount_ref=page.locator(base+"div:nth-child(1) > *:nth-child(1) > div:nth-child(1) > div:nth-child(1) > div:nth-child(3) > div:nth-child(1) > input:nth-child(1)")
            apply_ref=page.locator(base+"div:nth-child(2) > div:nth-child(1) > button:nth-child(1)")
            if amount_ref.count()!=1 or not amount_ref.is_visible() or parse_money(amount_ref.input_value())!=amount:
                raise ValueError("Valor global não confirmado antes de Aplicar.")
            if apply_ref.count()!=1 or not apply_ref.is_visible() or not apply_ref.is_enabled():
                raise ValueError("Botão Aplicar mapeado indisponível.")
            h=apply_ref.element_handle(timeout=3000)
            anchor=amount_ref.element_handle(timeout=3000)
            if not h.evaluate("""(e,a)=>{const x=e.getBoundingClientRect(),y=a.getBoundingClientRect();return e.matches('button')&&x.left>=y.right-20&&Math.abs((x.top+x.bottom-y.top-y.bottom)/2)<Math.max(40,y.height)&&!e.closest('[disabled],[aria-disabled=true]');}""",anchor):
                raise ValueError("Botão não está ao lado do campo de valor.")
            guard()
            if not h.evaluate("(e)=>e.isConnected") or not anchor.evaluate("(e)=>e.isConnected") or not h.is_enabled() or parse_money(anchor.input_value())!=amount:
                raise ValueError("Campo ou botão alterado antes de Aplicar.")
            h.click(timeout=5000)
            log("Aplicar: clique único enviado.")
            close_known_notice("Ordem transformada em solidária.")
            if any(x.is_visible() for x in dialogs.all()):
                raise ValueError("Janela de diálogo após Aplicar: confira manualmente.")
            completed.append(etapa)
            etapa="Conferência do executado e relacionamentos"
            from grade import classify
            result=None
            reason="grade ainda indisponível"
            for _ in range(25):
                guard()
                # Read only structured cells of a single visible table/grid.
                # Personal data remains in process memory; logs are aggregate.
                from grade import read_tables
                tables=read_tables(page)
                result,reason=classify(tables,v[4],v[3])
                if result is not None:
                    break
                page.wait_for_timeout(300)
            if result is None:
                raise ValueError("Leitura da grade inconclusiva: "+reason)
            log("Grade: similaridade do nome = "+format(result["score"],".2%")+" (exigido: superior a 75%).")
            if result["outcome"]!="NOME DIVERGENTE":
                log("Grade: Relacionamentos="+str(result["relacionamentos"])+"; Atingidas="+str(result["atingidas"])+".")
            log("Classificação de teste: "+result["outcome"]+".")
            completed.append(etapa)
            if finalize:
                etapa="Encaminhamento da rotina"
                from rotinas import execute
                attempted.add(digits(v[1]))
                outcome=execute(page,v,result,official,log,report,password)
                from rotinas import return_to_list
                return_to_list(page,official,log,result["outcome"])
                completed.append(etapa)
                status.set(outcome)
                log("Encaminhamento: "+outcome+".")
                return True
            else:
                status.set("Teste concluído: "+result["outcome"]+". Não foi salvo, protocolado ou gerado PDF.")
        except ValueError as exc:
            log("Teste integrado: interrompido em "+etapa+" — "+str(exc))
            status.set("Interrompido em "+etapa+". Confira o cadastro; não repita sobre a mesma minuta.")
        except Exception as exc:
            log("Teste integrado: falha em "+etapa+" — "+type(exc).__name__)
            status.set("Falha em "+etapa+". Confira o cadastro.")
        finally:
            log("Teste integrado: etapas concluídas: "+(", ".join(completed) if completed else "nenhuma")+".")
    def scan():
        try:
            page=select_page()
            result=map_page(page)
            folder=Path(__file__).resolve().parent/"Mapeamentos"
            folder.mkdir(exist_ok=True)
            path=folder/("Mapa_"+datetime.now().strftime("%Y%m%d_%H%M%S_%f")+".json")
            path.write_text(json.dumps({"versao":"0.15.0","etapa":stage.get(),"elementos":result},ensure_ascii=False,indent=2),encoding="utf-8")
            log(json.dumps({"etapa":stage.get(),"elementos":result},ensure_ascii=False,indent=2))
            log("Mapa salvo: "+path.name)
            status.set("Mapeamento concluído. Revise o JSON antes de compartilhar.")
        except ValueError as exc:
            status.set(str(exc))
        except Exception as exc:
            log("Falha no mapeamento: "+type(exc).__name__)
            status.set("Mapeamento interrompido; nenhuma ação judicial executada.")
    # Continuous, local-only recorder. No raw text, values, keystrokes,
    # attributes, screenshots, URLs or credentials are persisted.
    recorder={"active":False,"path":None,"records":[],"after":None,"page":None}
    recorder_script=r"""
    (labels) => {
        if(window.__robContinuous) return;
        const norm=s=>(s||"").normalize("NFD").replace(/[\u0300-\u036f]/g,"").toLowerCase().replace(/[*:]/g,"").replace(/\s+/g," ").trim();
        const safe=s=>labels.filter(x=>norm(x)===norm(s));
        const allowed=["html","body","main","header","footer","nav","article","aside","input","select","textarea","div","span","label","form","section","fieldset","td","tr","tbody","table","button","li","ul","p","a"];
        const controls='input,select,textarea,button,a,[role=button],[role=combobox],[role=option],[role=menuitem],[role=tab],[aria-haspopup],mat-select,ng-select,.ui-dropdown,.p-dropdown,.select2-selection,.ui-select-match,.ui-selectmenu-button,.ng-option,.ui-dropdown-item,.p-dropdown-item,.ui-autocomplete-list-item,.select2-results__option';
        const queue=[];
        const visible=e=>{const r=e.getBoundingClientRect();return !!(r.width&&r.height)&&getComputedStyle(e).visibility!=="hidden";};
        function describe(e){
            if(!e || e.closest('input[type=password],input[type=hidden]') || !visible(e)) return null;
            const path=[];
            let node=e;
            while(node&&path.length<80){
                const sib=node.parentElement?Array.from(node.parentElement.children):[node];
                const t=node.tagName.toLowerCase();
                path.unshift((allowed.includes(t)?t:"*")+":nth-child("+(sib.indexOf(node)+1)+")");
                node=node.parentElement;
            }
            const selector=path.join(" > ");
            const found=document.querySelectorAll(selector);
            const ids=(e.getAttribute("aria-labelledby")||"").split(/\s+/);
            const direct=[e.getAttribute("placeholder"),e.getAttribute("aria-label"),e.getAttribute("title"),...Array.from(e.labels||[],x=>x.textContent),...ids.map(id=>document.getElementById(id)?.textContent)];
            if(!e.matches('input,textarea,select')) direct.push(e.textContent);
            const nearby=[];
            let p=e.parentElement;
            for(let d=1;p&&d<=3;d++,p=p.parentElement){
                if(p.querySelectorAll(controls).length>5) break;
                const hints=Array.from(p.querySelectorAll("label,span,strong")).filter(x=>x.children.length===0).flatMap(x=>safe(x.textContent));
                if(hints.length) nearby.push({nivel:d,rotulos:[...new Set(hints)]});
            }
            const role=e.getAttribute("role")||"";
            const roles=["button","combobox","option","menuitem","tab","textbox","link","radio","checkbox"];
            const types=["text","search","number","tel","radio","checkbox","button","submit",""];
            const type=e.type||"";
            return {caminho:selector,unico:found.length===1&&found[0]===e,tag:allowed.includes(e.tagName.toLowerCase())?e.tagName.toLowerCase():"outro",role:roles.includes(role)?role:"",tipo:types.includes(type)?type:"outro",rotulos:[...new Set(direct.flatMap(safe))],proximos:nearby,habilitado:!e.disabled&&!e.closest('[aria-disabled=true]'),somente_leitura:!!e.readOnly};
        }
        function click(ev){
            if(!ev.isTrusted||queue.length>=500||!ev.target?.closest) return;
            const e=ev.target.closest(controls);
            const item=describe(e);
            if(item) queue.push(item);
        }
        document.addEventListener("click",click,true);
        window.__robContinuous={queue,inventory:()=>Array.from(document.querySelectorAll(controls)).filter(visible).slice(0,250).map(describe).filter(Boolean),stop:()=>{document.removeEventListener("click",click,true);delete window.__robContinuous;}};
    }
    """
    def save_recording():
        data={"versao":"0.15.0","modo":"mapeamento_continuo","eventos":recorder["records"]}
        path=recorder["path"]
        temp=path.with_suffix(".tmp")
        temp.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding="utf-8")
        temp.replace(path)
    def poll_recording(reschedule=True):
        if not recorder["active"]:
            return
        try:
            page=recorder["page"]
            if page.is_closed() or not official(page.url):
                raise ValueError("A aba saiu do domínio oficial ou foi fechada.")
            # Pump browser events in Tk's own thread; no background Playwright thread.
            page.wait_for_timeout(40)
            changed=False
            for i,fr in enumerate(page.frames):
                if not official(fr.url):
                    continue
                fr.evaluate(recorder_script,list(LABELS)+["Execução fiscal","76834"])
                result=fr.evaluate("() => ({cliques:window.__robContinuous.queue.splice(0),inventario:window.__robContinuous.inventory()})")
                for item in result["cliques"]:
                    recorder["records"].append({"tipo":"clique","frame":i,"elemento":item})
                    changed=True
                    log("Clique registrado #"+str(len(recorder["records"]))+" | "+(", ".join(item["rotulos"]) or "controle sem rótulo genérico"))
                snapshot={"tipo":"inventario","frame":i,"elementos":result["inventario"]}
                previous=next((x for x in reversed(recorder["records"]) if x["tipo"]=="inventario" and x["frame"]==i),None)
                if snapshot!=previous:
                    recorder["records"].append(snapshot)
                    changed=True
            if changed:
                save_recording()
            if reschedule:
                recorder["after"]=root.after(500,poll_recording)
        except Exception as exc:
            log("Mapeamento interrompido: "+type(exc).__name__)
            stop_recording(drain=False)
    def stop_recording(drain=True):
        if not recorder["active"]:
            return
        if recorder["after"] is not None:
            root.after_cancel(recorder["after"])
            recorder["after"]=None
        if drain:
            poll_recording(False)
            if not recorder["active"]:
                return
        recorder["active"]=False
        page=recorder["page"]
        try:
            if page and not page.is_closed() and official(page.url):
                for fr in page.frames:
                    if official(fr.url):
                        fr.evaluate("() => {if(window.__robContinuous) window.__robContinuous.stop();}")
        except Exception:
            pass
        try:
            save_recording()
            log("Mapa completo salvo: "+recorder["path"].name)
            status.set("Mapeamento finalizado. Revise o JSON antes de compartilhar.")
        except Exception as exc:
            log("Falha ao salvar mapa: "+type(exc).__name__)
            status.set("Falha ao salvar mapa.")
        map_button.configure(text="Iniciar mapeamento completo")
        test_button.configure(state="normal")
        final_button.configure(state="normal")
    def toggle_recording():
        if recorder["active"]:
            stop_recording()
            return
        try:
            page=select_page()
            folder=Path(__file__).resolve().parent/"Mapeamentos"
            folder.mkdir(exist_ok=True)
            recorder.update(active=True,path=folder/("Mapa_completo_"+datetime.now().strftime("%Y%m%d_%H%M%S_%f")+".json"),records=[],page=page,after=None)
            map_button.configure(text="Finalizar mapeamento")
            test_button.configure(state="disabled")
            final_button.configure(state="disabled")
            status.set("Mapeamento ativo. Navegue manualmente no Edge, em cadastro de teste. Não salve nem protocole.")
            poll_recording()
            if recorder["active"]:
                page.bring_to_front()
        except Exception as exc:
            log("Falha ao iniciar mapa: "+type(exc).__name__)
            stop_recording(drain=False)
    buttons=ttk.Frame(sheet)
    buttons.pack(fill="x",pady=8)
    ttk.Button(buttons,text="Abrir Edge",command=launch).pack(side="left",padx=4)
    ttk.Button(buttons,text="Carregar planilha",command=load_sheet).pack(side="left",padx=4)
    ttk.Label(buttons,text="Linha:").pack(side="left",padx=4)
    row_picker=ttk.Combobox(buttons,textvariable=chosen,state="readonly",width=8)
    row_picker.pack(side="left",padx=4)
    metrics=ttk.Frame(sheet)
    metrics.pack(fill="x",pady=(6,12))
    totals=[tk.StringVar(value="0") for _ in range(3)]
    for i,label in enumerate(("REGISTROS","VÁLIDOS","COM PENDÊNCIAS")):
        tile=ttk.Frame(metrics,style="Panel.TFrame",padding=(16,8))
        tile.pack(side="left",fill="x",expand=True,padx=(0,8))
        ttk.Label(tile,text=label,style="Panel.TLabel").pack(anchor="w")
        ttk.Label(tile,textvariable=totals[i],style="Metric.TLabel").pack(anchor="w")
    columns=("Linha",)+tuple(HEADERS)+("Validação",)
    table=ttk.Treeview(sheet,columns=columns,show="headings",selectmode="browse")
    for col in columns:
        table.heading(col,text=col)
        table.column(col,width=65 if col=="Linha" else 210 if col=="Validação" else 160,stretch=False)
    table.tag_configure("erro",foreground="#FF9292")
    sy=ttk.Scrollbar(sheet,orient="vertical",command=table.yview)
    sx=ttk.Scrollbar(sheet,orient="horizontal",command=table.xview)
    table.configure(yscrollcommand=sy.set,xscrollcommand=sx.set)
    sx.pack(side="bottom",fill="x")
    sy.pack(side="right",fill="y")
    table.pack(fill="both",expand=True)
    def select_row(event):
        selected=table.selection()
        if selected:
            chosen.set(selected[0])
    table.bind("<<TreeviewSelect>>",select_row)
    actions=ttk.Frame(frame)
    actions.pack(fill="x",pady=8)
    map_button=ttk.Button(mapping,text="Iniciar mapeamento completo",command=toggle_recording)
    map_button.pack(anchor="w",padx=4,pady=8)
    test_button=ttk.Button(actions,text="Testar preenchimento e classificação (sem salvar)",command=test_all)
    test_button.pack(side="left",padx=4)
    running=False
    stop_requested=False
    def request_stop():
        nonlocal stop_requested
        stop_requested=True
        status.set("Parada solicitada: concluir linha atual antes de parar.")
    def run_batch(single=False):
        nonlocal running,stop_requested
        if running:
            return
        from relatorio import Relatorio
        selected=[i for i,(n,v) in enumerate(rows) if str(n)==chosen.get()]
        if len(selected)!=1:
            status.set("Escolha uma linha válida.")
            return
        start=str(rows[selected[0]][0])
        ids=list(table.get_children())
        queue=ids[ids.index(start):]
        if single:
            queue=queue[:1]
        valid={str(n):v for n,v in rows}
        password=senha_protocolo.get()
        if not password:
            status.set("Informe a senha para protocolar.")
            return
        tabs.select(frame)
        running=True
        stop_requested=False
        for widget in (single_button,final_button,test_button,map_button):
            widget.configure(state="disabled")
        stop_button.configure(state="normal")
        try:
            report=Relatorio()
            log("Relatório Excel: "+str(report.path))
        except Exception as exc:
            running=False
            senha_protocolo.set("")
            for widget in (single_button,final_button,test_button,map_button):
                widget.configure(state="normal")
            stop_button.configure(state="disabled")
            status.set("Falha ao criar relatório: "+type(exc).__name__)
            return
        seen=set()
        def finish(message):
            nonlocal running,password
            running=False
            password=None
            senha_protocolo.set("")
            for widget in (single_button,final_button,test_button,map_button):
                widget.configure(state="normal")
            stop_button.configure(state="disabled")
            status.set(message)
            log(message)
        def step(index=0):
            if stop_requested:
                finish("Execução interrompida entre linhas.")
                return
            if index>=len(queue):
                finish("Execução concluída.")
                return
            key=queue[index]
            if key not in valid:
                finish("Linha "+key+" inválida; execução interrompida.")
                return
            process=digits(valid[key][1])
            if process in seen:
                finish("Processo duplicado; execução interrompida.")
                return
            seen.add(process)
            chosen.set(key)
            table.selection_set(key)
            table.see(key)
            log("Iniciando linha "+key+".")
            if not test_all(True,report,password):
                finish("Execução interrompida; consulte o registro.")
                return
            root.after(100,lambda:step(index+1))
        root.after(100,step)
    single_button=ttk.Button(actions,text="Executar linha selecionada",style="Primary.TButton",command=lambda:run_batch(True))
    single_button.pack(side="left",padx=4)
    final_button=ttk.Button(actions,text="Executar a partir da linha",style="Primary.TButton",command=run_batch)
    final_button.pack(side="left",padx=4)
    stop_button=ttk.Button(actions,text="Parar",style="Stop.TButton",command=request_stop,state="disabled")
    stop_button.pack(side="left",padx=4)
    ttk.Label(root,textvariable=status,wraplength=1100).pack(anchor="w",padx=24,pady=8)
    output.pack(fill="both",expand=True)
    def exit_app():
        if running:
            request_stop()
            return
        stop_recording()
        close_browser()
        root.destroy()
    root.protocol("WM_DELETE_WINDOW",exit_app)
    root.mainloop()

if __name__=="__main__":
    main()
