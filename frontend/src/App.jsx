import { useEffect, useState } from 'react'
import { ArrowRightLeft, LocateFixed, Loader2, Search, SlidersHorizontal, Sparkles, ExternalLink } from 'lucide-react'
import RouteMap from './components/RouteMap.jsx'
import ResultCard from './components/ResultCard.jsx'

const API_BASE = import.meta.env.VITE_API_BASE || '/api'

function currentHHMM() {
  const now = new Date()
  return `${String(now.getHours()).padStart(2, '0')}:${String(now.getMinutes()).padStart(2, '0')}`
}

function PlaceInput({ label, value, onChange, placeholder, rightAction }) {
  const [suggestions, setSuggestions] = useState([])
  const [open, setOpen] = useState(false)

  useEffect(() => {
    const q = value.trim()
    if (q.length < 2 || q.includes(',')) {
      setSuggestions([])
      return
    }
    const timer = setTimeout(async () => {
      try {
        const res = await fetch(`${API_BASE}/geocode?q=${encodeURIComponent(q)}`)
        if (res.ok) {
          setSuggestions(await res.json())
        }
      } catch {
        setSuggestions([])
      }
    }, 280)
    return () => clearTimeout(timer)
  }, [value])

  return (
    <div className="relative">
      <label className="mb-1 block text-xs font-semibold uppercase tracking-wide text-slate-500">
        {label}
      </label>
      <div className="flex items-center gap-1.5">
        <input
          type="text"
          value={value}
          onFocus={() => setOpen(true)}
          onBlur={() => setTimeout(() => setOpen(false), 180)}
          onChange={(e) => {
            onChange(e.target.value)
            setOpen(true)
          }}
          placeholder={placeholder}
          className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 shadow-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-100"
        />
        {rightAction}
      </div>
      {open && suggestions.length > 0 && (
        <ul className="absolute z-30 mt-1 max-h-56 w-full overflow-auto rounded-xl border border-slate-200 bg-white py-1 shadow-lg">
          {suggestions.map((s, idx) => (
            <li
              key={idx}
              onMouseDown={() => {
                onChange(s.name)
                setOpen(false)
              }}
              className="cursor-pointer px-3 py-2 text-xs hover:bg-indigo-50"
            >
              <div className="font-medium text-slate-900">{s.name}</div>
              <div className="truncate text-slate-500">{s.display_name}</div>
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}

export default function App() {
  const [fromLoc, setFromLoc] = useState('Swargate')
  const [toLoc, setToLoc] = useState('Hinjawadi Phase I')
  const [depTime, setDepTime] = useState(currentHHMM())
  const [smartQuery, setSmartQuery] = useState('')
  const [showPrefs, setShowPrefs] = useState(false)
  const [maxWalkM, setMaxWalkM] = useState(1000)
  const [weights, setWeights] = useState({ cost: 0.35, time: 0.35, transfers: 0.15, walk: 0.15 })

  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [plan, setPlan] = useState(null)
  const [selectedKey, setSelectedKey] = useState('balanced')
  const [explanations, setExplanations] = useState({})

  const handleUseMyLocation = () => {
    if (!navigator.geolocation) {
      setError('Geolocation is not supported by your browser.')
      return
    }
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        setFromLoc(`${pos.coords.latitude.toFixed(5)},${pos.coords.longitude.toFixed(5)}`)
        setError('')
      },
      () => setError('Location permission denied. Please enter your start location manually.')
    )
  }

  const runPlanSearch = async (fromVal, toVal, timeVal, prefKey) => {
    if (!fromVal.trim() || !toVal.trim()) {
      setError('Please enter both From and To locations.')
      return
    }
    setLoading(true)
    setError('')
    setExplanations({})
    try {
      const params = new URLSearchParams({
        from: fromVal,
        to: toVal,
        time: timeVal,
        max_walk_m: String(maxWalkM),
        w_cost: String(weights.cost),
        w_time: String(weights.time),
        w_transfers: String(weights.transfers),
        w_walk: String(weights.walk),
      })
      const res = await fetch(`${API_BASE}/plan?${params.toString()}`)
      const data = await res.json()
      if (!res.ok) {
        throw new Error(data.detail || 'Could not plan journey')
      }
      setPlan(data)
      if (prefKey && data[prefKey]) {
        setSelectedKey(prefKey)
      } else {
        setSelectedKey(data.balanced ? 'balanced' : data.fastest ? 'fastest' : 'cheapest')
      }
    } catch (err) {
      setError(err.message || 'Failed to reach PuneGo backend.')
    } finally {
      setLoading(false)
    }
  }

  const handleSmartParse = async (e) => {
    e.preventDefault()
    if (!smartQuery.trim()) return
    setError('')
    try {
      const res = await fetch(`${API_BASE}/parse-query`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ query: smartQuery }),
      })
      if (!res.ok) {
        throw new Error('Could not parse query.')
      }
      const data = await res.json()
      const nextFrom = data.from_text || fromLoc
      const nextTo = data.to_text || toLoc
      const nextTime = data.departure_time || depTime
      if (data.from_text) setFromLoc(data.from_text)
      if (data.to_text) setToLoc(data.to_text)
      if (data.departure_time) setDepTime(data.departure_time)
      if (data.preference) setSelectedKey(data.preference)

      if (!data.from_text || !data.to_text) {
        setError('Could not detect both origin and destination. Try: "from Swargate to Hinjewadi at 9 pm"')
        return
      }
      await runPlanSearch(nextFrom, nextTo, nextTime, data.preference)
    } catch (err) {
      setError(err.message || 'Failed to parse smart query.')
    }
  }

  const handleSearch = async (e) => {
    if (e) e.preventDefault()
    await runPlanSearch(fromLoc, toLoc, depTime, null)
  }

  const handleExplain = async (journey, key) => {
    try {
      const res = await fetch(`${API_BASE}/explain`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ journey, preference: key }),
      })
      if (res.ok) {
        const data = await res.json()
        setExplanations((prev) => ({ ...prev, [journey.id]: data.explanation }))
      }
    } catch {
      // ignore
    }
  }

  const selectedJourney = plan ? plan[selectedKey] || plan.balanced || plan.fastest || plan.cheapest : null

  return (
    <div className="min-h-screen bg-slate-50">
      {/* Header */}
      <header className="bg-gradient-to-r from-orange-600 via-orange-500 to-amber-500 text-white shadow-md">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-4 py-3.5">
          <div>
            <h1 className="text-2xl font-extrabold tracking-tight text-white">
              Pune<span className="text-amber-100">Go</span>
            </h1>
            <p className="text-xs text-orange-50/90">
              Unified commute planner • PMPML • Pune Metro • Walk • Rides
            </p>
          </div>
          <span className="rounded-full border border-white/25 bg-white/15 px-3 py-1 text-xs font-semibold text-white backdrop-blur-sm">
            Pune MVP
          </span>
        </div>
      </header>

      <main className="mx-auto max-w-6xl space-y-5 px-4 py-5">
        {/* Search Card */}
        <section className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
          {/* Optional Smart Query */}
          <form onSubmit={handleSmartParse} className="mb-3 flex gap-2">
            <input
              type="text"
              value={smartQuery}
              onChange={(e) => setSmartQuery(e.target.value)}
              placeholder='Try: "cheapest way from Hinjewadi to Swargate at 21:00"'
              className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-1.5 text-xs text-slate-800 focus:border-indigo-400 focus:bg-white focus:outline-none"
            />
            <button
              type="submit"
              className="inline-flex shrink-0 items-center gap-1 rounded-xl border border-indigo-200 bg-indigo-50 px-3 py-1.5 text-xs font-medium text-indigo-700 hover:bg-indigo-100"
            >
              <Sparkles className="h-3.5 w-3.5" />
              Fill
            </button>
          </form>

          <form onSubmit={handleSearch} className="grid grid-cols-1 gap-3 md:grid-cols-12 md:items-end">
            <div className="md:col-span-4">
              <PlaceInput
                label="From"
                value={fromLoc}
                onChange={setFromLoc}
                placeholder="e.g. Swargate, Kothrud"
                rightAction={
                  <button
                    type="button"
                    onClick={handleUseMyLocation}
                    title="Use my location"
                    className="rounded-xl border border-slate-300 bg-slate-50 p-2 text-slate-600 hover:bg-slate-100"
                  >
                    <LocateFixed className="h-4 w-4" />
                  </button>
                }
              />
            </div>

            <div className="flex justify-center md:col-span-1">
              <button
                type="button"
                onClick={() => {
                  setFromLoc(toLoc)
                  setToLoc(fromLoc)
                }}
                title="Swap locations"
                className="rounded-xl border border-slate-200 p-2 text-slate-500 hover:bg-slate-100"
              >
                <ArrowRightLeft className="h-4 w-4" />
              </button>
            </div>

            <div className="md:col-span-4">
              <PlaceInput
                label="To"
                value={toLoc}
                onChange={setToLoc}
                placeholder="e.g. Hinjawadi Phase I, Vanaz"
              />
            </div>

            <div className="md:col-span-2">
              <label className="mb-1 block text-xs font-semibold uppercase tracking-wide text-slate-500">
                Depart
              </label>
              <input
                type="time"
                value={depTime}
                onChange={(e) => setDepTime(e.target.value)}
                className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 shadow-sm focus:border-indigo-500 focus:outline-none"
              />
            </div>

            <div className="flex gap-2 md:col-span-1">
              <button
                type="submit"
                disabled={loading}
                className="inline-flex w-full items-center justify-center gap-1.5 rounded-xl bg-orange-600 px-4 py-2 text-sm font-semibold text-white shadow-sm hover:bg-orange-700 disabled:opacity-60"
              >
                {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Search className="h-4 w-4" />}
                <span className="md:hidden">{loading ? 'Finding trips...' : 'Plan Route'}</span>
              </button>
            </div>
          </form>

          <div className="mt-3 flex items-center justify-between">
            <button
              type="button"
              onClick={() => setShowPrefs(!showPrefs)}
              className="inline-flex items-center gap-1.5 text-xs font-medium text-slate-600 hover:text-slate-900"
            >
              <SlidersHorizontal className="h-3.5 w-3.5" />
              {showPrefs ? 'Hide preferences' : 'Adjust balanced weights & walk limit'}
            </button>
          </div>

          {showPrefs && (
            <div className="mt-3 grid grid-cols-2 gap-3 rounded-xl bg-slate-50 p-3 text-xs md:grid-cols-5">
              <div>
                <label className="font-medium text-slate-700">Max Walk (m): {maxWalkM}</label>
                <input
                  type="range"
                  min="300"
                  max="2500"
                  step="100"
                  value={maxWalkM}
                  onChange={(e) => setMaxWalkM(Number(e.target.value))}
                  className="w-full"
                />
              </div>
              {[
                ['cost', 'Cost Weight'],
                ['time', 'Time Weight'],
                ['transfers', 'Transfers Weight'],
                ['walk', 'Walk Weight'],
              ].map(([k, lbl]) => (
                <div key={k}>
                  <label className="font-medium text-slate-700">
                    {lbl}: {weights[k].toFixed(2)}
                  </label>
                  <input
                    type="range"
                    min="0"
                    max="1"
                    step="0.05"
                    value={weights[k]}
                    onChange={(e) => setWeights((prev) => ({ ...prev, [k]: Number(e.target.value) }))}
                    className="w-full"
                  />
                </div>
              ))}
            </div>
          )}

          {error && (
            <div className="mt-3 rounded-xl border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-700">
              {error}
            </div>
          )}
        </section>

        {/* Trip Finding Loader */}
        {loading && (
          <div className="rounded-2xl border border-orange-200 bg-white p-8 text-center shadow-sm">
            <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-full bg-orange-50 text-orange-600">
              <Loader2 className="h-6 w-6 animate-spin" />
            </div>
            <h2 className="mt-3 text-sm font-semibold text-slate-900">
              Finding best trips in Pune...
            </h2>
            <p className="mt-1 text-xs text-slate-500">
              Checking walking distance, Pune Metro, PMPML buses, and ride estimates
            </p>
            <div className="mt-5 grid grid-cols-1 gap-3 sm:grid-cols-3">
              {[0, 1, 2].map((i) => (
                <div key={i} className="h-24 animate-pulse rounded-xl bg-orange-50/70" />
              ))}
            </div>
          </div>
        )}

        {/* Results + Map */}
        {!loading && plan && (
          <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
            {/* Left: 3 Cards + Ride Estimates */}
            <div className="space-y-4 lg:col-span-5">
              {plan.notes?.length > 0 && (
                <div className="rounded-xl border border-amber-200 bg-amber-50 px-3 py-2 text-xs text-amber-800">
                  {plan.notes.join(' ')}
                </div>
              )}

              <ResultCard
                title="Cheapest"
                journey={plan.cheapest}
                selected={selectedKey === 'cheapest'}
                onSelect={() => setSelectedKey('cheapest')}
                onExplain={handleExplain}
                explanation={plan.cheapest ? explanations[plan.cheapest.id] : ''}
              />
              <ResultCard
                title="Fastest"
                journey={plan.fastest}
                selected={selectedKey === 'fastest'}
                onSelect={() => setSelectedKey('fastest')}
                onExplain={handleExplain}
                explanation={plan.fastest ? explanations[plan.fastest.id] : ''}
              />
              <ResultCard
                title="Balanced"
                journey={plan.balanced}
                selected={selectedKey === 'balanced'}
                onSelect={() => setSelectedKey('balanced')}
                onExplain={handleExplain}
                explanation={plan.balanced ? explanations[plan.balanced.id] : ''}
              />
            </div>

            {/* Right: Map + Ride Comparison */}
            <div className="space-y-4 lg:col-span-7">
              <RouteMap
                origin={plan.origin}
                destination={plan.destination}
                selectedJourney={selectedJourney}
              />

              {/* Private Ride Comparison */}
              <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
                <div className="flex items-center justify-between">
                  <h2 className="text-sm font-semibold text-slate-900">
                    Private Rides &amp; Auto Comparison
                  </h2>
                  <span className="rounded border border-amber-200 bg-amber-50 px-2 py-0.5 text-[11px] font-medium text-amber-700">
                    estimated fares
                  </span>
                </div>
                <div className="mt-3 grid grid-cols-1 gap-2 sm:grid-cols-2">
                  {plan.ride_options?.map((r) => (
                    <div
                      key={r.provider}
                      className="flex items-center justify-between rounded-xl border border-slate-200 px-3 py-2 text-xs"
                    >
                      <div>
                        <div className="font-semibold text-slate-900">{r.label}</div>
                        <div className="text-slate-500">
                          {Math.round(r.estimated_time_min)} min • {r.distance_km} km
                        </div>
                      </div>
                      <div className="text-right">
                        <div className="font-bold text-slate-900">
                          ₹{Math.round(r.estimated_fare_min_inr)}–₹{Math.round(r.estimated_fare_max_inr)}
                        </div>
                        <a
                          href={r.web_link}
                          target="_blank"
                          rel="noreferrer"
                          className="inline-flex items-center gap-0.5 font-medium text-indigo-600 hover:underline"
                        >
                          Open <ExternalLink className="h-3 w-3" />
                        </a>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          </div>
        )}
      </main>
    </div>
  )
}
