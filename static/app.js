'use strict';
const $ = id => document.getElementById(id);
let source, data, view = 'cleaned', version = 0, timer;
let worksheetIndex=null, workbookLoading=false;
const confirmations = new Set();
let checkpoints=[], workflowBusy=false;

function add(parent, tag, value = '', css = '') {
  const el = document.createElement(tag);
  el.textContent = value;
  el.className = css;
  parent.append(el);
  return el;
}

let previewData, previewSpec={query:'',column:'',filter:'all'}, previewSeq=0, previewAbort, previewBusy=false;

function cancelPreview(){
  ++previewSeq;
  if(previewAbort)previewAbort.abort();
  previewAbort=null;
}
function setPreviewBusy(busy){
  previewBusy=busy;
  for(const id of ['rowQuery','rowColumn','rowFilter','applyPreview','clearPreview','raw','cleaned'])$(id).disabled=busy;
  $('reviewRows').disabled=busy || !data || !data.review.verification.pending_rows;
  updateWorkflowControls();
  $('reviewComposite').disabled=busy || !data || !(data.validation.composite?.raw?.duplicate_members || data.validation.composite?.cleaned?.duplicate_members);
  $('compositeChoices').querySelectorAll('input').forEach(e=>e.disabled=busy);
  $('clearComposite').disabled=busy || !compositeKey.length;
  $('applyComposite').disabled=busy || !validCompositeDraft();
  for(const id of ['constraintType','constraintMin','constraintMax','constraintValues','applyConstraint'])$(id).disabled=busy;
  $('reviewConstraint').disabled=busy||!data||!(data.validation.raw[current]?.custom_invalid||data.validation.cleaned[current]?.custom_invalid);
  $('reviewKeys').disabled=busy || !data || !(data.validation.raw[current]?.duplicate_members || data.validation.cleaned[current]?.duplicate_members);
  $('table').querySelectorAll('.confirm-cell').forEach(b=>b.disabled=busy);
  $('prevPage').disabled=busy || !previewData || previewData.page<=1;
  $('nextPage').disabled=busy || !previewData || previewData.page>=previewData.pages;
}
function defaultPreview(){
  const count=(view==='raw'?data.before:data.after).rows;
  const review=view==='raw'?data.raw.map((row,i)=>({source_record:i+1,filled:[],missing:row.flatMap((v,j)=>v.trim()?[]:[j])})):data.review.cleaned;
  return {rows:data[view],attestations:view==='raw'?data.raw.map(()=>({})):data.review.attestations,row_numbers:data[view].map((_,i)=>i+1),review,total:count,source_rows:count,page:1,pages:Math.max(1,Math.ceil(count/50)),page_size:50};
}
function resetPreview(){
  previewSpec={query:'',column:'',filter:'all'};
  $('rowQuery').value='';
  $('rowColumn').replaceChildren(new Option('All columns',''),...data.header.map((h,i)=>new Option(h,String(i))));
  $('rowFilter').value='all';
  $('previewStatus').textContent='';
  previewData=defaultPreview();
  preview();
}
function preview(){
  for(const id of ['raw','cleaned'])$(id).classList.toggle('active',id===view);
  const table=$('table');
  table.replaceChildren();
  const d=previewData;
  const start=d.total?(d.page-1)*d.page_size+1:0;
  $('caption').textContent=(d.total?start+'–'+(start+d.rows.length-1):'0')+' of '+d.total+' matching rows · '+d.source_rows+' total';
  $('pageLabel').textContent='Page '+d.page+' of '+d.pages;
  $('rowFilter').querySelector('option[value=filled]').disabled=view==='raw';
  const head=add(table,'tr');
  add(head,'th','#','row-number');
  add(head,'th','Source','row-number').title='Imported data-record number';
  for(const label of data.header)add(head,'th',label).title=label;
  d.rows.forEach((row,i)=>{
    const tr=add(table,'tr');
    add(tr,'td',d.row_numbers[i],'row-number');
    const status=d.review[i];
    add(tr,'td',status.source_record,'row-number');
    row.forEach((value,j)=>{
      const filled=status.filled.includes(j);
      const cell=add(tr,'td',value.trim()?value:'Missing',filled?'filled-cell':value.trim()?'':'empty');
      cell.title=filled?'Filled by a cleaning rule; not source-verified: '+value:value.trim()?value:'Missing';
      if(d.key_flags?.[i]?.includes(j))add(cell,'span',previewSpec.filter==='custom'?'Constraint failed':previewSpec.filter==='composite'?'Repeated combination':'Repeated key','filled-tag');
      if(filled){
        const decision=d.attestations[i][String(j)];
        add(cell,'span',decision?.confirmed?'User checked':'Filled','filled-tag'+(decision?.confirmed?' checked-tag':''));
        if(decision){
          const button=add(cell,'button',decision.confirmed?'Undo check':'Confirm source','confirm-cell');
          button.type='button';
          button.setAttribute('aria-label',(decision.confirmed?'Undo source check':'Confirm source')+' for '+data.header[j]+', imported record '+status.source_record);
          button.onclick=()=>toggleConfirmation(decision);
          if(decision.confirmed)cell.title='User attested this replacement matches their source. Not independently verified: '+value;
        }
      }
    });
  });
  if(!d.rows.length)$('previewStatus').textContent='No matching rows.';
  setPreviewBusy(previewBusy);
}
function requestBody(kind){
  const body=new FormData();
  if(source==='insights')body.append('sample','insights');
  else if(Array.isArray(source))source.forEach(file=>body.append('file',file));
  else if(source)body.append('file',source);
  if(worksheetIndex!==null)body.append('sheet',String(worksheetIndex));
  for(const id of ['trim','dedup'])body.append(id,$(id).checked?'1':'0');
  for(const id of ['mode','fill','measure'])body.append(id,$(id).value);
  body.append('kind',kind);
  body.append('focus',$('focus').value);
  body.append('rules',JSON.stringify(rules));
  body.append('composite_key',JSON.stringify(compositeKey));
  body.append('confirmations',JSON.stringify([...confirmations]));
  return body;
}
async function requestPreview(page,spec=previewSpec,target=view){
  if(!data || previewBusy)return;
  cancelPreview();
  const seq=previewSeq, ticket=version;
  const controller=new AbortController();
  previewAbort=controller;
  const body=requestBody('preview');
  for(const [key,value] of Object.entries({...spec,page,view:target}))body.append(key,value);
  setPreviewBusy(true);
  $('previewStatus').textContent='Searching locally…';
  try{
    const res=await fetch('/process',{method:'POST',body,headers:{'X-Local':'1'},signal:controller.signal});
    if(!res.ok)throw Error((await res.json()).error||'Could not load preview.');
    const result=await res.json();
    if(seq!==previewSeq || ticket!==version)return;
    view=target;
    previewSpec=spec;
    previewData=result;
    $('rowQuery').value=spec.query;
    $('rowColumn').value=spec.column;
    $('rowFilter').value=spec.filter;
    $('previewStatus').textContent='';
    preview();
  }catch(err){
    if(seq===previewSeq && ticket===version)$('previewStatus').textContent=err.message;
  }finally{
    if(seq===previewSeq && ticket===version){previewAbort=null;setPreviewBusy(false);}
  }
}
$('previewForm').onsubmit=e=>{
  e.preventDefault();
  requestPreview(1,{query:$('rowQuery').value,column:$('rowColumn').value,filter:$('rowFilter').value});
};
$('clearPreview').onclick=()=>{if(!previewBusy)resetPreview()};
$('prevPage').onclick=()=>requestPreview(previewData.page-1);
$('nextPage').onclick=()=>requestPreview(previewData.page+1);

