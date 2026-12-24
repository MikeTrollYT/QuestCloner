const find = selector => document.querySelector(selector);
const word = find('#word'), position = find('#pos'), result = find('output');
function preview() {
  const segments = 'com.studio.game'.split('.');
  if (!/^[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*)*$/.test(word.value)) {
    result.textContent = document.documentElement.lang === 'es'
      ? 'Empieza cada parte con una letra. Usa minúsculas, números o _.'
      : 'Start each part with a letter. Use lowercase letters, digits or _.';
    return;
  }
  const highlight = document.createElement('strong');
  highlight.textContent = word.value;
  segments.splice(Number(position.value), 0, highlight);
  result.replaceChildren(...segments.flatMap((part, i) => i ? ['.', part] : [part]));
}
word.addEventListener('input', preview);
position.addEventListener('change', preview);
preview();
const dialog = find('dialog');
document.querySelectorAll('[data-zoom]').forEach(link => {
  link.onclick = event => {
    event.preventDefault();
    find('dialog img').src = link.href;
    find('dialog img').alt = link.firstElementChild.alt;
    dialog.showModal();
  };
});
dialog.onclick = () => dialog.close();

const picker = find('.languages');
const toggle = find('.lang');
const menu = find('#languages');
const alternative = menu.querySelector('button');
const preference = 'questcloner.language';

// Keep the original English values and update only translated text and attributes.
const translations = [];
for (const key of ['', 'content', 'aria-label', 'alt', 'href', 'src']) {
  const name = key ? 'data-es-' + key : 'data-es';
  for (const element of document.querySelectorAll('[' + name + ']')) {
    const en = key ? element.getAttribute(key) : element.textContent;
    const es = element.getAttribute(name);
    translations.push(language => {
      const value = language === 'es' ? es : en;
      if (key) element.setAttribute(key, value);
      else element.textContent = value;
    });
  }
}

function setLanguage(language) {
  document.documentElement.lang = language;
  translations.forEach(translate => translate(language));
  alternative.lang = language === 'es' ? 'en' : 'es';
  alternative.textContent = language === 'es' ? 'English' : 'Español';
  preview();
}

function expand(open) {
  toggle.setAttribute('aria-expanded', String(open));
  menu.hidden = !open;
  if (open) alternative.focus({preventScroll: true});
}

toggle.addEventListener('click', () => expand(menu.hidden));
alternative.addEventListener('click', () => {
  const language = alternative.lang;
  const section = [...document.querySelectorAll('main section, main .hero')]
    .find(node => node.getBoundingClientRect().bottom > innerHeight / 3);
  const top = section?.getBoundingClientRect().top;
  expand(false);
  toggle.focus({preventScroll: true});
  setLanguage(language);
  if (section) window.scrollBy({top: section.getBoundingClientRect().top - top, behavior: 'instant'});
  try { localStorage.setItem(preference, language); } catch {}
});
picker.addEventListener('keydown', event => {
  if (event.key === 'Escape') {
    expand(false);
    toggle.focus({preventScroll: true});
  } else if (event.key === 'ArrowDown') {
    event.preventDefault();
    expand(true);
  }
});
document.addEventListener('click', event => {
  if (!picker.contains(event.target)) expand(false);
});
document.addEventListener('focusin', event => {
  if (!picker.contains(event.target)) expand(false);
});
let savedLanguage;
try { savedLanguage = localStorage.getItem(preference); } catch {}
if (savedLanguage === 'es') setLanguage('es');
