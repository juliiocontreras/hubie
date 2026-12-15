// T005 Kanban. Tablero real con fases configurables y tarjetas ligadas a
// registros reales (tratos C002, expedientes C003 o registros genéricos).
// Arrastrar y soltar con HTML5 drag-and-drop; soltar persiste la fase en el
// servidor. Viewer solo mira; owner/admin/member mueven tarjetas.
// Marca Hubie: Nunito, tinta #16123a, morado #7c5cfc, rosa #ec4899.
// Sin emojis como iconografía, sin letras como iconos, sin barras visibles:
// las columnas se desplazan en horizontal dentro de su contenedor.
import {field,line,button,container} from './app-workflows.js';
const SOURCE_LABELS={C002:'Tratos (CRM)',C003:'Expedientes',generic:'Registros genéricos'};
const KANBAN_CSS='.kanban-columns{display:flex;gap:12px;align-items:flex-start;overflow-x:auto;padding:4px 2px 10px;scrollbar-width:none;-ms-overflow-style:none}'
 +'.kanban-columns::-webkit-scrollbar{display:none}'
 +'.kanban-column{flex:1 0 220px;max-width:320px;display:flex;flex-direction:column;gap:8px;padding:12px;border:1px solid #e5e3f0;border-radius:16px;background:#f6f7fb;color:#16123a}'
 +'.kanban-column h3{margin:0;font-size:14px;font-weight:800;color:#16123a;display:flex;justify-content:space-between;align-items:baseline;gap:8px}'
 +'.kanban-column h3 .kanban-count{font-size:12px;font-weight:700;color:var(--brand-1)}'
 +'.kanban-card{padding:10px 12px;border:1px solid #e5e3f0;border-radius:12px;background:#fff;color:#16123a;font-weight:600;box-shadow:0 1px 4px rgba(22,18,58,.06)}'
 +'.kanban-card[draggable="true"]{cursor:grab}'
 +'.kanban-empty{margin:0;padding:10px 12px;border:1px dashed #d9d4f2;border-radius:12px;color:#5b5675;font-size:13px;text-align:center}'
 +'@media (max-width:640px){.kanban-column{flex-basis:78vw;max-width:78vw}}';
