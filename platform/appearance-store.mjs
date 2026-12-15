import {randomUUID} from 'node:crypto';
import {executeSql,executeBatch} from '../database.mjs';
import {appearanceDefaults,brandColorDefaults,normalizeAppearance,splitAppearanceBody,assertOwnAppearanceAllowed} from './appearance.mjs';
import {requireTenantSession} from '../auth.mjs';
import {resolveTenant} from '../tenant.mjs';
const rows=r=>r?.rows?.map(row=>row.map(cell=>cell?.value??null))??[];
const cols=['dashboardPreset','sidebarPreset','dashboardColor','sidebarColor'];
const map=row=>row?normalizeAppearance(Object.fromEntries(cols.map((key,i)=>[key,row[i]]))):{...appearanceDefaults};
export async function getPlatformAppearance(){
 const r=await executeSql("SELECT dashboard_preset,sidebar_preset,dashboard_color,sidebar_color FROM platform_appearance WHERE id='madre'");
 return map(rows(r)[0]);
}
export async function setPlatformAppearance(input,actorId){
 const t=normalizeAppearance(input);
 await executeBatch([
  {sql:`INSERT INTO platform_appearance(id,dashboard_preset,sidebar_preset,dashboard_color,sidebar_color)
  VALUES('madre',?,?,?,?) ON CONFLICT(id) DO UPDATE SET
  dashboard_preset=excluded.dashboard_preset,sidebar_preset=excluded.sidebar_preset,
  dashboard_color=excluded.dashboard_color,sidebar_color=excluded.sidebar_color,updated_at=CURRENT_TIMESTAMP`,
  args:cols.map(k=>t[k])},
  {sql:"INSERT INTO audit_events(id,actor_user_id,action,target_type,target_id) VALUES(?,?,'appearance.platform_updated','platform','madre')",args:[randomUUID(),actorId]}
 ]);
 return t;
}
export async function getTenantAppearance(organizationId){
 const r=await executeSql('SELECT dashboard_preset,sidebar_preset,dashboard_color,sidebar_color FROM tenant_appearance WHERE organization_id=?',[organizationId]);
 return map(rows(r)[0]);
}
export async function getTenantBrandColors(organizationId){
 const r=await executeSql('SELECT primary_color,secondary_color FROM tenant_settings WHERE organization_id=?',[organizationId]);
 const row=rows(r)[0];
 return {primaryColor:row?.[0]||brandColorDefaults.primaryColor,secondaryColor:row?.[1]||brandColorDefaults.secondaryColor};
}
export async function getTenantAppearanceAdmin(organizationId){
 const found=rows(await executeSql('SELECT id FROM organizations WHERE id=?',[organizationId]));
 if(!found.length)throw Error('Not found');
 return {appearance:await getTenantAppearance(organizationId),...await getTenantBrandColors(organizationId)};
}
// Guarda fondos (tenant_appearance) y, si vienen en el cuerpo, colores de
// marca (tenant_settings) de UNA empresa, con auditoría. Solo Madre
// (superadmin): la empresa ya no puede pisar los colores (Julio 2026-12-15).
export async function setTenantAppearance(organizationId,input,actorId){
 const {appearance,brand}=splitAppearanceBody(input);
 const t=normalizeAppearance(appearance);
 const found=rows(await executeSql('SELECT id FROM organizations WHERE id=?',[organizationId]));
 if(!found.length)throw Error('Not found');
 const current=await getTenantBrandColors(organizationId);
 const colors={...current,...brand};
 const statements=[
  {sql:`INSERT INTO tenant_appearance(organization_id,dashboard_preset,sidebar_preset,dashboard_color,sidebar_color)
  VALUES(?,?,?,?,?) ON CONFLICT(organization_id) DO UPDATE SET
  dashboard_preset=excluded.dashboard_preset,sidebar_preset=excluded.sidebar_preset,
  dashboard_color=excluded.dashboard_color,sidebar_color=excluded.sidebar_color,updated_at=CURRENT_TIMESTAMP`,
  args:[organizationId,...cols.map(k=>t[k])]}];
 if(Object.keys(brand).length)statements.push(
  {sql:'UPDATE tenant_settings SET primary_color=?,secondary_color=?,updated_at=CURRENT_TIMESTAMP WHERE organization_id=?',
  args:[colors.primaryColor,colors.secondaryColor,organizationId]});
 statements.push(
  {sql:"INSERT INTO audit_events(id,organization_id,actor_user_id,action,target_type,target_id) VALUES(?,?,?,'appearance.tenant_updated','organization',?)",args:[randomUUID(),organizationId,actorId,organizationId]});
 await executeBatch(statements);
 return {appearance:t,...colors};
}
// Endpoint propio de la empresa: solo Madre manda en los colores, así que
// cualquier intento de cambiar color principal, acento, preset o color de
// fondo se rechaza (403) aunque venga en el payload directo. La foto de
// fondo sigue siendo de la empresa, por su endpoint de media. Sin campos
// de color, devuelve la apariencia vigente sin escribir nada.
export async function setOwnTenantAppearance(token,slug,input){
 const tenant=await resolveTenant(slug);
 if(!tenant)throw Error('Not found');
 await requireTenantSession(token,tenant.id,['owner','admin']);
 assertOwnAppearanceAllowed(input??{});
 return {appearance:await getTenantAppearance(tenant.id),...await getTenantBrandColors(tenant.id)};
}
