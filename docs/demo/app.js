// Copyright 2026 Amit Kumar Singh
// SPDX-License-Identifier: Apache-2.0
'use strict';
const $ = id => document.getElementById(id);
let view='after', result, dataset;
function add(parent,tag,content='',cls=''){
  const e=document.createElement(tag); e.textContent=content; e.className=cls; parent.append(e); return e;
}
function draw(){
  dataset=SAMPLES[$('dataset').value];
  const options={trim:$('trim').checked,dedup:$('dedup').checked,mode:$('mode').value,amountMethod:$('amountMethod').value};
  result=cleanSample(dataset.header,dataset.rows,options);
  const before=profileSample(dataset.header,dataset.rows), after=profileSample(dataset.header,result.rows);
  $('ring').style.setProperty('--score',after.score??0);
  $('score').textContent=after.score??'—';
  $('beforeScore').textContent='Before '+before.score;
  const diff=after.score===null?null:Number((after.score-before.score).toFixed(1));
  $('delta').textContent=diff===null?'No rows':(diff>0?'+':'')+diff+' pts';
  for(const [key,id] of [['rows','Rows'],['duplicates','Dup'],['missing','Missing']]){
    $(key).textContent=after[key]; $('before'+id).textContent='Before '+before[key];
  }
  $('bars').replaceChildren();
  dataset.header.forEach((name,i)=>{
    const row=add($('bars'),'div','','bar');add(row,'span',name).title=name;
    const track=add(row,'div','','track');
    add(track,'i','','sky').style.width=100*before.columns[i]/before.rows+'%';
    add(track,'i','','mint').style.width=100*after.columns[i]/before.rows+'%';
    add(row,'span',before.columns[i]+' → '+after.columns[i]);
  });
  $('activity').replaceChildren();
  for(const [key,label] of Object.entries({trimmed:'Cells trimmed',filled:'Cells filled',incomplete:'Incomplete rows removed',repeated:'Duplicates removed'}))
    add(add($('activity'),'div',label,'activity'),'b',result.changes[key]);
  $('medianNote').textContent=result.median===null?'No observed amounts.':'Observed amount median: '+result.median+'. Check whether imputation is appropriate.';
  $('csv').disabled=!result.rows.length;
  renderTable();
}
function renderTable(){
  for(const id of ['before','after'])$(id).setAttribute('aria-pressed',String(view===id));
  const rows=view==='before'?dataset.rows:result.rows;
  $('caption').textContent=rows.length+' rows · '+dataset.header.length+' columns · Synthetic sample';
  const table=$('table');table.replaceChildren();
  const head=add(table,'tr');dataset.header.forEach(v=>add(head,'th',v));
  for(const row of rows){
    const tr=add(table,'tr');row.forEach(v=>add(tr,'td',v.trim()?v:'Missing',v.trim()?'':'empty'));
  }
}
function reset(){
  $('trim').checked=$('dedup').checked=true;$('mode').value='keep';$('amountMethod').value='default';view='after';draw();
}
$('dataset').onchange=reset;
for(const id of ['trim','dedup','mode','amountMethod'])$(id).onchange=draw;
for(const id of ['before','after'])$(id).onclick=()=>{view=id;renderTable()};
$('reset').onclick=reset;
$('csv').onclick=()=>{
  const url=URL.createObjectURL(new Blob([sampleCSV(dataset.header,result.rows)],{type:'text/csv;charset=utf-8'}));
  const a=document.createElement('a');a.href=url;a.download='dataclean-sample.csv';a.click();setTimeout(()=>URL.revokeObjectURL(url),30000);
};
draw();
