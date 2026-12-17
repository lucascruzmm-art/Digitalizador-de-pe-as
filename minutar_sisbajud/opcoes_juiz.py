"""Snapshot atômico da lista do juiz; não espera texto de itens que sumiram."""
SCRIPT=r'''(input)=>{
 const visible=e=>{if(!e||!e.isConnected)return false;const r=e.getBoundingClientRect(),s=getComputedStyle(e);return r.width>0&&r.height>0&&s.visibility!=='hidden'&&s.display!=='none'};
 if(!visible(input))return {nomes:[],items:[]};
 const rect=input.getBoundingClientRect();
 const ids=((input.getAttribute('aria-controls')||'')+' '+(input.getAttribute('aria-owns')||'')).trim().split(/\s+/).filter(Boolean);
 const owned=ids.map(id=>document.getElementById(id)).filter(e=>e&&e.isConnected);
 const popup='[role=listbox],[role=menu],[role=list],.ui-autocomplete-panel,.p-autocomplete-panel,.ui-dropdown-panel,.p-dropdown-panel,.ui-select-choices,.select2-drop,.autocomplete-suggestions,.dropdown-menu,.ng-dropdown-panel,.autocomplete,.mat-autocomplete-panel,.mat-mdc-autocomplete-panel,.md-autocomplete-suggestions-container,.md-autocomplete-suggestions,.select2-results,.select2-results__options,md-virtual-repeat-container';
 const option='[role=option],[role=menuitem],li,mat-option,md-option,ng-option,nb-option,ui-select-choice,.ng-option,.p-autocomplete-item,.p-dropdown-item,.ui-autocomplete-list-item,.ui-autocomplete-item,.mat-option,.mat-mdc-option,.select2-results__option';
 const near=e=>{const r=e.getBoundingClientRect();return r.bottom>=rect.bottom-5&&r.top>=rect.top-5&&r.top<=rect.bottom+650&&r.left<=rect.right+30&&r.right>=rect.left-30};
 let found=Array.from(document.querySelectorAll(option)).filter(e=>visible(e)&&!e.closest('[aria-disabled=true],[disabled]')&&(owned.length?owned.some(p=>p===e||p.contains(e)):near(e)&&!!e.closest(popup)));
 for(const panel of document.querySelectorAll(popup)){
  if(!visible(panel)||!(owned.length?owned.some(p=>p===panel||p.contains(panel)):near(panel)))continue;
  for(const e of panel.querySelectorAll('div,span')){
   if(!e.children.length&&visible(e)&&!e.closest(option)&&!e.closest('[aria-disabled=true],[disabled]')&&(e.innerText||'').trim())found.push(e);
  }
 }
 found=Array.from(new Set(found));found=found.filter(e=>!found.some(x=>x!==e&&e.contains(x)));
 const text=e=>(e.innerText||e.textContent||'').replace(/\s+/g,' ').trim();
 found=found.filter(e=>text(e)&&text(e).length<=240);
 return {items:found,nomes:found.map(text)};
}'''
def listar(frame,input):
    handle=frame.evaluate_handle(SCRIPT,input)
    props=handle.get_properties();nomes=props['nomes'].json_value();items=props['items'].get_properties()
    opcoes=[items[str(i)].as_element() for i in range(len(nomes))]
    for prop in props.values():prop.dispose()
    handle.dispose()
    return nomes,opcoes

def textos(frame,input):
    return frame.evaluate('input => ('+SCRIPT+')(input).nomes',input)
