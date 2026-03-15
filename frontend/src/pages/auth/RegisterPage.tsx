import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { useMutation } from '@tanstack/react-query'
import { authApi } from '../../api/client'
import GoogleSignInButton from '../../components/auth/GoogleSignInButton'
import toast from 'react-hot-toast'

export default function RegisterPage() {
  const [form, setForm] = useState({ username: '', email: '', password: '', full_name: '' })
  const navigate = useNavigate()

  const registerMut = useMutation({
    mutationFn: () => authApi.register(form),
    onSuccess: () => {
      toast.success('Check your email for the verification code!')
      navigate(`/verify-email?email=${encodeURIComponent(form.email)}`)
    },
    onError: (e: any) => toast.error(e.response?.data?.detail || 'Registration failed'),
  })

  const set = (k: keyof typeof form) => (e: React.ChangeEvent<HTMLInputElement>) => setForm(f => ({ ...f, [k]: e.target.value }))

  return (
    <div className="min-h-screen flex items-center justify-center px-4 py-16">
      <div className="w-full max-w-sm">
        <div className="text-center mb-8">
          <Link to="/" className="inline-flex items-baseline gap-1 font-extrabold text-2xl no-underline mb-4">
            <span className="text-brand-blue">Hi</span><span className="text-brand-green2">CAIN</span>
            <span className="text-brand-muted text-sm font-normal ml-1">LMS</span>
          </Link>
          <h1 className="text-2xl font-extrabold">Create your account</h1>
          <p className="text-brand-muted text-sm mt-1">Free forever. No credit card needed.</p>
        </div>

        {/* Google SSO — fastest way to sign up */}
        <div className="mb-4">
          <GoogleSignInButton label="Sign up with Google" />
        </div>

        {/* Divider */}
        <div className="flex items-center gap-3 mb-4">
          <div className="flex-1 h-px bg-white/10" />
          <span className="text-xs text-brand-muted">or register with email</span>
          <div className="flex-1 h-px bg-white/10" />
        </div>

        <form className="card space-y-4" onSubmit={e => { e.preventDefault(); registerMut.mutate() }}>
          <div>
            <label className="label">Full name (optional)</label>
            <input className="input" type="text" placeholder="Ada Lovelace" value={form.full_name} onChange={set('full_name')} />
          </div>
          <div>
            <label className="label">Username</label>
            <input className="input" type="text" placeholder="ada-lovelace" value={form.username} onChange={set('username')} required />
          </div>
          <div>
            <label className="label">Email</label>
            <input className="input" type="email" placeholder="you@example.com" value={form.email} onChange={set('email')} required />
          </div>
          <div>
            <label className="label">Password</label>
            <input className="input" type="password" placeholder="Min. 8 characters" value={form.password} onChange={set('password')} required minLength={8} />
          </div>
          <button type="submit" className="btn-primary w-full justify-center" disabled={registerMut.isPending}>
            {registerMut.isPending ? 'Creating account…' : 'Create account'}
          </button>
          <p className="text-center text-sm text-brand-muted">
            Already have an account?{' '}
            <Link to="/login" className="text-brand-blue">Sign in</Link>
          </p>
        </form>
      </div>
    </div>
  )
}
