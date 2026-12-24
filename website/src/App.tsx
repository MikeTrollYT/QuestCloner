import { useEffect, useLayoutEffect, useRef, useState, type ReactNode } from "react";
import Icon from "./Icon";
import { content, DOWNLOAD_URL, REPO_URL, type Lang } from "./content";

const PREF = "questcloner.language";
const BASE_ID = ["com", "studio", "game"];
const ID_RE = /^[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*)*$/;
const asset = (file: string) => `${import.meta.env.BASE_URL}assets/${file}`;

function readLang(): Lang {
  try {
    return localStorage.getItem(PREF) === "es" ? "es" : "en";
  } catch {
    return "en";
  }
}

function buildId(word: string, pos: number) {
  const parts = BASE_ID.map((text) => ({ text, hl: false }));
  parts.splice(pos, 0, { text: word, hl: true });
  return parts;
}

/** Two-ink print: a pink plate slightly misregistered under a blue one. */
function Riso({ children, className = "" }: { children: ReactNode; className?: string }) {
  return (
    <span className={`relative inline-block ${className}`}>
      <span
        aria-hidden
        className="riso-plate absolute inset-0 text-pink mix-blend-multiply select-none"
      >
        {children}
      </span>
      <span className="relative text-blue mix-blend-multiply">{children}</span>
    </span>
  );
}

function CloneId({ parts }: { parts: { text: string; hl: boolean }[] }) {
  return (
    <code className="font-mono break-all">
      {parts.map((p, i) => (
        <span key={i}>
          {i > 0 && "."}
          {p.hl ? (
            <mark className="bg-pink/80 px-0.5 text-ink mix-blend-multiply">{p.text}</mark>
          ) : (
            p.text
          )}
        </span>
      ))}
    </code>
  );
}

function SectionHead({ title, lead }: { title: string; lead?: string }) {
  return (
    <div className="border-t-2 border-ink pt-8">
      <h2 className="display text-[clamp(48px,8vw,120px)]">{title}</h2>
      {lead && <p className="mt-5 max-w-[48ch] text-xl leading-snug text-soft">{lead}</p>}
    </div>
  );
}

function Kbd({ children }: { children: string }) {
  return (
    <kbd className="inline-flex h-7 min-w-7 items-center justify-center border border-ink bg-paper px-1.5 font-mono text-[11px] shadow-[2px_2px_0_var(--color-ink)]">
      {children}
    </kbd>
  );
}

function CropMarks() {
  const base = "absolute size-4 border-ink";
  return (
    <>
      <span aria-hidden className={`${base} -top-3 -left-3 border-t border-l`} />
      <span aria-hidden className={`${base} -top-3 -right-3 border-t border-r`} />
      <span aria-hidden className={`${base} -bottom-3 -left-3 border-b border-l`} />
      <span aria-hidden className={`${base} -right-3 -bottom-3 border-r border-b`} />
    </>
  );
}

