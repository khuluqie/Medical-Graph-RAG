import { describe, it, expect } from 'vitest'
import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import App from '../App'
import { ApiError } from '../api/client'

// Mock modul API — mock HANYA di unit test (PRD: tidak ada mock di produksi).
vi.mock('../api/client', async () => {
  const actual = await vi.importActual<typeof import('../api/client')>('../api/client')
  return {
    ...actual,
    fetchHealth: vi.fn(),
    sendChat: vi.fn(),
    fetchNodeDetail: vi.fn(),
  }
})

import { fetchHealth, sendChat, fetchNodeDetail } from '../api/client'

const healthOk = {
  status: 'ok',
  services: { neo4j: 'connected', ollama: 'available', llm: 'configured' },
}

const chatOk = {
  request_id: 'r1',
  conversation_id: 'c1',
  answer: 'Gejala demam berdarah meliputi demam dan nyeri.',
  retrieval_status: 'hybrid' as const,
  insufficient_evidence: false,
  disclaimer: 'Informasi edukatif, bukan pengganti konsultasi.',
  sources: [
    {
      chunk_id: 'CHUNK_1',
      document_id: 'DOC_1',
      title: 'Dengue',
      url: 'https://example.org/dengue',
      excerpt: 'Kutipan evidence nyata.',
      score: 0.82,
      origin: 'both',
      evidence_id: 'E1',
    },
  ],
  graph: {
    nodes: [
      { id: 'N1', label: 'Penyakit', name: 'Dengue', properties: {} },
      { id: 'N2', label: 'Gejala', name: 'demam', properties: {} },
    ],
    edges: [{ id: 'R1', source: 'N1', target: 'N2', type: 'MEMILIKI_GEJALA' }],
  },
  timings: {
    query_understanding_ms: 1,
    graph_retrieval_ms: 2,
    vector_retrieval_ms: 3,
    generation_ms: 4,
    total_ms: 10,
  },
  warnings: [],
}

describe('layout aplikasi', () => {
  it('merender header dan kedua panel', async () => {
    vi.mocked(fetchHealth).mockResolvedValue(healthOk)
    render(<App />)
    expect(screen.getByText(/Medical GraphRAG/i)).toBeInTheDocument()
    expect(
      screen.getByRole('heading', { name: 'Percakapan' }),
    ).toBeInTheDocument()
    expect(
      screen.getByRole('heading', { name: /Knowledge Graph/i }),
    ).toBeInTheDocument()
    await waitFor(() =>
      expect(screen.getByText(/connected/i)).toBeInTheDocument(),
    )
  })
})

describe('submit pertanyaan', () => {
  it('mengirim pesan dan merender jawaban + sources', async () => {
    vi.mocked(fetchHealth).mockResolvedValue(healthOk)
    vi.mocked(sendChat).mockResolvedValue(chatOk)
    render(<App />)

    const input = screen.getByPlaceholderText(/Ketik pertanyaan/i)
    fireEvent.change(input, { target: { value: 'Apa gejala demam berdarah?' } })
    fireEvent.keyDown(input, { key: 'Enter', code: 'Enter' })

    await waitFor(() => expect(sendChat).toHaveBeenCalled())
    const sent = vi.mocked(sendChat).mock.calls[0][0]
    expect(sent.message).toBe('Apa gejala demam berdarah?')
    expect(
      await screen.findByText(/Gejala demam berdarah meliputi/i),
    ).toBeInTheDocument()
    expect(screen.getAllByText('Dengue').length).toBeGreaterThan(0)
    expect(screen.getByText(/Kutipan evidence nyata/i)).toBeInTheDocument()
    expect(screen.getByText(/E1/)).toBeInTheDocument()
  })

  it('menampilkan status loading saat request berlangsung', async () => {
    vi.mocked(fetchHealth).mockResolvedValue(healthOk)
    let resolveChat: (v: typeof chatOk) => void = () => {}
    vi.mocked(sendChat).mockReturnValue(
      new Promise((r) => {
        resolveChat = r
      }),
    )
    render(<App />)
    const input = screen.getByPlaceholderText(/Ketik pertanyaan/i)
    fireEvent.change(input, { target: { value: 'tanya' } })
    fireEvent.keyDown(input, { key: 'Enter', code: 'Enter' })

    expect(await screen.findByText(/Menganalisis/i)).toBeInTheDocument()
    resolveChat(chatOk)
    await waitFor(() =>
      expect(screen.queryByText(/Menganalisis/i)).not.toBeInTheDocument(),
    )
  })

  it('menampilkan error state dan bisa retry saat API gagal', async () => {
    vi.mocked(fetchHealth).mockResolvedValue(healthOk)
    vi.mocked(sendChat).mockRejectedValueOnce(
      new ApiError(500, 'INTERNAL_ERROR', 'Terjadi kesalahan internal.', 'rid'),
    )
    render(<App />)
    const input = screen.getByPlaceholderText(/Ketik pertanyaan/i)
    fireEvent.change(input, { target: { value: 'tanya gagal' } })
    fireEvent.keyDown(input, { key: 'Enter', code: 'Enter' })

    expect(await screen.findByText(/Terjadi kesalahan internal/i)).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /coba lagi/i })).toBeInTheDocument()

    vi.mocked(sendChat).mockResolvedValueOnce(chatOk)
    fireEvent.click(screen.getByRole('button', { name: /coba lagi/i }))
    expect(await screen.findByText(/Gejala demam berdarah/i)).toBeInTheDocument()
  })

  it('menolak submit kosong', async () => {
    vi.mocked(fetchHealth).mockResolvedValue(healthOk)
    render(<App />)
    const input = screen.getByPlaceholderText(/Ketik pertanyaan/i) as HTMLInputElement
    expect(input.value).toBe('')
    fireEvent.keyDown(input, { key: 'Enter', code: 'Enter' })
    expect(sendChat).not.toHaveBeenCalled()
  })
})