export async function renderKanban(ctx){
 if(!document.getElementById('kanban-styles')){
  const st=document.createElement('style');st.id='kanban-styles';st.textContent=KANBAN_CSS;document.head.append(st);
 }
 const base='/api/app/'+encodeURIComponent(ctx.config.tenant.slug)+'/workflows/kanban';
 const canWrite=ctx.config.tenant.role!=='viewer';
 const host=document.getElementById('record-list'),boardsCard=container('card-soft'),boardHost=container('stack');
 const form=document.createElement('form');form.className='stack';
 const fields={name:field('kanban-name','Nombre del tablero'),sourceToolId:field('kanban-source','Registros del tablero','select',[['C002','Tratos (CRM)'],['C003','Expedientes'],['generic','Registros genéricos']])};
 const grid=container('field-grid');for(const entry of Object.values(fields))grid.append(entry.holder);
 form.append(grid);
 const save=button('Crear tablero','btn btn-primary');save.type='submit';
 form.append(save);
 boardsCard.append(line('Tableros Kanban','group-label'),form);
 host.replaceChildren(boardsCard);host.append(boardHost);
 let boards=[],current=null;
 async function reloadBoards(){
  boards=(await ctx.api(base)).boards||[];
  if(current&&boards.some(b=>b.id===current))await loadBoard(current);
  else{current=null;drawBoards();}
 }
 function drawBoards(){
  boardHost.replaceChildren();
  if(!boards.length){boardHost.append(line('Sin tableros todavía. Crea el primero con el formulario de arriba.','empty'));return;}
  for(const b of boards){
   const card=container('card-soft');
   card.append(line(b.name,'group-label'),line('Fuente: '+(SOURCE_LABELS[b.sourceToolId]||b.sourceToolId),'stat-label'));
   const open=button('Abrir tablero');open.addEventListener('click',()=>loadBoard(b.id),{signal:ctx.signal});
   card.append(open);boardHost.append(card);
  }
 }
 async function loadBoard(boardId){
  current=boardId;
  const data=await ctx.api(base+'/'+boardId);if(ctx.signal.aborted)return;
  const wrap=container('stack');
  const head=container('toolbar');
  head.append(line('Tablero: '+data.board.name,'group-label'));
  const back=button('Ver tableros');
  back.addEventListener('click',()=>{current=null;drawBoards();},{signal:ctx.signal});
  head.append(back);
  const columns=document.createElement('div');columns.className='kanban-columns';
  for(const phase of data.board.phases){
   const column=document.createElement('section');column.className='kanban-column';column.dataset.phaseId=phase.id;
   const cards=data.cards.filter(c=>c.phaseId===phase.id);
   const heading=document.createElement('h3');
   const title=document.createElement('span');title.textContent=phase.title;
   const count=document.createElement('span');count.className='kanban-count';count.textContent=String(cards.length);
   heading.append(title,count);column.append(heading);
   if(!cards.length){
    const empty=document.createElement('p');empty.className='kanban-empty';empty.textContent='Sin tarjetas';
    column.append(empty);
   }
   for(const card of cards){
    const el=document.createElement('article');el.className='kanban-card';el.textContent=card.title;el.draggable=canWrite;el.dataset.cardId=card.id;
    if(canWrite)el.addEventListener('dragstart',event=>{event.dataTransfer.setData('text/plain',card.id);event.dataTransfer.effectAllowed='move';},{signal:ctx.signal});
    column.append(el);
   }
   if(canWrite){
    column.addEventListener('dragover',event=>{event.preventDefault();event.dataTransfer.dropEffect='move';},{signal:ctx.signal});
    column.addEventListener('drop',async event=>{
     event.preventDefault();
     const cardId=event.dataTransfer.getData('text/plain');
     if(!cardId)return;
     try{
      await ctx.api(base+'/'+boardId+'/cards/'+encodeURIComponent(cardId)+'/move',{method:'PATCH',body:JSON.stringify({phaseId:phase.id})});
      await loadBoard(boardId);
     }catch(e){ctx.notice('No se pudo mover la tarjeta: '+e.message,true);}
    },{signal:ctx.signal});
   }
   columns.append(column);
  }
  const phaseForm=document.createElement('form');phaseForm.className='stack';
  const phaseField=field('kanban-phase','Nueva fase');
  phaseForm.append(phaseField.holder);
  const addPhase=button('Agregar fase');addPhase.type='submit';phaseForm.append(addPhase);
  phaseForm.addEventListener('submit',async event=>{
   event.preventDefault();
   const title=phaseField.input.value.trim();
   if(!title){ctx.notice('Escribe el nombre de la fase.',true);return;}
   try{
    await ctx.api(base+'/'+boardId+'/phases',{method:'POST',body:JSON.stringify({title})});
    ctx.notice('Fase «'+title+'» agregada al tablero.');
    await loadBoard(boardId);
   }catch(e){ctx.notice('No se pudo agregar la fase: '+e.message,true);}
  },{signal:ctx.signal});
  wrap.append(head,columns);
  if(canWrite)wrap.append(phaseForm);
  boardHost.replaceChildren(wrap);
 }
 form.addEventListener('submit',async event=>{
  event.preventDefault();
  const name=fields.name.input.value.trim();
  if(!name){ctx.notice('Escribe el nombre del tablero.',true);fields.name.input.focus();return;}
  save.disabled=true;
  try{
   const created=await ctx.api(base,{method:'POST',body:JSON.stringify({name,sourceToolId:fields.sourceToolId.input.value})});
   fields.name.input.value='';
   ctx.notice('Tablero «'+name+'» creado.');
   boards=(await ctx.api(base)).boards||[];
   await loadBoard(created.board.id);
  }catch(e){ctx.notice('No se pudo crear el tablero: '+e.message,true);}
  finally{save.disabled=false;}
 },{signal:ctx.signal});
 await reloadBoards();
}
