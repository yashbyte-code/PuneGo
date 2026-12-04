import { Bus, Car, Footprints, Train, Sparkles } from 'lucide-react'

const BADGE_STYLE = {
  cheapest: 'bg-emerald-100 text-emerald-800 border-emerald-200',
  fastest: 'bg-sky-100 text-sky-800 border-sky-200',
  balanced: 'bg-violet-100 text-violet-800 border-violet-200',
  walk: 'bg-slate-100 text-slate-800 border-slate-200',
  alternative: 'bg-slate-100 text-slate-700 border-slate-200',
}

const QUALITY_STYLE = {
  'official fare': 'bg-emerald-50 text-emerald-700 border-emerald-200',
  'scheduled time': 'bg-blue-50 text-blue-700 border-blue-200',
  estimated: 'bg-amber-50 text-amber-700 border-amber-200',
}

function ModeIcon({ mode }) {
  if (mode === 'metro') return <Train className="h-4 w-4 text-purple-700" />
  if (mode === 'bus') return <Bus className="h-4 w-4 text-orange-600" />
  if (mode === 'ride') return <Car className="h-4 w-4 text-teal-700" />
  return <Footprints className="h-4 w-4 text-slate-500" />
}

export default function ResultCard({ title, journey, selected, onSelect, onExplain, explanation }) {
  if (!journey) return null

  return (
    <div
      onClick={onSelect}
      className={`cursor-pointer rounded-2xl border p-4 transition-all ${
        selected
          ? 'border-indigo-600 bg-white ring-2 ring-indigo-100 shadow-md'
          : 'border-slate-200 bg-white hover:border-slate-300 shadow-sm'
      }`}
    >
      <div className="flex items-start justify-between gap-2">
        <div>
          <span
            className={`inline-block rounded-full border px-2.5 py-0.5 text-xs font-semibold uppercase tracking-wide ${
              BADGE_STYLE[title.toLowerCase()] || BADGE_STYLE.alternative
            }`}
          >
            {title}
          </span>
          <h3 className="mt-1.5 text-base font-semibold text-slate-900">{journey.summary}</h3>
        </div>
        <div className="text-right">
          <div className="text-xl font-bold text-slate-900">₹{Math.round(journey.total_fare_inr)}</div>
          <div className="text-sm font-medium text-slate-600">{Math.round(journey.total_time_min)} min</div>
        </div>
      </div>

      <div className="mt-2.5 flex flex-wrap items-center gap-2 text-xs text-slate-600">
        <span>{journey.transfers} transfer{journey.transfers === 1 ? '' : 's'}</span>
        <span>•</span>
        <span>{Math.round(journey.walking_distance_m)} m walk</span>
        <span className={`rounded border px-1.5 py-0.5 text-[11px] ${QUALITY_STYLE[journey.fare_label] || ''}`}>
          {journey.fare_label}
        </span>
        <span className={`rounded border px-1.5 py-0.5 text-[11px] ${QUALITY_STYLE[journey.time_label] || ''}`}>
          {journey.time_label}
        </span>
      </div>

      {/* Step-by-step timeline */}
      <div className="mt-3 space-y-2 border-t border-slate-100 pt-3">
        {journey.legs.map((leg, i) => (
          <div key={i} className="flex items-start gap-2.5 text-xs">
            <div className="mt-0.5 flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-slate-100">
              <ModeIcon mode={leg.mode} />
            </div>
            <div className="min-w-0 flex-1">
              <div className="flex items-center justify-between gap-2 font-medium text-slate-800">
                <span className="truncate">
                  {leg.mode === 'walk'
                    ? `Walk to ${leg.to_name}`
                    : `${leg.mode === 'metro' ? 'Metro' : leg.mode === 'bus' ? 'PMPML' : 'Ride'} ${leg.route_short_name || ''}`}
                </span>
                <span className="shrink-0 text-slate-500">
                  {Math.round(leg.duration_min)} min
                  {leg.fare_inr > 0 ? ` • ₹${Math.round(leg.fare_inr)}` : ''}
                </span>
              </div>
              <div className="truncate text-slate-500">
                {leg.from_name} → {leg.to_name}
                {leg.departure_time ? ` (${leg.departure_time}–${leg.arrival_time})` : ''}
              </div>
            </div>
          </div>
        ))}
      </div>

      <div className="mt-3 flex items-center justify-between border-t border-slate-100 pt-2.5">
        <button
          type="button"
          onClick={(e) => {
            e.stopPropagation()
            onExplain(journey, title.toLowerCase())
          }}
          className="inline-flex items-center gap-1 text-xs font-medium text-indigo-600 hover:text-indigo-800"
        >
          <Sparkles className="h-3.5 w-3.5" />
          Explain route
        </button>
        {selected && <span className="text-[11px] font-medium text-indigo-600">Shown on map</span>}
      </div>

      {explanation && (
        <div className="mt-2 rounded-xl bg-indigo-50 p-2.5 text-xs leading-relaxed text-indigo-950">
          {explanation}
        </div>
      )}
    </div>
  )
}
