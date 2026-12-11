"""Inspeção local, sem cliques, leitura de senhas ou transmissão de documentos."""
import hashlib,json
from pathlib import Path
from urllib.parse import urlsplit
VERSAO='1.3.58'

def salvar_diagnostico(page,pasta,erro,motor):
 dados=page.evaluate(r'''()=>{
  const texto=e=>(e.innerText||'').slice(0,120000);
  const tabelas=[...document.querySelectorAll('table,mat-table,[role="table"]')].map(t=>({tag:t.tagName,visivel:!!t.getClientRects().length,cabecalhos:[...t.querySelectorAll('th,mat-header-cell,[role="columnheader"]')].map(texto),linhas:[...t.querySelectorAll('tr,mat-row,[role="row"]')].slice(-5).map(l=>({texto:texto(l),cor:getComputedStyle(l).backgroundColor,celulas:[...l.querySelectorAll('td,mat-cell,[role="cell"]')].map(c=>({texto:texto(c),cor:getComputedStyle(c).backgroundColor}))}))}));
  const raiz=document.body.cloneNode(true);
  raiz.querySelectorAll('script,style,input,textarea,select,iframe,object,embed,svg,canvas,img,link,meta,template').forEach(e=>e.remove());
  for(const e of [raiz,...raiz.querySelectorAll('*')])for(const a of [...e.attributes])if(!['class','id','role','aria-label','aria-expanded','colspan','rowspan'].includes(a.name))e.removeAttribute(a.name);
  return {texto:texto(document.body),tabelas,paineis:document.querySelectorAll('mat-expansion-panel,.mat-expansion-panel').length,shadow_hosts:[...document.querySelectorAll('*')].filter(e=>e.shadowRoot).map(e=>e.tagName),html:raiz.innerHTML};
 }''')
 dados['leitura_juiz']=getattr(erro,'detalhes_ocr',None)
 dados['deposito_judicial']=getattr(erro,'detalhes_deposito',None)
 html=dados.pop('html');modulo=Path(motor).resolve();u=urlsplit(page.url)
 dados.update(versao_diagnostico=VERSAO,motor=str(modulo),sha256_motor=hashlib.sha256(modulo.read_bytes()).hexdigest(),pagina=u.scheme+'://'+u.netloc+u.path,erro=str(erro))
 pasta=Path(pasta)/'_diagnostico_juiz';pasta.mkdir(parents=True,exist_ok=True)
 (pasta/'estrutura.html').write_text('<!doctype html><meta charset="utf-8"><title>Estrutura local sem controles e scripts</title>'+html,encoding='utf-8')
 destino=pasta/'diagnostico.json';destino.write_text(json.dumps(dados,ensure_ascii=False,indent=2),encoding='utf-8')
 return destino
