import type { RelationDetail } from '../types'

interface Props {
  relation: RelationDetail
}

/** Detail relasi (klik edge) — hanya tipe + ujung aktual dari database. */
export default function RelationshipDetail({ relation }: Props) {
  return (
    <div className="rounded-lg border border-slate-200 bg-white p-3 text-sm">
      <h4 className="text-xs font-semibold uppercase tracking-wide text-slate-500">
        Relasi
      </h4>
      <p className="mt-1 font-mono text-slate-900">{relation.type}</p>
      <p className="mt-1 text-xs text-slate-600">
        {relation.source} → {relation.target}
      </p>
      {relation.id && (
        <p className="text-xs text-slate-500">id_relasi: {relation.id}</p>
      )}
      <p className="mt-1 text-xs text-slate-600">
        Ujung lain: {relation.other.name || relation.other.id} ({relation.other.label})
      </p>
    </div>
  )
}
