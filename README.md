# hubie
hubie app

## Estado (2026-12-26)

- Producción: Cloudflare Worker `hubie-api` en
  https://hubie-api.juliiocontreras.workers.dev (versión `2c25766e`),
  base Turso viva, `/healthz` ok con 84 tablas.
- `main` en GitHub: `1499238` (estándar visual del inicio en las 13
  páginas públicas). Las imágenes `assets/home-*.jpg` viven en el
  despliegue; su respaldo en GitHub sigue pendiente por ser binarios.
- Suite de tests: 593/593 antes de la cola del 2026-12-26.
- Precios: mensualidad $949 MXN/mes + IVA; configuración única desde
  $9,900 base + IVA según Suite. Stripe en modo prueba.
- Pendientes de Julio: dominio propio, llaves Stripe live, cron
  (Workers Paid o liberar slot), username Facebook `hubie.mx`
  (revisar hacia el 2026-12-29) y veredicto en iPhone.

## Integración con Hubie Commerce (2026-12-03)

Una empresa de Hubie puede vincular su tienda de Hubie Commerce
(`https://hubie-commerce.pages.dev`) y verla en su dashboard.

- **Vínculo empresa ↔ tienda**: la tienda guarda el slug de la empresa
  (`tenants.hubie_company_slug` en Hubie Commerce) y lo valida contra
  `GET /api/commerce/companies/:slug` antes de guardarlo.
- **Login compartido**: `GET /api/commerce/link/start` (sesión de Hubie,
  roles owner/admin) emite un token de enlace de 10 min y redirige al
  panel admin de la tienda, que lo canjea por su token propio. La
  contraseña de Hubie nunca sale de Hubie; el login por `ADMIN_PASSWORD`
  sigue como respaldo en Hubie Commerce.
- **Sincronización** (Hubie Commerce → Hubie): al pagar un pedido, Hubie
  Commerce llama a `POST /api/commerce/sync` con firma HMAC; Hubie crea
  o actualiza el cliente (C001), registra la cotización aceptada (T013)
  y el pedido confirmado (T024) con cobro (T014, tarjeta). Precios con
  IVA se convierten a sin IVA (÷1.16, redondeo por unidad). Idempotente
  por título de cotización `Pedido <número> · Hubie Commerce`. Si la
  empresa no tiene activas C001/T013/T024, responde 409
  `tool_disabled` y la tienda marca la sincronización como pendiente.
- **Tarjeta en el dashboard**: `GET /api/app/:slug/commerce` lee de la
  API de Hubie Commerce los pedidos y ventas del mes y los muestra en
  "Tienda en línea" (`worker/public/assets/operational-dashboard.js`).
- **Secreto compartido**: `HUBIE_LINK_SECRET`, mismo valor como secreto
  en ambos Workers (firma HMAC-SHA256 estilo Stripe, tolerancia 5 min).
  Sin él, los endpoints de vínculo responden 503 y la sincronización
  queda pendiente, sin tumbar nada.
- **Código**: `platform/commerce-link.mjs` (firma, token, sync) y
  `tests/commerce-link.test.mjs` (9/9). Variables en
  `worker/wrangler.toml`: `HUBIE_COMMERCE_API_URL`,
  `HUBIE_COMMERCE_SITE_URL`.
