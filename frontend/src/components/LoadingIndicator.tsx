interface Props {
  label?: string
}

/** Status proses — teks + ikon, tidak hanya warna (aksesibilitas PRD 13.4). */
export default function LoadingIndicator({ label = 'Memproses' }: Props) {
  return (
    <div
      className="flex items-center gap-2 text-sm text-slate-600"
      role="status"
      aria-live="polite"
    >
      <svg
        className="h-4 w-4 animate-spin text-slate-500"
        viewBox="0 0 24 24"
        fill="none"
        aria-hidden="true"
      >
        <circle
          cx="12"
          cy="12"
          r="10"
          stroke="currentColor"
          strokeWidth="4"
          className="opacity-25"
        />
        <path
          d="M4 12a8 8 0 0 1 8-8"
          stroke="currentColor"
          strokeWidth="4"
          strokeLinecap="round"
        />
      </svg>
      <span>{label}…</span>
    </div>
  )
}
