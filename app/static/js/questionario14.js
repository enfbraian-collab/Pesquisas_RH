'use strict';
const root=document.querySelector('#questionario');
if(root){
 const estado=document.querySelector('#estado'); let fila=Promise.resolve(); const falhas=new Set(); let pendentes=0;
 async function post(url,data){const r=await fetch(url,{method:'POST',headers:{'Content-Type':'application/json','X-CSRFToken':root.dataset.csrf},body:JSON.stringify(data)});const j=await r.json();if(!r.ok)throw Error(j.erro||'Falha na operação');return j;}
 function valor(f){const tipo=f.dataset.tipo;if(tipo==='LIKERT')return f.querySelector('input:checked')?.value??null;if(tipo==='SELECAO_UNICA'||tipo==='SELECAO_MULTIPLA'){const a=[...f.querySelectorAll('input:checked')].map(x=>x.value);return a.length?a:null;}if(tipo==='ESCALA_NUMERICA'&&f.querySelector('.escala14'))return f.querySelector('input[type=radio]:checked')?.value??null;const x=f.querySelector('select,textarea,input[type=number]');const v=x.value.trim();return v===''?null:tipo==='LISTA_SELECAO'?[v]:v;}
 function salvar(f){const v=valor(f);pendentes++;estado.textContent='Salvando…';fila=fila.then(async()=>{try{const j=await post(root.dataset.save,{id:f.dataset.id,valor:v});falhas.delete(f);const p=document.querySelector('#progresso');p.value=j.respondidas;document.querySelector('#contagem').textContent=`${j.respondidas} de ${p.max} respondidas`;estado.textContent=falhas.size?'Há respostas não salvas.':'Respostas salvas.';}catch(e){falhas.add(f);estado.textContent=e.message+' Altere a resposta para tentar novamente.';}finally{pendentes--;}});}

 function normalizarBusca(s){return s.normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase().trim();}
 function prepararLista(f){
  const busca=f.querySelector('.busca14'); if(!busca)return ()=>{};
  const lista=f.querySelector('select'); const total=f.querySelector('.total-lista14');
  const selecionado=f.querySelector('.selecionado14');
  const original=[...lista.options].map(o=>o.cloneNode(true));
  const atualizarSelecao=()=>{selecionado.textContent=lista.value?'Selecionado: '+lista.selectedOptions[0].textContent:'';};
  function filtrar(){
   const atual=lista.value; const termos=normalizarBusca(busca.value).split(/\s+/).filter(Boolean);
   const encontrados=original.slice(1).filter(o=>termos.every(t=>normalizarBusca(o.textContent).includes(t)));
   const visiveis=original.slice(1).filter(o=>o.value===atual||encontrados.includes(o));
   lista.replaceChildren(original[0].cloneNode(true),...visiveis.map(o=>o.cloneNode(true)));
   lista.value=atual;
   total.textContent=encontrados.length+' de '+(original.length-1)+' opções encontradas'+(atual&&!encontrados.some(o=>o.value===atual)?' (seleção atual mantida)':'');
   atualizarSelecao();
  }
  busca.addEventListener('input',filtrar);
  busca.addEventListener('change',e=>e.stopPropagation());
  lista.addEventListener('change',filtrar);
  f.querySelector('.filtro-lista14').hidden=false; filtrar();
  return ()=>{busca.value='';filtrar();};
 }
 for(const f of root.querySelectorAll('.pergunta')){const resetLista=prepararLista(f);const t=f.querySelector('textarea');if(t){const c=f.querySelector('.contador');const atualizar=()=>c.textContent=`${t.value.length}/${t.maxLength} caracteres`;atualizar();t.addEventListener('input',atualizar);}f.addEventListener('change',()=>salvar(f));f.querySelector('.limpar14')?.addEventListener('click',()=>{for(const x of f.querySelectorAll('input,textarea,select')){if(x.type==='radio'||x.type==='checkbox')x.checked=false;else x.value='';}resetLista();if(t)t.dispatchEvent(new Event('input'));salvar(f);});}
 async function pronto(){await fila;if(falhas.size){estado.textContent='Corrija as respostas não salvas antes de continuar.';return false;}return true;}
 for(const b of root.querySelectorAll('[data-ir]'))b.addEventListener('click',async()=>{b.disabled=true;try{if(await pronto()){await post(root.dataset.nav,{pagina:Number(b.dataset.ir)});location.href=root.dataset.destino||location.pathname;}}catch(e){estado.textContent=e.message;}finally{b.disabled=false;}});
 for(const a of root.querySelectorAll('[data-saida]'))a.addEventListener('click',async e=>{e.preventDefault();if(await pronto())location.href=a.href;});
 const sair=document.querySelector('#sair14');sair?.addEventListener('submit',async e=>{e.preventDefault();if(await pronto())sair.submit();});
 window.addEventListener('beforeunload',e=>{if(pendentes||falhas.size){e.preventDefault();e.returnValue='';}});
}
