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
find('.lang').onclick = event => event.currentTarget.hash = location.hash;
