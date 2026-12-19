(function(){
'use strict';
const reduced=window.matchMedia('(prefers-reduced-motion: reduce)');
let tracked=[],observer=null,raf=0,active=true;
function discover(){
 tracked=[...document.querySelectorAll('.hero')];
 if(observer)observer.disconnect();
 if('IntersectionObserver' in window){
  observer=new IntersectionObserver(entries=>{
   for(const entry of entries)entry.target.dataset.hubieVisible=entry.isIntersecting?'1':'0';
   schedule();
  },{rootMargin:'120px 0px'});
  tracked.forEach(el=>observer.observe(el));
 }else tracked.forEach(el=>el.dataset.hubieVisible='1');
 schedule();
}
function clearMotion(){
 for(const el of tracked){
  el.style.removeProperty('--hubie-scroll-y');
 }
}
function update(){
 raf=0;
 if(reduced.matches||!active)return;
 const vh=window.innerHeight||800;
 for(const el of tracked){
  if(el.dataset.hubieVisible==='0')continue;
  const rect=el.getBoundingClientRect();
  if(rect.bottom<0||rect.top>vh)continue;
  const progress=Math.max(-1,Math.min(1,(vh*.5-(rect.top+rect.height*.5))/(vh*.5+rect.height*.5)));
  el.style.setProperty('--hubie-scroll-y',(progress*-17).toFixed(1)+'px');
 }
}
function schedule(){if(!raf&&!reduced.matches&&active)raf=requestAnimationFrame(update);}
window.addEventListener('scroll',schedule,{passive:true});
window.addEventListener('resize',schedule,{passive:true});
document.addEventListener('visibilitychange',()=>{active=!document.hidden;if(active)schedule();});
reduced.addEventListener('change',()=>{if(reduced.matches){if(raf)cancelAnimationFrame(raf);raf=0;clearMotion();}else schedule();});
if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',discover,{once:true});else discover();
})();