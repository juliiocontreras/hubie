// Whitelisted Hubie PWA appearances. No CSS/url/html is ever stored as a theme.
export const appearanceDefaults=Object.freeze({
 dashboardPreset:'hubie',
 sidebarPreset:'midnight',
 dashboardColor:'#f6f7fb',
 sidebarColor:'#16123a'
});
export const dashboardPresets=Object.freeze(['hubie','pearl','silver','sand','custom']);
export const sidebarPresets=Object.freeze(['midnight','steel','platinum','graphite','custom']);
const fields=Object.keys(appearanceDefaults);
export function normalizeAppearance(input={}){
 if(!input||typeof input!=='object'||Array.isArray(input)||Object.keys(input).some(k=>!fields.includes(k)))throw Error('Invalid appearance');
 const theme={...appearanceDefaults,...input};
 if(!dashboardPresets.includes(theme.dashboardPreset)||!sidebarPresets.includes(theme.sidebarPreset))throw Error('Invalid appearance');
 for(const key of ['dashboardColor','sidebarColor']){
  if(typeof theme[key]!=='string'||!/^#[0-9a-fA-F]{6}$/.test(theme[key]))throw Error('Invalid appearance');
  theme[key]=theme[key].toLowerCase();
 }
 return theme;
}
export function mergeAppearance(oldTheme,patch){
 if(!patch||typeof patch!=='object'||Array.isArray(patch)||Object.keys(patch).some(k=>!fields.includes(k)))throw Error('Invalid appearance');
 return normalizeAppearance({...normalizeAppearance(oldTheme),...patch});
}
// Colores de marca de la suite (tenant_settings.primary_color/secondary_color):
// alimentan --brand-1/--brand-2 en la PWA cliente. Opcionales en el cuerpo;
// cada uno, si viene, debe ser hex #rrggbb. Sin CSS ni texto libre.
export const brandColorDefaults=Object.freeze({primaryColor:'#7c5cfc',secondaryColor:'#ec4899'});
export function normalizeBrandColors(input={}){
 if(!input||typeof input!=='object'||Array.isArray(input))throw Error('Invalid appearance');
 const out={};
 for(const key of ['primaryColor','secondaryColor']){
  if(input[key]===undefined)continue;
  if(typeof input[key]!=='string'||!/^#[0-9a-fA-F]{6}$/.test(input[key]))throw Error('Invalid appearance');
  out[key]=input[key].toLowerCase();
 }
 return out;
}
export function splitAppearanceBody(body={}){
 if(!body||typeof body!=='object'||Array.isArray(body))throw Error('Invalid appearance');
 const {primaryColor,secondaryColor,...appearance}=body;
 return {appearance,brand:normalizeBrandColors({primaryColor,secondaryColor})};
}
// Decisión de Julio (2026-12-15): solo Madre manda en los colores de cada
// suite. La propia empresa conserva su foto de fondo (endpoint de media),
// pero su endpoint de apariencia rechaza color principal, acento, presets y
// colores de fondo aunque lleguen en el payload directo.
export const suiteColorFields=Object.freeze([...fields,'primaryColor','secondaryColor']);
export function assertOwnAppearanceAllowed(input={}){
 if(!input||typeof input!=='object'||Array.isArray(input))throw Error('Invalid appearance');
 if(Object.keys(input).some(k=>suiteColorFields.includes(k)))throw Error('Forbidden');
 if(Object.keys(input).length)throw Error('Invalid appearance');
 return {};
}
