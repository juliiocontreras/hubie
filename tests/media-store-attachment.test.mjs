// addAttachment con fakes (costura deps): PDF grande aceptado con su
// inserción en pwa_media + auditoría, borde exacto de 10 MB y rechazos
// distinguibles sin tocar la base. Sin Turso ni red.
import test from 'node:test';
import assert from 'node:assert/strict';
import {addAttachment} from '../platform/media-store.mjs';
import {MEDIA_ERRORS,MAX_ATTACHMENT_BYTES} from '../platform/media-policy.mjs';

const ORG='11111111-1111-4111-8111-111111111111';
const USER='22222222-2222-4222-8222-222222222222';
const RECORD='33333333-3333-4333-8333-333333333333';
const pdfOfBytes=n=>Buffer.concat([Buffer.from('%PDF-1.7\n'),Buffer.alloc(n-9)]).toString('base64');
function fakes(){
 const calls={sql:[],batch:[]};
 const deps={
  authorize:async()=>({tenant:{id:ORG},session:{userId:USER}}),
  executeSql:async(sql,args)=>{
   calls.sql.push({sql,args});
   // checkRecord: el registro existe. Cuotas: 0 usados, 0 adjuntos.
   if(sql.includes('COUNT(*),COALESCE'))return {rows:[[{value:0},{value:0}]]};
   if(sql.includes('COUNT(*)'))return {rows:[[{value:0}]]};
   return {rows:[[{value:RECORD}]]};
  },
  executeBatch:async(commands)=>{calls.batch.push(commands);return commands.map(()=>({rowsAffected:1}));}
 };
 return {calls,deps};
}
const attach=(deps,data,extra={})=>addAttachment('token','demo-sa','C001',RECORD,
 {filename:'contrato.pdf',mime:'application/pdf',data,...extra},deps);

test('PDF de 5 MB aceptado: bytes, downloadUrl y batch con pwa_media + auditoría',async()=>{
 const {calls,deps}=fakes();
 const out=await attach(deps,pdfOfBytes(5_000_000));
 assert.equal(out.bytes,5_000_000);
 assert.equal(out.filename,'contrato.pdf');
 assert.match(out.downloadUrl,/^\/api\/app\/demo-sa\/attachments\/[0-9a-f-]{36}$/);
 assert.equal(calls.batch.length,1);
 const [insert,audit]=calls.batch[0];
 assert.match(insert.sql,/INSERT INTO pwa_media\(/);
 assert.ok(insert.sql.includes('size_bytes'));
 assert.equal(insert.args[8],5_000_000);
 assert.equal(insert.args[6],'contrato.pdf');
 assert.match(audit.sql,/INSERT INTO audit_events/);
 assert.ok(audit.sql.includes('media.attachment_uploaded'));
});

test('borde exacto 10_000_000 aceptado',async()=>{
 const {calls,deps}=fakes();
 const out=await attach(deps,pdfOfBytes(MAX_ATTACHMENT_BYTES));
 assert.equal(out.bytes,10_000_000);
 assert.equal(calls.batch.length,1);
 assert.equal(calls.batch[0][0].args[8],10_000_000);
});

test('10_000_001 rechazado con mensaje de tamaño y sin executeBatch',async()=>{
 const {calls,deps}=fakes();
 await assert.rejects(()=>attach(deps,pdfOfBytes(MAX_ATTACHMENT_BYTES+1)),
  {message:'El archivo supera el máximo de 10 MB.'});
 assert.equal(calls.batch.length,0);
});

test('tipo html rechazado con mensaje de tipos permitidos y sin executeBatch',async()=>{
 const {calls,deps}=fakes();
 await assert.rejects(()=>attach(deps,pdfOfBytes(1024),{filename:'hack.html',mime:'text/html'}),
  {message:MEDIA_ERRORS.attachmentType});
 assert.equal(calls.batch.length,0);
});
