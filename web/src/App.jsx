import { useCallback, useEffect, useMemo, useState } from 'react'
import data from './data/playlists.json'

const { stats, playlists, coverVersion } = data
const BASE = import.meta.env.BASE_URL
const COVER_V = coverVersion ? `?v=${coverVersion}` : ''

const LANGS = [['all', 'All'], ['cantonese', 'Cantonese'], ['english', 'English']]
const SERIES = [['all', 'All series'], ['zeongogo', '志安哥哥'], ['kafoo', '嘉芙姐姐'],
  ['sunshine', '天晴童謠'], ['therapy', 'Pre-school'], ['super-simple', 'Super Simple'],
  ['disney', 'Disney'], ['christmas', 'Christmas'], ['other', 'Other']]
const LENGTHS = [['all', 'Any length'], ['short', 'Under 20 min'], ['mid', '20–35 min'], ['long', '35 min +']]
const USES = [['all', 'Any use'], ['table', 'Table'], ['bath', 'Bath'], ['bedtime', 'Bedtime'],
  ['car', 'Car'], ['play', 'Play'], ['anywhere', 'Anywhere']]
const LEVELS = [['all', 'Any level'], ['sounds', 'Sounds'], ['words', 'Words'], ['phrases', 'Phrases']]
const TARGETS = [['all', 'Any target'], ['animals', 'Animals'], ['body', 'Body'], ['routines', 'Routines'],
  ['actions', 'Actions'], ['food', 'Food'], ['feelings', 'Feelings'], ['social', 'Social'],
  ['numbers', 'Numbers'], ['sounds', 'Noises'], ['choice', 'Choice'], ['concepts', 'Concepts']]
const ENERGIES = [['all', 'Any energy'], ['calm', 'Calm'], ['mixed', 'Mixed'], ['active', 'Active']]
const SORTS = [['rank', 'Best first'], ['short', 'Shortest first'], ['name', 'A–Z']]

const countBy = (key) => Object.fromEntries(
  SERIES.map(([group]) => [group, group === 'all' ? playlists.length : playlists.filter(p => p.series === group).length])
)
const SERIES_COUNTS = countBy()
const TAGGED = playlists.filter(p => p.speechLevel).length

const minutesOf = (p) => {
  const parts = (p.runtime || '').split(':').map(Number)
  if (parts.length === 2 && parts.every(Number.isFinite)) return parts[0] + parts[1] / 60
  if (parts.length === 3 && parts.every(Number.isFinite)) return parts[0] * 60 + parts[1] + parts[2] / 60
  return null
}
const lengthOf = (p) => {
  const m = minutesOf(p)
  if (m == null) return null
  return m < 20 ? 'short' : m < 35 ? 'mid' : 'long'
}

const matchesFilters = (p, f, q, skip = '') => {
  const needle = q.trim().toLowerCase()
  if (skip !== 'lang' && f.lang !== 'all' && p.lang !== f.lang) return false
  if (skip !== 'series' && f.series !== 'all' && p.series !== f.series) return false
  if (skip !== 'length' && f.length !== 'all' && lengthOf(p) !== f.length) return false
  if (skip !== 'use' && f.use !== 'all' && !(p.use || []).includes(f.use)) return false
  if (skip !== 'level' && f.level !== 'all' && p.speechLevel !== f.level) return false
  if (skip !== 'target' && f.target !== 'all' && !(p.targets || []).includes(f.target)) return false
  if (skip !== 'energy' && f.energy !== 'all' && p.energy !== f.energy) return false
  if (needle) {
    const hay = (p.name + ' ' + (p.subtitle || '') + ' ' + p.kicker + ' ' + p.why).toLowerCase()
    if (!hay.includes(needle)) return false
  }
  return true
}


const shortName = (p) => p.name.split(' — ')[0]

