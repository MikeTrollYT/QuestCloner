export type Lang = 'en' | 'es'

export const DOWNLOAD_URL =
  'https://github.com/MikeTrollYT/QuestCloner/releases/latest/download/QuestCloner.exe'
export const REPO_URL = 'https://github.com/MikeTrollYT/QuestCloner'

const en = {
  meta: {
    title: 'QuestCloner · User guide',
    description: 'Clone a Quest app on Windows, keep your original and check your saves.',
  },
  nav: { start: 'First clone', library: 'Library', saves: 'Saves' },
  download: 'Download',
  langLabel: 'Language',
  hero: {
    title: ['One headset.', 'Two copies.'],
    lead: 'Clone a Quest app over USB and keep the original installed.',
    cta: 'Download for Windows',
    access: 'Windows x64 · Sign in to GitHub with repository access.',
    guide: 'See how it works',
    chip: 'Clone ID',
    zoomHint: 'Click to enlarge',
    zoom: 'Enlarge the QuestCloner library',
  },
  start: {
    label: 'Quick start',
    title: 'Your first clone',
    lead: 'Choose an app you have permission to modify. Close it and leave space for both copies.',
    steps: [
      { title: 'Connect', body: 'Plug in with a USB data cable, enable USB debugging and accept the prompt in the headset.' },
      { title: 'Choose', body: 'Pick an app, check the new ID and turn on Keep the original.' },
      { title: 'Prepare', body: 'QuestCloner backs up, verifies and signs the copy. Large games take a few minutes.' },
      { title: 'Install', body: 'Confirm the device and both IDs. Launch the clone from Unknown Sources.' },
    ],
  },
  library: {
    label: 'Library',
    title: 'Find the right copy',
    rows: [
      { k: 'Search', v: 'By name or package ID', keys: ['Ctrl', 'F'] },
      { k: 'Refresh', v: 'Reload apps from the headset', keys: ['F5'] },
      { k: 'View', v: 'Grid or list · sort by name, package or size' },
      { k: 'Simulation', v: 'Enable in Settings to prepare a clone without installing it.' },
      { k: 'Packages', v: 'Single and split APKs. Check OBB sizes first.' },
    ],
    badges: [
      { icon: 'clone', v: 'Clone made on this PC' },
      { icon: 'check', v: 'Selected' },
      { icon: 'trash', v: 'Uninstall · PC backups stay safe' },
    ],
    badgesNote: 'Turn off Simulation in Settings to uninstall. Removing an app can erase local saves.',
  },
  demo: {
    title: 'Try a clone ID',
    live: 'Live',
    original: 'Original',
    custom: 'Custom text',
    position: 'Position',
    positions: ['Beginning', 'After com', 'After studio', 'End'],
    result: 'Result',
    invalid: 'Start each part with a letter. Use lowercase letters, digits or _.',
    note: 'Set this rule in Settings or edit Clone ID for one app. The title stays the same.',
  },
  saves: {
    label: 'Saves & recovery',
    title: 'Keep your progress',
    callout: 'Keep the original until the clone works.',
    calloutSub: 'Uninstalling can erase private saves. Private and cloud data can’t be copied.',
    cards: [
      { icon: 'copy', title: 'Copy external saves', body: 'Copies readable external files and settings. A file count doesn’t guarantee a working save.' },
      { icon: 'folder', title: 'Your backups', body: 'Backups, keys and logs stay on your PC. Keep your signing keys for future updates.', code: '%APPDATA%\\QuestCloner' },
      { icon: 'undo', title: 'Undo', body: 'Reconnect the same headset to remove the last clone and restore the original if needed. Deleting the original PC backup disables Undo.' },
    ],
  },
  footer: { top: 'Back to top' },
  close: 'Close',
}

export type Content = typeof en