$('reviewRows').onclick=()=>requestPreview(1,{query:'',column:'',filter:'pending'},'cleaned');
function renderReview(){
  const s=data.review.summary;
  const v=data.review.verification;
  $('reviewCount').textContent=v.pending_rows;
  $('confirmedCount').textContent=v.confirmed;
  $('clearedCount').textContent=v.cleared_rows;
  const m=v.measure;
  $('measureReport').hidden=!m;
  $('measurePrompt').hidden=!!m;
  if(m){
    $('measureLabel').textContent=data.header[m.column]+' · Included total';
    $('measureTotal').textContent=m.total;
    $('measureDetail').textContent=m.observed+' observed + '+m.confirmed+' user-checked values · Excluded: '+m.unconfirmed+' unconfirmed, '+m.missing+' blank, '+m.invalid+' invalid.';
  }
  $('filledCount').textContent=s.filled_cells;
  $('blankCount').textContent=s.missing_cells;
  $('reviewDetail').textContent=s.filled_rows+' '+(s.filled_rows===1?'row':'rows')+' with replacements · '+s.missing_rows+' '+(s.missing_rows===1?'row':'rows')+' with blanks'+
    (s.excluded_fills?' · '+s.excluded_fills+' fill operations on removed rows':'')+'. Source checks are user attestations, not independent verification.';
}

async function toggleConfirmation(decision){
  if(previewBusy)return;
  if(decision.confirmed)confirmations.delete(decision.token);
  else{
    if(confirmations.size>=data.review.verification.max_confirmations){
      $('previewStatus').textContent='Review limit reached. Export the audit before starting a new session.';
      return;
    }
    if(!window.confirm('Have you checked the original source and confirmed this replacement matches it? Do not confirm an estimate without evidence.'))return;
    confirmations.add(decision.token);
  }
  const spec={...previewSpec}, page=previewData.page;
  const target=view, ticket=version+1;
  await run();
  if(ticket===version&&data&&!previewBusy)await requestPreview(page,spec,target);
}
function renderSources(){
  const sources=data.sources||[];
  $('batchSources').hidden=!sources.length;
  const list=$('sourceList');
  list.replaceChildren();
  for(const item of sources){
    const row=add(list,'div','','batch-source');
    const title=add(row,'b',item.file+'. '+item.name);
    title.title=item.name;
    add(row,'span',item.rows+' records · Source '+item.first+'–'+item.last+(item.worksheet?' · '+item.worksheet:''));
  }
}
function render() {
  renderSources();
  const {before,after,changes,header,candidates} = data;
  const select = $('measure');
  const choice = select.value;
  select.replaceChildren(new Option('Keep all as text',''));
  for (const i of candidates) select.add(new Option(header[i],String(i)));
  select.value = choice;
  $('tip').textContent = choice !== ''
    ? 'Excel converts supported decimals only. Other values remain text. Global fill skips its blanks; drop still removes incomplete rows.'
    : candidates.length
      ? 'For Excel totals, select a measure such as ' + header[candidates[0]] + '. Avoid selecting identifiers.'
      : 'No plain numeric columns detected.';
  for (const id of ['metrics','bars','log']) $(id).replaceChildren();
  metrics(before,after);
  header.forEach((label,i) => {
    const bar = add($('bars'),'div','','bar');
    add(bar,'span',label).title = label;
    const track = add(bar,'div','','track');
    for (const stats of [before,after]) add(track,'div').style.width = (100*stats.columns[i]/before.rows)+'%';
    add(bar,'span',before.columns[i]+' → '+after.columns[i]);
  });
  const labels = {trimmed:'Cells trimmed',filled:'Cells filled',incomplete:'Incomplete rows removed',repeated:'Duplicates removed'};
  for (const key in labels) add(add($('log'),'div',labels[key],'flex'),'b',changes[key]);
  updateBars();
  renderInsights();
  studio();
  renderProfile();
  renderComposite();
  renderWorkflows();
  renderReview();
  advice();
  resetPreview();
}

