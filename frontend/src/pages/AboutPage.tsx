import { KeyRound, ShieldCheck, FileSignature, AlertTriangle, Globe } from 'lucide-react'

const steps = [
  {
    icon: FileSignature,
    title: '1. SHA-256 Digital Fingerprint',
    text: 'Every PDF circular has a unique mathematical fingerprint (SHA-256 hash). Changing even one letter, number, or date changes the fingerprint completely.',
  },
  {
    icon: KeyRound,
    title: '2. RSA-3072 Private/Public Key Pair',
    text: 'Each authorised publisher has a 3072-bit RSA key pair. The private key stays locked on the server inside keys/ and signs circulars. The public key lives in the trusted registry so anyone can verify signatures without being able to forge them.',
  },
  {
    icon: ShieldCheck,
    title: '3. RSA-PSS Signature Verification',
    text: 'When you upload a PDF, CampusSeal does NOT trust the database alone — it mathematically verifies the detached RSA-PSS signature against the exact uploaded PDF bytes using the university public key.',
  },
  {
    icon: Globe,
    title: '4. Official Anna University Source Check',
    text: 'Campus Seal compares extracted document details, subject codes, regulations, and URLs against verified public Anna University sources (annauniv.edu) and clearly flags when external confirmation is needed.',
  },
]

export function AboutPage() {
  return (
    <div className="mx-auto max-w-5xl space-y-8 px-4 py-10 sm:px-6">
      <div className="rounded-xl bg-navy-900 p-8 text-white">
        <h1 className="text-3xl font-bold tracking-tight">About CampusSeal</h1>
        <p className="mt-3 max-w-3xl text-base leading-relaxed text-slate-200">
          CampusSeal is an Academic Circular Authenticity and Digital Tampering
          Detection System designed to stop fake exam notices, altered fee
          circulars, and forged college announcements.
        </p>
      </div>

      <div className="grid gap-5 md:grid-cols-2">
        {steps.map(({ icon: Icon, title, text }) => (
          <div key={title} className="rounded-xl border border-slate-200 bg-white p-6 shadow-xs">
            <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-navy-100 text-navy-800">
              <Icon className="h-5 w-5" />
            </div>
            <h2 className="mt-4 text-lg font-semibold text-navy-900">{title}</h2>
            <p className="mt-2 text-sm leading-relaxed text-slate-600">{text}</p>
          </div>
        ))}
      </div>

      <div className="rounded-xl border border-slate-200 bg-white p-6">
        <h2 className="text-lg font-bold text-navy-900">Verification Verdict Guide</h2>
        <div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-3 text-sm">
          <div className="rounded-lg border border-emerald-200 bg-emerald-50 p-3">
            <p className="font-bold text-emerald-800">AUTHENTIC</p>
            <p className="mt-1 text-xs text-emerald-900">
              Trusted public key verified the RSA-PSS signature on exact PDF bytes and the notice is active.
            </p>
          </div>
          <div className="rounded-lg border border-red-200 bg-red-50 p-3">
            <p className="font-bold text-red-800">TAMPERED</p>
            <p className="mt-1 text-xs text-red-900">
              Signature verification failed. One or more bytes were altered after official signing.
            </p>
          </div>
          <div className="rounded-lg border border-amber-200 bg-amber-50 p-3">
            <p className="font-bold text-amber-900">REVOKED</p>
            <p className="mt-1 text-xs text-amber-900">
              Once valid, but formally withdrawn or superseded by university administration.
            </p>
          </div>
          <div className="rounded-lg border border-amber-200 bg-amber-50 p-3">
            <p className="font-bold text-amber-900">UNTRUSTED SIGNER</p>
            <p className="mt-1 text-xs text-amber-900">
              Missing signature, unknown circular, or signing key is untrusted/deactivated.
            </p>
          </div>
          <div className="rounded-lg border border-red-200 bg-red-50 p-3">
            <p className="font-bold text-red-800">INVALID DOCUMENT</p>
            <p className="mt-1 text-xs text-red-900">
              Uploaded file is not a valid, readable PDF or exceeds the allowed size limit.
            </p>
          </div>
        </div>
      </div>

      <div className="flex items-start gap-3 rounded-xl border border-amber-200 bg-amber-50 p-5 text-sm text-amber-950">
        <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0 text-amber-700" />
        <p>
          <strong>Prototype Notice:</strong> Development signing keys generated
          in <code>keys/</code> are clearly flagged as <em>development keys</em>.
          In a production university deployment, private keys should be stored
          inside an HSM (Hardware Security Module) or cloud KMS with strict key
          rotation policies.
        </p>
      </div>
    </div>
  )
}
