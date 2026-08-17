(() => {
  let started = false;
  function startApplication() {
    if (started) return;
    started = true;
    const application = document.createElement('script');
    application.src = 'app-main.js';
    application.onload = () => {
      const enhancement = document.createElement('script');
      enhancement.src = 'app-enhance.js';
      document.body.appendChild(enhancement);
    };
    document.body.appendChild(application);
  }

  const stylesheet = document.createElement('link');
  stylesheet.rel = 'stylesheet';
  stylesheet.href = 'overrides.css';
  stylesheet.onload = startApplication;
  stylesheet.onerror = startApplication;
  document.head.appendChild(stylesheet);
  window.setTimeout(startApplication, 1500);
})();
