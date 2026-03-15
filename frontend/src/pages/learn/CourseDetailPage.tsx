import { useParams, Link, useNavigate } from 'react-router-dom'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { coursesApi } from '../../api/client'
import { useAuthStore } from '../../store/authStore'
import { BookOpen, Play, Lock, CheckCircle, Clock, Users, Award } from 'lucide-react'
import toast from 'react-hot-toast'

export default function CourseDetailPage() {
  const { slug } = useParams<{ slug: string }>()
  const { user } = useAuthStore()
  const navigate = useNavigate()
  const qc = useQueryClient()

  const { data: course, isLoading } = useQuery({
    queryKey: ['course', slug],
    queryFn: () => coursesApi.get(slug!).then(r => r.data),
    enabled: !!slug,
  })

  const enrollMut = useMutation({
    mutationFn: () => coursesApi.enroll(slug!),
    onSuccess: () => {
      toast.success('Enrolled! Start learning →')
      qc.invalidateQueries({ queryKey: ['course', slug] })
    },
    onError: (e: any) => toast.error(e.response?.data?.detail || 'Enrollment failed'),
  })

  if (isLoading) return <div className="max-w-4xl mx-auto px-4 py-20 text-brand-muted">Loading…</div>
  if (!course) return <div className="max-w-4xl mx-auto px-4 py-20 text-brand-muted">Course not found.</div>

  const totalLessons = course.modules?.reduce((n: number, m: any) => n + (m.lessons?.length || 0), 0) || 0

  return (
    <div className="max-w-5xl mx-auto px-4 py-10">
      <div className="grid md:grid-cols-3 gap-8">
        {/* Main content */}
        <div className="md:col-span-2">
          <div className="flex gap-2 flex-wrap mb-4">
            <span className="badge badge-blue">{course.level}</span>
            {course.is_free && <span className="badge badge-green">Free</span>}
            {course.tags?.map((t: string) => <span key={t} className="badge badge-blue">{t}</span>)}
          </div>
          <h1 className="text-3xl font-extrabold mb-2">{course.title}</h1>
          {course.subtitle && <p className="text-lg text-brand-muted mb-4">{course.subtitle}</p>}
          <div className="flex gap-5 text-sm text-brand-muted mb-6">
            <span className="flex items-center gap-1.5"><BookOpen size={14}/>{totalLessons} lessons</span>
            <span className="flex items-center gap-1.5"><Users size={14}/>{course.enrolled_count} enrolled</span>
            <span className="flex items-center gap-1.5">by {course.instructor?.full_name || course.instructor?.username}</span>
          </div>

          {course.description && (
            <div className="mb-8">
              <h2 className="text-lg font-bold mb-3">About this course</h2>
              <p className="text-brand-muted leading-relaxed">{course.description}</p>
            </div>
          )}

          {/* Curriculum */}
          <div>
            <h2 className="text-lg font-bold mb-4">Curriculum</h2>
            <div className="space-y-3">
              {course.modules?.map((mod: any) => (
                <div key={mod.id} className="border border-brand-border rounded-xl overflow-hidden">
                  <div className="bg-brand-surface2 px-4 py-3 font-semibold text-sm">{mod.title}</div>
                  <div className="divide-y divide-brand-border">
                    {mod.lessons?.map((lesson: any) => (
                      <LessonRow key={lesson.id} lesson={lesson} slug={slug!} isEnrolled={course.is_enrolled} />
                    ))}
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>

        {/* Sidebar */}
        <div>
          <div className="card sticky top-20">
            {course.thumbnail_url && (
              <img src={course.thumbnail_url} alt={course.title} className="w-full rounded-lg mb-4 aspect-video object-cover" />
            )}
            {course.is_enrolled ? (
              <div>
                <div className="flex items-center gap-2 text-brand-green text-sm font-semibold mb-3">
                  <CheckCircle size={16}/> You're enrolled
                </div>
                {course.modules?.[0]?.lessons?.[0] && (
                  <button className="btn-primary w-full justify-center"
                    onClick={() => navigate(`/learn/${slug}/lessons/${course.modules[0].lessons[0].id}`)}>
                    <Play size={16}/> Continue Learning
                  </button>
                )}
              </div>
            ) : (
              <div>
                <div className="text-2xl font-extrabold mb-1">{course.is_free ? 'Free' : 'Premium'}</div>
                {user ? (
                  <button className="btn-primary w-full justify-center" onClick={() => enrollMut.mutate()} disabled={enrollMut.isPending}>
                    {enrollMut.isPending ? 'Enrolling…' : 'Enroll Now — Free'}
                  </button>
                ) : (
                  <Link to="/register" className="btn-primary w-full justify-center text-center block">
                    Sign up to Enroll
                  </Link>
                )}
              </div>
            )}
            <div className="mt-4 space-y-2 text-sm text-brand-muted">
              <div className="flex items-center gap-2"><Award size={14}/> Certificate on completion</div>
              <div className="flex items-center gap-2"><Clock size={14}/> Self-paced</div>
              <div className="flex items-center gap-2"><BookOpen size={14}/>{totalLessons} lessons</div>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}

function LessonRow({ lesson, slug, isEnrolled }: { lesson: any; slug: string; isEnrolled: boolean }) {
  const navigate = useNavigate()
  const accessible = lesson.is_preview || isEnrolled
  const icon = accessible ? <Play size={14} className="text-brand-blue"/> : <Lock size={14} className="text-brand-muted"/>

  return (
    <button
      className={`w-full flex items-center gap-3 px-4 py-3 text-left text-sm transition-colors ${accessible ? 'hover:bg-brand-surface2 cursor-pointer' : 'opacity-60 cursor-not-allowed'}`}
      onClick={() => accessible && navigate(`/learn/${slug}/lessons/${lesson.id}`)}
    >
      {icon}
      <span className="flex-1">{lesson.title}</span>
      {lesson.is_preview && <span className="badge badge-green text-xs">Preview</span>}
      {lesson.has_quiz && <span className="badge badge-amber text-xs">Quiz</span>}
      {lesson.video_duration_seconds && (
        <span className="text-xs text-brand-muted">{Math.round(lesson.video_duration_seconds / 60)}m</span>
      )}
    </button>
  )
}
