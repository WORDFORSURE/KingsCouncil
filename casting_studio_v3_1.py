"""KingsCouncil International Casting Studio v3.

Run from the KingsCouncil root with python -B casting_studio_v3.py.
Reuses the existing audition_server.py engine and HTTP authorization.
Does not change profiles, recordings, the original HTML, or the original server.
"""
import argparse
import io
import logging
import wave
import numpy as np
import importlib.util
import itertools
import json
import math
import re
from pathlib import Path
from http.server import ThreadingHTTPServer

HERE = Path(__file__).resolve().parent
STUDIO = HERE if HERE.name == "voice_auditions" else HERE / "voice_auditions"
HOST, PORT = "127.0.0.1", 8082
ORIGIN = f"http://{HOST}:{PORT}"

HTML = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>KingsCouncil | International Casting Chamber</title>
<style>
:root{color-scheme:dark;--bg:#151514;--panel:#22211e;--ink:#ece4d4;--mute:#b8ae9c;--gold:#d8b77a;--line:#6d5836;--field:#191918;--green:#a9cfaa;--red:#efaaaa}
*{box-sizing:border-box}body{margin:0;background:radial-gradient(ellipse at 50% 0%,#32291e 0%,var(--bg) 45%);color:var(--ink);font:16px Georgia,'Times New Roman',serif;padding-bottom:116px}
button,input,textarea,select{font:14px system-ui,sans-serif;color:var(--ink);background:var(--field);border:1px solid #796644;border-radius:5px;padding:10px}
button,select,input[type=checkbox],input[type=range]{cursor:pointer}button:hover:not(:disabled),button.active{background:#4e4028;border-color:var(--gold)}button:disabled{opacity:.45;cursor:not-allowed}button:focus-visible,input:focus-visible,textarea:focus-visible,select:focus-visible{outline:2px solid #efd59b;outline-offset:2px}
header,main{max-width:1240px;margin:auto;padding:26px 26px 0}header{padding-top:36px;padding-bottom:24px;border-bottom:1px solid var(--line);text-align:center}.emblem{display:inline-block;color:var(--gold);font-size:24px;line-height:1;padding:9px 12px;border:1px solid var(--line);border-radius:3px;transform:rotate(45deg);margin:0 0 12px}.emblem span{display:inline-block;transform:rotate(-45deg)}
.brand{text-transform:uppercase;letter-spacing:.32em;font:12px system-ui;color:var(--gold);margin-top:5px}h1{font-weight:normal;font-size:clamp(34px,5vw,52px);color:var(--gold);margin:10px 0}h2{font-weight:normal;font-size:25px;color:var(--gold);margin:0 0 14px}h3{font-weight:normal;margin:0 0 9px;color:#e3c58d;font-size:20px}p{line-height:1.55;margin:8px 0}.muted,.help{font:13px/1.5 system-ui,sans-serif;color:var(--mute)}.panel{background:linear-gradient(150deg,#27241f,#1c1c1b);border:1px solid var(--line);border-radius:9px;padding:22px;box-shadow:0 8px 22px #0003;margin-bottom:20px}
.split{display:grid;grid-template-columns:minmax(0,1.45fr) minmax(270px,1fr);gap:18px}.fields{display:grid;grid-template-columns:1fr 1fr;gap:13px}label.field{display:flex;flex-direction:column;gap:7px;font:13px system-ui;color:#e0c99f}select,textarea,input[type=search]{min-width:0;width:100%}textarea{resize:vertical;min-height:130px;line-height:1.55}
.line{display:flex;align-items:center;gap:8px;flex-wrap:wrap}.between{justify-content:space-between}.primary{background:linear-gradient(#d2b073,#a6854c);color:#1d180e;font-weight:700;border-color:#e8ca8e}.primary:hover:not(:disabled){background:#e4c489}.speed{width:100%;accent-color:var(--gold);padding:0}.value{color:var(--gold);font:600 15px system-ui}.warning{color:#f4ca8a;font:13px/1.5 system-ui;min-height:18px}.toolbar{display:flex;flex-wrap:wrap;gap:12px;align-items:center;margin:18px 0}.toolbar input[type=search]{flex:1;min-width:150px}.toolbar select{width:auto;max-width:100%}.toolbar label{font:13px system-ui;white-space:nowrap}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(242px,1fr));gap:12px}.voice{background:linear-gradient(145deg,#282621,#20201f);border:1px solid #55472f;padding:15px;border-radius:7px}.voicehead{display:flex;justify-content:space-between;align-items:flex-start;gap:5px}.voiceid{font:12px system-ui;color:var(--mute);margin:2px 0 10px}.favorite{padding:6px 9px;color:var(--gold);font-size:16px;line-height:1.3}.group{margin:25px 0}.group>h2{border-bottom:1px solid var(--line);padding-bottom:10px}.group-count{font:13px system-ui;color:var(--mute);margin-left:10px}.sample{padding:9px 8px;flex:1}.usevoice{margin-top:9px;width:100%}.assigned{font:14px system-ui;display:grid;grid-template-columns:minmax(0,1fr) max-content;gap:12px;align-items:center;border-bottom:1px solid #514431;padding:11px 0}.assigned-details{min-width:0;overflow-wrap:anywhere}.assigned-name{display:block;color:var(--ink);font-weight:600;margin-bottom:4px}.assigned-meta{display:block;font:12px/1.5 system-ui;color:var(--mute)}.assigned-actions{display:grid;grid-template-columns:54px 68px;gap:6px;align-items:center}.assigned-actions button{padding:7px 5px;font-size:12px;white-space:nowrap;overflow-wrap:normal;word-break:normal;min-height:34px}.assigned-actions button:last-child{color:#c8b79a}.notice{margin:10px 0;color:var(--green);font:13px/1.5 system-ui}.notice.error{color:var(--red)}.sampleinfo{font:13px/1.5 system-ui;color:var(--mute);margin:10px 0 0}.small{font-size:12px}footer{position:fixed;bottom:0;left:0;right:0;z-index:4;background:#201e1a;border-top:1px solid #9c814e;box-shadow:0 -8px 30px #0006;padding:14px 23px}.player{max-width:1200px;margin:auto;display:flex;align-items:center;gap:14px;flex-wrap:wrap}.track{flex:1;min-width:190px;font:14px/1.4 system-ui}.track strong{display:block;color:var(--gold);font-weight:600}audio{height:40px;max-width:100%;width:350px}#empty[hidden],#warning[hidden]{display:none}.visually-hidden{position:absolute;clip-path:inset(50%);width:1px;height:1px;overflow:hidden;white-space:nowrap}
@media(max-width:420px), (min-width:781px) and (max-width:1020px){.assigned{grid-template-columns:1fr;gap:7px}.assigned-actions{justify-content:end}}
@media(max-width:780px){.split,.fields{grid-template-columns:1fr}header,main{padding-left:15px;padding-right:15px}.panel{padding:16px}body{padding-bottom:177px}.player{gap:8px}.track{flex-basis:100%}audio{flex:1;min-width:150px}}
</style>
</head>
<body>
<header>
<div class="emblem" aria-hidden="true"><span>K</span></div>
<div class="brand">King's Council</div>
<h1>The Casting Chamber</h1>
<p id="inventory" class="muted" role="status">Loading the local voice library…</p>
</header>
<main>
<div class="split">
<section class="panel" id="custom" aria-labelledby="custom-title">
<h2 id="custom-title">Custom dialogue</h2>
<div class="fields">
<label class="field">Voice region<select id="voice-region" disabled><option value="">All regions</option></select></label>
<label class="field">Voice gender<select id="voice-gender" disabled><option value="">All voices</option><option value="f">Female</option><option value="m">Male</option></select></label>
<label class="field">Voice<select id="voice" disabled></select></label>
<label class="field">Pronunciation language<select id="language" disabled></select></label>
</div>
<p id="warning" class="warning" hidden></p>
<label class="field" for="dialogue">Dialogue<textarea id="dialogue" maxlength="2000">My friend, the measure of a decision is rarely found in its convenience. Tell me, what are you willing to sacrifice for what you believe is right?</textarea></label>
<div class="line between muted"><span>Local synthesis</span><span id="count">0 / 2000</span></div>
<label class="field" for="speed"><span class="line between">Delivery speed <output id="speed-value" class="value">0.85×</output></span><input id="speed" class="speed" type="range" min="0.50" max="2.00" step="0.05" value="0.85"></label>
<div class="line between muted"><span>0.50×</span><span>2.00×</span></div>
<div class="field" style="margin-top:12px"><div class="line between"><label for="pitch" class="muted">Voice pitch</label><span class="line"><output id="pitch-value" class="value">0 st</output><button type="button" id="reset-pitch" style="padding:4px 8px;font-size:12px">Reset</button></span></div><input id="pitch" class="speed" type="range" min="-6" max="6" step="0.5" value="0"></div>
<div class="line between muted"><span>−6 st · deeper</span><span>+6 st · higher</span></div>
<p class="help">Experimental pitch processing. Keep at 0 st for the original voice quality. Changes preserve duration but may alter timbre or introduce artifacts.</p>
<div class="line" style="margin-top:16px"><button class="primary" id="generate" disabled>Generate &amp; audition</button><button id="cancel" disabled>Cancel playback</button></div>
<p class="help" id="generation-status" role="status" aria-live="polite">Choose a voice and enter dialogue.</p>
</section>
<section class="panel" aria-labelledby="casting-title">
<h2 id="casting-title">Counselor assignments</h2>
<p class="muted">Save the current voice, language, speed and pitch as a provisional casting choice. Production profiles stay unchanged.</p>
<div class="line"><label class="visually-hidden" for="counselor">Counselor</label><select id="counselor" style="flex:1"></select><button id="assign" disabled>Assign current voice</button></div>
<p id="assignment-info" class="muted" aria-live="polite"></p><div id="assignments"></div>
<div class="line" style="margin-top:16px"><button id="import" disabled>Import selections</button><button id="export" disabled>Export selections</button><input type="file" id="import-file" accept=".json,application/json" hidden></div>
<p id="selection-status" class="notice" role="status"></p>
</section>
</div>
<section aria-labelledby="library-title">
<h2 id="library-title">Voice library</h2>
<p class="muted">Preview the original recordings instantly. Choose any international voice for custom synthesis.</p>
<div class="toolbar"><input type="search" id="search" placeholder="Find a voice or language" aria-label="Find a voice or language"><select id="library-region" aria-label="Voice region"><option value="">All regions</option></select><select id="library-gender" aria-label="Voice gender"><option value="">All voices</option><option value="f">Female</option><option value="m">Male</option></select><label><input type="checkbox" id="only"> Favorites only</label></div>
<p id="empty" class="muted" hidden>No matching voices.</p><div id="library"></div>
</section>
</main>
<footer><div class="player"><div class="track"><strong id="track">Choose a recording</strong><span id="player-status" class="muted" role="status"></span></div><audio id="audio" controls preload="none"></audio><button id="stop">Stop</button></div></footer>
<script>
'use strict';
const $ = id => document.getElementById(id);
const audio = $('audio');
const storageKey = 'kc-casting-v1';
const counselors = ['aragorn','aurelius','bombadil','christ','churchill','curie','douglass','elon','gandalf','gandhi','lincoln','lovelace','machiavelli','malala','mlk','moses','napoleon','noah','paul','socrates','suntzu'];
const names = {aragorn:'Aragorn',aurelius:'Marcus Aurelius',bombadil:'Tom Bombadil',christ:'Jesus',churchill:'Winston Churchill',curie:'Marie Curie',douglass:'Frederick Douglass',elon:'Elon Musk',gandalf:'Gandalf',gandhi:'Mahatma Gandhi',lincoln:'Abraham Lincoln',lovelace:'Ada Lovelace',machiavelli:'Niccolò Machiavelli',malala:'Malala Yousafzai',mlk:'Martin Luther King Jr.',moses:'Moses',napoleon:'Napoleon Bonaparte',noah:'Noah',paul:'Paul',socrates:'Socrates',suntzu:'Sun Tzu'};
const languages = {'en-us':'American English','en-gb':'British English','it':'Italian','es':'Spanish','fr-fr':'French','pt-br':'Brazilian Portuguese','hi':'Hindi','ja':'Japanese','cmn':'Mandarin Chinese','en-za':'South African English (experimental)','de':'German (experimental)'};
const categoryOrder = ['American Female','American Male','British Female','British Male','Italian Female','Italian Male','Spanish Female','Spanish Male','French Female','Hindi Female','Hindi Male','Japanese Female','Japanese Male','Brazilian Portuguese Female','Brazilian Portuguese Male','Mandarin Female','Mandarin Male'];
let voices=[], rows=[], byId=new Map(), acceptedLanguages=new Set(), experimental=new Set(), state={favorites:[],assignments:{}};
let epoch=0, pending=null, blobUrl=null, activeSample=null, ready=false;

function element(tag,text,parent){const node=document.createElement(tag);if(text!==undefined)node.textContent=text;if(parent)parent.append(node);return node}
function button(text,parent,handler){const b=element('button',text,parent);b.type='button';b.addEventListener('click',handler);return b}
function option(select,value,label){const o=element('option',label,select);o.value=value;return o}
function notify(text,failed=false){$('selection-status').textContent=text;$('selection-status').classList.toggle('error',failed)}
function setGeneration(text){$('generation-status').textContent=text}
function setPlayer(text){$('player-status').textContent=text}
function highlight(){document.querySelectorAll('[data-sample]').forEach(b=>b.classList.toggle('active',b.dataset.sample===activeSample))}
function cancelCurrent(){
  epoch++;
  if(pending){pending.abort();pending=null}
  audio.pause();audio.removeAttribute('src');audio.load();
  if(blobUrl){URL.revokeObjectURL(blobUrl);blobUrl=null}
  activeSample=null;highlight();
  $('generate').disabled=!ready||!byId.has($('voice').value);$('cancel').disabled=true;
  return epoch;
}
function stop(){
  const wasGenerating=!!pending;
  cancelCurrent();
  $('track').textContent='Playback stopped';setPlayer('');
  setGeneration(wasGenerating?'Request canceled in the browser. The local engine may finish its current synthesis.':'Playback stopped.');
}
$('stop').onclick=stop;$('cancel').onclick=stop;
audio.addEventListener('ended',()=>{activeSample=null;highlight();setPlayer('Finished')});
audio.addEventListener('error',()=>{if(audio.getAttribute('src'))setPlayer('Audio could not be loaded. Check the local server.')});
window.addEventListener('pagehide',()=>{if(pending)pending.abort();if(blobUrl)URL.revokeObjectURL(blobUrl)});
async function startPlayback(token,source,caption){
  if(token!==epoch)return;
  audio.src=source;$('track').textContent=caption;setPlayer('Ready');
  try{await audio.play();if(token===epoch)setPlayer('Playing')}
  catch(e){if(token===epoch)setPlayer('Press Play in the audio controls to listen.')}
}
function refreshVoicePicker(preferred=$('voice').value){
  const region=$('voice-region').value,gender=$('voice-gender').value;
  const matching=voices.filter(v=>(!region||v.category===region)&&(!gender||v.id[1]===gender));
  const select=$('voice');
  select.replaceChildren();
  if(!matching.length){option(select,'','No matching voices');select.disabled=true;$('generate').disabled=true;$('assign').disabled=true;return}
  const groups=[...new Set(matching.map(v=>category(v)))].sort((a,b)=>categoryOrder.indexOf(a)-categoryOrder.indexOf(b));
  for(const group of groups){
    const el=element('optgroup',undefined,select);el.label=group;
    for(const v of matching.filter(v=>category(v)===group))option(el,v.id,displayVoice(v)+' ('+v.id+')');
  }
  select.value=matching.some(v=>v.id===preferred)?preferred:matching[0].id;
  select.disabled=!ready;$('generate').disabled=!ready||!!pending;$('assign').disabled=!ready;
}
function chooseVoice(id,takeNative=true){
  if(!byId.has(id))return;
  $('voice-region').value=byId.get(id).category;$('voice-gender').value=id[1];
  refreshVoicePicker(id);
  if(takeNative)$('language').value=byId.get(id).language;
  updateWarning();
}
function playSample(row){
  const token=cancelCurrent();
  chooseVoice(row.voice_id);$('speed').value=row.speed;updateSpeed();$('pitch').value=0;updatePitch();
  activeSample=row.filename;highlight();
  setGeneration('Playing a prerecorded sample.');
  startPlayback(token,row.filename,row.voice_id+' · '+row.speed.toFixed(2)+'×');
}
function updateWarning(){
  const exp=experimental.has($('language').value);$('warning').hidden=!exp;
  const lang=$('language').value;
  $('warning').textContent=lang==='en-za'?'Experimental South African English phonemizer. The selected voice model remains unchanged. Accent accuracy needs a listening test.':
    lang==='de'?'Experimental German pronunciation. English text may be mispronounced. This is not a native German voice model.':
    exp?'Experimental pronunciation. Native-script support and audio quality are not fully verified.':'';
}
function updateSpeed(){$('speed-value').textContent=Number($('speed').value).toFixed(2)+'×'}
function pitchLabel(n){return (n>0?'+':'')+Number(n).toString()+' st'}
function updatePitch(){$('pitch-value').textContent=pitchLabel(Number($('pitch').value))}
$('pitch').oninput=updatePitch;$('reset-pitch').onclick=()=>{$('pitch').value=0;updatePitch()};
function changeVoiceFilters(){const previous=$('voice').value;refreshVoicePicker(previous);if(byId.has($('voice').value)&&previous!==$('voice').value){$('language').value=byId.get($('voice').value).language;updateWarning()}}
$('voice-region').onchange=changeVoiceFilters;$('voice-gender').onchange=changeVoiceFilters;
$('voice').onchange=()=>{if(byId.has($('voice').value)){$('language').value=byId.get($('voice').value).language;updateWarning()}};
function updateCount(){$('count').textContent=$('dialogue').value.length+' / 2000'}
$('language').onchange=updateWarning;$('speed').oninput=updateSpeed;$('dialogue').oninput=updateCount;
updateSpeed();updatePitch();updateCount();
$('generate').onclick=async()=>{
  if(!ready)return;
  const text=$('dialogue').value.trim();
  if(!text||text.length>2000){setGeneration('Enter between 1 and 2000 characters.');return}
  const data={voice_id:$('voice').value,language:$('language').value,speed:Number($('speed').value),pitch_semitones:Number($('pitch').value),text};
  if(!byId.has(data.voice_id)||!acceptedLanguages.has(data.language)){setGeneration('Choose a valid voice and pronunciation language.');return}
  const token=cancelCurrent(), controller=new AbortController();
  pending=controller;$('generate').disabled=true;$('cancel').disabled=false;
  setGeneration('Generating locally. First use may take longer.');$('track').textContent='Generating '+data.voice_id+'…';setPlayer('');
  try{
    const response=await fetch('/api/audition',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data),signal:controller.signal});
    if(!response.ok){
      let err='HTTP '+response.status;try{const p=await response.json();if(typeof p.error==='string')err=p.error}catch(_){}
      throw new Error(err);
    }
    if(!(response.headers.get('Content-Type')||'').startsWith('audio/wav'))throw new Error('Unexpected audio response');
    const wav=await response.blob();if(wav.size<=44)throw new Error('Empty WAV response');
    if(token!==epoch)return;
    blobUrl=URL.createObjectURL(wav);pending=null;setGeneration('Custom audition ready.');
    await startPlayback(token,blobUrl,data.voice_id+' · '+languages[data.language]+' · '+data.speed.toFixed(2)+'× · '+pitchLabel(data.pitch_semitones));
  }catch(e){if(token===epoch){setGeneration('Synthesis failed: '+e.message);$('track').textContent='Generation failed';setPlayer('See message above.');}}
  finally{if(token===epoch){pending=null;$('generate').disabled=!byId.has($('voice').value);$('cancel').disabled=true}}
};
function category(v){return v.category+(v.id[1]==='f'?' Female':' Male')}
function displayVoice(v){return v.id.split('_').slice(1).join(' ').replace(/\b\w/g,c=>c.toUpperCase())}
function validatedState(raw){
  if(!raw||typeof raw!=='object'||Array.isArray(raw)||!Array.isArray(raw.favorites)||!raw.assignments||typeof raw.assignments!=='object'||Array.isArray(raw.assignments))throw new Error('Expected a Casting Chamber selections JSON file.');
  if(raw.favorites.length>54||Object.keys(raw.assignments).length>counselors.length)throw new Error('Selections exceed the local inventory.');
  const favorites=[...new Set(raw.favorites)];
  if(favorites.some(id=>typeof id!=='string'||!byId.has(id)))throw new Error('Unknown favorite voice.');
  const assignments={};
  for(const [id,a] of Object.entries(raw.assignments)){
    if(!counselors.includes(id)||!a||typeof a!=='object'||Array.isArray(a)||!byId.has(a.voice_id)||!Object.prototype.hasOwnProperty.call(languages,a.language)||typeof a.speed!=='number'||!Number.isFinite(a.speed)||a.speed<.5||a.speed>2)throw new Error('Invalid assignment for '+id+'.');
    const pitch=a.pitch_semitones===undefined?0:a.pitch_semitones;
    if(typeof pitch!=='number'||!Number.isFinite(pitch)||pitch< -6||pitch>6||pitch*2!==Math.round(pitch*2))throw new Error('Invalid pitch for '+id+'.');
    assignments[id]={voice_id:a.voice_id,language:a.language,speed:a.speed,pitch_semitones:pitch};
  }
  return {favorites,assignments};
}
function save(message='Selections saved in this browser. Export a backup when finished.'){
  try{localStorage.setItem(storageKey,JSON.stringify(state));notify(message)}
  catch(e){notify('Browser storage unavailable. Export your selections before closing.',true)}
}
function updateAssignButton(){
  const current=state.assignments[$('counselor').value];
  $('assign').textContent=current?'Replace assignment':'Assign current voice';
  $('assignment-info').textContent=current?'Already assigned: '+current.voice_id+' · '+languages[current.language]+' · '+current.speed.toFixed(2)+'× · '+pitchLabel(current.pitch_semitones??0):'';
}
function renderCounselorPicker(){
  const select=$('counselor'),previous=select.value;
  select.replaceChildren();
  option(select,'','Choose counselor');
  const alphabetic=[...counselors].sort((a,b)=>names[a].localeCompare(names[b]));
  for(const assigned of [false,true]){
    const available=alphabetic.filter(id=>Boolean(state.assignments[id])===assigned);
    if(!available.length)continue;
    const group=element('optgroup',undefined,select);group.label=assigned?'Assigned ('+available.length+')':'Unassigned ('+available.length+')';
    for(const id of available){
      const current=state.assignments[id];
      option(group,id,names[id]+(current?' — '+current.voice_id:''));
    }
  }
  select.value=counselors.includes(previous)?previous:'';
  updateAssignButton();
}
$('counselor').onchange=updateAssignButton;
function renderAssignments(){
  renderCounselorPicker();
  const root=$('assignments');root.replaceChildren();
  const entries=Object.entries(state.assignments).sort((a,b)=>names[a[0]].localeCompare(names[b[0]]));
  if(!entries.length){element('p','No saved casting choices yet.',root).className='muted';return}
  for(const [id,r] of entries){
    const line=element('div',undefined,root);line.className='assigned';
    const detail=element('div',undefined,line);detail.className='assigned-details';
    element('span',names[id],detail).className='assigned-name';
    element('span',r.voice_id+' · '+languages[r.language]+' · '+r.speed.toFixed(2)+'×'+((r.pitch_semitones??0)!==0?' · '+pitchLabel(r.pitch_semitones):''),detail).className='assigned-meta';
    const actions=element('div',undefined,line);actions.className='assigned-actions';
    const load=button('Load',actions,()=>{
      if(!acceptedLanguages.has(r.language)){notify('This saved pronunciation language is unavailable on the current server.',true);return}
      chooseVoice(r.voice_id,false);$('language').value=r.language;$('speed').value=r.speed;$('pitch').value=r.pitch_semitones??0;$('counselor').value=id;updateAssignButton();updateSpeed();updatePitch();updateWarning();notify('Loaded '+names[id]+' for audition.');
    });
    button('Remove',actions,()=>{if(!window.confirm('Remove the saved assignment for '+names[id]+'?'))return;delete state.assignments[id];save();renderAssignments()});
  }
}
$('assign').onclick=()=>{
  const id=$('counselor').value;
  if(!counselors.includes(id)){notify('Choose a counselor first.',true);return}
  const voice_id=$('voice').value,language=$('language').value,speed=Number($('speed').value),pitch=Number($('pitch').value);
  if(!byId.has(voice_id)||!acceptedLanguages.has(language)||!Number.isFinite(speed)||speed<.5||speed>2||!Number.isFinite(pitch)||pitch< -6||pitch>6||pitch*2!==Math.round(pitch*2)){notify('Choose valid audition settings.',true);return}
  const next={voice_id,language,speed,pitch_semitones:pitch};
  const previous=state.assignments[id];
  if(previous){
    const unchanged=previous.voice_id===voice_id&&previous.language===language&&previous.speed===speed&&(previous.pitch_semitones??0)===pitch;
    if(unchanged){notify(names[id]+' already has this assignment.');return}
    if(!window.confirm('Replace '+names[id]+'\'s current voice?\n\nCurrent: '+previous.voice_id+' · '+languages[previous.language]+' · '+previous.speed.toFixed(2)+'× · '+pitchLabel(previous.pitch_semitones??0)+'\nNew: '+voice_id+' · '+languages[language]+' · '+speed.toFixed(2)+'× · '+pitchLabel(pitch))){notify('Assignment preserved.');return}
  }
  state.assignments[id]=next;save('Assigned '+names[id]+'. Production is unchanged.');renderAssignments();
};
function render(){
  const root=$('library');root.replaceChildren();
  const q=$('search').value.trim().toLowerCase(),region=$('library-region').value,gender=$('library-gender').value;
  let shown=0;
  for(const group of categoryOrder){
    const list=voices.filter(v=>category(v)===group&&(!region||v.category===region)&&(!gender||v.id[1]===gender)&&(!q||[v.id,group,languages[v.language]].join(' ').toLowerCase().includes(q))&&(!$('only').checked||state.favorites.includes(v.id)));
    if(!list.length)continue;shown+=list.length;
    const section=element('section',undefined,root);section.className='group';
    const heading=element('h2',group,section);element('span',list.length+' voices',heading).className='group-count';
    const grid=element('div',undefined,section);grid.className='grid';
    for(const v of list){
      const card=element('article',undefined,grid);card.className='voice';
      const head=element('div',undefined,card);head.className='voicehead';
      element('h3',displayVoice(v),head);
      const fav=button(state.favorites.includes(v.id)?'★':'☆',head,()=>{
        state.favorites=state.favorites.includes(v.id)?state.favorites.filter(x=>x!==v.id):[...state.favorites,v.id];save();render();
      });
      fav.className='favorite';fav.setAttribute('aria-label',(state.favorites.includes(v.id)?'Remove favorite ':'Favorite ')+v.id);fav.setAttribute('aria-pressed',String(state.favorites.includes(v.id)));
      element('div',v.id+' · '+languages[v.language],card).className='voiceid';
      const samples=rows.filter(r=>r.voice_id===v.id).sort((a,b)=>a.speed-b.speed);
      if(samples.length){
        const line=element('div',undefined,card);line.className='line';
        for(const r of samples){
          const b=button('▶ '+r.speed.toFixed(2)+'×',line,()=>playSample(r));b.className='sample';b.dataset.sample=r.filename;b.title=r.duration_sec+' seconds';
        }
      }else element('p','Custom synthesis'+(experimental.has(v.language)?' · experimental pronunciation':''),card).className='sampleinfo';
      const use=button('Use in custom audition',card,()=>{chooseVoice(v.id);$('custom').scrollIntoView({behavior:'smooth',block:'start'});$('dialogue').focus({preventScroll:true})});use.className='usevoice';
    }
  }
  $('empty').hidden=shown!==0;highlight();
}
$('search').oninput=render;$('library-region').onchange=render;$('library-gender').onchange=render;$('only').onchange=render;
$('export').onclick=()=>{
  const url=URL.createObjectURL(new Blob([JSON.stringify(state,null,2)],{type:'application/json'}));
  const a=document.createElement('a');a.href=url;a.download='kingscouncil-casting-selections.json';document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);
  notify('Selections exported.');
};
$('import').onclick=()=>$('import-file').click();
$('import-file').onchange=async()=>{
  const file=$('import-file').files[0];$('import-file').value='';if(!file)return;
  try{
    if(file.size>65536)throw new Error('Selections file is too large.');
    const incoming=validatedState(JSON.parse(await file.text()));
    const conflicts=Object.entries(incoming.assignments).filter(([id,a])=>{const b=state.assignments[id];return b&&(a.voice_id!==b.voice_id||a.language!==b.language||a.speed!==b.speed||a.pitch_semitones!==(b.pitch_semitones??0))});
    if(conflicts.length&&!window.confirm('Import will replace '+conflicts.length+' existing assignment(s): '+conflicts.map(([id])=>names[id]).join(', ')+'. Continue?')){notify('Import canceled. Existing selections preserved.');return}
    // Merge existing choices after confirming any replacements.
    state=validatedState({favorites:[...new Set([...state.favorites,...incoming.favorites])],assignments:{...state.assignments,...incoming.assignments}});
    save('Imported selections. Matching counselor choices updated.');render();renderAssignments();
  }catch(e){notify('Import rejected: '+e.message,true)}
};
async function getJSON(path){const r=await fetch(path,{cache:'no-store'});if(!r.ok)throw new Error(path+' returned HTTP '+r.status);return r.json()}
async function initialize(){
  try{
    const [inventory,manifest]=await Promise.all([getJSON('/api/voices'),getJSON('/manifest.json')]);
    voices=inventory.voices;rows=manifest;
    if(!Array.isArray(voices)||voices.length!==54||!Array.isArray(rows)||rows.length!==84)throw new Error('Unexpected voice or recording inventory.');
    byId=new Map(voices.map(v=>[v.id,v]));acceptedLanguages=new Set(inventory.languages);experimental=new Set(inventory.experimental_languages);
    for(const region of [...new Set(voices.map(v=>v.category))].sort())for(const id of ['voice-region','library-region'])option($(id),region,region);
    for(const lang of inventory.languages)option($('language'),lang,languages[lang]||lang);
    // Nicola is the owner's successful audition settings. No assignment is made automatically.
    refreshVoicePicker('im_nicola');$('language').value='en-gb';updateWarning();
    try{const saved=localStorage.getItem(storageKey);if(saved)state=validatedState(JSON.parse(saved));}
    catch(e){notify('Existing browser selections could not be loaded. Import the exported JSON to restore them.',true)}
    ready=true;
    for(const id of ['voice','voice-region','voice-gender','language','generate','assign','import','export'])$(id).disabled=false;
    refreshVoicePicker('im_nicola');
    $('inventory').textContent=voices.length+' voices · '+rows.length+' instant recordings · Fully local';
    render();renderAssignments();
  }catch(e){$('inventory').textContent='Unable to load the studio: '+e.message;setGeneration('Check the PowerShell server window.')}
}
initialize();
</script>
</body>
</html>
"""

def load_api():
    path = STUDIO / "audition_server.py"
    if not path.is_file():
        raise FileNotFoundError(f"Existing audition API missing: {path}")
    spec = importlib.util.spec_from_file_location("kc_audition_api", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    if module.HOST != f"{HOST}:{PORT}":
        raise RuntimeError("Existing audition API is configured for another host or port")
    return module


def configure_languages(api):
    """Enable extra phonemizers only when the local tokenizer produces phonemes."""
    candidates = {
        "en-za": "Good morning. The weather is pleasant today.",
        "de": "Guten Morgen. Weisheit braucht Geduld.",
    }
    notices = []
    try:
        from kokoro_onnx.tokenizer import Tokenizer
        tokenizer = Tokenizer()
    except Exception as exc:
        print(f"Optional pronunciation probes unavailable: {exc}", flush=True)
        return
    for code, sample in candidates.items():
        try:
            phonemes = tokenizer.phonemize(sample, lang=code)
            if not phonemes or not phonemes.strip() or "(en)" in phonemes:
                raise ValueError("Empty output or fallback to English")
        except Exception as exc:
            notices.append(f"{code}: unavailable ({exc})")
        else:
            api.LANGS.add(code)
            api.EXPERIMENTAL.add(code)
            notices.append(f"{code}: experimental phonemization available")
    for notice in notices:
        print(notice, flush=True)


def pitch_shift_wav(wav_bytes, semitones):
    """Change pitch independently of duration using phase vocoder + FFT resampling.

    Accepts mono PCM16 at 24 kHz from the existing validated synthesis engine.
    Neutral pitch returns the original bytes without re-encoding.
    """
    if semitones == 0:
        return wav_bytes
    if not math.isfinite(semitones) or not -6 <= semitones <= 6:
        raise ValueError("Pitch outside supported range")
    with wave.open(io.BytesIO(wav_bytes), "rb") as stream:
        rate = stream.getframerate()
        n = stream.getnframes()
        if rate != 24000 or stream.getnchannels() != 1 or stream.getsampwidth() != 2 or not 0 < n <= rate * 600:
            raise ValueError("Expected mono PCM16 audio shorter than ten minutes")
        raw = stream.readframes(n)
    signal = np.frombuffer(raw, dtype="<i2").astype(np.float64) / 32768
    if len(signal) != n:
        raise ValueError("Incomplete audio")
    ratio = 2 ** (semitones / 12)
    desired = max(1, round(n * ratio))
    fft_size, hop = 1024, 256
    half = fft_size // 2
    window = np.hanning(fft_size)
    phase_advance = 2 * np.pi * hop * np.arange(half + 1) / fft_size
    padded = np.pad(signal, (half, fft_size * 2))
    n_frames = (desired + half + hop - 1) // hop + 1
    ola = np.zeros((n_frames - 1) * hop + fft_size)
    norm = np.zeros_like(ola)

    def spectrum(index):
        start = index * hop
        frame = padded[start:start + fft_size]
        if len(frame) < fft_size:
            frame = np.pad(frame, (0, fft_size - len(frame)))
        return np.fft.rfft(frame * window)

    phase = np.angle(spectrum(0))
    previous = -1
    one = two = None
    for out_index in range(n_frames):
        input_index = out_index / ratio
        i = int(input_index)
        fraction = input_index - i
        if i != previous:
            if i == previous + 1 and two is not None:
                one = two
            else:
                one = spectrum(i)
            two = spectrum(i + 1)
            previous = i
        magnitude = (1 - fraction) * np.abs(one) + fraction * np.abs(two)
        transformed = np.fft.irfft(magnitude * np.exp(1j * phase), fft_size)
        delta = np.angle(two) - np.angle(one) - phase_advance
        delta -= 2 * np.pi * np.round(delta / (2 * np.pi))
        phase += phase_advance + delta
        start = out_index * hop
        ola[start:start + fft_size] += transformed * window
        norm[start:start + fft_size] += window ** 2
    stretch = ola[half:half + desired] / np.maximum(norm[half:half + desired], 1e-9)

    # Band-limited FFT resampling back to the original length preserves tempo.
    freq = np.fft.rfft(stretch)
    target = np.zeros(n // 2 + 1, dtype=np.complex128)
    keep = min(len(freq), len(target))
    target[:keep] = freq[:keep]
    if n < desired and n % 2 == 0:
        target[-1] *= 2
    elif desired < n and desired % 2 == 0:
        target[desired // 2] *= 0.5
    result = np.fft.irfft(target, n) * (n / desired)
    if not np.isfinite(result).all() or np.sqrt(np.mean(result ** 2)) <= .0001:
        raise ValueError("Invalid pitch-shifted audio")
    peak = np.max(np.abs(result))
    if peak > .98:
        result *= .98 / peak
    # Brief fade prevents boundary clicks from the resampling.
    fade = min(72, n // 2)
    if fade:
        ramp = np.linspace(0, 1, fade)
        result[:fade] *= ramp
        result[-fade:] *= ramp[::-1]
    pcm = np.rint(np.clip(result, -1, 32767 / 32768) * 32768).astype("<i2")
    buf = io.BytesIO()
    with wave.open(buf, "wb") as stream:
        stream.setnchannels(1)
        stream.setsampwidth(2)
        stream.setframerate(rate)
        stream.writeframes(pcm.tobytes())
    return buf.getvalue()


def checked_manifest(engine):
    root = STUDIO.resolve()
    sample_root = (root / "samples").resolve()
    if sample_root.parent != root:
        raise ValueError("Samples directory must remain inside voice_auditions")
    rows = json.loads((root / "manifest.json").read_text(encoding="utf-8-sig"))
    english = {v for v in engine.ids if v.startswith(("af_", "am_", "bf_", "bm_"))}
    expected = set(itertools.product(english, (0.75, 0.90, 1.00)))
    if len(english) != 28 or not isinstance(rows, list) or len(rows) != 84:
        raise ValueError("Expected 84 recordings for 28 English voices")
    seen, routes, clean_rows = set(), {}, []
    for row in rows:
        voice, speed = row["voice_id"], row["speed"]
        key = (voice, speed)
        if key not in expected or key in seen or not re.fullmatch(r"[a-z]{2}_[a-z0-9_]+", voice):
            raise ValueError(f"Unexpected or duplicate manifest entry: {key}")
        filename = f"samples/{voice}_{speed:.2f}.wav"
        if row["filename"] != filename:
            raise ValueError(f"Unexpected manifest filename: {row['filename']}")
        path = (root / filename).resolve()
        if path.parent != sample_root or not path.is_file() or path.stat().st_size <= 44:
            raise ValueError(f"Missing or invalid sample: {filename}")
        duration = row["duration_sec"]
        if type(duration) not in (int, float) or not math.isfinite(duration) or duration <= 0:
            raise ValueError(f"Invalid duration: {filename}")
        seen.add(key)
        routes["/" + filename] = path
        clean_rows.append({
            "voice_id": voice, "speed": speed, "filename": filename,
            "duration_sec": duration, "category": row["category"], "language": row["language"],
        })
    if seen != expected:
        raise ValueError("Incomplete recording manifest")
    return json.dumps(clean_rows, ensure_ascii=True).encode("utf-8"), routes


def make_handler(api, manifest, sample_routes):
    html = HTML.encode("utf-8")

    class StudioHandler(api.Handler):
        def end_headers(self):
            self.send_header("Content-Security-Policy",
                             "default-src 'none'; script-src 'unsafe-inline'; "
                             "style-src 'unsafe-inline'; connect-src 'self'; "
                             "media-src 'self' blob:; base-uri 'none'; frame-ancestors 'none'; "
                             "form-action 'none'")
            self.send_header("Referrer-Policy", "no-referrer")
            super().end_headers()

        def do_GET(self):
            if self.path == "/api/voices":
                return super().do_GET()
            if not self.authorized():
                return
            if self.path in ("/", "/casting_studio_new.html"):
                return self.send_data(200, html, "text/html; charset=utf-8")
            if self.path == "/manifest.json":
                return self.send_data(200, manifest, "application/json")
            path = sample_routes.get(self.path)
            if path is None:
                return self.error(404, "Not found")
            try:
                # Check again in case a recording was relocated after startup.
                if path.resolve() != path or not path.is_file():
                    raise OSError("Recording no longer exists")
                data = path.read_bytes()
            except OSError:
                return self.error(404, "Recording unavailable")
            return self.send_data(200, data, "audio/wav")

        def do_POST(self):
            if self.path != "/api/audition":
                return super().do_POST()
            if not self.authorized():
                return
            if "Transfer-Encoding" in self.headers:
                return self.error(400, "Transfer-Encoding rejected")
            if self.headers.get_content_type() != "application/json":
                return self.error(415, "Expected application/json")
            lengths = self.headers.get_all("Content-Length", [])
            if len(lengths) != 1 or not lengths[0].isascii() or not lengths[0].isdigit() or len(lengths[0]) > 8:
                return self.error(400, "Invalid Content-Length")
            length = int(lengths[0])
            if not 1 <= length <= 16384:
                return self.error(413, "Invalid body size")
            try:
                body = self.rfile.read(length)
                if len(body) != length:
                    raise ValueError("Incomplete body")
                p = json.loads(body.decode("utf-8"))
                if not isinstance(p, dict):
                    raise ValueError("Expected JSON object")
                voice, language, speed, text, pitch = (p.get(k) for k in (
                    "voice_id", "language", "speed", "text", "pitch_semitones"))
                if not isinstance(voice, str) or voice not in self.server.engine.ids:
                    raise ValueError("Unknown voice")
                if not isinstance(language, str) or language not in api.LANGS:
                    raise ValueError("Unsupported language")
                if type(speed) not in (int, float) or not .5 <= speed <= 2 or not math.isfinite(speed):
                    raise ValueError("Invalid speed")
                if type(pitch) not in (int, float) or not -6 <= pitch <= 6 or not math.isfinite(pitch) or pitch * 2 != round(pitch * 2):
                    raise ValueError("Invalid pitch")
                if not isinstance(text, str) or not 1 <= len(text.strip()) <= 2000:
                    raise ValueError("Invalid text length")
            except (ValueError, OSError, RecursionError, OverflowError) as exc:
                return self.error(400, str(exc))
            try:
                original = self.server.engine.synthesize(voice, language, speed, text.strip())
                if not original:
                    raise ValueError("Empty audio")
                result = pitch_shift_wav(original, pitch)
            except Exception:
                logging.exception("Audition synthesis failed")
                return self.error(500, "Audition synthesis failed; inspect local console")
            return self.send_data(200, result, "audio/wav")

    return StudioHandler


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Validate inventory without starting a server")
    args = parser.parse_args()
    api = load_api()
    engine = api.Engine()
    configure_languages(api)
    manifest, routes = checked_manifest(engine)
    print(f"Verified {len(engine.ids)} voices and {len(routes)} prerecorded WAV paths.", flush=True)
    if args.check:
        return
    handler = make_handler(api, manifest, routes)
    with ThreadingHTTPServer((HOST, PORT), handler) as server:
        server.engine = engine
        print(f"Casting Chamber v3 ready: {ORIGIN}/", flush=True)
        print("Press Ctrl+C to stop. Production backend is untouched.", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
