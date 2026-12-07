// Motion Graphics Studio v5 — Proyectos + wizard 5 pasos + Estudio/Editor + Editar con IA
document.addEventListener('DOMContentLoaded',()=>{
 window._audioId=null; window._bgPath=null; window._project=null; window._currentScript=null;
 let wizStep=1;
 const f=document.getElementById('genForm');
 function showStep(n){
  wizStep=Math.max(1,Math.min(5,n));
  document.querySelectorAll('.wiz-step').forEach(el=>{el.style.display=(parseInt(el.dataset.step)===wizStep)?'':'none';});
  const lab=document.getElementById('wizStepLabel'); if(lab) lab.textContent=wizStep+' de 5';
  if(wizStep===5){const d=formData(); const rb=document.getElementById('reviewBox');
   if(rb) rb.innerHTML='<b>'+(d.title||'')+'</b><br>'+(d.description||'')+'<br>Formato: '+d.orientation+' '+d.resolution+' · Estilo: '+d.style+' · Presentador: '+d.character+' · Voz: '+(d.audio_mode==='own'?'Mi audio':'TTS');}
 }
 const np=document.getElementById('newProjectBtn');
 if(np) np.addEventListener('click',()=>{document.getElementById('wizard').style.display=''; document.getElementById('projectsCard').scrollIntoView(); showStep(1);});
 const wn=document.getElementById('wizNext'); if(wn) wn.addEventListener('click',()=>showStep(wizStep+1));
 const wb=document.getElementById('wizBack'); if(wb) wb.addEventListener('click',()=>showStep(wizStep-1));
 // Plantillas (solo las de la galería, no las tarjetas de proyecto)
 document.querySelectorAll('#tplGrid .tpl').forEach(el=>{
  el.addEventListener('click',()=>{
   const t=JSON.parse(el.dataset.tpl);
   document.querySelectorAll('#tplGrid .tpl').forEach(x=>x.classList.remove('active')); el.classList.add('active');
   if(!f) return;
   f.title.value=t.name; f.description.value=t.description; f.type.value=t.type; f.style.value=t.style;
   f.orientation.value=t.orientation; f.resolution.value=t.resolution; f.voice.value=t.voice; f.scenes.value=t.scenes;
  });
 });
 // Voz muestra
 const vb=document.getElementById('voiceBtn');
 if(vb) vb.addEventListener('click',async()=>{
  const v=document.getElementById('voiceSel').value; vb.textContent='⏳ Generando muestra…';
  const a=document.getElementById('voiceAudio'); a.src='/api/tts/sample/'+encodeURIComponent(v); a.classList.remove('hidden'); a.play().catch(()=>{});
  vb.textContent='🔊 Escuchar esta voz';
 });
 const lf=document.getElementById('logoFile');
 if(lf) lf.addEventListener('change',async()=>{if(!lf.files.length) return; const fd=new FormData(); fd.append('logo',lf.files[0]); const r=await fetch('/api/upload/logo',{method:'POST',body:fd}); const j=await r.json(); alert(j.message||'Logo guardado');});
 const bf=document.getElementById('bgFile');
 if(bf) bf.addEventListener('change',async()=>{if(!bf.files.length) return; const fd=new FormData(); fd.append('image',bf.files[0]); const r=await fetch('/api/upload/image',{method:'POST',body:fd}); const j=await r.json(); if(j.ok){window._bgPath=j.path; alert(j.message);} else alert(j.message);});
 // ---- Mi audio (v3, sin cambios) ----
 function drawWave(peaks){const c=document.getElementById('waveCanvas'); if(!c) return; const x=c.getContext('2d'); x.clearRect(0,0,c.width,c.height); x.fillStyle='#06b6d4'; const w=c.width/peaks.length; peaks.forEach((p,i)=>{const h=Math.max(3,p*c.height*0.9); x.fillRect(i*w+1,(c.height-h)/2,w-2,h);});}
 function showAudio(info){window._audioId=info.id; document.getElementById('audioInfo').classList.remove('hidden'); document.getElementById('audioName').textContent=info.name||info.original_name||'Mi audio'; document.getElementById('audioDur').textContent=(info.duration||0)+'s'; document.getElementById('audioSegs').textContent=(info.segments?info.segments.length:0)+' frases detectadas'; document.getElementById('audioTransc').textContent=info.message||''; const pl=document.getElementById('audioPlayer'); pl.src='/api/audio/'+info.id+'/play'; if(info.waveform) drawWave(info.waveform); const mo=document.getElementById('modeOwn'); mo.disabled=false; mo.checked=true; document.getElementById('autoScriptBtn').classList.remove('hidden');}
 async function uploadAudioFile(file){const fd=new FormData(); fd.append('audio',file); const r=await fetch('/api/audio/upload',{method:'POST',body:fd}); const j=await r.json(); if(!j.ok){alert('❌ '+j.message); return;} showAudio(j); alert('✅ '+j.message);}
 const dz=document.getElementById('dropZone'), af=document.getElementById('audioFile');
 if(dz&&af){dz.addEventListener('click',()=>af.click()); af.addEventListener('change',()=>{if(af.files.length) uploadAudioFile(af.files[0]);}); dz.addEventListener('dragover',e=>{e.preventDefault(); dz.style.borderColor='#f5c542';}); dz.addEventListener('dragleave',()=>{dz.style.borderColor='';}); dz.addEventListener('drop',e=>{e.preventDefault(); dz.style.borderColor=''; if(e.dataTransfer.files.length) uploadAudioFile(e.dataTransfer.files[0]);});}
 let mediaRec=null, recChunks=[];
 const rb2=document.getElementById('recordBtn'), sr2=document.getElementById('stopRecordBtn');
 if(rb2) rb2.addEventListener('click',async()=>{try{const stream=await navigator.mediaDevices.getUserMedia({audio:true}); mediaRec=new MediaRecorder(stream); recChunks=[]; mediaRec.ondataavailable=e=>recChunks.push(e.data); mediaRec.onstop=async()=>{const blob=new Blob(recChunks,{type:mediaRec.mimeType||'audio/webm'}); const file=new File([blob],'nota-de-voz.webm',{type:blob.type}); await uploadAudioFile(file); stream.getTracks().forEach(t=>t.stop());}; mediaRec.start(); rb2.classList.add('hidden'); sr2.classList.remove('hidden');}catch(e){alert('No se pudo usar el micrófono: '+e.message);}});
 if(sr2) sr2.addEventListener('click',()=>{if(mediaRec&&mediaRec.state!=='inactive') mediaRec.stop(); sr2.classList.add('hidden'); rb2.classList.remove('hidden');});
 document.querySelectorAll('.use-audio').forEach(b=>b.addEventListener('click',async()=>{const r=await fetch('/api/audio/'+b.dataset.id+'/waveform'); const j=await r.json(); showAudio({id:b.dataset.id,name:b.dataset.name,duration:parseFloat(b.dataset.dur),segments:[],waveform:j.waveform,message:'Audio cargado de tu biblioteca.'});}));
 const rmA=document.getElementById('removeAudioBtn');
 if(rmA) rmA.addEventListener('click',()=>{window._audioId=null; document.getElementById('audioInfo').classList.add('hidden'); document.getElementById('modeOwn').disabled=true; document.querySelector('input[name="audio_mode"][value="tts"]').checked=true; document.getElementById('autoScriptBtn').classList.add('hidden');});
 const asb=document.getElementById('autoScriptBtn');
 if(asb) asb.addEventListener('click',async()=>{if(!window._audioId) return; asb.textContent='⏳ Transcribiendo tu audio…'; const r=await fetch('/api/audio/'+window._audioId+'/auto-script',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({title:f.title.value||'Mi video con mi audio',scenes:parseInt(f.scenes.value||3)})}); const script=await r.json(); asb.textContent='✨ Auto-guion desde mi audio'; if(script.error){alert(script.error); return;} alert((script.transcribed||0)===script.total_scenes?'✅ Audio transcrito completo. Revisa y edita las escenas.':'⚠️ Revisa y edita las escenas con los tiempos de tu audio.'); showScenes(script);});
 // ---- Formulario / proyecto ----
 function formData(){const d=Object.fromEntries(new FormData(f).entries()); d.scenes=parseInt(d.scenes||3); d.music=!!f.music?.checked; d.intro_outro=!!f.intro_outro?.checked; d.normalize=!!f.normalize?.checked; d.audio_mode=document.querySelector('input[name="audio_mode"]:checked')?.value||'tts'; d.audio_id=window._audioId||null; d.background_image=window._bgPath||null; d.speed=parseFloat(d.speed||1); return d;}
 function showScenes(script){window._currentScript=script; const warn=document.getElementById('scriptWarn'); if(script.openrouter_error){warn.textContent='⚠️ OpenRouter no respondió ('+script.openrouter_error+'). Guion local usado.'; warn.classList.remove('hidden');} else if(warn){warn.classList.add('hidden');} const list=document.getElementById('sceneList'); list.innerHTML=''; script.scenes.forEach((sc,i)=>{const timing=(sc.start!==undefined)?` <span class="pill">⏱️ ${sc.start.toFixed(1)}s – ${sc.end.toFixed(1)}s</span>`:''; const div=document.createElement('div'); div.className='scene'; div.innerHTML=`<b>Escena ${i+1}</b>${timing}<label>Título<input data-k="heading" data-i="${i}" value="${(sc.heading||'').replace(/"/g,'&quot;')}"></label><label>Narración<textarea rows="2" data-k="narration" data-i="${i}">${sc.narration||''}</textarea></label><label>Texto en pantalla<input data-k="on_screen" data-i="${i}" value="${(sc.on_screen||'').replace(/"/g,'&quot;')}"></label><label>Animación de entrada <select data-k="animation" data-i="${i}"><option value="pop">Pop</option><option value="bounce">Rebote</option><option value="slide">Deslizar</option><option value="zoom">Zoom</option><option value="fade">Fundido</option></select></label>`; const sel=div.querySelector('select'); if(sc.animation) sel.value=sc.animation; list.appendChild(div);});}
 function collectScript(){const s=JSON.parse(JSON.stringify(window._currentScript)); document.querySelectorAll('#sceneList [data-k]').forEach(el=>{s.scenes[parseInt(el.dataset.i)][el.dataset.k]=el.value;}); return s;}
 async function openStudio(project){window._project=project; document.getElementById('studio').style.display=''; document.getElementById('studioTitle').textContent=project.title; showScenes(project.script||{scenes:[]}); document.getElementById('studio').scrollIntoView({behavior:'smooth'});}
 const cpb=document.getElementById('createProjectBtn');
 if(cpb) cpb.addEventListener('click',async()=>{const d=formData(); if(!d.title||!d.description){alert('Escribe el título y la descripción primero.'); return;} cpb.textContent='⏳ Creando proyecto con IA…'; const r=await fetch('/api/projects',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)}); const p=await r.json(); cpb.textContent='🤖 Crear proyecto con IA'; if(p.error){alert(p.error); return;} window._project=p; document.getElementById('projectCreatedMsg').textContent='✅ Proyecto creado con IA ('+(p.script.source||'')+'): '+(p.script.scenes||[]).length+' escenas. Sigue configurando.'; showStep(2);});
 const esb=document.getElementById('enterStudioBtn');
 if(esb) esb.addEventListener('click',async()=>{const d=formData(); if(window._project){const r=await fetch('/api/projects/'+window._project.id,{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify({...d,scenes_count:d.scenes})}); window._project=await r.json(); openStudio(window._project);} else {const r=await fetch('/api/projects',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)}); window._project=await r.json(); openStudio(window._project);}});
 document.querySelectorAll('.open-project').forEach(b=>b.addEventListener('click',async()=>{const r=await fetch('/api/projects/'+b.dataset.id); const p=await r.json(); if(p.error){alert(p.error); return;} openStudio(p);}));
 document.querySelectorAll('.dup-project').forEach(b=>b.addEventListener('click',async()=>{await fetch('/api/projects/'+b.dataset.id+'/duplicate',{method:'POST'}); location.reload();}));
 document.querySelectorAll('.del-project').forEach(b=>b.addEventListener('click',async()=>{if(!confirm('¿Eliminar este proyecto?')) return; await fetch('/api/projects/'+b.dataset.id,{method:'DELETE'}); location.reload();}));
 const spb=document.getElementById('saveProjectBtn');
 if(spb) spb.addEventListener('click',async()=>{if(!window._project) return; const d=formData(); const r=await fetch('/api/projects/'+window._project.id,{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify({...d,script:collectScript(),scenes_count:d.scenes})}); const p=await r.json(); window._project=p; document.getElementById('saveMsg').textContent='✅ Proyecto guardado.';});
 const aeb=document.getElementById('aiEditBtn');
 if(aeb) aeb.addEventListener('click',async()=>{if(!window._project){alert('Abre un proyecto primero.'); return;} const txt=document.getElementById('aiEditText').value.trim(); if(!txt){alert('Describe qué quieres cambiar.'); return;} aeb.textContent='⏳ Editando con IA…'; const r=await fetch('/api/projects/'+window._project.id+'/ai-edit',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({instruction:txt})}); const j=await r.json(); aeb.textContent='✨ Aplicar cambio con IA'; const msg=document.getElementById('aiEditMsg'); if(j.ok){window._project=j.project; msg.textContent='✅ ('+j.source+') '+j.changes.join(' · ')+(j.note?' — '+j.note:''); showScenes(j.project.script);} else {msg.textContent='❌ '+(j.error||'No se pudo aplicar el cambio.');}});
 // ---- Generar video (desde el Estudio) ----
 function startPoll(job_id){const job=document.getElementById('job'); job.classList.remove('hidden'); document.getElementById('scheduleBox').classList.remove('hidden'); const poll=setInterval(async()=>{const s=await (await fetch('/api/jobs/'+job_id)).json(); document.getElementById('barFill').style.width=(s.progress||0)+'%'; document.getElementById('jobStatus').textContent=s.status+' — '+(s.progress||0)+'%'; document.getElementById('jobLog').textContent=(s.log||[]).join('\n'); if(s.status==='done'){clearInterval(poll); const v=document.getElementById('preview'); v.src='/api/jobs/'+job_id+'/download'; v.classList.remove('hidden'); const dl=document.getElementById('downloadBtn'); dl.href='/api/jobs/'+job_id+'/download'; dl.classList.remove('hidden'); const sr=document.getElementById('srtBtn'); sr.href='/api/jobs/'+job_id+'/srt'; sr.classList.remove('hidden'); const th=document.getElementById('thumbBtn'); th.href='/api/jobs/'+job_id+'/thumbnail'; th.target='_blank'; th.classList.remove('hidden'); const pb=document.getElementById('publishBtn'); pb.classList.remove('hidden'); pb.onclick=async()=>{const pr=await fetch('/api/publish/facebook',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({job_id})}); const pd=await pr.json(); document.getElementById('publishMsg').textContent=pd.message;}; const sb=document.getElementById('scheduleBtn'); sb.onclick=async()=>{const at=document.getElementById('scheduleAt').value.replace('T',' '); const pr=await fetch('/api/schedule/facebook',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({job_id,publish_at:at})}); const pd=await pr.json(); document.getElementById('scheduleMsg').textContent=pd.message;};}
  if(s.status==='error'){clearInterval(poll);}},2000);}
 const reb=document.getElementById('renderEditedBtn');
 if(reb) reb.addEventListener('click',async()=>{
  if(!window._project){alert('Crea o abre un proyecto primero.'); return;}
  const d=formData(); d.script=collectScript();
  // Guardar los cambios del editor en el proyecto y generar desde el proyecto
  await fetch('/api/projects/'+window._project.id,{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify({...d,script:d.script})});
  const r=await fetch('/api/projects/'+window._project.id+'/generate',{method:'POST'}); const j=await r.json();
  if(j.error){alert(j.error); return;} startPoll(j.job_id);
 });
 if(f) f.addEventListener('submit',e=>e.preventDefault());
 const bb=document.getElementById('batchBtn');
 if(bb) bb.addEventListener('click',async()=>{const lines=document.getElementById('batchText').value.split('\n').map(s=>s.trim()).filter(Boolean); const videos=lines.map(l=>{const [t,...rest]=l.split('|'); return {title:t.trim(),description:rest.join('|').trim()||t.trim()};}); if(!videos.length){alert('Escribe al menos un título.'); return;} const d=formData(); const r=await fetch('/api/batch',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({...d,videos})}); const j=await r.json(); document.getElementById('batchMsg').textContent=j.job_ids?`✅ Lote creado: ${j.count} videos en cola.`:(j.error||'Error'); if(j.job_ids) startPoll(j.job_ids[0]);});
 const bn=document.getElementById('backupNow');
 if(bn) bn.addEventListener('click',async()=>{bn.textContent='⏳ Respaldando…'; const r=await fetch('/api/backup/now',{method:'POST'}); const j=await r.json(); document.getElementById('backupMsg').textContent=j.message; bn.textContent='☁️ Respaldar ahora en Supabase';});
 const br=document.getElementById('backupRestore');
 if(br) br.addEventListener('click',async()=>{const r=await fetch('/api/backup/restore'); const j=await r.json(); document.getElementById('backupMsg').textContent=j.message+' ('+(j.videos||[]).length+' videos en la nube)';});
});