async function run(kind = '', recipe = null) {
  if(workbookLoading)return;
  clearTimeout(timer);
  const ticket = ++version;
  workflowBusy=false;
  cancelPreview();
  setPreviewBusy(true);
  const body = requestBody(kind);
  if (recipe !== null) body.append('recipe', recipe);
  const buttons = document.querySelectorAll('[data-kind]');
  buttons.forEach(b => b.disabled = true);
  $('smart').disabled=true;
  $('loadRecipe').disabled=true;
  $('profileAdvice').querySelectorAll('button').forEach(b=>b.disabled=true);
  $('status').textContent = 'Processing locally…';
  try {
    const res = await fetch('/process',{method:'POST',body,headers:{'X-Local':'1'}});
    if (!res.ok) throw Error(res.status === 413 ? 'File too large.' : (await res.json()).error);
    const result = kind ? await res.blob() : await res.json();
    if (ticket !== version) return;
    if (kind) {
      if (data) {renderInsights();renderProfile();}
      const a = document.createElement('a');
      a.href = URL.createObjectURL(result);
      a.download = kind === 'pdf' ? 'quality.pdf' : kind === 'recipe' ? 'cleaning-recipe.json' : kind === 'review' ? 'review-audit.csv' : kind === 'cleared' ? 'review-cleared.csv' : kind === 'audit' ? 'cleaning-audit.csv' : kind === 'issues' ? 'quality-issues.csv' : kind === 'sources' ? 'source-manifest.csv' : 'cleaned.'+kind;
      a.click();
      setTimeout(()=>URL.revokeObjectURL(a.href),30000);
    } else {
      data = result;
      if (recipe !== null) {
        const settings = result.settings;
        $('measure').replaceChildren(new Option('Keep all as text',''), ...result.candidates.map(i=>new Option(result.header[i],String(i))));
        applySettings(settings);
        remember();
      }
      document.querySelector('article').hidden = false;
      render();
    }
    $('status').textContent = recipe !== null ? 'Recipe applied. Review the result before exporting.' : data.after.rows ? '' : 'No rows left. Change the cleaning rules.';
    buttons.forEach(b => b.disabled = !data.after.rows && !['pdf','recipe','review','cleared','audit','issues','sources'].includes(b.dataset.kind));
    $('loadRecipe').disabled=false;
    setPreviewBusy(false);
    if(kind)$('previewStatus').textContent='';
  } catch (err) {
    if (ticket !== version) return;
    $('status').textContent = err.message;
    if (!kind && recipe === null) document.querySelector('article').hidden = true;
    else if (data) {
      buttons.forEach(b=>b.disabled=!data.after.rows && !['pdf','recipe','review','cleared','audit','issues','sources'].includes(b.dataset.kind));
      $('loadRecipe').disabled=false;
      renderInsights();
      renderProfile();
      setPreviewBusy(false);
    }
  }
}

function resetDataset(demo=false) {
  clearTimeout(timer);
  ++version;
  cancelPreview();
  data=null;
  document.querySelector('article').hidden=true;
  document.querySelectorAll('[data-kind]').forEach(b=>b.disabled=true);
  $('loadRecipe').disabled=true;
  confirmations.clear();
  checkpoints=[];workflowBusy=false;
  $('workflowStatus').textContent='';$('checkpointName').value='';
  defaults();
  $('focus').replaceChildren();
  if(demo)$('focus').add(new Option('Amount','2'));
  current=0;
  profileColumn=0;
  profileView='cleaned';
  historyList=[snapshot()];
  cursor=0;
  historyButtons();
  view = 'cleaned';
  setPreviewBusy(true);
}

async function load(file, demo=false) {
  resetDataset(demo);
  worksheetIndex=null;
  workbookLoading=false;
  $('worksheetPicker').hidden=true;
  $('worksheet').replaceChildren();
  source = demo?'insights':file;
  $('name').textContent = demo?'Sample · insights.csv':Array.isArray(file)?file.length+' files · Consolidated dataset':file ? file.name : 'Sample · orders.csv';
  if(file && !Array.isArray(file) && file.size>5*1024**2){
    $('status').textContent=/\.csv$/i.test(file.name)
      ? 'Dashboard limit is 5 MiB. For basic cleaning of larger CSV files, use LARGE-CSV.cmd in the project folder.'
      : 'Dashboard limit is 5 MiB. Split the workbook or export it to CSV.';
    return;
  }
  if(Array.isArray(file)){
    if(file.length>5 || file.reduce((total,item)=>total+item.size,0)>5*1024**2){
      $('status').textContent='Select up to 5 files totaling no more than 5 MiB.';
      return;
    }
  }
  if(file && !Array.isArray(file) && /\.xlsx$/i.test(file.name)){
    workbookLoading=true;
    const ticket=version;
    $('status').textContent='Reading worksheet names locally…';
    const body=new FormData();
    body.append('file',file);
    body.append('kind','sheets');
    try{
      const res=await fetch('/process',{method:'POST',body,headers:{'X-Local':'1'}});
      if(!res.ok)throw Error(res.status===413?'File too large.':(await res.json()).error);
      const info=await res.json();
      if(ticket!==version)return;
      if(!info.sheets.length)throw Error('Workbook has no worksheets.');
      $('worksheet').replaceChildren(...info.sheets.map((sheet,i)=>
        new Option(sheet.name+(sheet.state==='visible'?'':' ('+sheet.state+')'),String(i))));
      $('worksheetPicker').hidden=false;
      worksheetIndex=0;
    }catch(err){
      if(ticket!==version)return;
      $('status').textContent=err.message;
      return;
    }finally{
      if(ticket===version)workbookLoading=false;
    }
  }
  run();
}
$('worksheet').onchange=()=>{
  worksheetIndex=Number($('worksheet').value);
  resetDataset();
  run();
};
$('mlDemo').onclick=()=>load(null,true);
$('demo').onclick = () => load(null);
$('upload').onclick = () => $('file').click();
function importFiles(fileList){
  const files=Array.from(fileList);
  if(files.length)load(files.length===1?files[0]:files);
}
$('file').onchange = e => {
  importFiles(e.target.files);
  e.target.value = '';
};
$('drop').ondragover = e => e.preventDefault();
$('drop').ondrop = e => {
  e.preventDefault();
  importFiles(e.dataTransfer.files);
};
for(const id of ['raw','cleaned'])$(id).onclick=()=>{
  if(previewBusy || id===view)return;
  if(!previewSpec.query && previewSpec.filter==='all'){
    view=id;
    resetPreview();
  }else requestPreview(1,id==='raw'&&previewSpec.filter==='filled'?{...previewSpec,filter:'all'}:previewSpec,id);
};
for (const id of ['trim','dedup','mode','measure']) $(id).onchange = () => {
  $('fill').hidden = $('mode').value !== 'fill';
  commit();
};
$('fill').oninput = () => {
  if(workbookLoading)return;
  clearTimeout(timer);
  document.querySelectorAll('[data-kind]').forEach(b=>b.disabled=true);
  ++version;
  workflowBusy=false;
  cancelPreview();
  setPreviewBusy(true);
  $('smart').disabled=true;
  $('loadRecipe').disabled=true;
  $('profileAdvice').querySelectorAll('button').forEach(b=>b.disabled=true);
  timer = setTimeout(commit,350);
};
$('reset').onclick=()=>{defaults();commit()};
function defaults(){
  rules={};
  compositeKey=[];
  $('trim').checked = $('dedup').checked = $('fill').hidden = true;
  $('mode').value = 'keep';
  $('fill').value = 'Unknown';
  $('measure').value = '';
}
document.querySelectorAll('[data-kind]').forEach(b=>b.onclick=()=>run(b.dataset.kind));
$('loadRecipe').onclick=()=>$('recipeFile').click();
$('recipeFile').onchange=async e=>{
  const file=e.target.files[0];
  e.target.value='';
  if(!file)return;
  if(file.size>65536){$('status').textContent='Recipe exceeds 64 KiB.';return}
  const ticket=version;
  try{
    const encoded=await file.text();
    if(ticket===version)run('',encoded);
  }catch(err){$('status').textContent='Could not read recipe.'}
};

