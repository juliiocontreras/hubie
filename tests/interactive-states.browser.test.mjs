import test from 'node:test';
import assert from 'node:assert/strict';
import {createServer} from 'node:http';
import {readFile, access} from 'node:fs/promises';
import {chromium, firefox, webkit} from 'playwright-core';

const browserName = process.env.HUBIE_TEST_BROWSER || 'chromium';
const browserTypes = {chromium, firefox, webkit};
const browserType = browserTypes[browserName];
if (!browserType) throw new Error(`Navegador no soportado: ${browserName}`);

// En otros entornos se puede indicar el binario Chromium con CHROMIUM_PATH.
const chromiumPath = process.env.CHROMIUM_PATH || '/usr/bin/chromium';
const onboardingCta = '.onb-step-actions .onb-btn.primary';
const html = `<!doctype html>
<html lang="es" data-sidebar-preset="midnight">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <link rel="stylesheet" href="/assets/pwa-console.css">
  <link rel="stylesheet" href="/assets/pwa-refined.css">
  <link rel="stylesheet" href="/assets/pwa-install.css">
  <title>Hubie interactive states test</title>
</head>
<body style="background:#fff">
  <div class="shell">
    <aside class="sidebar"><button id="sidebar-control" class="nav-item" type="button">Navegación</button></aside>
    <main class="workspace">
      <button id="primary" class="btn btn-primary" type="button">Guardar</button>
      <button id="install" class="btn pwa-install-trigger" type="button">Instalar app</button>
      <section id="home"></section>
    </main>
  </div>
  <script type="module">
    import {mountOnboardingGuide} from '/assets/onboarding.js';
    mountOnboardingGuide({
      getConfig: () => ({tenant: {slug: 'browser-test'}, tools: []}),
      api: async () => ({doneCount: 0, total: 1, complete: false, demoSeeded: false,
        steps: [{key: 'profile', title: 'Personaliza tu espacio', description: 'Configura tu suite.', done: false}]}),
      write: async () => ({}), notice: () => {}, showAppearance: () => {}
    });
  </script>
</body>
</html>`;

const assetPaths = new Set([
  '/assets/pwa-console.css',
  '/assets/pwa-refined.css',
  '/assets/pwa-install.css',
  '/assets/onboarding.js',
  '/assets/ui-icons.js'
]);

async function startFixtureServer() {
  const server = createServer(async (request, response) => {
    const pathname = new URL(request.url, 'http://127.0.0.1').pathname;
    if (pathname === '/') {
      response.writeHead(200, {'content-type': 'text/html; charset=utf-8'});
      response.end(html);
      return;
    }
    if (assetPaths.has(pathname)) {
      const asset = await readFile(new URL(`..${pathname}`, import.meta.url));
      const type = pathname.endsWith('.css') ? 'text/css' : 'text/javascript';
      response.writeHead(200, {'content-type': `${type}; charset=utf-8`});
      response.end(asset);
      return;
    }
    response.writeHead(404);
    response.end('Not found');
  });
  await new Promise((resolve, reject) => {
    server.once('error', reject);
    server.listen(0, '127.0.0.1', resolve);
  });
  const {port} = server.address();
  return {server, url: `http://127.0.0.1:${port}/`};
}

function contrastRatio(foreground, background) {
  const luminance = color => {
    const channels = color.match(/[\d.]+/g).slice(0, 3).map(Number).map(value => {
      const channel = value / 255;
      return channel <= 0.04045 ? channel / 12.92 : ((channel + 0.055) / 1.055) ** 2.4;
    });
    return 0.2126 * channels[0] + 0.7152 * channels[1] + 0.0722 * channels[2];
  };
  const [lighter, darker] = [luminance(foreground), luminance(background)].sort((a, b) => b - a);
  return (lighter + 0.05) / (darker + 0.05);
}

