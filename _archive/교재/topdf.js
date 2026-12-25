const { chromium } = require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage();
await p.goto('file://'+process.argv[2],{waitUntil:'load'});await p.waitForTimeout(1500);
console.log(await p.title());
const over=await p.evaluate(()=>[...document.querySelectorAll('[data-over]')].map(e=>e.querySelector('.run').innerText.slice(0,40)));
console.log(JSON.stringify(over.slice(0,20)));
const sc=await p.evaluate(()=>{const v=[...document.querySelectorAll('.in')].map(e=>parseFloat(e.style.getPropertyValue('--s')||1));return [Math.min(...v), v.filter(x=>x<0.85).length, v.length]});
console.log('minscale,below.85,pages',sc);
await p.pdf({path:process.argv[3],preferCSSPageSize:true,printBackground:true});await b.close();})();
