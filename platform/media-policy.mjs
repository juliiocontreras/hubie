// A small, constrained Turso-backed upload bridge for staging.
// Never accept scriptable SVG/HTML, arbitrary URLs, or unbounded base64.
export const MAX_BACKGROUND_BYTES=900_000;
export const MAX_ATTACHMENT_BYTES=10_000_000;
// Mensajes de cara al usuario, distinguibles por causa (la UI los muestra
// tal cual). El transporte HTTP reutiliza attachmentTooLarge en su 413 y
// processApi mapea el resto a 400, como antes con el genérico 'Invalid media'.
export const MEDIA_ERRORS={
 attachmentTooLarge:'El archivo supera el máximo de 10 MB.',
 backgroundTooLarge:'La imagen supera el máximo de 900 KB.',
 attachmentType:'Tipo de archivo no permitido. Tipos permitidos: PNG, JPG, WebP, PDF, TXT, CSV, DOCX y XLSX.',
 backgroundType:'Tipo de imagen no permitido. Tipos permitidos: PNG, JPG y WebP.',
 contentMismatch:'El contenido del archivo no coincide con su tipo.',
 invalidData:'El archivo no se pudo leer: los datos recibidos no son válidos. Vuelve a intentarlo.',
 invalidFilename:'El nombre del archivo no es válido.',
 invalid:'El archivo no es válido.'
};
const imageTypes=['image/png','image/jpeg','image/webp'];
const attachments=[...imageTypes,'application/pdf','text/plain','text/csv',
 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'];
export function validateMediaUpload(input,kind){
 if(!input||typeof input!=='object'||Array.isArray(input)||!['background','attachment'].includes(kind))throw Error(MEDIA_ERRORS.invalid);
 const max=kind==='background'?MAX_BACKGROUND_BYTES:MAX_ATTACHMENT_BYTES;
 const tooLarge=kind==='background'?MEDIA_ERRORS.backgroundTooLarge:MEDIA_ERRORS.attachmentTooLarge;
 const mime=typeof input.mime==='string'?input.mime.trim().toLowerCase():'';
 if(!(kind==='background'?imageTypes:attachments).includes(mime))throw Error(kind==='background'?MEDIA_ERRORS.backgroundType:MEDIA_ERRORS.attachmentType);
 if(typeof input.data!=='string')throw Error(MEDIA_ERRORS.invalidData);
 // Sobre el tope de base64 el archivo seguro supera el máximo: mensaje de
 // tamaño, no de datos inválidos. El resto de fallos de formato sí son datos.
 if(input.data.length>Math.ceil(max/3)*4+8)throw Error(tooLarge);
 if(input.data.length%4!==0)throw Error(MEDIA_ERRORS.invalidData);
 // Linear base64 checks: the old grouped regex blew the stack on ~13M-char payloads,
 // so a legit 10 MB upload crashed instead of validating. Round-trip below still
 // enforces canonical base64.
 if(/[^A-Za-z0-9+/=]/.test(input.data))throw Error(MEDIA_ERRORS.invalidData);
 const padAt=input.data.indexOf('=');
 if(padAt!==-1&&padAt<input.data.length-2)throw Error(MEDIA_ERRORS.invalidData);
 const buffer=Buffer.from(input.data,'base64');
 if(buffer.length>max)throw Error(tooLarge);
 if(!buffer.length||buffer.toString('base64')!==input.data)throw Error(MEDIA_ERRORS.invalidData);
 const head=buffer.subarray(0,20);
 const png=head.subarray(0,8).equals(Buffer.from('89504e470d0a1a0a','hex'));
 const jpg=head.subarray(0,3).equals(Buffer.from('ffd8ff','hex'));
 const webp=head.subarray(0,4).toString()==='RIFF'&&head.subarray(8,12).toString()==='WEBP';
 const pdf=head.subarray(0,5).toString()==='%PDF-';
 const zip=head.subarray(0,4).equals(Buffer.from('504b0304','hex'));
 const expected=mime==='image/png'?png:mime==='image/jpeg'?jpg:mime==='image/webp'?webp:
  mime==='application/pdf'?pdf:mime.startsWith('application/vnd.openxmlformats-')?zip:true;
 if(!expected)throw Error(MEDIA_ERRORS.contentMismatch);
 // Don't trust path separators or browser-provided filenames.
 const filename=typeof input.filename==='string'?input.filename.split(/[\\/]/).pop().trim().replace(/[\u0000-\u001f]/g,'').slice(0,120):'';
 if(!filename||/[<>:"|?*]/.test(filename))throw Error(MEDIA_ERRORS.invalidFilename);
 return {filename,mime,data:input.data,bytes:buffer.length};
}
