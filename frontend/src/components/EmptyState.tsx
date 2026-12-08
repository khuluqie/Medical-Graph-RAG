interface Props {
  title: string
  description?: string
}

export default function EmptyState({ title, description }: Props) {
  return (
    <div className="flex h-full min-h-[160px] flex-col items-center justify-center gap-1 rounded-lg border border-dashed border-slate-300 bg-white p-6 text-center">
      <p className="text-sm font-medium text-slate-600">{title}</p>
      {description && (
        <p className="text-xs text-slate-500">{description}</p>
      )}
    </div>
  )
}
