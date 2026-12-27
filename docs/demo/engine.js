// Copyright 2026 Amit Kumar Singh
// SPDX-License-Identifier: Apache-2.0
'use strict';

// Small browser-only implementation of the sample cleaning workflow.
// The full local Python application supports additional rules and imports.
function cleanSample(header, rows, options) {
  const {trim, dedup, mode, amountMethod} = options;
  const amount = header.indexOf('Amount');
  const changes = {trimmed:0, filled:0, incomplete:0, repeated:0};
  const distinct = (table) => {
    if (!dedup) return table;
    const seen = new Set();
    return table.filter(row => {
      const key = JSON.stringify(row);
      if (seen.has(key)) { changes.repeated++; return false; }
      seen.add(key);
      return true;
    });
  };
  let work = distinct(rows.map(row => row.map(value => {
    const v = trim ? value.trim() : value;
    changes.trimmed += Number(value !== v);
    return v;
  })));
  const observed = work.map(row => row[amount]).filter(v => v.trim()).map(Number).sort((a,b)=>a-b);
  const mid = Math.floor(observed.length/2);
  const median = observed.length ? (observed.length%2 ? observed[mid] : (observed[mid-1]+observed[mid])/2) : null;
  const drop = new Set();
  for (let i=0;i<header.length;i++) {
    const method = i===amount && amountMethod!=='default' ? amountMethod : mode;
    work.forEach((row,j)=>{
      if (row[i].trim()) return;
      if (method==='drop') drop.add(j);
      if (method==='fill' || (method==='median' && median!==null)) {
        row[i] = method==='median' ? String(median) : 'Unknown';
        changes.filled++;
      }
    });
  }
  changes.incomplete = drop.size;
  work = distinct(work.filter((_,j)=>!drop.has(j)));
  return {rows:work,changes,median};
}

function profileSample(header,rows) {
  const columns = header.map((_,i)=>rows.reduce((n,r)=>n+Number(!r[i].trim()),0));
  const missing = columns.reduce((a,b)=>a+b,0);
  const duplicates = rows.length-new Set(rows.map(row=>JSON.stringify(row))).size;
  const score = rows.length ? Number((100*(1-missing/(header.length*rows.length))*(1-duplicates/rows.length)).toFixed(1)) : null;
  return {rows:rows.length,columns,missing,duplicates,score};
}

function sampleCSV(header,rows) {
  return '\uFEFF'+[header,...rows].map(row=>row.map(value=>'"'+value.replaceAll('"','""')+'"').join(',')).join('\r\n')+'\r\n';
}

if (typeof module !== 'undefined') module.exports = {cleanSample,profileSample,sampleCSV};
