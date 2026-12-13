// Lädt die Schrift "Inter" lokal vom Pi (kein Internet nötig).
// Eingebunden über frontend: extra_module_url in configuration.yaml.
(() => {
  if (document.getElementById("panel-fonts")) return;
  const s = document.createElement("style");
  s.id = "panel-fonts";
  s.textContent = `@font-face{font-family:"Inter";font-style:normal;font-weight:200 600;font-display:swap;
src:url("/local/fonts/inter-latin.woff2") format("woff2");
unicode-range:U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,U+0304,U+0308,U+0329,U+2000-206F,U+20AC,U+2122,U+2191,U+2193,U+2212,U+2215,U+FEFF,U+FFFD;}`;
  document.head.appendChild(s);
})();