const es: Content = {
  meta: {
    title: 'QuestCloner · Guía de uso',
    description: 'Clona una app de Quest en Windows, conserva el original y comprueba tus partidas.',
  },
  nav: { start: 'Primer clon', library: 'Biblioteca', saves: 'Partidas' },
  download: 'Descargar',
  langLabel: 'Idioma',
  hero: {
    title: ['Un visor.', 'Dos copias.'],
    lead: 'Clona una app de Quest por USB y conserva el original instalado.',
    cta: 'Descargar para Windows',
    access: 'Windows x64 · Inicia sesión en GitHub con acceso al repositorio.',
    guide: 'Cómo funciona',
    chip: 'ID del clon',
    zoomHint: 'Clic para ampliar',
    zoom: 'Ampliar la biblioteca de QuestCloner',
  },
  start: {
    label: 'Inicio rápido',
    title: 'Tu primer clon',
    lead: 'Elige una app que tengas permiso para modificar. Ciérrala y deja espacio para ambas copias.',
    steps: [
      { title: 'Conecta', body: 'Usa un cable USB de datos, activa la depuración USB y acepta el aviso en el visor.' },
      { title: 'Elige', body: 'Selecciona una app, revisa el nuevo ID y marca Conservar el original.' },
      { title: 'Prepara', body: 'QuestCloner respalda, verifica y firma la copia. Los juegos grandes tardan unos minutos.' },
      { title: 'Instala', body: 'Confirma el visor y ambos ID. Abre el clon desde Fuentes desconocidas.' },
    ],
  },
  library: {
    label: 'Biblioteca',
    title: 'Distingue tus copias',
    rows: [
      { k: 'Buscar', v: 'Por nombre o ID de paquete', keys: ['Ctrl', 'F'] },
      { k: 'Actualizar', v: 'Recarga las apps del visor', keys: ['F5'] },
      { k: 'Vista', v: 'Mosaico o lista · ordena por nombre, paquete o tamaño' },
      { k: 'Simulación', v: 'Actívala en Ajustes para preparar el clon sin instalarlo.' },
      { k: 'Paquetes', v: 'APK únicos y divididos. Revisa antes los OBB.' },
    ],
    badges: [
      { icon: 'clone', v: 'Clon creado en este PC' },
      { icon: 'check', v: 'Seleccionada' },
      { icon: 'trash', v: 'Desinstalar · las copias del PC se mantienen' },
    ],
    badgesNote: 'Desactiva Simulación en Ajustes para desinstalar. Se pueden perder partidas locales.',
  },
  demo: {
    title: 'Prueba un ID de clon',
    live: 'En vivo',
    original: 'Original',
    custom: 'Texto personalizado',
    position: 'Posición',
    positions: ['Al inicio', 'Tras com', 'Tras studio', 'Al final'],
    result: 'Resultado',
    invalid: 'Empieza cada parte con una letra. Usa minúsculas, números o _.',
    note: 'Define esta regla en Ajustes o edita el ID de un solo clon. El título de la app no cambia.',
  },
  saves: {
    label: 'Partidas y recuperación',
    title: 'Conserva tu progreso',
    callout: 'Conserva el original hasta probar el clon.',
    calloutSub: 'Desinstalar puede borrar partidas privadas. Los datos privados y en la nube no se copian.',
    cards: [
      { icon: 'copy', title: 'Copiar partidas externas', body: 'Copia los archivos externos accesibles y los ajustes. El recuento no garantiza que la partida funcione.' },
      { icon: 'folder', title: 'Tus copias', body: 'Copias, claves y registros se quedan en tu PC. Conserva las claves para actualizar.', code: '%APPDATA%\\QuestCloner' },
      { icon: 'undo', title: 'Deshacer', body: 'Reconecta el mismo visor para quitar el último clon y restaurar el original si hace falta. Si borras la copia original del PC, no podrás deshacer.' },
    ],
  },
  footer: { top: 'Volver arriba' },
  close: 'Cerrar',
}

export const content: Record<Lang, Content> = { en, es }
