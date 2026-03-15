import { useParams, useNavigate } from 'react-router-dom'
import { useQuery, useMutation } from '@tanstack/react-query'
import { coursesApi } from '../../api/client'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import { useState } from 'react'
import { CheckCircle, ChevronRight, ChevronLeft, PlayCircle, FileText, FlaskConical } from 'lucide-react'
import toast from 'react-hot-toast'
import QuizPanel from '../../components/quiz/QuizPanel'

export default function LessonViewerPage() {
  const { slug, lessonId } = useParams<{ slug: string; lessonId: string }>()
  const navigate = useNavigate()
  const [showQuiz, setShowQuiz] = useState(false)

  const { data: lesson, isLoading } = useQuery({
    queryKey: ['lesson', slug, lessonId],
    queryFn: () => coursesApi.getLesson(slug!, lessonId!).then(r => r.data),
    enabled: !!slug && !!lessonId,
  })

  const { data: course } = useQuery({
    queryKey: ['course', slug],
    queryFn: () => coursesApi.get(slug!).then(r => r.data),
    enabled: !!slug,
  })

  const progressMut = useMutation({
    mutationFn: ({ completed, watchSeconds }: { completed: boolean; watchSeconds?: number }) =>
      coursesApi.updateProgress(slug!, lessonId!, completed, watchSeconds),
    onSuccess: () => toast.success('Progress saved'),
  })

  // All lessons flat list for prev/next navigation
  const allLessons = course?.modules?.flatMap((m: any) => m.lessons || []) || []
  const currentIdx = allLessons.findIndex((l: any) => l.id === lessonId)
  const prevLesson = currentIdx > 0 ? allLessons[currentIdx - 1] : null
  const nextLesson = currentIdx < allLessons.length - 1 ? allLessons[currentIdx + 1] : null

  if (isLoading) return <div className="flex items-center justify-center h-64 text-brand-muted">Loading lesson…</div>
  if (!lesson) return <div className="text-center py-20 text-brand-muted">Lesson not found.</div>

  return (
    <div className="max-w-7xl mx-auto px-4 py-6 grid md:grid-cols-4 gap-6">
      {/* ── Sidebar: curriculum ── */}
      <aside className="md:col-span-1 order-2 md:order-1">
        <div className="sticky top-20 max-h-[calc(100vh-6rem)] overflow-y-auto">
          <h3 className="font-bold text-sm mb-3 text-brand-muted uppercase tracking-wide">Course Content</h3>
          <div className="space-y-2">
            {course?.modules?.map((mod: any) => (
              <div key={mod.id}>
                <p className="text-xs font-semibold text-brand-muted uppercase tracking-wide py-1.5 px-2">{mod.title}</p>
                {mod.lessons?.map((l: any) => (
                  <button key={l.id} onClick={() => navigate(`/learn/${slug}/lessons/${l.id}`)}
                    className={`sidebar-link w-full ${l.id === lessonId ? 'active' : ''}`}>
                    {l.lesson_type === 'video' ? <PlayCircle size={13}/> : <FileText size={13}/>}
                    <span className="truncate text-xs">{l.title}</span>
                  </button>
                ))}
              </div>
            ))}
          </div>
        </div>
      </aside>

      {/* ── Main content ── */}
      <main className="md:col-span-3 order-1 md:order-2">
        <h1 className="text-2xl font-extrabold mb-4">{lesson.title}</h1>

        {/* Video */}
        {lesson.lesson_type === 'video' && lesson.video_url && (
          <div className="aspect-video w-full mb-6 rounded-xl overflow-hidden bg-black">
            <iframe src={lesson.video_url} className="w-full h-full" allowFullScreen title={lesson.title} />
          </div>
        )}

        {/* Markdown content */}
        {lesson.content_md && (
          <div className="prose prose-invert max-w-none mb-8 text-brand-muted leading-relaxed">
            <ReactMarkdown remarkPlugins={[remarkGfm]}>{lesson.content_md}</ReactMarkdown>
          </div>
        )}

        {/* Quiz toggle */}
        {lesson.has_quiz && !showQuiz && (
          <button className="btn-outline mb-6" onClick={() => setShowQuiz(true)}>
            <FlaskConical size={16}/> Take Quiz
          </button>
        )}
        {showQuiz && <QuizPanel slug={slug!} lessonId={lessonId!} onComplete={() => progressMut.mutate({ completed: true })} />}

        {/* Actions */}
        <div className="flex items-center justify-between pt-6 border-t border-brand-border mt-8">
          <button className="btn-outline" disabled={!prevLesson} onClick={() => prevLesson && navigate(`/learn/${slug}/lessons/${prevLesson.id}`)}>
            <ChevronLeft size={16}/> Previous
          </button>
          <button className="btn-ghost text-sm flex items-center gap-2 text-brand-green" onClick={() => progressMut.mutate({ completed: true })}>
            <CheckCircle size={16}/> Mark complete
          </button>
          <button className="btn-primary" disabled={!nextLesson} onClick={() => nextLesson && navigate(`/learn/${slug}/lessons/${nextLesson.id}`)}>
            Next <ChevronRight size={16}/>
          </button>
        </div>
      </main>
    </div>
  )
}
