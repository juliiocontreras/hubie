export function setupPwaInstall({window, document, navigator}) {
 const buttons = [...document.querySelectorAll('[data-pwa-install]')];
 const dialog = document.getElementById('pwa-install-dialog');
 if (!buttons.length || !dialog) return;

 const platform = String(navigator.userAgentData?.platform || navigator.platform || navigator.userAgent || '');
 const userAgent = String(navigator.userAgent || '');
 const isIOS = /iPad|iPhone|iPod/i.test(`${platform} ${userAgent}`)
  || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1);
 const isAndroid = /Android/i.test(`${platform} ${userAgent}`);
 const sections = {
  ios: document.getElementById('pwa-install-ios'),
  android: document.getElementById('pwa-install-android'),
  desktop: document.getElementById('pwa-install-desktop')
 };
 const hideButtons = () => buttons.forEach(button => { button.hidden = true; });
 const standalone = window.matchMedia?.('(display-mode: standalone)').matches || navigator.standalone === true;
 let installPrompt = null;

 if (standalone) hideButtons();

	 const showInstructions = () => {
	  if (sections.ios) sections.ios.hidden = !isIOS;
	  if (sections.android) sections.android.hidden = !isAndroid;
	  if (sections.desktop) sections.desktop.hidden = isIOS || isAndroid;
	  if (typeof dialog.showModal === 'function') dialog.showModal();
	  else dialog.setAttribute('open', '');
 };

 window.addEventListener('beforeinstallprompt', event => {
  event.preventDefault?.();
  installPrompt = event;
 });
 window.addEventListener('appinstalled', hideButtons);

 buttons.forEach(button => {
  button.addEventListener('click', async () => {
   if (!installPrompt) {
    showInstructions();
    return;
   }

   const prompt = installPrompt;
   installPrompt = null;
   try {
    await prompt.prompt();
    const choice = await prompt.userChoice;
    if (choice?.outcome === 'accepted') hideButtons();
   } catch {
    showInstructions();
   }
  });
 });
}

if (typeof window !== 'undefined' && typeof document !== 'undefined') {
 setupPwaInstall({window, document, navigator});
}
