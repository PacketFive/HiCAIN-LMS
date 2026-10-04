import { useQuery } from '@tanstack/react-query'
import { certificatesApi } from '../../api/client'
import { Award, Download, ExternalLink } from 'lucide-react'

export default function CertificatesPage() {
  const { data: certs, isLoading } = useQuery({
    queryKey: ['my-certs'],
    queryFn: () => certificatesApi.myCertificates().then(r => r.data),
  })

  const downloadPdf = async (token: string, courseTitle: string) => {
    const res = await certificatesApi.downloadPdf(token)
    const url = URL.createObjectURL(res.data)
    const a = document.createElement('a')
    a.href = url; a.download = `hicain-certificate-${courseTitle.toLowerCase().replace(/\s+/g, '-')}.pdf`
    a.click(); URL.revokeObjectURL(url)
  }

  if (isLoading) return <div className="max-w-4xl mx-auto px-4 py-20 text-brand-muted">Loading…</div>

  return (
    <div className="max-w-4xl mx-auto px-4 py-10">
      <div className="mb-8">
        <h1 className="text-3xl font-extrabold mb-2">My Certificates</h1>
        <p className="text-brand-muted">Certificates earned for completing PacketFive LMS courses</p>
      </div>

      {!certs?.length ? (
        <div className="card text-center py-16 text-brand-muted">
          <Award size={48} className="mx-auto mb-4 opacity-30"/>
          <p className="font-semibold mb-2">No certificates yet</p>
          <p className="text-sm">Complete any course to earn a verified certificate.</p>
        </div>
      ) : (
        <div className="grid sm:grid-cols-2 gap-5">
          {certs.map((c: any) => (
            <div key={c.id} className="card">
              <div className="flex items-start gap-3 mb-4">
                <Award size={24} className="text-amber-400 flex-shrink-0 mt-0.5"/>
                <div>
                  <h3 className="font-bold">{c.course_title}</h3>
                  <p className="text-sm text-brand-muted">Issued {new Date(c.issued_at).toLocaleDateString('en-US', { year: 'numeric', month: 'long', day: 'numeric' })}</p>
                </div>
              </div>
              <div className="flex gap-2">
                <button className="btn-outline text-sm py-1.5 flex-1 justify-center" onClick={() => downloadPdf(c.verify_token, c.course_title)}>
                  <Download size={14}/> PDF
                </button>
                <a href={c.verify_url} target="_blank" rel="noopener" className="btn-ghost text-sm py-1.5 flex-1 justify-center no-underline">
                  <ExternalLink size={14}/> Verify
                </a>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