const paths = {
 grid:'M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z',
 chart:'M4 19V9m8 10V4m8 15v-6',
 table:'M3 4h18v16H3zM3 10h18M10 10v10M3 15h18',
 sun:'M16 12a4 4 0 1 1-8 0 4 4 0 1 1 8 0M12 2v2m0 16v2M2 12h2m16 0h2M5 5l1 1m12 12 1 1M5 19l1-1M18 6l1-1',
 moon:'M21 14A9 9 0 0 1 10 3a9 9 0 1 0 11 11Z',
 upload:'M12 16V3m-5 5 5-5 5 5M4 15v5h16v-5',
 down:'M12 3v13m-5-5 5 5 5-5M4 17v4h16v-4',
 file:'M5 3h9l5 5v13H5zM14 3v6h5M8 12h8v6H8zM12 12v6M8 15h8',
 report:'M5 3h9l5 5v13H5zM14 3v6h5M9 13h6m-6 4h4',
 pulse:'M2 12h5l3-9 4 18 3-9h5',
 spark:'M10 4Q9 12 2 13q7 1 8 9 1-8 8-9-7-1-8-9ZM19 2v6m-3-3h6',
 duplicates:'M9 9h12v12H9zM5 15H3V3h12v2',
 missing:'M12 3a9 9 0 1 0 .01 0M12 8v5m0 3v.1'
};
function icon(el,key) {
  const svg = document.createElementNS('http://www.w3.org/2000/svg','svg');
  svg.setAttribute('viewBox','0 0 24 24');
  svg.setAttribute('aria-hidden','true');
  svg.innerHTML = '<path stroke="currentColor" stroke-width="1.8" stroke-linejoin="round" stroke-linecap="round" fill="none" d="'+paths[key]+'"/>';
  el.prepend(svg);
}
document.querySelectorAll('[data-icon]').forEach(el=>icon(el,el.dataset.icon));
$('theme').onclick=()=>{
  const light=document.body.classList.toggle('light');
  $('theme').replaceChildren();
  icon($('theme'),light?'moon':'sun');
};
function highlight(){
  document.querySelectorAll('nav a').forEach(a=>a.classList.toggle('current',a.hash===(location.hash||'#overview')));
}
window.addEventListener('hashchange',highlight);
highlight();
const drop=$('drop');
drop.onclick=$('upload').onclick;
drop.addEventListener('dragover',()=>drop.classList.add('drag'));
for(const ev of ['dragleave','drop']) drop.addEventListener(ev,()=>drop.classList.remove('drag'));