export default function App() {
  const [lang, setLang] = useState<Lang>(readLang);
  const [word, setWord] = useState("blue");
  const [pos, setPos] = useState(1);
  const dialogRef = useRef<HTMLDialogElement>(null);
  const anchor = useRef<{ el: Element; top: number } | null>(null);
  const t = content[lang];
  const other: Lang = lang === "en" ? "es" : "en";
  const languages = useRef<HTMLDetailsElement>(null);

  useEffect(() => {
    function closeOutside(event: PointerEvent) {
      const menu = languages.current;
      if (menu && !menu.contains(event.target as Node)) menu.open = false;
    }
    document.addEventListener("pointerdown", closeOutside);
    if (location.hash) document.getElementById(location.hash.slice(1))?.scrollIntoView({ behavior: "instant" });
    return () => document.removeEventListener("pointerdown", closeOutside);
  }, []);

  function closeMenu() {
    const menu = languages.current;
    if (!menu) return;
    menu.open = false;
    menu.querySelector("summary")?.focus({ preventScroll: true });
  }

  const valid = ID_RE.test(word) && word.length + BASE_ID.join(".").length + 1 <= 200;
  const shot = asset(lang === "es" ? "library-es.png" : "library.png");

  useEffect(() => {
    document.documentElement.lang = lang;
    document.title = t.meta.title;
    let meta = document.querySelector<HTMLMetaElement>('meta[name="description"]');
    if (!meta) {
      meta = document.createElement("meta");
      meta.name = "description";
      document.head.appendChild(meta);
    }
    meta.content = t.meta.description;
  }, [lang, t]);

  // Keep the section in view anchored when text length changes between languages.
  useLayoutEffect(() => {
    if (!anchor.current) return;
    const { el, top } = anchor.current;
    window.scrollBy({ top: el.getBoundingClientRect().top - top, behavior: "instant" });
    anchor.current = null;
  }, [lang]);

  function changeLang(next: Lang) {
    if (next === lang) return;
    const el = [...document.querySelectorAll("main > section")].find(
      (node) => node.getBoundingClientRect().bottom > innerHeight / 3,
    );
    if (el) anchor.current = { el, top: el.getBoundingClientRect().top };
    setLang(next);
    try {
      localStorage.setItem(PREF, next);
    } catch {}
  }

  const nav = [
    ["start", t.nav.start],
    ["library", t.nav.library],
    ["saves", t.nav.saves],
  ] as const;

  return (
    <div className="min-h-screen text-ink">
      <header className="sticky top-0 z-30 border-b border-ink bg-paper/95 backdrop-blur-sm">
        <nav className="wrap flex h-14 items-center gap-1 lg:gap-8">
          <a
            href="#home"
            className="flex items-center gap-2 font-mono text-[13px] font-semibold uppercase tracking-wide"
          >
            <img src={asset("headset.png")} alt="" className="hidden size-7 min-[380px]:block" />
            QuestCloner
          </a>
          <div className="hidden items-center gap-6 font-mono text-[11px] uppercase tracking-wider lg:flex">
            {nav.map(([id, label], i) => (
              <a key={id} href={`#${id}`} className="group flex gap-1.5">
                <span className="text-blue">0{i + 1}</span>
                <span className="decoration-pink decoration-2 underline-offset-4 group-hover:underline">
                  {label}
                </span>
              </a>
            ))}
          </div>
          <div className="ml-auto flex items-stretch self-stretch">
            <details
              ref={languages}
              className="relative my-auto font-mono text-[11px] uppercase"
              onKeyDown={(e) => { if (e.key === "Escape") closeMenu(); }}
              onBlur={(e) => {
                if (e.relatedTarget && !e.currentTarget.contains(e.relatedTarget)) e.currentTarget.open = false;
              }}
            >
              <summary
                aria-label={t.langLabel + " · " + (lang === "en" ? "English" : "Español")}
                className="mx-1 flex cursor-pointer list-none items-center gap-1 bg-ink px-2 py-1.5 text-paper sm:mx-4 [&::-webkit-details-marker]:hidden"
              >
                {lang}
                <svg aria-hidden="true" width="10" height="6" viewBox="0 0 10 6">
                  <path d="M1 1l4 4 4-4" fill="none" stroke="currentColor" />
                </svg>
              </summary>
              <button
                type="button"
                lang={other}
                className="absolute right-1 top-full mt-2 border border-ink bg-paper px-5 py-3 uppercase shadow-[4px_4px_0_var(--color-pink)] hover:bg-blue hover:text-paper sm:right-4"
                onClick={() => { closeMenu(); changeLang(other); }}
              >
                {other === "en" ? "English" : "Español"}
              </button>
            </details>
            <a
              href={REPO_URL}
              target="_blank"
              rel="noreferrer"
              className="flex items-center gap-2 border-l border-ink bg-blue px-2 sm:px-4 font-mono text-[11px] font-semibold uppercase tracking-wider text-paper transition-colors hover:bg-ink"
            >
              <span>GitHub</span>
              <Icon name="external" className="size-4" />
            </a>
          </div>
        </nav>
      </header>

      <main>
        {/* Hero */}
        <section
          id="home"
          className="wrap grid items-center gap-14 py-14 lg:min-h-[calc(100svh-3.5rem)] lg:grid-cols-12 lg:gap-12 lg:py-10"
        >
          <div className="min-w-0 lg:col-span-5">
            <h1 className="display text-[clamp(64px,8.6vw,148px)]">
              <span className="block">{t.hero.title[0]}</span>
              <Riso className="riso-in">{t.hero.title[1]}</Riso>
            </h1>
            <p className="mt-8 max-w-[26ch] text-2xl leading-tight font-medium tracking-[-0.01em]">
              {t.hero.lead}
            </p>
            <div className="mt-9 flex flex-wrap items-center gap-x-7 gap-y-5">
              <a
                href={DOWNLOAD_URL}
                className="group flex h-14 items-stretch border border-ink bg-ink text-paper transition-colors hover:bg-blue hover:border-blue"
              >
                <span className="flex items-center px-5 text-[15px] font-semibold">
                  {t.hero.cta}
                </span>
                <span className="flex w-14 items-center justify-center border-l border-paper/25">
                  <Icon
                    name="download"
                    className="size-5 transition-transform group-hover:translate-y-0.5"
                  />
                </span>
              </a>
              <a
                href="#start"
                className="inline-flex items-center gap-2 font-mono text-[11px] uppercase tracking-wider underline decoration-pink decoration-2 underline-offset-4 hover:text-blue"
              >
                {t.hero.guide}
                <Icon name="arrow" className="size-4" />
              </a>
            </div>
            <p className="mt-4 text-xs text-soft">{t.hero.access}</p>
          </div>

          <figure className="lg:col-span-7">
            <button
              type="button"
              onClick={() => dialogRef.current?.showModal()}
              aria-label={t.hero.zoom}
              className="group relative block w-full cursor-zoom-in"
            >
              <CropMarks />
              <span
                aria-hidden
                className="absolute inset-0 translate-x-3 translate-y-3 bg-pink transition-transform group-hover:translate-x-4 group-hover:translate-y-4"
              />
              <img
                src={shot}
                alt=""
                width={1220}
                height={815}
                className="relative block h-auto w-full border border-ink"
              />
            </button>
            <figcaption className="mt-6 flex flex-wrap items-baseline justify-between gap-3 font-mono text-[11px] uppercase tracking-wider">
              <span>Fig. 1 — {t.library.label}</span>
              <span className="text-soft">{t.hero.zoomHint}</span>
            </figcaption>
          </figure>
        </section>

        {/* Quick start */}
        <section id="start" className="wrap pt-10 pb-28 lg:pb-36">
          <SectionHead title={t.start.title} lead={t.start.lead} />
          <ol className="mt-16 grid border-t border-ink sm:grid-cols-2 lg:grid-cols-4">
            {t.start.steps.map((s, i) => (
              <li
                key={s.title}
                className="group border-b border-ink py-8 sm:px-6 sm:odd:border-r lg:border-r lg:first:pl-0 lg:last:border-r-0 lg:last:pr-0"
              >
                <span className="outline-num display block text-[120px] transition-colors group-hover:text-blue">
                  {i + 1}
                </span>
                <h3 className="mt-6 text-2xl font-bold tracking-[-0.02em]">{s.title}</h3>
                <p className="mt-3 text-[16px] leading-relaxed text-soft">{s.body}</p>
              </li>
            ))}
          </ol>
        </section>

        {/* Library */}
        <section id="library" className="wrap pb-28 lg:pb-36">
          <SectionHead title={t.library.title} />
          <div className="mt-16 grid gap-16 lg:grid-cols-12 lg:gap-10">
            <div className="lg:col-span-7">
              <dl className="border-t border-ink">
                {t.library.rows.map((r) => (
                  <div
                    key={r.k}
                    className="grid grid-cols-[6rem_1fr_auto] items-center gap-2 sm:gap-4 border-b border-ink py-5 sm:grid-cols-[9rem_1fr_auto]"
                  >
                    <dt className="font-mono text-[11px] uppercase tracking-wider">{r.k}</dt>
                    <dd className="text-[17px] leading-snug">{r.v}</dd>
                    <dd className="flex gap-1.5">
                      {r.keys?.map((k) => (
                        <Kbd key={k}>{k}</Kbd>
                      ))}
                    </dd>
                  </div>
                ))}
              </dl>
              <ul className="mt-10 flex flex-wrap gap-x-8 gap-y-4">
                {t.library.badges.map((b) => (
                  <li key={b.icon} className="flex items-center gap-3 text-[15px]">
                    <span
                      className={`grid size-8 place-items-center border border-ink ${
                        b.icon === "trash"
                          ? "bg-pink text-ink"
                          : b.icon === "check"
                            ? "bg-blue text-paper"
                            : "bg-paper"
                      }`}
                    >
                      <Icon name={b.icon} className="size-4" />
                    </span>
                    {b.v}
                  </li>
                ))}
              </ul>
              <p className="mt-5 font-mono text-[11px] uppercase tracking-wider text-soft">
                * {t.library.badgesNote}
              </p>
            </div>

            {/* Clone ID label maker — the pink plate behind is its "copy". */}
            <div className="min-w-0 lg:col-span-5">
              <div className="relative">
                <span
                  aria-hidden
                  className="absolute inset-0 translate-x-3 translate-y-3 bg-blue"
                />
                <div className="relative border border-ink bg-paper">
                  <div className="flex items-center justify-between bg-ink px-5 py-3 font-mono text-[11px] uppercase tracking-wider text-paper">
                    <span>{t.demo.title}</span>
                    <span className="flex items-center gap-2">
                      <span className="size-2 animate-pulse bg-pink" />
                      {t.demo.live}
                    </span>
                  </div>
                  <div className="p-5 sm:p-7">
                    <p className="font-mono text-[12px] text-soft">
                      {t.demo.original}: <span className="text-ink">com.studio.game</span>
                    </p>
                    <div className="mt-6 grid gap-5 sm:grid-cols-[minmax(0,1fr)_10rem]">
                      <label className="grid min-w-0 gap-1.5">
                        <span className="font-mono text-[10px] uppercase tracking-wider text-soft">
                          {t.demo.custom}
                        </span>
                        <input
                          value={word}
                          onChange={(e) => setWord(e.target.value)}
                          maxLength={184}
                          spellCheck={false}
                          autoComplete="off"
                          aria-invalid={!valid}
                          className="field font-mono"
                        />
                      </label>
                      <label className="grid min-w-0 gap-1.5">
                        <span className="font-mono text-[10px] uppercase tracking-wider text-soft">
                          {t.demo.position}
                        </span>
                        <select
                          value={pos}
                          onChange={(e) => setPos(Number(e.target.value))}
                          className="field select"
                        >
                          {t.demo.positions.map((p, i) => (
                            <option key={i} value={i}>
                              {p}
                            </option>
                          ))}
                        </select>
                      </label>
                    </div>
                    <div className="mt-8 border-t border-dashed border-ink pt-5">
                      <p className="font-mono text-[10px] uppercase tracking-wider text-soft">
                        {t.demo.result}
                      </p>
                      <output
                        aria-live="polite"
                        className="mt-2 block min-h-8 text-[22px] leading-snug"
                      >
                        {valid ? (
                          <CloneId parts={buildId(word, pos)} />
                        ) : (
                          <span className="text-[15px] font-medium text-pink-deep">
                            {t.demo.invalid}
                          </span>
                        )}
                      </output>
                    </div>
                    <p className="mt-6 text-[13px] text-soft">{t.demo.note}</p>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </section>

        {/* Saves */}
        <section id="saves" className="pb-28 lg:pb-36">
          <div className="wrap">
            <SectionHead title={t.saves.title} />
          </div>
          <div className="mt-16 bg-blue text-paper">
            <div className="wrap py-14 lg:py-20">
              <p className="display max-w-[18ch] text-[clamp(40px,6vw,88px)]">{t.saves.callout}</p>
              <p className="mt-6 max-w-[48ch] text-lg text-paper/80">{t.saves.calloutSub}</p>
            </div>
          </div>
          <div className="wrap mt-16 grid border-t border-ink md:grid-cols-3">
            {t.saves.cards.map((c) => (
              <article
                key={c.icon}
                className="flex flex-col border-b border-ink py-8 md:border-r md:px-6 md:first:pl-0 md:last:border-r-0 md:last:pr-0"
              >
                <Icon name={c.icon} className="size-8 text-blue" />
                <h3 className="mt-8 text-2xl font-bold tracking-[-0.02em]">{c.title}</h3>
                <p className="mt-3 text-[16px] leading-relaxed text-soft">{c.body}</p>
                {c.code && (
                  <code className="mt-6 self-start bg-ink px-2 py-1 font-mono text-[12px] text-paper">
                    {c.code}
                  </code>
                )}
              </article>
            ))}
          </div>
        </section>
      </main>

      <footer className="border-t-2 border-ink">
        <div className="wrap flex flex-wrap items-center gap-x-8 gap-y-3 py-6 font-mono text-[11px] uppercase tracking-wider">
          <span className="mr-auto flex items-center gap-2">
            <img src={asset("headset.png")} alt="" className="size-5" />
            QuestCloner
          </span>
          <a href={REPO_URL} className="inline-flex items-center gap-1 hover:text-blue">
            GitHub
            <Icon name="external" className="size-4" />
          </a>
          <a href="#home" className="inline-flex items-center gap-1 hover:text-blue">
            {t.footer.top}
            <Icon name="up" className="size-4" />
          </a>
        </div>
      </footer>

      <dialog
        ref={dialogRef}
        onClick={() => dialogRef.current?.close()}
        className="m-auto max-h-none max-w-[min(1220px,94vw)] overflow-visible bg-transparent p-0 backdrop:bg-ink/85"
      >
        <button
          type="button"
          aria-label={t.close}
          className="absolute -top-12 right-0 grid size-10 place-items-center border border-paper bg-ink text-2xl leading-none text-paper hover:bg-blue"
        >
          ×
        </button>
        <img
          src={shot}
          alt={t.hero.zoom}
          className="block h-auto max-h-[88vh] w-full border border-paper object-contain"
        />
      </dialog>
    </div>
  );
}
