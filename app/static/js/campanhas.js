document.addEventListener('DOMContentLoaded', () => {
 const search=document.getElementById('camp-search'), status=document.getElementById('camp-status'), rows=[...document.querySelectorAll('[data-camp-row]')], empty=document.getElementById('camp-empty');
 const norm=s=>s.normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase();
 function filter(){let count=0;rows.forEach(r=>{const show=norm(r.dataset.search).includes(norm(search.value.trim()))&&(!status.value||r.dataset.status===status.value);r.hidden=!show;if(show)count++;});if(empty)empty.hidden=count>0||rows.length===0;}
 if(search&&status){search.addEventListener('input',filter);status.addEventListener('change',filter);}
 const input=document.getElementById('perguntas_por_tela'), estimate=document.getElementById('camp-estimate');
 function update(){const n=Number(input.value);estimate.textContent=Number.isInteger(n)&&n>=1&&n<=10?`Simulação com 60 perguntas: ${Math.ceil(60/n)} telas de respostas.`:'Informe de 1 a 10 perguntas por tela.';}
 if(input&&estimate){input.addEventListener('input',update);update();}
 document.querySelectorAll('[data-camp-confirm]').forEach(f=>f.addEventListener('submit',e=>{if(!window.confirm('Confirma o cancelamento definitivo desta campanha?'))e.preventDefault();}));
});