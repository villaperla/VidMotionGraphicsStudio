document.addEventListener('DOMContentLoaded',()=>{
 // --- Plantillas: rellenan el formulario ---
 document.querySelectorAll('.tpl').forEach(el=>{
  el.addEventListener('click',()=>{
   const t=JSON.parse(el.dataset.tpl);
   document.querySelectorAll('.tpl').forEach(x=>x.classList.remove('active'));
   el.classList.add('active');
   const f=document.getElementById('genForm'); if(!f) return;
   f.title.value=t.name;
   f.description.value=t.description;
   f.type.value=t.type; f.style.value=t.style; f.orientation.value=t.orientation;
   f.resolution.value=t.resolution; f.voice.value=t.voice; f.scenes.value=t.scenes;
   f.scrollIntoView({behavior:'smooth'});
  });
 });
 // --- Escuchar voz ---
 const vb=document.getElementById('voiceBtn');
 if(vb) vb.addEventListener('click',async()=>{
  const v=document.getElementById('voiceSel').value;
  vb.textContent='⏳ Generando muestra…';
  const a=document.getElementById('voiceAudio');
  a.src='/api/tts/sample/'+encodeURIComponent(v); a.classList.remove('hidden'); a.play().catch(()=>{});
  vb.textContent='🔊 Escuchar esta voz';
 });
 // --- Subir logo ---
 const lf=document.getElementById('logoFile');
 if(lf) lf.addEventListener('change',async()=>{
  if(!lf.files.length) return;
  const fd=new FormData(); fd.append('logo',lf.files[0]);
  const r=await fetch('/api/upload/logo',{method:'POST',body:fd});
  const j=await r.json(); alert(j.message||'Logo guardado');
 });
 const f=document.getElementById('genForm'); if(!f) return;
 let currentScript=null;
 function formData(){
  const d=Object.fromEntries(new FormData(f).entries());
  d.scenes=parseInt(d.scenes||3); d.music=!!f.music?.checked; d.intro_outro=!!f.intro_outro?.checked;
  return d;
 }
 function showScenes(script){
  currentScript=script;
  const box=document.getElementById('scriptBox'); box.classList.remove('hidden');
  const list=document.getElementById('sceneList'); list.innerHTML='';
  script.scenes.forEach((sc,i)=>{
   const div=document.createElement('div'); div.className='scene';
   div.innerHTML=`<b>Escena ${i+1}</b>
    <label>Título<input data-k="heading" data-i="${i}" value="${(sc.heading||'').replace(/"/g,'&quot;')}"></label>
    <label>Narración<textarea rows="2" data-k="narration" data-i="${i}">${sc.narration||''}</textarea></label>
    <label>Texto en pantalla<input data-k="on_screen" data-i="${i}" value="${(sc.on_screen||'').replace(/"/g,'&quot;')}"></label>`;
   list.appendChild(div);
  });
  box.scrollIntoView({behavior:'smooth'});
 }
 function collectScript(){
  const s=JSON.parse(JSON.stringify(currentScript));
  document.querySelectorAll('#sceneList [data-k]').forEach(el=>{
   s.scenes[parseInt(el.dataset.i)][el.dataset.k]=el.value;
  });
  return s;
 }
 function startPoll(job_id){
  const job=document.getElementById('job'); job.classList.remove('hidden');
  const poll=setInterval(async()=>{
   const s=await (await fetch('/api/jobs/'+job_id)).json();
   document.getElementById('barFill').style.width=(s.progress||0)+'%';
   document.getElementById('jobStatus').textContent=s.status+' — '+(s.progress||0)+'%';
   document.getElementById('jobLog').textContent=(s.log||[]).join('\n');
   if(s.status==='done'){
    clearInterval(poll);
    const v=document.getElementById('preview'); v.src='/api/jobs/'+job_id+'/download'; v.classList.remove('hidden');
    const dl=document.getElementById('downloadBtn'); dl.href='/api/jobs/'+job_id+'/download'; dl.classList.remove('hidden');
    const pb=document.getElementById('publishBtn'); pb.classList.remove('hidden');
    pb.onclick=async()=>{const pr=await fetch('/api/publish/facebook',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({job_id})});const pd=await pr.json();document.getElementById('publishMsg').textContent=pd.message;};
   }
   if(s.status==='error'){clearInterval(poll);}
  },2000);
 }
 f.addEventListener('submit',async e=>{
  e.preventDefault();
  const d=formData();
  if(document.getElementById('editScenes')?.checked){
   const r=await fetch('/api/script',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)});
   const script=await r.json(); showScenes(script); return;
  }
  const r=await fetch('/api/generate',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)});
  const j=await r.json(); startPoll(j.job_id);
 });
 const rb=document.getElementById('renderEditedBtn');
 if(rb) rb.addEventListener('click',async()=>{
  const d=formData(); d.script=collectScript();
  const r=await fetch('/api/render',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)});
  const j=await r.json(); startPoll(j.job_id);
 });
 // --- Botones de respaldo (Admin) ---
 const bn=document.getElementById('backupNow');
 if(bn) bn.addEventListener('click',async()=>{
  bn.textContent='⏳ Respaldando…';
  const r=await fetch('/api/backup/now',{method:'POST'}); const j=await r.json();
  document.getElementById('backupMsg').textContent=j.message; bn.textContent='☁️ Respaldar ahora en Supabase';
 });
 const br=document.getElementById('backupRestore');
 if(br) br.addEventListener('click',async()=>{
  const r=await fetch('/api/backup/restore'); const j=await r.json();
  document.getElementById('backupMsg').textContent=j.message+' ('+(j.videos||[]).length+' videos en la nube)';
 });
});