function readHash() {
  const raw = (window.location.hash || '').replace(/^#/, '') || '/'
  const [path, qs] = raw.split('?')
  return { path: path || '/', params: Object.fromEntries(new URLSearchParams(qs || '')) }
}

function buildHash(path, params) {
  const sp = new URLSearchParams()
  for (const [k, v] of Object.entries(params)) {
    if (v && v !== 'all' && !(k === 'sort' && v === 'rank')) sp.set(k, v)
  }
  const qs = sp.toString()
  return '#' + path + (qs ? '?' + qs : '')
}

function useHashRoute() {
  const [route, setRoute] = useState(readHash)
  useEffect(() => {
    const onHash = () => setRoute(readHash())
    window.addEventListener('hashchange', onHash)
    return () => window.removeEventListener('hashchange', onHash)
  }, [])
  const go = useCallback((path, params, replace = false) => {
    const url = buildHash(path, params)
    if (replace) {
      window.history.replaceState(null, '', url)
      setRoute(readHash())
    } else {
      window.location.hash = url
    }
  }, [])
  return [route, go]
}

function Stars({ n, max = 5 }) {
  return (
    <span className="stars" aria-label={`${n} of ${max}`}>
      {'★'.repeat(n)}<span className="starsOff">{'★'.repeat(max - n)}</span>
    </span>
  )
}

function ChipGroup({ label, options, value, counts, onChange }) {
  return (
    <div className="panelGroup">
      <p className="panelLabel">{label}</p>
      <div className="chips">
        {options.map(([v, text]) => (
          <button key={v} type="button" className="chip"
            aria-pressed={value === v} onClick={() => onChange(v)}>
            {text}{counts && counts[v] != null && <span className="chipCount">{counts[v]}</span>}
          </button>
        ))}
      </div>
    </div>
  )
}

function Card({ p }) {
  const facts = [p.tracks + (p.tracks === 1 ? ' song' : ' songs'), p.runtime].filter(Boolean)
  return (
    <a className="card" href={`#/p/${p.folder}`}>
      <img className="cardCover" src={`${BASE}covers/${p.folder}.jpg${COVER_V}`} alt=""
        loading="lazy" decoding="async" width="400" height="634" />
      <div className="cardText">
        <p className="cardLine">{p.rank} · {p.kicker}</p>
        <h2 className="cardTitle">{shortName(p)}</h2>
        <p className="cardFacts">{facts.join(' · ')}</p>
      </div>
    </a>
  )
}

function Detail({ p, onBack }) {
  const structured = Boolean(p.speechLevel || (p.targets && p.targets.length))
  return (
    <main className="detail">
      <button className="back" type="button" onClick={onBack}>← All cards</button>
      <div className="detailHead">
        <img className="detailCover" src={`${BASE}covers/full/${p.folder}.jpg${COVER_V}`} alt={`${p.name} cover`} />
        <div>
          <p className="detailLine">{p.kicker}</p>
          <h1 className="detailTitle">{p.name}</h1>
          {p.subtitle && <p className="detailSub">{p.subtitle}</p>}
          <p className="detailMeta">
            Rank {p.rank} of {stats.count} · {p.tracks} songs{p.runtime ? ` · ${p.runtime}` : ''}
          </p>
          {structured ? (
            <p className="detailTags">
              {p.speechLevel && <span><em>Level</em>{p.speechLevel}</span>}
              {p.targets && p.targets.length > 0 && <span><em>Targets</em>{p.targets.join(' · ')}</span>}
              {p.use && p.use.length > 0 && <span><em>Use</em>{p.use.join(' · ')}</span>}
              {p.energy && <span><em>Energy</em>{p.energy}</span>}
            </p>
          ) : (
            <p className="detailScores">
              <span>Speech <Stars n={p.speech} /></span>
              <span>Age 2 <Stars n={p.age} /></span>
            </p>
          )}
        </div>
      </div>
      <p className="why">{p.why}</p>
      <article className="prose" dangerouslySetInnerHTML={{ __html: p.body }} />
    </main>
  )
}

export default function App() {
  const [route, go] = useHashRoute()
  const [open, setOpen] = useState(false)

  useEffect(() => {
    if (!open) return
    const previous = document.body.style.overflow
    document.body.style.overflow = 'hidden'
    return () => { document.body.style.overflow = previous }
  }, [open])

  const { path, params } = route
  const q = params.q || ''
  const filters = {
    lang: params.lang || 'all',
    series: params.series || 'all',
    length: params.length || 'all',
    use: params.use || 'all',
    level: params.level || 'all',
    target: params.target || 'all',
    energy: params.energy || 'all',
  }
  const sort = params.sort === 'short' || params.sort === 'name' ? params.sort : 'rank'

  const set = (patch, replace = true) => go(path, { ...params, ...patch }, replace)

  const shown = useMemo(() => {
    const list = playlists.filter(p => matchesFilters(p, filters, q))
    if (sort === 'name') list.sort((a, b) => shortName(a).localeCompare(shortName(b), 'zh-Hant'))
    if (sort === 'short') list.sort((a, b) => (minutesOf(a) ?? 99) - (minutesOf(b) ?? 99) || a.rank - b.rank)
    if (sort === 'rank') list.sort((a, b) => a.rank - b.rank)
    return list
  }, [q, filters.lang, filters.series, filters.length, filters.use, filters.level, filters.target, filters.energy, sort])

  const activeCount = Object.values(filters).filter(v => v !== 'all').length
  const panelCount = activeCount
  const labelOf = (options, v) => (options.find(([value]) => value === v) || [null, v])[1]
  const activeLabels = [
    filters.series !== 'all' && labelOf(SERIES, filters.series),
    filters.lang !== 'all' && labelOf(LANGS, filters.lang),
    filters.use !== 'all' && labelOf(USES, filters.use),
    filters.length !== 'all' && labelOf(LENGTHS, filters.length),
    filters.level !== 'all' && labelOf(LEVELS, filters.level),
    filters.target !== 'all' && labelOf(TARGETS, filters.target),
    filters.energy !== 'all' && labelOf(ENERGIES, filters.energy),
    sort !== 'rank' && labelOf(SORTS, sort),
  ].filter(Boolean)

  const facets = useMemo(() => {
    const make = (key, options) => Object.fromEntries(options.map(([value]) => [
      value, playlists.filter(p => matchesFilters(p, { ...filters, [key]: value }, q)).length,
    ]))
    return {
      series: make('series', SERIES),
      lang: make('lang', LANGS),
      length: make('length', LENGTHS),
      use: make('use', USES),
      level: make('level', LEVELS),
      target: make('target', TARGETS),
      energy: make('energy', ENERGIES),
    }
  }, [q, filters.lang, filters.series, filters.length, filters.use, filters.level, filters.target, filters.energy])
  const detail = path.startsWith('/p/') ? playlists.find(p => p.folder === path.slice(3)) : null

  const onBack = () => {
    if (window.history.length > 1) window.history.back()
    else window.location.hash = '#/'
  }

  const pickRandom = () => {
    const pool = shown.length ? shown : playlists
    const p = pool[Math.floor(Math.random() * pool.length)]
    window.location.hash = `#/p/${p.folder}`
  }

  if (detail) {
    return (
      <div className="app">
        <Detail p={detail} onBack={onBack} />
        <footer className="foot">
          <span>Art belongs to its owners · built from RANKING.md</span>
          <a href={`${BASE}covers-sheet.jpg${COVER_V}`}>All covers</a>
        </footer>
      </div>
    )
  }

  return (
    <div className="app">
      <div className="intro">
        <div className="introTop">
          <a className="wordmark" href="#/">Him<span>Him</span></a>
          <div className="tools">
            <button className="tool" type="button" onClick={pickRandom}>Pick one</button>
          </div>
        </div>
        <div className="introGrid">
          <div>
            <h1>{stats.count} cards,<br />for one two-year-old.</h1>
            <p className="lede">
              Cantonese first, then English — ordered by what helps him talk, not by what looks good on a shelf.
            </p>
          </div>
          <p className="aside">
            {stats.songs} songs · {stats.runtime}
            <br />
            <a href={`${BASE}covers-sheet.jpg${COVER_V}`}>Every cover on one page</a>
          </p>
        </div>
      </div>

      <header className="masthead">
        <div className="searchRow">
          <label className="srOnly" htmlFor="q">Search cards</label>
          <input className="search" id="q" type="search" value={q} enterKeyHint="search"
            placeholder="Search a card by name" aria-label="Search cards"
            onChange={e => set({ q: e.target.value })} />
          <button className="moreBtn" type="button" onClick={() => setOpen(o => !o)}
            aria-expanded={open}>
            Filters{panelCount > 0 && <span className="filterCount">{panelCount}</span>}
          </button>
        </div>
        <div className="langRow" role="group" aria-label="Language">
          {LANGS.map(([value, label]) => (
            <button key={value} type="button" className="chip"
              aria-pressed={filters.lang === value}
              onClick={() => set({ lang: value })}>
              {label}<span className="chipCount">{facets.lang[value]}</span>
            </button>
          ))}
        </div>
      </header>

      <div className="filtersFlow">
        <div className="rail" role="group" aria-label="Series">
          {SERIES.map(([group, label]) => (
            <button key={group} type="button" className="chip"
              aria-pressed={filters.series === group}
              onClick={() => set({ series: group })}>
              {label}<span className="chipCount">{SERIES_COUNTS[group]}</span>
            </button>
          ))}
        </div>

        {(activeCount > 0 || q || sort !== 'rank') && (
          <div className="statusLine">
            <span className="counting">
              {shown.length} of {stats.count} cards
              {activeLabels.length > 0 && ` · ${activeLabels.join(' · ')}`}
            </span>
            <button className="clearBtn" type="button" onClick={() => go('/', {}, true)}>Clear</button>
          </div>
        )}
      </div>

      {open && (
          <div className="sheetScrim" onMouseDown={() => setOpen(false)}>
            <div className="sheet" role="dialog" aria-modal="true" aria-label="Filters"
              onMouseDown={e => e.stopPropagation()}>
              <div className="sheetHead">
                <div>
                  <h2>Filters</h2>
                  <p className="sheetNote">Speech tags cover {TAGGED} of {stats.count} cards so far.</p>
                </div>
                <button className="sheetClose" type="button" onClick={() => setOpen(false)}>Done</button>
              </div>
              <div className="sheetBody">
                <ChipGroup label="Series" options={SERIES} value={filters.series}
                  counts={facets.series} onChange={v => set({ series: v })} />
                <ChipGroup label="Language" options={LANGS} value={filters.lang}
                  counts={facets.lang} onChange={v => set({ lang: v })} />
                <ChipGroup label="Length" options={LENGTHS} value={filters.length}
                  counts={facets.length} onChange={v => set({ length: v })} />
                <ChipGroup label="Use it" options={USES} value={filters.use}
                  counts={facets.use} onChange={v => set({ use: v })} />
                <ChipGroup label="Speech level" options={LEVELS} value={filters.level}
                  counts={facets.level} onChange={v => set({ level: v })} />
                <ChipGroup label="Target" options={TARGETS} value={filters.target}
                  counts={facets.target} onChange={v => set({ target: v })} />
                <ChipGroup label="Energy" options={ENERGIES} value={filters.energy}
                  counts={facets.energy} onChange={v => set({ energy: v })} />
                <ChipGroup label="Sort" options={SORTS} value={sort}
                  onChange={v => set({ sort: v })} />
              </div>
              <div className="sheetFoot">
                <button className="clearBtn" type="button" onClick={() => go('/', {}, true)}>Clear all</button>
                <button className="applyBtn" type="button" onClick={() => setOpen(false)}>
                  Show {shown.length} cards
                </button>
              </div>
            </div>
          </div>
      )}

      <main className="shelf" aria-live="polite">
        {shown.map(p => <Card key={p.folder} p={p} />)}
      </main>

      {!shown.length && (
        <p className="empty">
          No card matches that. <button className="linkBtn" type="button" onClick={() => go('/', {}, true)}>Show all {stats.count}</button>
        </p>
      )}

      <footer className="foot">
        <span>{stats.songs} songs · {stats.runtime} · art belongs to its owners</span>
        <a href={`${BASE}covers-sheet.jpg${COVER_V}`}>Every cover on one page</a>
      </footer>
    </div>
  )
}
