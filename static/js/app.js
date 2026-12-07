document.addEventListener('DOMContentLoaded',()=>{
 // --- Plantillas ---
 document.querySelectorAll('.tpl').forEach(el=>{
  el.addEventListener('click',()=>{
   const t=JSON.parse(el.dataset.tpl);
   document.querySelectorAll('.tpl').forEach(x=>x.classList.remove('active'));
   el.classList.add('active');
   const f=document.getElementById('genForm'); if(!f) return;
   f.title.value=t.name; f.description.value=t.description;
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
 // --- Imagen de fondo propia ---
 window._bgPath=null;
 const bf=document.getElementById('bgFile');
 if(bf) bf.addEventListener('change',async()=>{
  if(!bf.files.length) return;
  const fd=new FormData(); fd.append('image',bf.files[0]);
  const r=await fetch('/api/upload/image',{method:'POST',body:fd});
  const j=await r.json(); if(j.ok){window._bgPath=j.path; alert(j.message);} else alert(j.message);
 });
 // ================= MI AUDIO (v3) =================
 window._audioId=null; window._audioWave=null;
 function drawWave(peaks){
  const c=document.getElementById('waveCanvas'); if(!c) return;
  const x=c.getContext('2d'); x.clearRect(0,0,c.width,c.height);
  x.fillStyle='#06b6d4';
  const w=c.width/peaks.length;
  peaks.forEach((p,i)=>{const h=Math.max(3,p*c.height*0.9); x.fillRect(i*w+1,(c.height-h)/2,w-2,h);});
 }
 function showAudio(info){
  window._audioId=info.id; window._audioWave=info.waveform;
  document.getElementById('audioInfo').classList.remove('hidden');
  document.getElementById('audioName').textContent=info.name||info.original_name||'Mi audio';
  document.getElementById('audioDur').textContent=(info.duration||0)+'s';
  document.getElementById('audioSegs').textContent=(info.segments?info.segments.length:0)+' frases detectadas';
  document.getElementById('audioTransc').textContent=info.message||'';
  const pl=document.getElementById('audioPlayer');
  pl.src='/api/audio/'+info.id+'/play';
  if(info.waveform) drawWave(info.waveform);
  const mo=document.getElementById('modeOwn'); mo.disabled=false; mo.checked=true;
  document.getElementById('autoScriptBtn').classList.remove('hidden');
 }
 async function uploadAudioFile(file){
  const fd=new FormData(); fd.append('audio',file);
  const r=await fetch('/api/audio/upload',{method:'POST',body:fd});
  const j=await r.json();
  if(!j.ok){alert('❌ '+j.message); return;}
  showAudio(j); alert('✅ '+j.message);
 }
 const dz=document.getElementById('dropZone'), af=document.getElementById('audioFile');
 if(dz&&af){
  dz.addEventListener('click',()=>af.click());
  af.addEventListener('change',()=>{if(af.files.length) uploadAudioFile(af.files[0]);});
  dz.addEventListener('dragover',e=>{e.preventDefault(); dz.style.borderColor='#f5c542';});
  dz.addEventListener('dragleave',()=>{dz.style.borderColor='';});
  dz.addEventListener('drop',e=>{e.preventDefault(); dz.style.borderColor=''; if(e.dataTransfer.files.length) uploadAudioFile(e.dataTransfer.files[0]);});
 }
 // Grabar nota de voz con el micrófono
 let mediaRec=null, recChunks=[];
 const rb2=document.getElementById('recordBtn'), sr2=document.getElementById('stopRecordBtn');
 if(rb2) rb2.addEventListener('click',async()=>{
  try{
   const stream=await navigator.mediaDevices.getUserMedia({audio:true});
   mediaRec=new MediaRecorder(stream); recChunks=[];
   mediaRec.ondataavailable=e=>recChunks.push(e.data);
   mediaRec.onstop=async()=>{
    const blob=new Blob(recChunks,{type:mediaRec.mimeType||'audio/webm'});
    const file=new File([blob],'nota-de-voz.webm',{type:blob.type});
    await uploadAudioFile(file);
    stream.getTracks().forEach(t=>t.stop());
   };
   mediaRec.start(); rb2.classList.add('hidden'); sr2.classList.remove('hidden');
  }catch(e){alert('No se pudo usar el micrófono: '+e.message);}
 });
 if(sr2) sr2.addEventListener('click',()=>{if(mediaRec&&mediaRec.state!=='inactive') mediaRec.stop(); sr2.classList.add('hidden'); rb2.classList.remove('hidden');});
 // Usar un audio guardado
 document.querySelectorAll('.use-audio').forEach(b=>b.addEventListener('click',async()=>{
  const r=await fetch('/api/audio/'+b.dataset.id+'/waveform'); const j=await r.json();
  showAudio({id:b.dataset.id, name:b.dataset.name, duration:parseFloat(b.dataset.dur), segments:[], waveform:j.waveform, message:'Audio cargado de tu biblioteca.'});
 }));
 const rmA=document.getElementById('removeAudioBtn');
 if(rmA) rmA.addEventListener('click',()=>{
  window._audioId=null; document.getElementById('audioInfo').classList.add('hidden');
  document.getElementById('modeOwn').disabled=true;
  document.querySelector('input[name="audio_mode"][value="tts"]').checked=true;
  document.getElementById('autoScriptBtn').classList.add('hidden');
 });
 // Auto-guion desde mi audio (transcripción gratis)
 const asb=document.getElementById('autoScriptBtn');
 if(asb) asb.addEventListener('click',async()=>{
  if(!window._audioId) return;
  asb.textContent='⏳ Transcribiendo tu audio…';
  const f=document.getElementById('genForm');
  const r=await fetch('/api/audio/'+window._audioId+'/auto-script',{method:'POST',headers:{'Content-Type':'application/json'},
   body:JSON.stringify({title:f.title.value||'Mi video con mi audio', scenes:parseInt(f.scenes.value||3)})});
  const script=await r.json();
  asb.textContent='✨ Auto-guion desde mi audio';
  if(script.error){alert(script.error); return;}
  const n=script.transcribed||0;
  alert(n===script.total_scenes?'✅ Audio transcrito completo. Revisa y edita las escenas.':
        n>0?`⚠️ Se transcribieron ${n} de ${script.total_scenes} escenas. Edita el texto de las demás.`:
        '⚠️ No se pudo transcribir el audio. Las escenas están temporizadas por tus pausas: edita el texto de cada una.');
  showScenes(script);
 });
 // --- Formulario principal ---
 const f=document.getElementById('genForm'); if(!f) return;
 let currentScript=null;
 function formData(){
  const d=Object.fromEntries(new FormData(f).entries());
  d.scenes=parseInt(d.scenes||3); d.music=!!f.music?.checked; d.intro_outro=!!f.intro_outro?.checked;
  d.normalize=!!f.normalize?.checked; d.trim_silence=!!f.trim_silence?.checked;
  d.audio_mode=document.querySelector('input[name="audio_mode"]:checked')?.value||'tts';
  d.audio_id=window._audioId||null;
  d.background_image=window._bgPath||null;
  d.speed=parseFloat(d.speed||1);
  return d;
 }
 function showScenes(script){
  currentScript=script;
  const warn=document.getElementById('scriptWarn');
  if(script.openrouter_error){ warn.textContent='⚠️ OpenRouter no respondió ('+script.openrouter_error+'). Guion local usado: el video se crea igual. Revisa tu token en Administración.'; warn.classList.remove('hidden'); }
  else if(warn){ warn.classList.add('hidden'); }
  const box=document.getElementById('scriptBox'); box.classList.remove('hidden');
  const list=document.getElementById('sceneList'); list.innerHTML='';
  script.scenes.forEach((sc,i)=>{
   const timing=(sc.start!==undefined)?` <span class="pill">⏱️ ${sc.start.toFixed(1)}s – ${sc.end.toFixed(1)}s</span>`:'';
   const div=document.createElement('div'); div.className='scene';
   div.innerHTML=`<b>Escena ${i+1}</b>${timing}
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
  document.getElementById('scheduleBox').classList.remove('hidden');
  const poll=setInterval(async()=>{
   const s=await (await fetch('/api/jobs/'+job_id)).json();
   document.getElementById('barFill').style.width=(s.progress||0)+'%';
   document.getElementById('jobStatus').textContent=s.status+' — '+(s.progress||0)+'%';
   document.getElementById('jobLog').textContent=(s.log||[]).join('\n');
   if(s.status==='done'){
    clearInterval(poll);
    const v=document.getElementById('preview'); v.src='/api/jobs/'+job_id+'/download'; v.classList.remove('hidden');
    const dl=document.getElementById('downloadBtn'); dl.href='/api/jobs/'+job_id+'/download'; dl.classList.remove('hidden');
    const sr=document.getElementById('srtBtn'); sr.href='/api/jobs/'+job_id+'/srt'; sr.classList.remove('hidden');
    const th=document.getElementById('thumbBtn'); th.href='/api/jobs/'+job_id+'/thumbnail'; th.target='_blank'; th.classList.remove('hidden');
    const pb=document.getElementById('publishBtn'); pb.classList.remove('hidden');
    pb.onclick=async()=>{const pr=await fetch('/api/publish/facebook',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({job_id})});const pd=await pr.json();document.getElementById('publishMsg').textContent=pd.message;};
    const sb=document.getElementById('scheduleBtn');
    sb.onclick=async()=>{const at=document.getElementById('scheduleAt').value.replace('T',' ');
     const pr=await fetch('/api/schedule/facebook',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({job_id,publish_at:at})});
     const pd=await pr.json(); document.getElementById('scheduleMsg').textContent=pd.message;};
   }
   if(s.status==='error'){clearInterval(poll);}
  },2000);
 }
 f.addEventListener('submit',async e=>{
  e.preventDefault();
  const d=formData();
  if(d.audio_mode==='own'&&!d.audio_id){alert('Elegiste “Usar MI audio” pero no subiste ninguno. Sube tu audio arriba o elige voz TTS.'); return;}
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
 // --- Lote ---
 const bb=document.getElementById('batchBtn');
 if(bb) bb.addEventListener('click',async()=>{
  const lines=document.getElementById('batchText').value.split('\n').map(s=>s.trim()).filter(Boolean);
  const videos=lines.map(l=>{const [t,...rest]=l.split('|'); return {title:t.trim(), description:rest.join('|').trim()||t.trim()};});
  if(!videos.length){alert('Escribe al menos un título.'); return;}
  const d=formData();
  const r=await fetch('/api/batch',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({...d, videos})});
  const j=await r.json();
  document.getElementById('batchMsg').textContent=j.job_ids?`✅ Lote creado: ${j.count} videos en cola.`:(j.error||'Error');
  if(j.job_ids) startPoll(j.job_ids[0]);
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
