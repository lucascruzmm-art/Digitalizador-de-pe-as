"""Limpeza solicitada pelo operador; relatórios e PDFs permanecem preservados."""
from pathlib import Path
import json,uuid
from datetime import datetime
ROTULOS={'saj':'Rotina SAJ','minutar':'Minutar','relacionamento':'Consultas','desdobramento':'Desdobrar ordem'}

def arquivos_historico(modo,base=None,raiz_saj=None):
    if modo=='saj':
        r=Path(raiz_saj or Path(__file__).resolve().parent)
        return [p for p in (r/'historico_saj_beta.csv',r/'historico_saj.csv') if p.is_file()]
    if not base:return []
    b=Path(base).resolve()
    nomes={'minutar':('HISTORICO_MINUTAR.jsonl',),'desdobramento':('HISTORICO_DESDOBRAMENTO.json',),'relacionamento':('REGISTRO_RELACIONAMENTO.jsonl','EXECUCAO_RELACIONAMENTO.json')}[modo]
    dirs=[b]+([p for p in b.glob('Execucao_*') if p.is_dir() and not p.is_symlink()] if modo=='relacionamento' else [])
    return [d/n for d in dirs for n in nomes if (d/n).is_file() and not (d/n).is_symlink()]

def limpar_arquivos(modo,base=None,raiz_saj=None):
    paths=arquivos_historico(modo,base,raiz_saj)
    for p in paths:p.unlink()
    return len(paths)

def ocupado(app):
    return app.executando or any(getattr(app,n,False) for n in ('rel_operando','min_operando','des_operando'))

def solicitar(app):
    if ocupado(app):app.estado.set('Aguarde a pausa ou o término da execução para apagar o histórico.');return
    modo=app.modo_execucao()
    app.mostrar_aviso('Apagar histórico',f'Tem certeza que deseja apagar o histórico de {ROTULOS[modo]}?\nOs processos da lista poderão ser executados novamente.',
        [('Sim',lambda:efetivar(app,modo)),('Não',app.fechar_aviso_controle)])

def efetivar(app,modo):
    if ocupado(app):return
    if modo!=app.modo_execucao():return
    app.fechar_aviso_controle()
    from tkinter import messagebox
    try:
        base=app.pasta.get().strip()
        # Uma nova rodada mantém os arquivos anteriores fora do diretório ativo.
        nova=None
        if modo!='saj' and base:
            raiz=Path(base).resolve()
            if raiz.name.startswith('Nova_execucao_'):raiz=raiz.parent
            nova=raiz/('Nova_execucao_'+datetime.now().strftime('%Y%m%d_%H%M%S')+'_'+uuid.uuid4().hex[:8])
            nova.mkdir(parents=True)
        limpar_arquivos(modo,base)
        if modo=='saj':
            for r in app.registros.values():
                r.update(resultado='',tentado=False)
                r.pop('_resultados_funcoes',None)
            for e in app.edicoes_manuais.values():e.pop('resultado',None)
            app.lote_retomavel=None;app.metricas=app.metricas.__class__()
            for iid,r in app.registros.items():app.tabela.set(iid,'resultado',r.get('erro') or 'Pronto para as ações selecionadas')
        else:
            prefixo={'minutar':'min','relacionamento':'rel','desdobramento':'des'}[modo]
            dados=getattr(app,prefixo+'_dados')
            for r in dados:
                for k in ('pdf','pdfs','protocolo','data_hora','nome_encontrado','resultado_nome','erro_nome','avisos'):r.pop(k,None)
                if modo=='minutar':r.update(resultado='PENDENTE' if not r.get('erro') else 'Não apto: '+r['erro'],pdf='',protocolo='')
                elif modo=='relacionamento':
                    r.update(resultado='PENDENTE' if r.get('apto_consulta',True) else 'NÃO APTO',quantidade='')
                    if r.get('apto_consulta',True):r['detalhe']=''
                else:r.update(estado='PENDENTE',resultado='Pronto para consultar',ordens=[],pdf='')
            setattr(app,prefixo+'_plano',[]);getattr(app,prefixo+'_falhas').clear();setattr(app,prefixo+'_pasta_atual','')
            if hasattr(app,prefixo+'_execucao'):getattr(app,prefixo+'_execucao').set('Execução atual: —')
            if modo=='relacionamento':app.rel_historicos=[]
            metricas=getattr(app,prefixo+'_metricas');setattr(app,prefixo+'_metricas',metricas.__class__());app.metricas=getattr(app,prefixo+'_metricas')
            if nova:
                app.pasta.set(str(nova));setattr(app,prefixo+'_destino',str(nova))
                cfgdir=getattr(app,prefixo+'_config_dir');cfgdir.mkdir(parents=True,exist_ok=True);cfgfile=cfgdir/'preferencias.json'
                try:cfg=json.loads(cfgfile.read_text(encoding='utf-8'))
                except (OSError,ValueError):cfg={}
                cfg['pasta']=str(nova);cfgfile.write_text(json.dumps(cfg,ensure_ascii=False),encoding='utf-8')
            getattr(app,prefixo+'_renderizar')()
        from controle_execucao import SinalExecucao
        app.parar=SinalExecucao();app._controle_preparacao=None;app._controle_pedido=None;app._controle_assinatura=None;app._repetir_explicitos=set();app._controle_normal=False
        app.log.configure(state='normal');app.log.delete('1.0','end');app.log.configure(state='disabled')
        app.progresso['value']=0;app.atual.set('Pronto para nova execução');app.definir_executando(False)
        app.estado.set('Histórico apagado. A lista está liberada para uma nova execução.')
    except (OSError,ValueError) as exc:messagebox.showerror('Apagar histórico',str(exc),parent=app.root)

def instalar(app,ttk):
    barra=ttk.Frame(app.btn_lote.master.master)
    barra.pack(after=app.btn_lote.master,fill='x',pady=(3,0))
    app.btn_apagar_historico=ttk.Button(barra,text='Apagar histórico',image=app.icone('trash',tamanho=16),compound='left',command=lambda:solicitar(app))
    app.btn_apagar_historico.pack(side='right',padx=4)
    app.controles.append(app.btn_apagar_historico)
