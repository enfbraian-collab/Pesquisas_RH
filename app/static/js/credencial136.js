const codigo=document.getElementById('codigo');
const aviso=document.getElementById('aviso');
document.getElementById('copiar').addEventListener('click',async()=>{try{await navigator.clipboard.writeText(codigo.value);aviso.textContent='Código copiado.';}catch{codigo.select();aviso.textContent='Selecione e copie manualmente.';}});
document.getElementById('salvar').addEventListener('click',()=>{const u=URL.createObjectURL(new Blob(['Código de recuperação GPTW: '+codigo.value+'\nGuarde em local seguro.'],{type:'text/plain'}));const a=document.createElement('a');a.href=u;a.download='gptw-recuperacao.txt';a.click();setTimeout(()=>URL.revokeObjectURL(u),1000);});
document.getElementById('guardado').addEventListener('change',e=>{document.getElementById('prosseguir').hidden=!e.target.checked;});
