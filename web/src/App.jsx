import { useCallback, useEffect, useMemo, useState } from 'react'
import data from './data/playlists.json'

const { stats, playlists } = data
const BASE = import.meta.env.BASE_URL

const LANGS = [['all', 'All'], ['cantonese', 'Cantonese'], ['english', 'English']]
const SERIES = [['all', 'All series'], ['zeongogo', '志安哥哥'], ['kafoo', '嘉芙姐姐'],
  ['sunshine', '天晴童謠'], ['therapy', 'Pre-school'], ['super-simple', 'Super Simple'],
  ['disney', 'Disney'], ['other', 'Other']]
const LENGTHS = [['all', 'Any length'], ['short', 'Under 20 min'], ['mid', '20–35 min'], ['long', '35 min +']]
const TIERS = [['all', 'Any tier'], ['CORE', 'Core'], ['GOOD', 'Good'], ['FUN', 'Fun'], ['LATER', 'Later']]

const countBy = (key) => Object.fromEntries(
  SERIES.map(([group]) => [group, group === 'all' ? playlists.length : playlists.filter(p => p.series === group).length])
)
const SERIES_COUNTS = countBy()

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

function Select({ label, options, value, onChange }) {
  return (
    <span className="selectWrap">
      <select className="select" aria-label={label} value={value}
        onChange={e => onChange(e.target.value)}>
        {options.map(([v, text]) => <option key={v} value={v}>{text}</option>)}
      </select>
    </span>
  )
}

function Card({ p }) {
  const facts = [p.tracks + (p.tracks === 1 ? ' song' : ' songs'), p.runtime].filter(Boolean)
  return (
    <a className="card" href={`#/p/${p.folder}`}>
      <img className="cardCover" src={`${BASE}covers/${p.folder}.jpg`} alt=""
        loading="lazy" decoding="async" width="400" height="634" />
      <div className="cardText">
        <p className="cardLine">{p.rank} · {p.kicker}</p>
        <h2 className="cardTitle">{shortName(p)}</h2>
        <p className="cardFacts">
          {facts.join(' · ')}
          {(p.verdict === 'CORE' || p.verdict === 'LATER') &&
            <span className={'verdict ' + p.verdict}>{p.verdict}</span>}
        </p>
      </div>
    </a>
  )
}

function Detail({ p, onBack }) {
  return (
    <main className="detail">
      <button className="back" type="button" onClick={onBack}>← All cards</button>
      <div className="detailHead">
        <img className="detailCover" src={`${BASE}covers/full/${p.folder}.jpg`} alt={`${p.name} cover`} />
        <div>
          <p className="detailLine">{p.kicker}</p>
          <h1 className="detailTitle">{p.name}</h1>
          {p.subtitle && <p className="detailSub">{p.subtitle}</p>}
          <p className="detailMeta">
            Rank {p.rank} of {stats.count} · {p.tracks} songs{p.runtime ? ` · ${p.runtime}` : ''}
          </p>
          <p className="detailScores">
            <span>Speech <Stars n={p.speech} /></span>
            <span>Age 2 <Stars n={p.age} /></span>
          </p>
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

  const { path, params } = route
  const q = params.q || ''
  const filters = {
    lang: params.lang || 'all',
    series: params.series || 'all',
    length: params.length || 'all',
    tier: params.tier || 'all',
  }
  const sort = params.sort === 'short' || params.sort === 'name' ? params.sort : 'rank'

  const set = (patch, replace = true) => go(path, { ...params, ...patch }, replace)

  const shown = useMemo(() => {
    const needle = q.trim().toLowerCase()
    const list = playlists.filter(p => {
      if (filters.lang !== 'all' && p.lang !== filters.lang) return false
      if (filters.series !== 'all' && p.series !== filters.series) return false
      if (filters.length !== 'all' && lengthOf(p) !== filters.length) return false
      if (filters.tier !== 'all' && p.verdict !== filters.tier) return false
      if (needle) {
        const hay = (p.name + ' ' + (p.subtitle || '') + ' ' + p.kicker + ' ' + p.why).toLowerCase()
        if (!hay.includes(needle)) return false
      }
      return true
    })
    if (sort === 'name') list.sort((a, b) => shortName(a).localeCompare(shortName(b), 'zh-Hant'))
    if (sort === 'short') list.sort((a, b) => (minutesOf(a) ?? 99) - (minutesOf(b) ?? 99) || a.rank - b.rank)
    if (sort === 'rank') list.sort((a, b) => a.rank - b.rank)
    return list
  }, [q, filters.lang, filters.series, filters.length, filters.tier, sort])

  const activeCount = Object.values(filters).filter(v => v !== 'all').length
  const panelCount = [filters.length, filters.tier].filter(v => v !== 'all').length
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
          <a href={`${BASE}covers-sheet.jpg`}>All covers</a>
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
            <a href={`${BASE}covers-sheet.jpg`}>Every cover on one page</a>
          </p>
        </div>
      </div>

      <header className="masthead">
        <div className="searchRow">
          <label className="srOnly" htmlFor="q">Search cards</label>
          <input className="search" id="q" type="search" value={q} enterKeyHint="search"
            placeholder="Search a card by name" aria-label="Search cards"
            onChange={e => set({ q: e.target.value })} />
        </div>

        <div className="rail" role="group" aria-label="Series">
          {SERIES.map(([group, label]) => (
            <button key={group} type="button" className="chip"
              aria-pressed={filters.series === group}
              onClick={() => set({ series: group })}>
              {label}<span className="chipCount">{SERIES_COUNTS[group]}</span>
            </button>
          ))}
        </div>

        <div className="controls">
          <span className="seg" role="group" aria-label="Language">
            {LANGS.map(([value, label]) => (
              <button key={value} type="button" className="segBtn"
                aria-pressed={filters.lang === value}
                onClick={() => set({ lang: value })}>{label}</button>
            ))}
          </span>
          <span className="spacer" />
          <Select label="Order" options={[['rank', 'Best first'], ['short', 'Shortest first'], ['name', 'A–Z']]}
            value={sort} onChange={v => set({ sort: v })} />
          <button className="moreBtn" type="button" onClick={() => setOpen(o => !o)} aria-expanded={open}>
            {open ? 'Fewer filters' : 'Filters'}{panelCount > 0 && !open ? ` · ${panelCount}` : ''}
          </button>
        </div>

        {open && (
          <div className="morePanel">
            <div className="panelGroup">
              <p className="panelLabel">Length</p>
              <div className="chips">
                {LENGTHS.map(([value, label]) => (
                  <button key={value} type="button" className="chip"
                    aria-pressed={filters.length === value}
                    onClick={() => set({ length: value })}>{label}</button>
                ))}
              </div>
            </div>
            <div className="panelGroup">
              <p className="panelLabel">Shelf tier</p>
              <div className="chips">
                {TIERS.map(([value, label]) => (
                  <button key={value} type="button" className="chip"
                    aria-pressed={filters.tier === value}
                    onClick={() => set({ tier: value })}>{label}</button>
                ))}
              </div>
            </div>
          </div>
        )}

        {(activeCount > 0 || q) && (
          <div className="statusLine">
            <span className="counting">{shown.length} of {stats.count} cards</span>
            <button className="clearBtn" type="button" onClick={() => go('/', {}, true)}>Clear</button>
          </div>
        )}
      </header>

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
        <a href={`${BASE}covers-sheet.jpg`}>Every cover on one page</a>
      </footer>
    </div>
  )
}
