// Cliente mínimo de correo (Resend). Sin RESEND_API_KEY no se envía nada:
// el flujo de invitaciones degrada con gracia y muestra el enlace al admin.
// Nunca se finge un envío: sendInvitationEmail devuelve {sent:false} cuando
// no hay clave, y {sent:true} solo tras un 2xx real de la API de Resend.
// Un fetch que lanza (red caída, DNS, timeout) tampoco tumba al llamador:
// devuelve {sent:false, reason:'email-send-failed'} y el enlace de
// invitación siempre vuelve al admin para compartirlo a mano.
const RESEND_ENDPOINT = 'https://api.resend.com/emails';
export const EMAIL_TIMEOUT_MS = 10000;
// Remitente por defecto: dominio verificado en Resend (el mismo de
// worker/wrangler.toml). RESEND_FROM lo puede sobreescribir.
export const DEFAULT_RESEND_FROM = 'Hubie <invitaciones@tapmarketing.site>';
export function emailConfigured() { return Boolean(process.env.RESEND_API_KEY); }
export function resendFrom() { return process.env.RESEND_FROM || DEFAULT_RESEND_FROM; }
async function postResend(fetchFn, payload) {
 let response;
 try {
  response = await fetchFn(RESEND_ENDPOINT, {
   method: 'POST',
   headers: {'authorization': 'Bearer ' + process.env.RESEND_API_KEY, 'content-type': 'application/json'},
   body: JSON.stringify(payload),
   signal: AbortSignal.timeout(EMAIL_TIMEOUT_MS)
  });
 } catch {
  return {sent: false, reason: 'email-send-failed'};
 }
 if (!response.ok) return {sent: false, reason: 'email-send-failed', status: response.status};
 return {sent: true};
}
// Envío de campaña de marketing (T029) por Resend. Sin RESEND_API_KEY no se
// envía nada: devuelve {sent:false, reason:'email-not-configured'} y el
// llamador registra el envío como 'sin_envio'. Nunca se finge un envío:
// {sent:true} solo tras un 2xx real de la API de Resend.
export async function sendMarketingEmail({to, subject, content, fetchFn = fetch}) {
 if (!emailConfigured()) return {sent: false, reason: 'email-not-configured'};
 return postResend(fetchFn, {
  from: resendFrom(), to: [to],
  subject,
  text: content,
  html: '<p>' + escapeHtml(content).replace(/\n/g, '<br>') + '</p>'
 });
}
// fetchFn inyectable para tests; en producción es el fetch global.
export async function sendInvitationEmail({to, inviteUrl, tenantName, role, fetchFn = fetch}) {
 if (!emailConfigured()) return {sent: false, reason: 'email-not-configured'};
 const roleLabel = {admin: 'Administrador', member: 'Colaborador', viewer: 'Solo lectura'}[role] || role;
 return postResend(fetchFn, {
  from: resendFrom(), to: [to],
  subject: 'Te invitaron a ' + tenantName + ' en Hubie',
  text: 'Te invitaron a ' + tenantName + ' en Hubie como ' + roleLabel + '.\n\nAcepta tu invitación aquí (válida 7 días, un solo uso):\n' + inviteUrl + '\n\nSi no esperabas este correo, ignóralo.',
  html: '<p>Te invitaron a <strong>' + escapeHtml(tenantName) + '</strong> en Hubie como ' + escapeHtml(roleLabel) + '.</p><p><a href="' + escapeHtml(inviteUrl) + '">Aceptar invitación</a> (válida 7 días, un solo uso).</p><p>Si no esperabas este correo, ignóralo.</p>'
 });
}
function escapeHtml(value) {
 return String(value).replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
}