function metrics(before,after){
  const hero=add($('metrics'),'div','','card');
  const wave=add(hero,'div');
  let lines='';
  for(let i=0;i<18;i++)lines+='<path d="M0 '+(75+i*4)+' Q100 '+(175-i*4)+' 210 '+(97+i*2)+' T360 '+(20+i*5)+'"/>';
  wave.innerHTML='<svg class="wave" viewBox="0 0 330 135" preserveAspectRatio="none" stroke="#62efdb" stroke-width=".65" opacity=".16" fill="none">'+lines+'</svg>';
  const ring=add(hero,'div','','ring');
  ring.innerHTML='<svg viewBox="0 0 100 100" fill="none" stroke-width="7"><circle cx="50" cy="50" r="45" stroke="#225353"/><circle cx="50" cy="50" r="45" stroke="#5ef0bf" stroke-linecap="round" pathLength="100" stroke-dasharray="100" stroke-dashoffset="100"/></svg>';
  const circle=ring.querySelector('circle:last-child');
  requestAnimationFrame(()=>requestAnimationFrame(()=>circle.style.strokeDashoffset=100-(after.score||0)));
  add(ring,'b',after.score??'—');
  const copy=add(hero,'div','Quality / 100','scorecopy');
  add(copy,'small','Before '+before.score);
  const diff=+(after.score-before.score).toFixed(1);
  add(copy,'strong',after.score===null?'No rows':(diff>0?'+':'')+diff+' pts');
  for(const [key,label] of Object.entries({rows:'Total rows',duplicates:'Duplicates',missing:'Missing cells'})){
    const box=add($('metrics'),'div','','card');
    const title=add(box,'div','','flex');
    add(title,'span',label);
    icon(add(title,'span'),key==='rows'?'table':key);
    add(box,'b',after[key]);
    add(box,'small','Before '+before[key]);
  }
}
function updateBars(){
  const on=id=>$(id).getAttribute('aria-pressed')==='true';
  document.querySelectorAll('.track').forEach(track=>{
    track.children[0].hidden=!on('pre');
    track.children[1].hidden=!on('post');
  });
}
for(const id of ['pre','post']) $(id).onclick=()=>{
  const enabled=$(id).getAttribute('aria-pressed')==='true';
  $(id).setAttribute('aria-pressed',String(!enabled));
  if(enabled) $(id==='pre'?'post':'pre').setAttribute('aria-pressed','true');
  updateBars();
};
let profileView='cleaned', profileColumn=0;
function renderProfile(){
  const cols=data.profiling[profileView], validation=data.validation[profileView], table=$('profileTable');
  profileColumn=Math.min(profileColumn,cols.length-1);
  for(const [id,key] of [['profileRaw','raw'],['profileCleaned','cleaned']]){
    $(id).classList.toggle('active',key===profileView);
    $(id).setAttribute('aria-pressed',String(key===profileView));
  }
  const metrics=$('profileMetrics');metrics.replaceChildren();
  for(const [label,value] of [['Columns',cols.length],['With missing values',cols.filter(c=>c.missing).length],['Constant columns',cols.filter(c=>c.distinct===1&&c.present>=2).length],['All observed values unique',cols.filter(c=>c.present>=5&&c.unique===c.present).length]]){
    const box=add(metrics,'div','','profile-stat');add(box,'small',label);add(box,'b',value);
  }
  table.replaceChildren();
  const head=add(table,'thead'), tr=add(head,'tr');
  for(const label of ['Column','Nonblank','Missing','Completeness','Distinct','Single-occurrence','Rule score','Invalid','Repeated keys','Custom failures'])add(tr,'th',label);
  const body=add(table,'tbody');
  cols.forEach((c,i)=>{
    const row=add(body,'tr');
    const name=add(add(row,'td'),'button',data.header[i],'profile-column');
    name.title=data.header[i];name.setAttribute('aria-pressed',String(i===profileColumn));
    name.onclick=()=>{profileColumn=i;renderProfile();$('profileTable').querySelectorAll('button')[i].focus({preventScroll:true})};
    for(const n of [c.present,c.missing])add(row,'td',n);
    const cell=add(row,'td',c.completeness===null?'N/A':c.completeness+'%');
    if(c.completeness!==null){const track=add(cell,'div','','profile-track');add(track,'i').style.width=c.completeness+'%'}
    add(row,'td',c.distinct);add(row,'td',c.unique);
    const v=validation[i];
    for(const n of [v.score??'N/A', v.invalid, v.unique?v.duplicate_members:'Off',v.constraint?v.custom_invalid:'Off'])add(row,'td',n);
  });
  const c=cols[profileColumn], freq=$('profileFrequency');freq.replaceChildren();
  $('profileField').textContent=data.header[profileColumn];
  if(!c.frequent.length)add(freq,'p','No observed values.');
  else for(const item of c.frequent){
    const row=add(freq,'div','','profile-frequency');
    const value=add(row,'span',item.value+(item.truncated?'…':''));value.title=value.textContent;
    const track=add(row,'div','','profile-track');add(track,'i').style.width=(100*item.count/c.present)+'%';
    add(row,'b',item.count);
  }
  const advice=$('profileAdvice');advice.replaceChildren();
  // Recommendations always refer to the current cleaned result.
  const items=data.profiling.recommendations.filter(r=>r.index===profileColumn);
  if(!items.length)add(advice,'p','No profile-based suggestions for this column. Verify business accuracy separately.');
  else for(const item of items){
    const box=add(advice,'div','','profile-tip '+item.priority);
    add(box,'b',item.title);add(box,'p',item.reason);
  }
  const button=add(advice,'button','Review in Column studio');
  button.onclick=()=>{current=profileColumn;studio();$('audit').scrollIntoView({block:'start'});$('check').focus({preventScroll:true})};
}
$('profileRaw').onclick=()=>{if(data){profileView='raw';renderProfile()}};
$('profileCleaned').onclick=()=>{if(data){profileView='cleaned';renderProfile()}};
function advice(){
  const {after,header,candidates,changes}=data;
  const affected=header.filter((_,i)=>after.columns[i]);
  let title='Review the cleaned rows', text='Check identifiers and amounts before exporting.', target='preview';
  if(!after.rows){
    title='No rows left';text='Keep empty cells to retain incomplete records.';target='mode';
  }else if(after.duplicates){
    title='Check repeated rows';text='Remove duplicates only if repeated transactions are unintended.';target='dedup';
  }else if(after.missing){
    title='Review '+after.missing+' missing '+(after.missing===1?'cell':'cells');
    text=affected.slice(0,3).join(', ')+(affected.length>3?' and more':'')+'. Keep unknown amounts blank for accurate totals.';
    target='mode';
  }else if(changes.filled){
    title='Check replacement values';text='Filled cells count as complete. Verify that placeholders belong in each column.';target='mode';
  }else if(candidates.length && !$('measure').value){
    title='Prepare Excel totals';text='Consider '+header[candidates[0]]+' as a numeric column if it represents a measure.';target='measure';
  }
  $('adviceTitle').textContent=title;
  $('adviceText').textContent=text;
  $('review').onclick=()=>{
    $(target).scrollIntoView({block:'center'});
    $(target).focus({preventScroll:true});
  };
}
let rules={}, compositeKey=[], current=0, cursor=0;
function snapshot(){
  return JSON.stringify({trim:$('trim').checked,dedup:$('dedup').checked,
    mode:$('mode').value,measure:$('measure').value,fill:$('fill').value,rules,composite_key:compositeKey});
}
let historyList=[snapshot()];
function historyButtons(){
  $('undo').disabled=cursor===0;
  $('redo').disabled=cursor===historyList.length-1;
}
function remember(){
  const state=snapshot();
  if(historyList[cursor]!==state){
    historyList.splice(cursor+1);
    historyList.push(state);
    if(historyList.length>51)historyList.shift();
    cursor=historyList.length-1;
  }
  historyButtons();
}
function commit(){remember();run()}
function restore(delta){
  const saved=JSON.parse(historyList[cursor+=delta]);
  applySettings(saved);
  historyButtons();
  run();
}
function applySettings(saved){
  rules=saved.rules;
  compositeKey=saved.composite_key||[];
  for(const id of ['trim','dedup'])$(id).checked=saved[id];
  for(const id of ['fill','mode','measure'])$(id).value=saved[id];
  $('fill').hidden=saved.mode!=='fill';
}
$('undo').onclick=()=>restore(-1);
$('redo').onclick=()=>restore(1);
$('clearRule').onclick=()=>{delete rules[current];commit()};
function numericField(i){
  return data.candidates.includes(i) && ['number','text'].includes(data.details[i].kind);
}
for(const id of ['method','check','uniqueKey'])$(id).onchange=()=>{
  if(id==='uniqueKey'){
    rules[current]={...(rules[current]||{}),unique:$('uniqueKey').checked};
    commit();return;
  }
  const method=!['auto','text','number'].includes($('check').value)
    && ['mean','median'].includes($('method').value)?'keep':$('method').value;
  rules[current]={...(rules[current]||{}),method,check:$('check').value,unique:$('uniqueKey').checked};
  commit();
};
function updateWorkflowControls(){
  const busy=previewBusy||workflowBusy||!data;
  const name=$('checkpointName').value.trim();
  $('saveCheckpoint').disabled=busy||!name||checkpoints.length>=10;
  $('exportWorkflow').disabled=busy||!checkpoints.length;
  $('importWorkflow').disabled=busy;
  $('checkpointName').disabled=busy;
  $('checkpointList').querySelectorAll('button').forEach(b=>b.disabled=busy);
}
function renderWorkflows(){
  const list=$('checkpointList');list.replaceChildren();
  $('checkpointCount').textContent=checkpoints.length+' / 10';
  if(!checkpoints.length)add(list,'p','No checkpoints saved for this session.','note');
  checkpoints.forEach((checkpoint,i)=>{
    const row=add(list,'div','','checkpoint-row');
    const info=add(row,'div','','checkpoint-info');
    add(info,'strong',checkpoint.name);
    const s=checkpoint.settings;
    const date=new Date(checkpoint.saved_at);
    add(info,'small',date.toLocaleString()+' · '+Object.keys(s.rules).length+' column rules · '+(s.dedup?'Deduplicate':'Keep duplicates'));
    const buttons=add(row,'div','','group');
    const restore=add(buttons,'button','Restore');
    restore.onclick=()=>run('',JSON.stringify({version:1,header:data.header,settings:checkpoint.settings}));
    const remove=add(buttons,'button','Remove');
    remove.onclick=()=>{checkpoints.splice(i,1);renderWorkflows();$('workflowStatus').textContent='Checkpoint removed from this session.';};
  });
  updateWorkflowControls();
}
$('checkpointName').oninput=updateWorkflowControls;
$('saveCheckpoint').onclick=()=>{
  if(previewBusy||workflowBusy||!data||checkpoints.length>=10)return;
  const name=$('checkpointName').value.trim();
  if(!name||name.length>80||/[\u0000-\u001f\u007f]/.test(name)||checkpoints.some(c=>c.name.toLowerCase()===name.toLowerCase())){
    $('workflowStatus').textContent='Use a distinct printable checkpoint name.';return;
  }
  const checkpoint={name,saved_at:new Date().toISOString(),settings:JSON.parse(JSON.stringify(data.settings))};
  const draft={version:1,header:data.header,checkpoints:[...checkpoints,checkpoint]};
  if(new Blob([JSON.stringify(draft)]).size>262144){$('workflowStatus').textContent='Workflow exceeds 256 KiB.';return;}
  workflowAction(async ticket=>{
    const result=await validatedWorkflow(JSON.stringify(draft));
    if(ticket!==version)return;
    checkpoints=result.checkpoints;
    $('checkpointName').value='';
    $('workflowStatus').textContent='Checkpoint saved in this session. Download the workflow to keep it.';
    renderWorkflows();
  });
};
async function validatedWorkflow(encoded){
  const body=requestBody('workflow');
  body.append('workflow',encoded);
  const response=await fetch('/process',{method:'POST',body,headers:{'X-Local':'1'}});
  if(!response.ok)throw Error(response.status===413?'Workflow or source file too large.':(await response.json()).error);
  return response.json();
}
async function workflowAction(action){
  if(workflowBusy||previewBusy||!data)return;
  const ticket=version;
  workflowBusy=true;updateWorkflowControls();
  try{await action(ticket);}
  catch(err){if(ticket===version)$('workflowStatus').textContent=err.message||'Workflow operation failed.';}
  finally{if(ticket===version){workflowBusy=false;updateWorkflowControls();}}
}
$('exportWorkflow').onclick=()=>workflowAction(async ticket=>{
  const encoded=JSON.stringify({version:1,header:data.header,checkpoints});
  const result=await validatedWorkflow(encoded);
  if(ticket!==version)return;
  const a=document.createElement('a');
  a.href=URL.createObjectURL(new Blob([JSON.stringify(result)],{type:'application/json'}));
  a.download='dataclean-workflow.json';a.click();
  setTimeout(()=>URL.revokeObjectURL(a.href),30000);
  $('workflowStatus').textContent='Workflow downloaded. Keep the JSON private if its settings contain sensitive text.';
});
$('importWorkflow').onclick=()=>$('workflowFile').click();
$('workflowFile').onchange=e=>{
  const file=e.target.files[0];e.target.value='';
  if(!file)return;
  if(file.size>262144){$('workflowStatus').textContent='Workflow exceeds 256 KiB.';return;}
  if(checkpoints.length && !window.confirm('Replace the session checkpoint list? Download it first if you want to keep it.'))return;
  workflowAction(async ticket=>{
    const encoded=await file.text();
    if(ticket!==version)return;
    const result=await validatedWorkflow(encoded);
    if(ticket!==version)return;
    // Import replaces the temporary list; existing source data and settings stay unchanged.
    checkpoints=result.checkpoints;
    $('workflowStatus').textContent='Workflow imported. Select Restore to apply a checkpoint.';
    renderWorkflows();
  });
};
function compositeDraft(){
  return [...$('compositeChoices').querySelectorAll('input:checked')].map(e=>Number(e.value));
}
function validCompositeDraft(){
  const selected=compositeDraft();
  return selected.length>=2 && selected.length<=5 && JSON.stringify(selected)!==JSON.stringify([...compositeKey].sort((a,b)=>a-b));
}
function renderComposite(){
  const result=data.validation.composite;
  const container=$('compositeChoices');
  container.replaceChildren();
  data.header.forEach((name,i)=>{
    const label=add(container,'label','','composite-choice');
    const box=add(label,'input');
    box.type='checkbox';box.value=String(i);box.checked=compositeKey.includes(i);
    box.onchange=()=>{$('applyComposite').disabled=previewBusy||!validCompositeDraft();};
    add(label,'span',name).title=name;
  });
  const panel=$('compositeMetrics');panel.replaceChildren();
  $('compositeStatus').textContent=result.columns.length?'Configured: '+result.columns.map(i=>data.header[i]).join(' + '):'No composite key configured. Select two to five columns, then apply.';
  if(result.raw){
    for(const [label,k] of [['Incomplete keys','incomplete'],['Duplicate members','duplicate_members'],['Duplicate groups','duplicate_groups'],['Key score / 100','score']]){
      const tile=add(panel,'div','','composite-metric');
      add(tile,'span',label);
      add(tile,'strong',(result.raw[k]??'N/A')+' → '+(result.cleaned[k]??'N/A'));
    }
  }
}
$('applyComposite').onclick=()=>{
  if(!validCompositeDraft()||previewBusy)return;
  compositeKey=compositeDraft();commit();
};
$('clearComposite').onclick=()=>{if(!previewBusy&&compositeKey.length){compositeKey=[];commit();}};
$('reviewComposite').onclick=async()=>{
  if(previewBusy)return;
  const target=data.validation.composite.cleaned.duplicate_members?'cleaned':'raw';
  await requestPreview(1,{query:'',column:'',filter:'composite'},target);
  $('preview').scrollIntoView({block:'start'});
};
function studio(){
  const {details,header,before,after,validation}=data;
  const total=details.reduce((sum,d,i)=>sum+d.invalid+d.outliers+validation.cleaned[i].duplicate_members+validation.cleaned[i].custom_invalid,0);
  $('summary').textContent=total+' flag events · '+Object.keys(rules).length+' custom rules';
  const list=$('columns');
  const offset=list.scrollTop;
  list.replaceChildren();
  details.forEach((d,i)=>{
    const item=add(list,'button','','flex');
    item.setAttribute('aria-pressed',String(i===current));
    const label=add(item,'span',header[i]+(rules[i]?' •':''));
    label.title=header[i];
    const count=d.invalid+d.outliers+validation.cleaned[i].duplicate_members+validation.cleaned[i].custom_invalid;
    add(item,'small',count?count+' flagged':d.kind,count?'flag':'');
    item.onclick=()=>{current=i;studio();$('columns').children[i].focus({preventScroll:true})};
  });
  list.scrollTop=offset;
  const d=details[current], setting=rules[current]||{};
  $('field').textContent=header[current];
  $('check').value=setting.check||'auto';
  $('uniqueKey').checked=Boolean(setting.unique);
  const constraint=setting.constraint;
  $('constraintType').value=constraint?.type||'';
  $('constraintMin').value=constraint?.min||'';
  $('constraintMax').value=constraint?.max||'';
  $('constraintValues').value=constraint?.values?.join('\n')||'';
  constraintFields();
  $('constraintStatus').textContent=constraint?'Custom failures: '+validation.raw[current].custom_invalid+' → '+validation.cleaned[current].custom_invalid:'No custom constraint applied.';
  $('reviewConstraint').disabled=previewBusy||!(validation.raw[current].custom_invalid||validation.cleaned[current].custom_invalid);
  $('reviewKeys').disabled=previewBusy || !(validation.raw[current].duplicate_members || validation.cleaned[current].duplicate_members);
  const select=$('method');
  select.replaceChildren(new Option('Use sidebar rule','default'),new Option('Keep empty','keep'));
  if(numericField(current)){
    select.add(new Option('Mean','mean'));
    select.add(new Option('Median','median'));
  }
  select.add(new Option('Most frequent (mode)','mode'));
  select.add(new Option('Drop row if blank','drop'));
  select.value=setting.method||'default';
  $('stats').replaceChildren();
  const stats={observed:d.observed,blanks:before.columns[current]+' → '+after.columns[current],...d.stats};
  for(const [key,value] of Object.entries(stats)){
    const box=add($('stats'),'div');
    add(box,'small',key);
    add(box,'b',value);
  }
  const info=[d.filled+' filled',d.invalid+' format flag'+(d.invalid===1?'':'s'),d.outliers+' outlier'+(d.outliers===1?'':'s')];
  if(d.converted)info.push(d.converted+' dates standardized');
  if(d.examples.length)info.push('Review rows '+d.examples.join(', '));
  if(d.note)info.push(d.note);
  if(['date','dmy','mdy'].includes(d.kind))info.push('Valid dates become YYYY-MM-DD');
  $('findings').textContent=info.join(' · ');
  const v=validation.raw[current], w=validation.cleaned[current];
  $('validationFindings').textContent='Rule score '+(v.score??'N/A')+' → '+(w.score??'N/A')+' / 100 · Invalid format '+v.invalid+' → '+w.invalid+' · '+(w.unique?'Repeated key members '+v.duplicate_members+' → '+w.duplicate_members+' ('+w.duplicate_groups+' groups after)':'Unique-key check off');
}
function decimalOrder(a,b){
  const places=Math.max((a.split('.')[1]||'').length,(b.split('.')[1]||'').length);
  const scaled=v=>{
    const [whole,fraction='']=v.replace(/^[+-]/,'').split('.');
    return BigInt((whole||'0')+fraction.padEnd(places,'0'))*(v.startsWith('-')?-1n:1n);
  };
  return scaled(a)>scaled(b);
}
function constraintFields(){
  $('rangeFields').hidden=$('constraintType').value!=='range';
  $('allowedFields').hidden=$('constraintType').value!=='allowed';
}
$('constraintType').onchange=constraintFields;
$('applyConstraint').onclick=()=>{
  if(previewBusy||!data)return;
  const type=$('constraintType').value;
  const rule={...(rules[current]||{})};
  const invalid=message=>{$('constraintStatus').textContent=message;};
  if(type==='range'){
    const min=$('constraintMin').value.trim(),max=$('constraintMax').value.trim();
    const decimal=/^[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)$/;
    if((!min&&!max)||(min&&!decimal.test(min))||(max&&!decimal.test(max))||(min&&max&&decimalOrder(min,max)))return invalid('Enter valid inclusive bounds.');
    rule.constraint={type,min,max};
  }else if(type==='allowed'){
    const values=$('constraintValues').value.split(/\r?\n/).filter(v=>v.trim());
    if(!values.length||values.length>20||new Set(values).size!==values.length||values.some(v=>[...v].length>100))return invalid('Enter 1–20 distinct permitted values, up to 100 characters each.');
    rule.constraint={type,values};
  }else delete rule.constraint;
  rules[current]=rule;
  commit();
};
$('reviewConstraint').onclick=()=>{
  if(previewBusy)return;
  const target=data.validation.cleaned[current].custom_invalid?'cleaned':'raw';
  requestPreview(1,{query:'',column:String(current),filter:'custom'},target);
  $('preview').scrollIntoView({block:'start'});
};
$('reviewKeys').onclick=()=>{
  const target=data.validation.cleaned[current].duplicate_members?'cleaned':'raw';
  requestPreview(1,{query:'',column:String(current),filter:'key'},target);
  $('preview').scrollIntoView({block:'start'});
};
$('focus').onchange=()=>run();
function renderInsights(){
  const d=data.insights;
  $('focus').hidden=$('analysisPanel').hidden=!d;
  $('explain').textContent=d?
    'Observed values before filling or dropping. Row numbers start at 1 after initial trimming and duplicate removal.':
    'No numeric measures found. Import a column of plain numbers to analyze its distribution.';
  if(!d)return;
  $('focus').replaceChildren(...d.numeric.map(i=>new Option(data.header[i],i)));
  $('focus').value=String(d.index);
  $('samples').textContent=d.count+' observed';
  $('minimum').textContent=d.low;
  $('maximum').textContent=d.high;
  const hist=$('histogram');
  hist.replaceChildren();
  const max=Math.max(...d.counts);
  const step=(d.high-d.low)/d.counts.length;
  const fmt=x=>Number(x.toPrecision(7));
  const intervals=[];
  d.counts.forEach((n,i)=>{
    const bar=add(hist,'button');
    const title='['+fmt(d.low+i*step)+', '+fmt(d.low+(i+1)*step)+(i===d.counts.length-1?']':')')+' · '+n+' observations';
    intervals.push(title);
    bar.title=title;
    bar.setAttribute('aria-label',title);
    add(bar,'span',n);
    add(bar,'i').style.height=Math.max(2,95*n/max)+'px';
    bar.onmouseenter=bar.onfocus=bar.onclick=()=>{$('interval').textContent=title};
  });
  $('interval').textContent=intervals[d.counts.indexOf(max)];
  $('flagCount').textContent=d.trained?d.flagged+' flagged':'Skipped';
  $('anomalies').replaceChildren();
  if(!d.trained)add($('anomalies'),'p','Needs at least 8 observed values with variation.');
  else if(!d.flagged)add($('anomalies'),'p','No scores reached the review threshold.');
  for(const example of d.examples){
    const row=add($('anomalies'),'div','','flex');
    add(row,'small','Row '+example.row);
    add(row,'b',example.value);
    add(row,'span',example.score.toFixed(3),'flag');
  }
  const pairs=$('pairs');
  pairs.replaceChildren();
  if(!d.pairs.length)add(pairs,'p','Add a second numeric column to compare measures.');
  for(const pair of d.pairs){
    const row=add(pairs,'div','','pair');
    add(row,'span',data.header[pair.index]).title=data.header[pair.index];
    const axis=add(row,'div','','axis');
    const fill=add(axis,'i');
    const r=pair.r??0;
    fill.style.width=Math.abs(r)*50+'%';
    fill.style.left=50+Math.min(0,r)*50+'%';
    fill.style.background=r<0?'var(--sky)':'var(--mint)';
    add(row,'b',pair.r===null?'N/A':r.toFixed(3));
    add(row,'small','n = '+pair.n);
  }
  const i=d.index, name=data.header[i], detail=data.details[i];
  const missing=numericField(i) && data.before.columns[i]>0 && detail.method==='keep' && data.after.columns[i]>0;
  $('smart').disabled=!missing;
  $('proposal').textContent=missing?'Fill gaps in '+name+' with '+detail.stats.median:'Review '+name;
  $('reason').textContent=missing?
    'Smart Clean applies the observed median only to blanks in this column. Duplicate rules still apply. Use Undo to revert.':
    d.flagged?'Check unusual values against the source before making edits.':
    'No unhandled blanks. Review the distribution before exporting.';
}
$('smart').onclick=()=>{
  const i=data.insights.index;
  rules[i]={...rules[i],method:'median'};
  current=i;
  commit();
};
run();