test(`botones Hubie responden a hover, foco-visible de teclado y pulsación en ${browserName}`, async () => {
  await access(browserName === 'chromium' ? chromiumPath : browserType.executablePath());
  const {server, url} = await startFixtureServer();
  let browser;
  try {
    const launchOptions = {headless: true};
    if (browserName === 'chromium') {
      launchOptions.executablePath = chromiumPath;
      launchOptions.args = ['--no-sandbox', '--disable-dev-shm-usage'];
    }
    browser = await browserType.launch(launchOptions);
    const page = await browser.newPage({viewport: {width: 1100, height: 800}});
    await page.goto(url, {waitUntil: 'networkidle'});
    // Medimos los estilos finales de cada pseudoestado, no el fotograma intermedio de sus transiciones.
    await page.addStyleTag({content: '*,*::before,*::after{transition:none!important;animation:none!important}'});
    await page.locator(onboardingCta).waitFor({state: 'attached'});
    await page.locator(onboardingCta).evaluate(element => { element.id = 'onb-cta'; });
    const disclosureSummary = page.locator('.onb-disclosure-summary');
    const hasDisclosureSummary = await disclosureSummary.count() > 0;
    if (hasDisclosureSummary) {
      await disclosureSummary.evaluate(element => {
        element.id = 'onb-disclosure-summary';
        element.parentElement.open = true;
      });
      await page.waitForFunction(() => document.querySelector('.onb-disclosure')?.open === true);
    }

    for (const [selector, expectedY] of [['#primary', -2], ['#install', -1]]) {
      await page.locator(selector).hover();
      await page.waitForFunction(({selector, expectedY}) => {
        const matrix = new DOMMatrixReadOnly(getComputedStyle(document.querySelector(selector)).transform);
        return Math.abs(matrix.m42 - expectedY) < 0.1;
      }, {selector, expectedY});
      const hover = await page.locator(selector).evaluate(element => ({
        hovered: element.matches(':hover'),
        backgroundImage: getComputedStyle(element).backgroundImage,
        background: getComputedStyle(element).backgroundColor,
        color: getComputedStyle(element).color
      }));
      assert.equal(hover.hovered, true, `${selector} entra en hover`);
      if (selector === '#primary') {
        const stops = [...hover.backgroundImage.matchAll(/rgb\([^)]*\)/g)].map(([stop]) => stop);
        assert.ok(stops.length >= 3, 'el botón primario conserva el gradiente accesible durante hover');
        for (const stop of stops) assert.ok(contrastRatio(hover.color, stop) >= 4.5, `${stop}: texto legible durante hover`);
      } else {
        assert.ok(contrastRatio(hover.color, hover.background) >= 4.5, 'el botón de instalación mantiene contraste durante hover');
      }
    }

    await page.locator(onboardingCta).hover();
    const onboardingHover = await page.locator(onboardingCta).evaluate(element => ({
      hovered: element.matches(':hover'),
      background: getComputedStyle(element).backgroundColor,
      color: getComputedStyle(element).color
    }));
    assert.equal(onboardingHover.hovered, true, 'el CTA de onboarding entra en hover');
    assert.ok(contrastRatio(onboardingHover.color, onboardingHover.background) >= 4.5, 'el CTA de onboarding conserva contraste durante hover');

    await page.evaluate(() => document.activeElement.blur());
    await page.mouse.move(1, 1);
    const focusExpectations = [
      ['sidebar-control', 'rgb(255, 255, 255)', true],
      ['primary', 'rgb(124, 92, 252)', false],
      ['install', 'rgb(91, 52, 240)', false],
      ...(hasDisclosureSummary ? [['onb-disclosure-summary', 'rgb(124, 92, 252)', false]] : []),
      ['onb-cta', 'rgb(124, 92, 252)', false]
    ];
    for (const [id, outlineColor, doubleRing] of focusExpectations) {
      await page.keyboard.press('Tab');
      await page.waitForFunction(({doubleRing}) => {
        const style = getComputedStyle(document.activeElement);
        return style.outlineStyle === 'solid' && (!doubleRing || style.boxShadow.includes('rgb(91, 52, 240)'));
      }, {doubleRing});
      const focus = await page.evaluate(() => {
        const element = document.activeElement;
        const style = getComputedStyle(element);
        return {
          id: element.id,
          focusVisible: element.matches(':focus-visible'),
          outlineColor: style.outlineColor,
          outlineStyle: style.outlineStyle,
          outlineWidth: style.outlineWidth,
          boxShadow: style.boxShadow
        };
      });
      assert.equal(focus.id, id, `Tab enfoca ${id} en orden lógico`);
      assert.equal(focus.focusVisible, true, `${id} expone foco visible al navegar por teclado`);
      assert.equal(focus.outlineStyle, 'solid', `${id} tiene contorno sólido`);
      assert.equal(focus.outlineWidth, '3px', `${id} tiene contorno de 3px`);
      assert.equal(focus.outlineColor, outlineColor, `${id} usa el color de foco esperado`);
      if (doubleRing) assert.match(focus.boxShadow, /rgb\(91, 52, 240\)/, 'la navegación conserva el segundo anillo');
      if (id === 'onb-disclosure-summary') {
        await page.keyboard.press('Enter');
        await page.waitForFunction(() => document.querySelector('.onb-disclosure')?.open === false);
        await page.keyboard.press('Enter');
        await page.waitForFunction(() => document.querySelector('.onb-disclosure')?.open === true);
      }
    }

    for (const [selector, expectedY] of [['#primary', 0], ['#install', 0]]) {
      await page.locator(selector).hover();
      await page.mouse.down();
      const active = await page.locator(selector).evaluate(element => ({
        pressed: element.matches(':active'),
        transformY: new DOMMatrixReadOnly(getComputedStyle(element).transform).m42,
        backgroundImage: getComputedStyle(element).backgroundImage,
        background: getComputedStyle(element).backgroundColor,
        color: getComputedStyle(element).color
      }));
      assert.equal(active.pressed, true, `${selector} entra en estado active al mantener pulsado`);
      assert.ok(Math.abs(active.transformY - expectedY) < 0.1,
        `${selector} aplica la posición visual de pulsación (y=${active.transformY})`);
      if (selector === '#primary') {
        const stops = [...active.backgroundImage.matchAll(/rgb\([^)]*\)/g)].map(([stop]) => stop);
        assert.ok(stops.length >= 3, 'el primario mantiene sus paradas de gradiente durante active');
        for (const stop of stops) assert.ok(contrastRatio(active.color, stop) >= 4.5, `${stop}: texto legible durante active`);
      } else {
        assert.ok(contrastRatio(active.color, active.background) >= 4.5, 'instalación mantiene contraste durante active');
      }
      await page.mouse.up();
    }

    await page.locator(onboardingCta).hover();
    await page.mouse.down();
    const onboardingActive = await page.locator(onboardingCta).evaluate(element => ({
      pressed: element.matches(':active'),
      background: getComputedStyle(element).backgroundColor,
      color: getComputedStyle(element).color
    }));
    assert.equal(onboardingActive.pressed, true,
      'el CTA de onboarding entra en estado active al mantener pulsado');
    assert.ok(contrastRatio(onboardingActive.color, onboardingActive.background) >= 4.5,
      'el CTA de onboarding conserva contraste durante active');
    await page.mouse.up();
  } finally {
    await browser?.close();
    await new Promise(resolve => server.close(resolve));
  }
});