describe('graph panel', () => {
  it('merender node dan edge hasil retrieval (via mock Cytoscape)', async () => {
    vi.mocked(fetchHealth).mockResolvedValue(healthOk)
    vi.mocked(sendChat).mockResolvedValue(chatOk)
    render(<App />)
    const input = screen.getByPlaceholderText(/Ketik pertanyaan/i)
    fireEvent.change(input, { target: { value: 'tanya' } })
    fireEvent.keyDown(input, { key: 'Enter', code: 'Enter' })

    // Fallback list/table selalu ada (aksesibilitas PRD 12.2/13.4).
    expect(await screen.findByText(/MEMILIKI_GEJALA/i)).toBeInTheDocument()
    expect(screen.getAllByText(/Dengue/i).length).toBeGreaterThan(0)
  })

  it('menampilkan empty state bila tidak ada graph evidence', async () => {
    vi.mocked(fetchHealth).mockResolvedValue(healthOk)
    vi.mocked(sendChat).mockResolvedValue({
      ...chatOk,
      retrieval_status: 'no_evidence',
      sources: [],
      graph: { nodes: [], edges: [] },
      answer: 'Maaf, dataset tidak menyediakan informasi yang memadai.',
      insufficient_evidence: true,
    })
    render(<App />)
    const input = screen.getByPlaceholderText(/Ketik pertanyaan/i)
    fireEvent.change(input, { target: { value: 'zzqq' } })
    fireEvent.keyDown(input, { key: 'Enter', code: 'Enter' })

    expect(await screen.findByText(/Tidak ada graph/i)).toBeInTheDocument()
  })
})

describe('detail node', () => {
  it('memuat dan menampilkan detail node saat diklik', async () => {
    vi.mocked(fetchHealth).mockResolvedValue(healthOk)
    vi.mocked(sendChat).mockResolvedValue(chatOk)
    vi.mocked(fetchNodeDetail).mockResolvedValue({
      id: 'N1',
      labels: ['Penyakit'],
      properties: { nama: 'Dengue', deskripsi: 'viral infection' },
      relations: [
        {
          id: 'R1',
          type: 'MEMILIKI_GEJALA',
          source: 'N1',
          target: 'N2',
          other: { id: 'N2', label: 'Gejala', name: 'demam' },
        },
      ],
      truncated: false,
    })
    render(<App />)
    const input = screen.getByPlaceholderText(/Ketik pertanyaan/i)
    fireEvent.change(input, { target: { value: 'tanya' } })
    fireEvent.keyDown(input, { key: 'Enter', code: 'Enter' })

    const nodeBtn = await screen.findByRole('button', { name: /Dengue/i })
    fireEvent.click(nodeBtn)

    expect(await screen.findByText(/viral infection/i)).toBeInTheDocument()
    expect(fetchNodeDetail).toHaveBeenCalledWith('N1', expect.anything())
  })
})
